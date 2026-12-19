"""Acquire distinct Street View perspectives aimed at a landmark without a UI."""
import argparse
import datetime
import hashlib
import json
import math
from pathlib import Path
import stat
import sys
import os

import streetview as api


def cameras(lat, lon, radius, count, pitch, fov):
    api.link(lat, lon, 0, pitch, fov)
    if not (1 <= count <= 8 and 5 <= radius <= 100 and abs(lat) < 89):
        raise ValueError("Invalid search bounds")
    seen = set()
    positions = []
    for i in range(count):
        angle = 2 * math.pi * i / count
        x = lat + radius * math.cos(angle) / 111195
        y = lon + radius * math.sin(angle) / (111195 * math.cos(math.radians(lat)))
        try:
            info, _ = api.inspect_view(x, y, 0, pitch, fov, min(radius * .7, 25),
                                       include_position=True)
        except api.Failure as e:
            if str(e) in ("ZERO_RESULTS", "NOT_FOUND", "TOO_FAR"):
                continue
            raise
        a, b = info.pop("position")
        east = (lon - b) * math.cos(math.radians(lat)) * 111195
        north = (lat - a) * 111195
        if (info["pano_id"] in seen or math.hypot(east, north) < 2
                or any(math.hypot(east-u, north-v) < 2 for u, v in positions)):
            continue
        seen.add(info["pano_id"])
        positions.append((east, north))
        yield dict(info, heading=round(math.degrees(math.atan2(east, north)) % 360, 2),
                   pitch=pitch, fov=fov, target_m=round(math.hypot(east, north), 2))


def grant(path, lat, lon):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(data, dict) or data.get("target") != [lat, lon]
            or data.get("provider") != "Google Street View"
            or not isinstance(data.get("agreement"), str) or not data["agreement"].strip()
            or data.get("storage") is not True or data.get("analysis") is not True
            or datetime.date.fromisoformat(data.get("expires", "")) < datetime.date.today()):
        raise api.Failure("CHECK_RIGHTS")
    return {k: data.get(k) is True for k in ("analysis", "texture", "photogrammetry")}


def main(args):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lat", type=float)
    p.add_argument("lon", type=float)
    p.add_argument("--radius", type=float, default=25)
    p.add_argument("--count", type=int, default=4)
    p.add_argument("--pitch", type=float, default=0)
    p.add_argument("--fov", type=float, default=75)
    p.add_argument("--allow-billing", action="store_true")
    p.add_argument("--grant", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--index", type=int, help="Display one zero-based result via a pipe")
    a = p.parse_args(args)
    if bool(a.grant) != bool(a.out) or (a.out and a.index is not None):
        p.error("Use --grant with --out or use --index separately")
    if (a.out or a.index is not None) and not a.allow_billing:
        p.error("Image requests require --allow-billing")
    try:
        if a.out and a.out.exists():
            p.error("Choose a new directory")
        rights = grant(a.grant, a.lat, a.lon) if a.grant else None
        views = list(cameras(a.lat, a.lon, a.radius, a.count, a.pitch, a.fov))
        if not views:
            raise api.Failure("NO_COVERAGE")
        if a.index is not None:
            if not 0 <= a.index < len(views):
                raise api.Failure("NO_SUCH_CAMERA")
            if not stat.S_ISFIFO(os.fstat(sys.stdout.fileno()).st_mode):
                raise api.Failure("DISPLAY_PIPE_REQUIRED")
            views = [views[a.index]]
        elif not a.out:
            print(json.dumps(dict(status="OK", cameras=len(views), subject_verified=False)))
            return 0
        else:
            a.out.mkdir(parents=True, exist_ok=False)
        saved = []
        for i, view in enumerate(views):
            image = api.request(dict(pano=view["pano_id"], size="640x640",
                                     heading=view["heading"], pitch=a.pitch, fov=a.fov,
                                     return_error_code="true"), False)
            if not a.out:
                sys.stdout.buffer.write(image)
                return 0
            name = f"street{i:02d}.jpg"
            (a.out / name).write_bytes(image)
            saved.append(dict(view, file=name, sha256=hashlib.sha256(image).hexdigest()))
            (a.out / "CREDITS.json").write_text(json.dumps(dict(
                permissions=rights, grant_sha256=hashlib.sha256(a.grant.read_bytes()).hexdigest(),
                complete=len(saved) == len(views), photos=saved), indent=2), encoding="utf8")
        print(json.dumps(dict(saved=len(saved), subject_verified=False)))
        return 0
    except (api.Failure, ValueError, OSError, TypeError) as e:
        print(json.dumps(dict(status=str(e) if isinstance(e, api.Failure) else "CHECK_INPUT_OR_IO")),
              file=sys.stderr)
        return 2
