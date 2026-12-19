"""Render perspective frames from a rights-cleared local equirectangular photo."""

import argparse, json, math
from pathlib import Path
import quality
import cv2, numpy as np


def frame(img, heading, pitch, fov, size):
    h, w = img.shape[:2]
    if w != 2 * h or not (
        0 <= heading <= 360
        and -90 <= pitch <= 90
        and 10 <= fov <= 110
        and 64 <= size <= 2048
    ):
        raise ValueError(
            "Expected 2:1 input, heading 0..360, pitch -90..90, FOV 10..110, size 64..2048"
        )
    q = (np.arange(size, dtype=np.float32) + 0.5 - size / 2) * (
        2 * math.tan(math.radians(fov / 2)) / size
    )
    x, y = np.meshgrid(q, -q)
    a = math.radians(pitch)
    z = math.cos(a) - y * math.sin(a)
    u = ((np.arctan2(x, z) + math.radians(heading)) / (2 * math.pi) + 0.5) * w - 0.5
    v = (
        0.5 - np.arctan2(y * math.cos(a) + math.sin(a), np.hypot(x, z)) / math.pi
    ) * h - 0.5
    return cv2.remap(
        img,
        u.astype("float32"),
        v.clip(0, h - 1).astype("float32"),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_WRAP,
    )


def main(args=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--headings", type=float, nargs="+", required=True)
    p.add_argument("--pitch", type=float, default=0)
    p.add_argument("--fov", type=float, default=75)
    p.add_argument("--size", type=int)
    quality.add(p)
    a = p.parse_args(args)
    q = quality.PRESETS[a.quality]
    if a.size is None:
        a.size = q.size
    if not 1 <= len(a.headings) <= 24:
        p.error("Provide 1 to 24 views")
    if not a.input.is_file() or a.output.exists():
        p.error("Use an existing file and a new output folder")
    cv2.setNumThreads(2)
    img = cv2.imdecode(np.fromfile(a.input, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        p.error("Unreadable image")
    if any(not 0 <= x <= 360 for x in a.headings):
        p.error("Heading outside 0..360")
    views = []
    for i, angle in enumerate(a.headings):
        try:
            pic = frame(img, angle, a.pitch, a.fov, a.size)
        except ValueError as e:
            p.error(str(e))
        if not i:
            a.output.mkdir(parents=True)
        name = f"view-{i:02}.png"
        ok, encoded = cv2.imencode(".png", pic)
        if not ok:
            p.error("PNG encoding failed")
        encoded.tofile(a.output / name)
        views.append(
            dict(file=name, heading=angle, pitch=a.pitch, hfov=a.fov, size=a.size)
        )
    (a.output / "views.json").write_text(
        json.dumps(
            dict(quality=a.quality, shared_camera_center=True, views=views), indent=2
        )
    )
    print(json.dumps(dict(status="OK", frames=len(views))))


if __name__ == "__main__":
    main()
