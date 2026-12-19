"""Plan road viewpoints and index dated panoramas in a user-defined circle."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen
from urllib.parse import urlencode

import cv2 as cv
import numpy as np
import shapely as geo

import multiview
import pano_local
import streetfree
import streetview


def table(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields.split())
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(
                ("=", "+", "-", "@")) else v for k, v in row.items()})


def road_data(a, dx, dy):
    if a.roads:
        return json.loads(a.roads.read_text(encoding="utf-8-sig"))
    south, west, north, east = a.lat-dy, a.lon-dx, a.lat+dy, a.lon+dx
    if a.radius <= 200:
        url = f"https://api.openstreetmap.org/api/0.6/map.json?bbox={west},{south},{east},{north}"
        data = None
    else:
        url = "https://overpass-api.de/api/interpreter"
        query = f"[out:json][timeout:45];way[highway]({south},{west},{north},{east});out geom;"
        data = urlencode({"data":query}).encode()
    req = Request(url, data, {"User-Agent":"RealWorldMapBuilder/4.4 (+https://github.com/Billiz1122/real-world-map-builder)"})
    with urlopen(req, timeout=55) as response:
        return json.loads(response.read(32_000_000))


def roads(osm, xy, radius, step):
    if osm.get("remark") or "elements" not in osm:
        raise ValueError("Incomplete road data")
    elements = osm["elements"]
    nodes = {n["id"]: n for n in elements if n["type"] == "node"}
    area = geo.Point(0, 0).buffer(radius, quad_segs=128)
    points, ways = {}, []
    for w in elements:
        tags = w.get("tags", {})
        if w["type"] != "way" or not tags.get("highway"):
            continue
        coords = w.get("geometry") or [nodes[i] for i in w["nodes"]]
        line = geo.LineString([xy(n["lat"], n["lon"]) for n in coords])
        label = str(w["id"]) + "_" + str(tags.get("name") or tags["highway"])
        label = re.sub(r'[^\w.-]', '_', label)[:65]
        clipped = line.intersection(area)
        if clipped.is_empty:
            continue
        ways.append((label, clipped))
        for first, second in zip(line.coords, list(line.coords)[1:]):
            part = geo.LineString([first, second]).intersection(area)
            if part.is_empty:
                continue
            steps = max(1, math.ceil(part.length / step))
            for i in range(steps + 1):
                point = part if part.geom_type == "Point" else part.interpolate(i / steps, normalized=True)
                key = round(point.x, 2), round(point.y, 2)
                points.setdefault(key, set()).add(label)
    return points, ways


def tiles(a, dx, dy, stats):
    queue = [(a.lon-dx, a.lat-dy, a.lon+dx, a.lat+dy)]
    visited = set()
    while queue and stats["requests"] < a.max_queries:
        box = queue.pop(0)
        stats["requests"] += 1
        result = streetfree.query(a.lat, a.lon, radius=a.radius, bounds_override=box)
        if result["status"] == "SEARCH_FAILED":
            stats["failed_boxes"].append(box)
        if result.get("page_size", 0) >= 50:
            l, b, r, t = box
            if (t-b)*111195 < 5:
                stats["saturated_boxes"].append(box)
            else:
                x, y = (l+r)/2, (b+t)/2
                queue.extend([(l,b,x,y), (x,b,r,y), (l,y,x,t), (x,y,r,t)])
        for row in result["photos"]:
            if row["id"] not in visited:
                visited.add(row["id"])
                stats["nearby_records"] += 1
                if row["fov"] == 360 and multiview.allowed(row):
                    yield dict(row, provider="Panoramax")
        time.sleep(.25)
    stats["pending_boxes"] = queue


def main(args):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lat", type=float)
    p.add_argument("lon", type=float)
    p.add_argument("out", type=Path)
    p.add_argument("--radius", type=int, required=True)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--roads", type=Path)
    source.add_argument("--osm", action="store_true", help="Fetch public OSM roads online")
    p.add_argument("--step", type=float, default=10)
    p.add_argument("--local", type=Path)
    p.add_argument("--open-panos", action="store_true")
    p.add_argument("--max-queries", type=int, default=64)
    p.add_argument("--max-panos", type=int, default=100)
    p.add_argument("--size", type=int, default=1024)
    p.add_argument("--pitch", type=float, nargs="+", default=[0, 30, -30])
    a = p.parse_args(args)
    if not (1 <= a.radius <= 1000 and 2 <= a.step <= 100 and abs(a.lat) < 89
            and abs(a.lon) <= 180 and 1 <= a.max_queries <= 512 and 1 <= a.max_panos <= 1000
            and 64 <= a.size <= 2048 and 1 <= len(a.pitch) <= 9
            and all(-90 <= v <= 90 for v in a.pitch)):
        p.error("Check coordinates, radius 1..1000 m, step 2..100 m and limits")
    sx, sy = math.cos(math.radians(a.lat))*111195, 111195
    def xy(lat, lon):
        return (lon-a.lon)*sx, (lat-a.lat)*sy
    osm = road_data(a, a.radius/sx, a.radius/sy)
    points, ways = roads(osm, xy, a.radius, a.step)
    out = a.out
    out.mkdir(parents=True, exist_ok=False)
    angles = [(h, pitch) for pitch in dict.fromkeys(a.pitch) for h in range(0, 360, 45)]
    stats = dict(center=[a.lat, a.lon], radius_m=a.radius, step_m=a.step, ways=len(ways),
                 planned_points=len(points), google="UNCHECKED", google_history="UNCHECKED",
                 open_search=a.open_panos, requests=0, failed_boxes=[], saturated_boxes=[],
                 pending_boxes=[], nearby_records=0, skipped=[], duplicates=0, limited=False)
    stats["open_coverage"] = "UNCHECKED"
    def plan():
        for i, ((x, y), names) in enumerate(points.items()):
            lat, lon = round(a.lat+y/sy, 7), round(a.lon+x/sx, 7)
            for h, pitch in angles:
                yield dict(point=i, road=" | ".join(sorted(names)), lat=lat, lon=lon,
                           heading=h, pitch=pitch, google="UNCHECKED",
                           url=streetview.link(lat, lon, h, pitch, 80))
    table(out/"plan.csv", "point road lat lon heading pitch google url", plan())

    def sources():
        if a.local:
            data = json.loads(a.local.read_text(encoding="utf-8-sig"))
            for row in data["candidates"]:
                yield dict(row, provider="local")
        if a.open_panos:
            yield from tiles(a, a.radius/sx, a.radius/sy, stats)

    photos, credits, centers, seen, frames = [], [], set(), set(), set()
    cv.setNumThreads(2)
    for i, row in enumerate(sources()):
        if len(credits) >= a.max_panos:
            stats["limited"] = True
            break
        try:
            lat, lon = row["lat"], row["lon"]
            x, y = xy(lat, lon)
            if not math.hypot(x,y) <= a.radius:
                continue
            if not row.get("author") or not row.get("license") or not 0 <= row["heading"] <= 360:
                raise ValueError("orientation or credit missing")
            if row["provider"] == "local":
                folder = a.local.resolve().parent
                path = (folder/row["file"]).resolve()
                if not path.is_relative_to(folder):
                    raise ValueError("external path")
                raw = path.read_bytes()
            else:
                raw = streetfree.fetch(row["url"], True)
                time.sleep(.25)
            digest = hashlib.sha256(raw).hexdigest()
            if digest != row.get("sha256", digest):
                raise ValueError("source changed")
            if digest in seen:
                stats["duplicates"] += 1
                continue
            image = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_COLOR)
            if image is None or image.shape[1] != image.shape[0]*2:
                raise ValueError("expected 2:1 panorama")
        except Exception as error:
            stats["skipped"].append(dict(index=i, reason=type(error).__name__, id=row.get("id")))
            continue
        seen.add(digest)
        point = geo.Point(x,y)
        street = min(ways, key=lambda w:w[1].distance(point))[0] if ways else "unmapped"
        coord = f"{lat:.7f}_{lon:.7f}"
        date = str(row.get("date") or "unknown")
        dest = out/street/coord/("date_"+re.sub("[^0-9A-Za-z-]", "_", date)[:40])
        dest.mkdir(parents=True, exist_ok=True)
        centers.add(coord)
        credits.append(dict(row, sha256=digest))
        for h, pitch in angles:
            frame = pano_local.frame(image, (h-row["heading"]) % 360, pitch, 80, a.size)
            key = hashlib.sha256(frame).digest()
            if key in frames:
                stats["duplicates"] += 1
                continue
            frames.add(key)
            file = dest/f"{coord}_H{h:03d}_P{pitch:+g}_{digest[:12]}.jpg"
            cv.imencode(".jpg", frame, [cv.IMWRITE_JPEG_QUALITY, 95])[1].tofile(file)
            photos.append(dict(road=street, lat=lat, lon=lon, heading=h, pitch=pitch,
                               date=date, source=row.get("url") or row.get("file"),
                               provider=row["provider"], panorama=digest,
                               file=file.relative_to(out).as_posix()))
    if a.open_panos:
        stats["open_coverage"] = "INCOMPLETE" if any((stats["pending_boxes"], stats["failed_boxes"],
            stats["saturated_boxes"], stats["limited"])) else (
            "RECORDS_FOUND" if stats["nearby_records"] else "NO_RECORDS_RETURNED")
    saved_points = [xy(row["lat"], row["lon"]) for row in credits]
    def checkpoints():
        for i, ((x, y), names) in enumerate(points.items()):
            nearest = min((math.hypot(x-u, y-v) for u,v in saved_points), default=None)
            yield dict(point=i, road=" | ".join(sorted(names)), lat=round(a.lat+y/sy,7),
                       lon=round(a.lon+x/sx,7), google="UNCHECKED",
                       nearest_saved_m=round(nearest,2) if nearest is not None else "",
                       saved_within_step=nearest is not None and nearest <= a.step)
    table(out/"points.csv","point road lat lon google nearest_saved_m saved_within_step",checkpoints())
    table(out/"index.csv","road lat lon heading pitch date provider source panorama file",photos)
    stats.update(positions=len(centers), panoramas=len(credits), images=len(photos),
                 planned_links=len(points)*len(angles))
    for name, body in [("summary",stats),("sources",credits)]:
        (out/(name+".json")).write_text(json.dumps(body, indent=2), encoding="utf8")
    (out/"CREDITS.txt").write_text("Roads © OpenStreetMap contributors https://www.openstreetmap.org/copyright\nPhoto credits in sources.json. Perspective crops. Road labels use nearest mapped way.\n", encoding="utf8")
    print(json.dumps({k:v for k,v in stats.items() if not isinstance(v,list)}))
    return 2 if stats["limited"] or stats["pending_boxes"] or stats["failed_boxes"] or stats["saturated_boxes"] or stats["skipped"] else 0
