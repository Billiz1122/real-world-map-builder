"""Portable local-first CLI for Real World Map Builder V4."""

import argparse, sys, os, shutil, subprocess, json, platform
from pathlib import Path
import quality

here = Path(__file__).resolve().parent
settings = Path(
    os.environ.get(
        "RWM_CONFIG", Path.home() / ".config/real-world-map-builder/config.json"
    )
)
config = (
    json.loads(settings.read_text(encoding="utf-8-sig")) if settings.is_file() else {}
)
root = Path(os.environ.get("RWM_HOME", config.get("home", settings.parent)))


def tool(name):
    suffix = ".exe" if os.name == "nt" else ""
    if name in config:
        return config[name]
    if name == "python":
        return str(
            root / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        )
    f = (
        root
        / ("colmap/bin" if name == "colmap" else "openmvs/vc17/x64/Release")
        / (name + suffix)
    )
    return str(f) if f.is_file() else shutil.which(name)


def profile():
    gb = 8
    try:
        import psutil

        gb = round(psutil.virtual_memory().total / 2**30)
    except ImportError:
        if os.name == "nt":
            import ctypes

            mem = (ctypes.c_ulonglong * 8)()
            mem[0] = 64
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
                gb = round(mem[1] / 2**30)
    cpu = os.cpu_count() or 4
    return dict(
        threads=max(1, min(12, cpu - 2, gb // 4)),
        ram_gb=gb,
        max_side=quality.PRESETS["high"].scan,
    )


def scan(args):
    p = argparse.ArgumentParser()
    p.add_argument("images", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--threads", type=int, default=profile()["threads"])
    p.add_argument("--size", type=int)
    p.add_argument("--ordered", action="store_true")
    p.add_argument("--single-camera", action="store_true")
    p.add_argument("--resume", action="store_true")
    quality.add(p)
    a = p.parse_args(args)
    q = quality.PRESETS[a.quality]
    if a.size is None:
        a.size = q.scan
    if not (1 <= a.threads <= 128 and 480 <= a.size <= 8192):
        p.error("Threads 1..128, image side 480..8192")
    images = a.images.resolve()
    files = sorted(
        f
        for f in images.iterdir()
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff")
    )
    if len(files) < 5:
        p.error("Use at least 5 overlapping images. Aim for 20+.")
    out = a.out.resolve()
    if out.is_relative_to(images):
        p.error("Keep outputs outside images")
    out.mkdir(parents=True, exist_ok=True)
    rec = out / "stages.json"
    key = [
        [[str(f), f.stat().st_size, f.stat().st_mtime_ns] for f in files],
        a.threads,
        a.size,
        a.ordered,
        a.single_camera,
        a.quality,
    ]
    if any(out.iterdir()) and not (a.resume and rec.exists()):
        p.error("Use a new directory or --resume")
    state = json.loads(rec.read_text()) if rec.exists() else dict(key=key, done=[])
    if key != state["key"]:
        p.error("Inputs or settings changed. Start a new scan.")
    quality.record(
        out, a.quality, size=a.size, views=q.views, texture=q.texture, level=q.level
    )
    import provenance
    provenance.carry(files, out, ["analysis", "photogrammetry", "texture"])
    t = str(a.threads)
    sz = str(a.size)

    def run(name, *args):
        if name in state["done"]:
            return
        cmd = list(map(str, args))
        print(name, flush=True)
        with (out / "scan.log").open("ab") as log:
            subprocess.run(
                cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True
            )
        state["done"].append(name)
        rec.write_text(json.dumps(state, indent=2))

    c = tool("colmap")
    for name in [
        "colmap",
        "InterfaceCOLMAP",
        "DensifyPointCloud",
        "ReconstructMesh",
        "TextureMesh",
    ]:
        if not tool(name):
            p.error("Missing " + name)
    db = ["--database_path", "features.db"]
    (out / "sparse").mkdir(exist_ok=True)
    run(
        "extract",
        c,
        "feature_extractor",
        *db,
        "--image_path",
        images,
        "--ImageReader.single_camera",
        int(a.single_camera),
        "--FeatureExtraction.use_gpu",
        0,
        "--FeatureExtraction.num_threads",
        t,
        "--FeatureExtraction.max_image_size",
        sz
    )
    run(
        "match",
        c,
        "sequential_matcher" if a.ordered else "exhaustive_matcher",
        *db,
        "--FeatureMatching.use_gpu",
        0,
        "--FeatureMatching.num_threads",
        t
    )
    run(
        "map",
        c,
        "mapper",
        *db,
        "--image_path",
        images,
        "--output_path",
        "sparse",
        "--Mapper.num_threads",
        t,
        "--Mapper.min_model_size",
        5
    )
    models = list((out / "sparse").glob("*/images.bin"))
    if not models:
        sys.exit("No sparse reconstruction. Check overlap, focus and camera grouping.")

    def count(f):
        with f.open("rb") as r:
            return int.from_bytes(r.read(8), "little")

    best = max(models, key=count)
    run(
        "undistort",
        c,
        "image_undistorter",
        "--image_path",
        images,
        "--input_path",
        best.parent,
        "--output_path",
        "dense",
        "--max_image_size",
        sz,
    )
    opts = ["--max-threads", t]
    run(
        "convert",
        tool("InterfaceCOLMAP"),
        "-i",
        "dense",
        "-o",
        "scene.mvs",
        "--image-folder",
        "images",
        *opts
    )
    run(
        "depth",
        tool("DensifyPointCloud"),
        "-i",
        "scene.mvs",
        "-o",
        "dense.mvs",
        "--resolution-level",
        str(q.level),
        "--min-resolution",
        "480",
        "--max-resolution",
        sz,
        "--number-views",
        str(q.views),
        *opts
    )
    run(
        "surface",
        tool("ReconstructMesh"),
        "-i",
        "dense.mvs",
        "-o",
        "surface.mvs",
        *opts
    )
    run(
        "texture",
        tool("TextureMesh"),
        "-i",
        "dense.mvs",
        "-m",
        "surface.ply",
        "-o",
        "scan",
        "--export-type",
        "obj",
        "--max-texture-size",
        str(q.texture),
        *opts
    )
    if not (out / "scan.obj").is_file():
        sys.exit("Check TextureMesh log for the output filename")
    print(
        json.dumps(
            dict(
                registered=count(best),
                total=len(files),
                mesh=str(out / "scan.obj"),
                scale="unscaled",
            )
        )
    )


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(
            "rwm.py quality | doctor | views | city | survey | camera | select | streetfree | streetshots | streetview | pano-local | scan | materials | optimize | assemble | shape | paint | build | capture | fit  [args]"
        )
        return
    mode, *args = sys.argv[1:]
    if mode == "quality":
        parser = argparse.ArgumentParser()
        quality.add(parser)
        print(json.dumps(quality.describe(parser.parse_args(args).quality), indent=2))
        return
    if mode in ("views", "select"):
        import multiview

        sys.exit(multiview.main(mode, args))
    if mode == "survey":
        import survey

        sys.exit(survey.main(args))
    if mode == "camera":
        import camera

        sys.exit(camera.main(args))
    if mode == "streetshots":
        import streetshots

        sys.exit(streetshots.main(args))
    if mode == "streetfree":
        import streetfree

        sys.exit(streetfree.main(args))
    if mode == "streetview":
        import streetview

        sys.exit(streetview.main(args))
    if mode == "pano-local":
        import pano_local

        return pano_local.main(args)
    if mode == "doctor":
        tools = {
            k: tool(k)
            for k in [
                "blender",
                "colmap",
                "InterfaceCOLMAP",
                "DensifyPointCloud",
                "ReconstructMesh",
                "TextureMesh",
                "python",
            ]
        }
        info = dict(
            default_quality="high",
            host=platform.system(),
            profile=profile(),
            tools=tools,
            missing=[k for k, v in tools.items() if not v or not Path(v).is_file()],
            model_root=str(root / "models"),
        )
        info["weights_present"] = {
            name: (root / "models" / name).is_file()
            for name in [
                "hunyuan3d-dit-v2-mini-turbo/model.fp16.safetensors",
                "hunyuan3d-paint-v2-0-turbo/unet/diffusion_pytorch_model.safetensors",
                "hunyuan3d-delight-v2-0/unet/diffusion_pytorch_model.safetensors",
            ]
        }
        if shutil.which("nvidia-smi"):
            gpu = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,compute_cap,memory.free,memory.total",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
            )
            info["gpu_name_cc_free_total_mib"] = gpu.stdout.strip().splitlines()
        print(json.dumps(info, indent=2))
    elif mode == "scan":
        scan(args)
    elif mode in ("assemble", "optimize", "materials"):
        if not tool("blender"):
            sys.exit("Configure Blender first")
        subprocess.run(
            [
                tool("blender"),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                here / (mode + ".py"),
                "--",
                *args,
            ],
            check=True,
        )
    elif mode in ("shape", "paint"):
        if any(arg in ("--help", "-h") for arg in args):
            subprocess.run(
                [sys.executable, here / "generate.py", mode, root, "--help"], check=True
            )
            return
        if not Path(tool("python")).is_file():
            sys.exit("Set RWM_HOME or configure the Hunyuan Python runtime")
        if config.get("prefetch"):
            os.environ.setdefault("RWM_PREFETCH", "1")
        with (root / ".inference.lock").open("a+b") as lock:
            try:
                if os.name == "nt":
                    import msvcrt

                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                sys.exit("GPU worker busy. Wait for it to finish.")
            subprocess.run(
                [tool("python"), "-u", here / "generate.py", mode, root, *args],
                check=True,
            )
    elif mode in ("city", "build", "fit", "capture"):
        if mode != "capture" and "--blender" not in args and tool("blender"):
            args += ["--blender", tool("blender")]
        sys.exit(subprocess.call([sys.executable, here / (mode + ".py"), *args]))
    else:
        sys.exit("Unknown command")


if __name__ == "__main__":
    main()
