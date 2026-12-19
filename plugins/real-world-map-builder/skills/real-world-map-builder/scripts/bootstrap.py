"""Install a per-user map runtime and agent skill, without administrator privileges."""

import argparse, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from uuid import uuid4

scripts = Path(__file__).resolve().parent
skill = scripts.parent
name = "real-world-map-builder"
version = "5.2.2"
label = f"blender-{version}-windows-x64"
checksum = "3849d17a682cba006075aaa3f3597ecb5c9c30ec31035b2e092c53e40679b535"
modules = "import cv2,numpy,scipy.optimize,psutil,shapely;assert hasattr(shapely,'constrained_delaunay_triangles')"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def probe(program, *args):
    if not program or not Path(program).is_file():
        return False
    try:
        return (
            subprocess.run(
                [str(program), *args],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=45,
            ).returncode
            == 0
        )
    except (OSError, subprocess.TimeoutExpired):
        return False


def blender(home, explicit, configured):
    portable = home / label / "blender.exe"
    if explicit:
        options = [explicit]
    else:
        options = [configured, shutil.which("blender"), portable]
        if os.name == "nt":
            base = (
                Path(os.environ.get("ProgramFiles", "C:/Program Files"))
                / "Blender Foundation"
            )
            options.extend(sorted(base.glob("Blender */blender.exe"), reverse=True))
        else:
            options.append("/Applications/Blender.app/Contents/MacOS/Blender")
    for option in options:
        if option and probe(option, "--version"):
            return str(Path(option).resolve())
    if (
        explicit
        or os.name != "nt"
        or platform.machine().lower() not in ("amd64", "x86_64")
    ):
        raise RuntimeError("Supply a working Blender executable with --blender PATH")
    if portable.parent.exists():
        raise RuntimeError("Incomplete existing Blender. Check " + str(portable.parent))
    cache = home / "cache"
    cache.mkdir(exist_ok=True)
    archive = cache / (label + ".zip")
    if not archive.is_file() or digest(archive) != checksum:
        print("Downloading portable Blender", version, flush=True)
        url = f"https://download.blender.org/release/Blender5.2/{label}.zip"
        with tempfile.TemporaryDirectory(dir=cache) as td:
            tmp = Path(td) / archive.name
            subprocess.run(
                [
                    "curl.exe",
                    "-fsSL",
                    "--proto",
                    "=https",
                    "--retry",
                    "2",
                    "--max-time",
                    "1200",
                    "-o",
                    str(tmp),
                    url,
                ],
                check=True,
            )
            if digest(tmp) != checksum:
                raise RuntimeError("Blender checksum mismatch")
            tmp.replace(archive)
    print("Extracting verified Blender archive", flush=True)
    with tempfile.TemporaryDirectory(dir=home) as td:
        with zipfile.ZipFile(archive) as z:
            if (
                shutil.disk_usage(home).free
                < sum(i.file_size for i in z.infolist()) + 100_000_000
            ):
                raise RuntimeError("Insufficient space for Blender")
            z.extractall(td)
        (Path(td) / label).rename(portable.parent)
    if not probe(portable, "--version"):
        raise RuntimeError("Blender startup failed")
    return str(portable)


def files(folder):
    return {
        p.relative_to(folder): digest(p)
        for p in folder.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and p.suffix not in (".pyc", ".pyo")
    }


def check_target(dest, upgrade):
    if dest.is_symlink() or (hasattr(dest, "is_junction") and dest.is_junction()):
        raise RuntimeError("Review linked destination: " + str(dest))
    if not dest.exists():
        return True
    if dest.resolve() == skill or files(dest) == files(skill):
        return False
    if not upgrade or not (dest / "SKILL.md").is_file():
        raise RuntimeError(
            f"Existing files at {dest}. Use --upgrade to keep a backup and replace a previous skill."
        )
    return True


def put(dest, upgrade):
    if not check_target(dest, upgrade):
        print("Already installed:", dest)
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        stage = Path(td) / name
        shutil.copytree(
            skill, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")
        )
        if files(stage) != files(skill):
            raise RuntimeError("Copy verification failed")
        backup = None
        if dest.exists():
            backup = dest.parent.parent / "rwm-backups" / (name + "-" + uuid4().hex)
            backup.parent.mkdir(exist_ok=True)
            dest.rename(backup)
            print("Previous skill preserved at", backup)
        try:
            stage.rename(dest)
        except Exception:
            if backup and not dest.exists():
                backup.rename(dest)
            raise
    print("Installed:", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=["all", "shared", "claude"], default="all")
    parser.add_argument("--runtime-only", action="store_true")
    parser.add_argument("--upgrade", action="store_true")
    parser.add_argument("--blender", type=Path)
    for k in ("scan", "hunyuan", "paint"):
        parser.add_argument("--" + k, action="store_true")
    parser.add_argument("--run", nargs=argparse.REMAINDER)
    a = parser.parse_args()
    if a.run is not None:
        a.runtime_only = True
    profile = Path.home()
    settings = Path(
        os.environ.get("RWM_CONFIG", profile / ".config" / name / "config.json")
    ).resolve()
    cfg = (
        json.loads(settings.read_text(encoding="utf-8-sig"))
        if settings.exists()
        else {}
    )
    home = Path(
        os.environ.get("RWM_HOME", cfg.get("home", settings.parent / "runtime"))
    ).resolve()
    if cfg.get("home") and Path(cfg["home"]).resolve() != home:
        raise RuntimeError(
            "RWM_HOME conflicts with configuration. Set RWM_CONFIG to a separate file."
        )
    dests = []
    if not a.runtime_only:
        if a.agent != "claude":
            dests.append(profile / ".agents" / "skills" / name)
        if a.agent != "shared":
            dests.append(profile / ".claude" / "skills" / name)
    for dest in dests:
        check_target(dest, a.upgrade)
    home.mkdir(parents=True, exist_ok=True)
    default_py = (
        home / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    py = Path(cfg.get("python", default_py))
    if a.run is not None:
        args = a.run or ["doctor"]
        if args[0] in ("streetfree", "streetshots", "streetview", "--help", "-h"):
            return subprocess.call([sys.executable, str(scripts / "rwm.py"), *args])
        if (
            py.is_file()
            and Path(cfg.get("blender", "")).is_file()
            and probe(py, "-c", modules)
        ):
            return subprocess.call([str(py), str(scripts / "rwm.py"), *args])
    extras = ["--" + k for k in ("scan", "hunyuan", "paint") if getattr(a, k)]
    if extras or not probe(py, "-c", modules):
        if py.resolve() != default_py.resolve():
            raise RuntimeError(
                "Custom Python environment needs dependencies. Select a separate RWM_CONFIG."
            )
        if not shutil.which("uv"):
            raise RuntimeError("Install uv or use Install.cmd on Windows x64")
        if (a.hunyuan or a.paint) and not shutil.which("git"):
            raise RuntimeError("Install Git first for Hunyuan")
        subprocess.run(
            [sys.executable, str(scripts / "runtime_setup.py"), str(home), *extras],
            check=True,
            stdout=sys.stderr,
        )
    subprocess.run([str(py), "-c", modules], check=True)
    import contextlib

    with contextlib.redirect_stdout(sys.stderr):
        exe = blender(home, a.blender, cfg.get("blender"))
    cfg.update(home=str(home), blender=exe)
    settings.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=settings.parent) as td:
        staged = Path(td) / "config.json"
        staged.write_text(json.dumps(cfg, indent=2), encoding="utf8")
        env = dict(os.environ, RWM_CONFIG=str(staged), RWM_HOME=str(home))
        info = json.loads(
            subprocess.check_output(
                [str(py), str(scripts / "rwm.py"), "doctor"], env=env
            )
        )
        required = ["python", "blender"]
        if a.scan:
            required += [
                "colmap",
                "InterfaceCOLMAP",
                "DensifyPointCloud",
                "ReconstructMesh",
                "TextureMesh",
            ]
        absent = sorted(set(info["missing"]) & set(required))
        if absent:
            raise RuntimeError("Missing tools: " + ", ".join(absent))
        if a.hunyuan or a.paint:
            flags = info["weights_present"]
            if not all(v for k, v in flags.items() if a.paint or "dit" in k):
                raise RuntimeError("Missing model weights")
        if (
            not settings.exists()
            or json.loads(settings.read_text(encoding="utf-8-sig")) != cfg
        ):
            if settings.exists():
                shutil.copy2(
                    settings, settings.with_name("config-" + uuid4().hex + ".bak")
                )
            staged.replace(settings)
    for dest in dests:
        put(dest, a.upgrade)
    if a.run is not None:
        return subprocess.call([str(py), str(scripts / "rwm.py"), *args])
    print(
        "Ready. Restart your agent if needed.\nPython:",
        py,
        "\nBlender:",
        exe,
        "\nSettings:",
        settings,
    )


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        sys.exit("Setup failed: " + str(e))
