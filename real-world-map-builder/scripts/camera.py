"""Offline virtual camera for a collection of geotagged equirectangular photos."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2 as cv
import numpy as np
import pano_local
import quality


def shoot(manifest, out, size, fov, pitch):
    doc = json.loads(manifest.read_text(encoding="utf-8-sig"))
    lat, lon = doc["target"]
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid target")
    shots, positions, hashes = [], [], set()
    folder = manifest.resolve().parent
    out.mkdir(parents=True, exist_ok=False)
    cv.setNumThreads(2)
    for row in doc["candidates"]:
        path = (folder / row["file"]).resolve()
        if not path.is_relative_to(folder) or not row.get("license") or not row.get("author"):
            raise ValueError("Check source path and attribution")
        if row.get("heading") is None:
            continue
        a, b = row["lat"], row["lon"]
        if not (-90 <= a <= 90 and -180 <= b <= 180 and 0 <= row["heading"] <= 360):
            raise ValueError("Invalid camera position or orientation")
        x = (lon - b) * math.cos(math.radians(lat)) * 111195
        y = (lat - a) * 111195
        if math.hypot(x, y) < 1 or any(math.hypot(x-u, y-v) < 1 for u,v in positions):
            continue
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != row.get("sha256", digest):
            raise ValueError("Changed source")
        if digest in hashes:
            continue
        img = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_COLOR)
        if img is None or img.shape[1] != 2 * img.shape[0]:
            continue
        bearing = math.degrees(math.atan2(x, y)) % 360
        yaw = (bearing - row["heading"]) % 360
        pic = pano_local.frame(img, yaw, pitch, fov, size)
        name = f"camera{len(shots):02d}.png"
        cv.imencode(".png", pic)[1].tofile(out / name)
        positions.append((x, y))
        hashes.add(digest)
        shots.append(dict(file=name, sha256=hashlib.sha256((out / name).read_bytes()).hexdigest(), source=row, source_sha256=digest,
                          bearing=bearing, yaw=yaw, pitch=pitch, hfov=fov,
                          f=size/(2*math.tan(math.radians(fov/2)))))
    (out / "CREDITS.json").write_text(json.dumps(dict(
        target=[lat, lon], photos=shots, subject_verified=False,
        changes="Perspective projection from 360 originals"), indent=2), encoding="utf8")
    return len(shots)


def main(args):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--fov", type=float, default=75)
    p.add_argument("--pitch", type=float, default=0)
    quality.add(p)
    a = p.parse_args(args)
    n = shoot(a.manifest, a.out, quality.PRESETS[a.quality].size, a.fov, a.pitch)
    print(json.dumps(dict(saved=n, offline=True)))
    return 0 if n else 2
