"""Optional sequential disk reads, one model stage at a time. No persistent copies."""

import hashlib
import os

HASHES = {
    "hunyuan3d-dit-v2-mini-turbo/model.fp16.safetensors": "bdbcef30dd0149a281e17d5b5b1fdad1122c904e098a42f3100e04e03c247bc4",
    "hunyuan3d-delight-v2-0/text_encoder/model.safetensors": "bc1827c465450322616f06dea41596eac7d493f4e95904dcb51f0fc745c4e13f",
    "hunyuan3d-delight-v2-0/unet/diffusion_pytorch_model.safetensors": "0ce61d15a43d11ba19079ab8f24dfce78b876d3f5291470079ef64b17e08ca58",
    "hunyuan3d-delight-v2-0/vae/diffusion_pytorch_model.safetensors": "3e4c08995484ee61270175e9e7a072b66a6e4eeb5f0c266667fe1f45b90daf9a",
    "hunyuan3d-paint-v2-0-turbo/image_encoder/model.safetensors": "ae616c24393dd1854372b0639e5541666f7521cbe219669255e865cb7f89466a",
    "hunyuan3d-paint-v2-0-turbo/text_encoder/pytorch_model.bin": "c3e254d7b61353497ea0be2c4013df4ea8f739ee88cffa0ba58cd085459ed565",
    "hunyuan3d-paint-v2-0-turbo/unet/diffusion_pytorch_model.safetensors": "d6acffa4a22f4da61d87f446bfa83e7ac245481c1535fbf25b200fe4462d0b22",
    "hunyuan3d-paint-v2-0-turbo/vae/diffusion_pytorch_model.bin": "1b4889b6b1d4ce7ae320a02dedaeff1780ad77d415ea0d744b476155c6377ddc",
}


def prepare(folder):
    for name, expected in HASHES.items():
        if not name.startswith(folder.name + "/"):
            continue
        path = folder.parent / name
        if not path.is_file():
            raise FileNotFoundError(path)
        if not name.endswith(".bin") and os.getenv("RWM_PREFETCH") != "1":
            continue
        print("Reading", name, flush=True)
        with path.open("rb", buffering=0) as stream:
            h = hashlib.sha256()
            buf = memoryview(bytearray(8 * 1024 * 1024))
            while n := stream.readinto(buf):
                h.update(buf[:n])
        if h.hexdigest() != expected:
            raise ValueError("Unexpected checkpoint: " + name)
