"""Headless discovery and review of openly licensed street photography."""
import argparse
import hashlib
import html
import json
import math
import re
import shutil
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import cv2 as cv
import numpy as np

import streetfree


def commons(lat, lon, radius):
    params = dict(action="query", format="json", formatversion=2,
                  generator="geosearch", ggscoord=f"{lat}|{lon}", ggsradius=radius,
                  ggsnamespace=6, ggslimit=50, prop="coordinates|imageinfo",
                  iiprop="url|extmetadata|mime", iiurlwidth=1920,
                  iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl|DateTimeOriginal")
    data = streetfree.fetch("https://commons.wikimedia.org/w/api.php?" + urlencode(params))
    if "error" in data:
        raise ValueError("Commons query failed")
    for page in data.get("query", {}).get("pages", []):
        try:
            info = page["imageinfo"][0]
            if info["mime"] != "image/jpeg":
                continue
            pos = page["coordinates"][0]
            m = info["extmetadata"]

            def field(key):
                value = m.get(key, {}).get("value", "")
                return " ".join(html.unescape(re.sub("<[^>]*>", "", value)).split())

            lic = field("LicenseShortName").upper().replace(" ", "-")
            yield dict(id=page["title"], lat=pos["lat"], lon=pos["lon"],
                       url=info.get("thumburl") or info["url"], source=info["descriptionurl"],
                       author=field("Artist"), date=field("DateTimeOriginal"),
                       license="CC0-1.0" if lic == "CC0" else lic,
                       license_url=field("LicenseUrl"))
        except (IndexError, KeyError, TypeError):
            continue


def allowed(p):
    lic = p.get("license")
    if not p.get("author") or not p.get("url") or not p.get("license_url"):
        return False
    if lic not in ("CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-SA-3.0", "CC-BY-3.0"):
        return False
    url = urlsplit(p["license_url"])
    code, version = lic.lower().rsplit("-", 1)
    path = "publicdomain/zero" if code == "cc0" else "licenses/" + code[3:]
    return url.scheme in ("http", "https") and (
        (url.netloc == "creativecommons.org" and url.path.rstrip("/") == f"/{path}/{version}")
        or (url.netloc == "spdx.org" and url.path == f"/licenses/{lic}.html")
    )


def order(items, lat, lon, radius):
    groups = {}
    for p in items:
        try:
            if not allowed(p):
                continue
            x = (p["lon"] - lon) * math.cos(math.radians(lat))
            y = p["lat"] - lat
            d = 111195 * math.hypot(x, y)
            if not 0 <= d <= radius:
                continue
            angle = math.degrees(math.atan2(x, y)) % 360
            heading = p.get("heading")
            error = abs((heading - angle) % 360 - 180) if isinstance(heading, (int, float)) else 45
            p.update(meters=round(d, 2), bearing=round(angle, 1))
            groups.setdefault(int(angle // 45), []).append((d + radius * error / 180, p))
        except (TypeError, ValueError, KeyError):
            continue
    for group in groups.values():
        group.sort(key=lambda pair: pair[0])
    while any(groups.values()):
        for group in groups.values():
            if group:
                yield group.pop(0)[1]


def discover(lat, lon, out, radius, limit):
    if not (1 <= radius <= 1000 and 1 <= limit <= 40):
        raise ValueError("radius 1..1000 and limit 1..40")
    result = streetfree.query(lat, lon, radius=radius)
    out.mkdir(parents=True, exist_ok=False)
    statuses = {"Panoramax": result["status"]}
    pool = result["photos"]
    for p in pool:
        p.update(provider="Panoramax", source=p["url"])
    try:
        extra = list(commons(lat, lon, radius))
        statuses["Commons"] = "FOUND" if extra else "NO_MATCH"
        pool.extend(dict(p, provider="Commons") for p in extra)
    except Exception as e:
        statuses["Commons"] = "SEARCH_FAILED " + type(e).__name__ + " " + str(getattr(e, "code", ""))
    accepted, previews, fingerprints = [], [], []
    attempted = failed = duplicates = 0
    ranked = list(order(pool, lat, lon, radius))
    for p in ranked[:limit * 2]:
        if len(accepted) >= limit:
            break
        attempted += 1
        try:
            raw = streetfree.fetch(p["url"], True)
            img = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_REDUCED_COLOR_2)
            if img is None or min(img.shape[:2]) < 80:
                raise ValueError("Invalid or small image")
            gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
            fp = cv.resize(gray, (32, 32), interpolation=cv.INTER_AREA)
            if any(cv.absdiff(fp, other).mean() < 3 for other in fingerprints):
                duplicates += 1
                continue
        except Exception:
            failed += 1
            continue
        fingerprints.append(fp)
        name = f"view{len(accepted):02d}.jpg"
        (out / name).write_bytes(raw)
        h, w = gray.shape
        ratio = min(360 / w, 216 / h)
        tile = np.zeros((252, 368, 3), np.uint8)
        preview = cv.resize(img, (max(1, int(w * ratio)), max(1, int(h * ratio))))
        tile[:preview.shape[0], :preview.shape[1]] = preview
        cv.putText(tile, f"{name} {p['provider']} {p['meters']}m", (3, 240),
                   cv.FONT_HERSHEY_SIMPLEX, .52, (255, 255, 255), 1, cv.LINE_AA)
        previews.append(tile)
        accepted.append(dict(p, file=name, sha256=hashlib.sha256(raw).hexdigest(),
                             sharpness=round(cv.Laplacian(gray, cv.CV_64F).var(), 1)))
    if previews:
        while len(previews) % 3:
            previews.append(np.zeros_like(previews[0]))
        sheet = np.vstack([np.hstack(previews[i:i+3]) for i in range(0, len(previews), 3)])
        cv.imencode(".jpg", sheet)[1].tofile(out / "review.jpg")
    report = dict(target=[lat, lon], radius=radius, providers=statuses,
                  google_maps_link=result["google_maps_link"], subject_verified=False,
                  eligible=len(ranked), attempted=attempted, failed=failed,
                  duplicates=duplicates, candidates=accepted)
    (out / "views.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(dict(providers=statuses, saved=len(accepted), failed=failed)))
    return 0 if accepted else 2


def select(folder, out, ids):
    rows = json.loads((folder / "views.json").read_text(encoding="utf8"))["candidates"]
    if len(set(ids)) != len(ids) or not all(0 <= i < len(rows) for i in ids):
        raise ValueError("Choose distinct candidate numbers from review.jpg")
    selected = []
    for i in ids:
        p = rows[i]
        src = folder / f"view{i:02d}.jpg"
        if (not allowed(p) or p["file"] != src.name or src.is_symlink()
                or hashlib.sha256(src.read_bytes()).hexdigest() != p["sha256"]):
            raise ValueError("Review changed source or license")
        selected.append(p)
    out.mkdir(parents=True, exist_ok=False)
    for p in selected:
        shutil.copyfile(folder / p["file"], out / p["file"])
    (out / "CREDITS.json").write_text(json.dumps(selected, indent=2), encoding="utf8")


def main(mode, args):
    parser = argparse.ArgumentParser()
    if mode == "views":
        parser.add_argument("lat", type=float)
        parser.add_argument("lon", type=float)
        parser.add_argument("out", type=Path)
        parser.add_argument("--radius", type=int, default=150)
        parser.add_argument("--limit", type=int, default=16)
        return discover(**vars(parser.parse_args(args)))
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("ids", nargs="+", type=int)
    return select(**vars(parser.parse_args(args)))
