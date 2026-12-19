"""Local adapter. Run through rwm.py. Requires separately licensed Tencent components."""

import argparse, os, sys, time
from pathlib import Path
import quality

p = argparse.ArgumentParser()
p.add_argument("mode", choices=["shape", "paint"])
p.add_argument("root", type=Path)
p.add_argument("image", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--mesh", type=Path)
p.add_argument("--resolution", type=int)
p.add_argument("--steps", type=int, default=5)
p.add_argument("--seed", type=int, default=1234)
quality.add(p)
a = p.parse_args()
q = quality.PRESETS[a.quality]
if a.out.exists() or a.out.suffix.lower() != ".glb":
    p.error("Choose a new GLB file")
if a.resolution is not None and not (
    32 <= a.resolution <= 512 if a.mode == "shape" else 256 <= a.resolution <= 4096
):
    p.error("Invalid resolution for this mode")
if not 1 <= a.steps <= 100:
    p.error("Invalid step count")
if a.mode == "paint" and not a.mesh:
    p.error("Use --mesh source.glb")
repo = a.root / "Hunyuan3D-2"
sys.path.insert(0, str(repo.resolve()))
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HOME"] = str((a.root / "hf").resolve())
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ.setdefault("TORCH_FORCE_WEIGHTS_ONLY_LOAD", "1")
import torch, trimesh
from PIL import Image

if not torch.cuda.is_available():
    sys.exit("CUDA required for this adapter")
torch.set_num_threads(max(1, min(6, (os.cpu_count() or 4) // 2)))
free, total = torch.cuda.mem_get_info()
print("Free VRAM MiB", free // 2**20, flush=True)
img = Image.open(a.image)
if img.mode != "RGBA" or img.getextrema()[3][0] == 255:
    p.error("Use an isolated object with transparent background")
models = (a.root / "models").resolve()
a.out.parent.mkdir(parents=True, exist_ok=True)
if a.mode == "shape":
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline

    m = models / "hunyuan3d-dit-v2-mini-turbo"
    from model_io import prepare

    prepare(m)
    pipe = Hunyuan3DDiTFlowMatchingPipeline.from_single_file(
        str(m / "model.fp16.safetensors"),
        str(m / "config.yaml"),
        device="cuda",
        dtype=torch.float16,
        use_safetensors=True,
    )
    mesh = pipe(
        image=img,
        num_inference_steps=a.steps,
        octree_resolution=a.resolution or q.shape,
        num_chunks=6000,
        generator=torch.manual_seed(a.seed),
        output_type="trimesh",
    )[0]
else:
    from paint_adapter import paint

    mesh = paint(
        models, img, trimesh.load(a.mesh, force="mesh"), a.resolution or q.paint
    )
if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
    sys.exit("No surface reconstructed")
mesh.export(str(a.out))
print(
    "faces",
    len(mesh.faces),
    "peak allocated MiB",
    torch.cuda.max_memory_allocated() // 2**20,
)
