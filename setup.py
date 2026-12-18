"""Optional portable tool bootstrap. Run explicitly from a trusted checkout."""

import argparse, hashlib, json, os, shutil, subprocess, zipfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("home", type=Path)
p.add_argument("--scan", action="store_true")
p.add_argument("--hunyuan", action="store_true")
p.add_argument("--paint", action="store_true")
p.add_argument("--torch-index", default="https://download.pytorch.org/whl/cu124")
a = p.parse_args()
home = a.home.resolve()
home.mkdir(parents=True, exist_ok=True)


def run(*cmd):
    subprocess.run([str(i) for i in cmd], check=True)


def sha(path):
    with path.open("rb") as reader:
        return hashlib.file_digest(reader, "sha256").hexdigest()


def fetch(url, dest, checksum=None, size=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".partial")
    if dest.exists():
        if checksum and sha(dest) != checksum:
            raise ValueError("Unexpected local file " + str(dest))
        if size and dest.stat().st_size != size:
            raise ValueError("Unexpected size " + str(dest))
        return
    for i in range(10):
        result = subprocess.run(
            [
                "curl",
                "--fail",
                "--location",
                "--silent",
                "--show-error",
                "--continue-at",
                "-",
                "--output",
                str(tmp),
                url + "?download=true&attempt=" + str(i),
            ]
        )
        if result.returncode == 0 or (
            size and tmp.exists() and tmp.stat().st_size == size
        ):
            break
    else:
        raise RuntimeError("Download failed: " + url)
    if size and tmp.stat().st_size != size:
        raise ValueError("Incomplete file " + url)
    if checksum and sha(tmp) != checksum:
        raise ValueError("Invalid hash " + url)
    tmp.rename(dest)


if a.scan:
    if os.name != "nt":
        p.error("Install native COLMAP and OpenMVS binaries on PATH on Unix.")
    for name, rel, digest in [
        (
            "colmap",
            "colmap/colmap/releases/download/4.2.1/colmap-x64-windows-nocuda.zip",
            "c493d88cb4a43f21afba42cb55bf786e5434a0420e73db0ba1454c5d8b3686ae",
        ),
        (
            "openmvs",
            "cdcseacave/openMVS/releases/download/v2.4.0/OpenMVS_Windows_x64.zip",
            "0c31660c15c9ebc4c106873cf67564d9570d404aef7a6403451da1b6178b2167",
        ),
    ]:
        dest = home / (name + ".zip")
        fetch("https://github.com/" + rel, dest, digest)
        if not (home / name).exists():
            with zipfile.ZipFile(dest) as z:
                z.extractall(home / name)
py = home / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if not py.exists():
    run("uv", "venv", "--python", "3.11", home / "venv")


def install(*deps):
    run("uv", "pip", "install", "--python", py, *deps)


install("-r", Path(__file__).with_name("requirements.txt"))
if a.hunyuan or a.paint:
    repo = home / "Hunyuan3D-2"
    revision = "f8db63096c8282cb27354314d896feba5ba6ff8a"
    if not repo.exists():
        run("git", "init", repo)
        run(
            "git",
            "-C",
            repo,
            "fetch",
            "--depth",
            "1",
            "https://github.com/Tencent-Hunyuan/Hunyuan3D-2.git",
            revision,
        )
        run("git", "-C", repo, "checkout", "--detach", revision)
    if (
        subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip()
        != revision
    ):
        raise RuntimeError("Expected pinned Hunyuan checkout")
    install("torch==2.6.0", "torchvision==0.21.0", "--index-url", a.torch_index)
    install("-r", Path(__file__).with_name("requirements-hunyuan.txt"))
    folder = "hunyuan3d-dit-v2-mini-turbo"
    for name, digest in [
        (
            "model.fp16.safetensors",
            "bdbcef30dd0149a281e17d5b5b1fdad1122c904e098a42f3100e04e03c247bc4",
        ),
        (
            "config.yaml",
            "be28205844da01bd5d3c5ba5160f5886fb9765d542483f9d12bda8f17324db5e",
        ),
    ]:
        fetch(
            "https://huggingface.co/tencent/Hunyuan3D-2mini/resolve/f90a0f7df7d5e6f71109cf333f6a95a0ae3194a6/"
            + folder
            + "/"
            + name,
            home / "models" / folder / name,
            digest,
        )
if a.paint:
    rev = "9cd649ba6913f7a852e3286bad86bfa9a2d83dcf"
    manifest = json.loads(
        subprocess.check_output(
            [
                "curl",
                "-fsSL",
                "https://huggingface.co/api/models/tencent/Hunyuan3D-2/revision/"
                + rev
                + "?blobs=true",
            ]
        )
    )
    if manifest["sha"] != rev:
        raise ValueError("Wrong model revision")
    for entry in manifest["siblings"]:
        n = entry["rfilename"]
        if not n.startswith(
            ("hunyuan3d-paint-v2-0-turbo/", "hunyuan3d-delight-v2-0/")
        ) or n.endswith(
            ("unet/diffusion_pytorch_model.bin", "README.md", ".gitattributes")
        ):
            continue
        if not (home / "models" / n).resolve().is_relative_to(home / "models"):
            raise ValueError(n)
        fetch(
            "https://huggingface.co/tencent/Hunyuan3D-2/resolve/" + rev + "/" + n,
            home / "models" / n,
            entry.get("lfs", {}).get("sha256"),
            entry["size"],
        )
print("Set RWM_HOME to", home, "and use", py)
