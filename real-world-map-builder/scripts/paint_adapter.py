"""Sequential Paint inference with CPU barycentric rasterization for older CUDA GPUs."""

import gc, sys
import numpy as np
import torch
from numba import njit


@njit
def draw(points, faces, h, w):
    z = np.full((h, w), np.inf)
    ids = np.zeros((h, w), np.int32)
    weights = np.zeros((h, w, 3), np.float32)
    for i in range(len(faces)):
        a, b, c = faces[i, :3]
        x0, y0, z0 = points[a]
        x1, y1, z1 = points[b]
        x2, y2, z2 = points[c]
        det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(det) < 1e-10:
            continue
        for y in range(max(0, int(min(y0, y1, y2))), min(h, int(max(y0, y1, y2)) + 1)):
            for x in range(
                max(0, int(min(x0, x1, x2))), min(w, int(max(x0, x1, x2)) + 1)
            ):
                u = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / det
                v = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / det
                t = 1 - u - v
                d = u * z0 + v * z1 + t * z2
                if min(u, v, t) >= -1e-6 and d < z[y, x]:
                    ids[y, x] = i + 1
                    weights[y, x, 0] = u
                    weights[y, x, 1] = v
                    weights[y, x, 2] = t
                    z[y, x] = d
    return ids, weights


def rasterize(pos, tri, resolution):
    h, w = resolution
    pts = pos[0].float().cpu().numpy()
    coords = pts[:, :3] / pts[:, 3:]
    coords[:, :2] = (coords[:, :2] + 1) * np.array([w - 1, h - 1]) * 0.5
    indices, bary = draw(coords, tri.cpu().numpy(), h, w)
    return torch.from_numpy(indices).to(pos.device), torch.from_numpy(bary).to(
        pos.device
    )


def interpolate(values, indices, weights, tri):
    corners = tri[(indices.long() - 1).clamp_min(0)].long()
    return (values[0][corners] * weights[..., None]).sum(dim=2).unsqueeze(0)


def paint(models, img, mesh, size):
    sys.modules["custom_rasterizer"] = sys.modules[__name__]
    from hy3dgen.texgen.pipelines import (
        Hunyuan3DPaintPipeline,
        Hunyuan3DTexGenConfig,
        Light_Shadow_Remover,
        Multiview_Diffusion_Net,
    )

    class Lazy:
        def __init__(self, cls, config):
            self.cls, self.cfg = cls, config

        def __call__(self, *args):
            gc.collect()
            torch.cuda.empty_cache()
            print("Loading", self.cls.__name__, flush=True)
            # The pinned custom U-Net requests a .bin file even if only SafeTensors exists.
            # Map this exact local path inside this single-purpose child process.
            from pathlib import Path
            from safetensors.torch import load_file
            from model_io import prepare

            prepare(
                models
                / (
                    "hunyuan3d-delight-v2-0"
                    if self.cls is Light_Shadow_Remover
                    else "hunyuan3d-paint-v2-0-turbo"
                )
            )

            target = (
                models
                / "hunyuan3d-paint-v2-0-turbo"
                / "unet"
                / "diffusion_pytorch_model.bin"
            ).resolve()
            original = torch.load

            def local_load(path, *args, **kwargs):
                if isinstance(path, (str, Path)) and Path(path).resolve() == target:
                    # This pinned SafeTensors also contains an optional image adapter absent
                    # from the pinned Turbo U-Net. Retain upstream strict key/shape checks.
                    source = target.with_suffix(".safetensors")
                    weights = load_file(str(source))
                    extra = [
                        k
                        for k in weights
                        if k.startswith("unet.image_proj_model.")
                        or k.endswith((".to_k_ip.weight", ".to_v_ip.weight"))
                    ]
                    if len(extra) != 36:
                        raise ValueError("Unexpected Turbo adapter revision")
                    for k in extra:
                        del weights[k]
                    return weights
                return original(path, *args, **kwargs)

            try:
                torch.load = local_load
                instance = self.cls(self.cfg)
            finally:
                torch.load = original
            if self.cls is Multiview_Diffusion_Net and size <= 1024:
                instance.view_size = 256
            result = instance(*args)
            del instance
            gc.collect()
            torch.cuda.empty_cache()
            return result

    class Staged(Hunyuan3DPaintPipeline):
        def load_models(self):
            self.models = {
                "delight_model": Lazy(Light_Shadow_Remover, self.config),
                "multiview_model": Lazy(Multiview_Diffusion_Net, self.config),
            }

    folder = "hunyuan3d-paint-v2-0-turbo"
    cfg = Hunyuan3DTexGenConfig(
        str(models / "hunyuan3d-delight-v2-0"), str(models / folder), folder
    )
    cfg.render_size = cfg.texture_size = size
    return Staged(cfg)(mesh, img)
