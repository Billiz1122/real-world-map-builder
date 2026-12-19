"""Offline frame selection for one building, with incremental source cache."""

import argparse, hashlib, json, math
from pathlib import Path
import quality
import cv2 as cv
import numpy as np

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("project", type=Path)
p.add_argument("building")
p.add_argument("source", type=Path)
p.add_argument("--seconds", type=float)
p.add_argument("--sharp", type=float, default=35)
p.add_argument("--duplicate", type=float, default=3)
p.add_argument("--limit", type=int)
quality.add(p)
a = p.parse_args()
q = quality.PRESETS[a.quality]
if a.seconds is None:
    a.seconds = q.seconds
if a.limit is None:
    a.limit = q.limit
if not (0.1 <= a.seconds <= 600 and 1 <= a.limit <= 500):
    p.error("Check sampling interval and limit")
project = a.project.resolve()
plan = json.loads((project / "district.json").read_text(encoding="utf8"))
ids = [b["id"] for b in plan["buildings"]]
if (
    a.building not in ids
    or not a.building.startswith("Building_")
    or not a.building.replace("_", "").isalnum()
):
    p.error("Choose a building ID from SHOTS.md")
target = project / "capture" / a.building
src = a.source.resolve()
if target.is_relative_to(src):
    p.error("Keep originals separate from generated project")
photos = {".png", ".jpeg", ".jpg", ".webp", ".bmp"}
files = [
    f
    for f in (sorted(src.iterdir()) if src.is_dir() else [src])
    if f.is_file()
    and f.suffix.lower() in photos | {".mp4", ".mov", ".mkv", ".avi", ".m4v"}
]
if not files:
    p.error("No photos or videos in source")


def digest(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


key = hashlib.sha256(
    json.dumps(
        [
            digest(Path(__file__)),
            [(f.name, digest(f)) for f in files],
            a.quality,
            a.seconds,
            a.sharp,
            a.duplicate,
            a.limit,
        ]
    ).encode()
).hexdigest()[:16]
out = target / key
log = out / "selection.json"


def frames(f):
    if f.suffix.lower() in photos:
        im = cv.imdecode(np.fromfile(f, np.uint8), 1)
        if im is None:
            raise ValueError(f)
        yield 0, im
    else:
        cap = cv.VideoCapture(str(f))
        if not cap.isOpened():
            raise ValueError(f)
        fps = cap.get(cv.CAP_PROP_FPS)
        if not fps > 0:
            raise ValueError("No frame rate")
        stride = max(1, round(fps * a.seconds))
        n = 0
        while cap.grab():
            if n % stride == 0:
                ok, im = cap.retrieve()
                if ok:
                    yield n, im
            n += 1
        cap.release()


def save(path, im):
    cv.imencode(".png", im)[1].tofile(path)


if not log.exists():
    out.mkdir(parents=True, exist_ok=True)
    candidates = []
    for f in files:
        for n, im in frames(f):
            h, w = im.shape[:2]
            scale = min(1, 800 / max(h, w))
            gray = cv.cvtColor(
                cv.resize(im, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA),
                cv.COLOR_BGR2GRAY,
            )
            score = round(cv.Laplacian(gray, cv.CV_64F).var(), 2)
            small = cv.resize(gray, (64, 48), interpolation=cv.INTER_AREA)
            candidates.append((dict(source=f.name, frame=n, sharpness=score), small))
    if not candidates:
        raise ValueError("No decoded frames")
    seen = []
    for row, small in sorted(candidates, key=lambda item: -item[0]["sharpness"]):
        if row["sharpness"] < a.sharp:
            row["reason"] = "soft"
        elif len(seen) >= a.limit:
            row["reason"] = "limit"
        elif any(cv.absdiff(small, t).mean() <= a.duplicate for t in seen):
            row["reason"] = "similar"
        else:
            row["reason"] = "selected"
            row["file"] = f"view{len(seen):03}.png"
            seen.append(small)
    tiles = []
    for f in files:
        wanted = {
            row["frame"]: row["file"]
            for row, _ in candidates
            if row["source"] == f.name and "file" in row
        }
        if not wanted:
            continue
        for n, im in frames(f):
            if n not in wanted:
                continue
            filename = wanted.pop(n)
            save(out / filename, im)
            tile = np.zeros((205, 320, 3), np.uint8)
            s = min(320 / im.shape[1], 180 / im.shape[0])
            thumb = cv.resize(im, None, fx=s, fy=s, interpolation=cv.INTER_AREA)
            tile[: thumb.shape[0], : thumb.shape[1]] = thumb
            cv.putText(
                tile,
                filename,
                (6, 197),
                cv.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv.LINE_AA,
            )
            tiles.append(tile)
            if not wanted:
                break
        if wanted:
            raise ValueError("Unstable video decode")
    for k in range(0, len(tiles), 12):
        group = tiles[k : k + 12]
        group.extend([np.zeros_like(group[0])] * ((-len(group)) % 3))
        save(
            out / f"sheet{k//12}.png",
            np.vstack([np.hstack(group[i : i + 3]) for i in range(0, len(group), 3)]),
        )
    log.write_text(
        json.dumps(
            dict(
                quality=a.quality,
                seconds=a.seconds,
                limit=a.limit,
                selected=len(seen),
                frames=[row for row, _ in candidates],
            ),
            indent=2,
        ),
        encoding="utf8",
    )
else:
    print("Reusing", key)
(target / "current.txt").write_text(key, encoding="utf8")
lines = [
    "# Building capture status",
    "",
    "Selected frames still need identity, rights and baseline review.",
    "",
]
for b in ids:
    loc = project / "capture" / b
    if (loc / "current.txt").exists():
        token = (loc / "current.txt").read_text(encoding="utf8")
        count = json.loads((loc / token / "selection.json").read_text(encoding="utf8"))[
            "selected"
        ]
        state = f"{count} candidates, " + (
            "inspect viewpoints" if count >= 3 else "need more views"
        )
    else:
        state = "no captures"
    lines.append(f"- {b} | {state}")
(project / "STATUS.md").write_text("\n".join(lines), encoding="utf8")
print(log)
