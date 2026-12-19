"""Build a local metric OSM blockout in an isolated Blender process."""

import argparse, json, math, os, re, shutil, subprocess, sys, time
from pathlib import Path
import quality
import zones
import surfaces
from urllib.request import Request, urlopen
from urllib.parse import urlencode

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("lat", type=float)
p.add_argument("lon", type=float)
p.add_argument("radius", type=int, help="half side of square in metres")
p.add_argument("out", type=Path)
p.add_argument(
    "--source", type=Path, help="offline OSM map JSON or Overpass JSON with out geom"
)
p.add_argument("--blender", default=shutil.which("blender") or "")
p.add_argument("--tile", type=int, default=128)
p.add_argument("--grid-lat", type=float, help="Shared city grid latitude")
quality.add(p)
zones.add_target(p)
a = p.parse_args()
q = quality.PRESETS[a.quality]
start = time.monotonic()
r = a.radius
if not (
    5 <= r <= 2000 and 16 <= a.tile <= 512 and abs(a.lat) < 85 and abs(a.lon) < 179.7
):
    p.error("Use a local area, radius 5..2000 m and tile 16..512 m")
if not Path(a.blender).is_file():
    p.error("Pass --blender with full path to Blender")
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=True)
if any(out.iterdir()):
    p.error("Choose a new or empty output folder")
deps = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache"))
    / "RealWorldMapBuilder"
    / f"py{sys.version_info.major}{sys.version_info.minor}"
)
if deps.is_dir():
    sys.path.insert(0, str(deps))
import shapely as g

if not hasattr(g, "constrained_delaunay_triangles"):
    p.error("Use Shapely 2.1+ with GEOS 3.10+")
phi = math.radians(a.lat if a.grid_lat is None else a.grid_lat)
xunit = 111412.84 * math.cos(phi) - 93.5 * math.cos(3 * phi) + 0.118 * math.cos(5 * phi)
yunit = 111132.92 - 559.82 * math.cos(2 * phi) + 1.175 * math.cos(4 * phi)
bbox = ",".join(
    map(
        str,
        [a.lat - r / yunit, a.lon - r / xunit, a.lat + r / yunit, a.lon + r / xunit],
    )
)
cache = out.parent / f"osm3_{a.lat}_{a.lon}_{r}.json"
source = a.source or cache
if not a.source and not cache.exists():
    query = f'[out:json][timeout:45][bbox:{bbox}];(way[building];way[highway];way[leisure~"^(park|garden)$"];way[landuse~"^(grass|forest|meadow)$"];way[natural~"^(water|wood|grassland)$"];way[waterway=riverbank];way[amenity=parking];node[natural=tree];node[highway=street_lamp];node[amenity~"^(bench|waste_basket)$"];node[barrier=bollard];node[emergency=fire_hydrant];);out geom;'
    req = Request(
        "https://overpass-api.de/api/interpreter",
        urlencode({"data": query}).encode(),
        {"User-Agent": "RealWorldMapBuilder/4.0 (local Blender map creation)"},
    )
    if r <= 200:
        south, west, north, east = bbox.split(",")
        req = Request(
            f"https://api.openstreetmap.org/api/0.6/map.json?bbox={west},{south},{east},{north}",
            headers={"User-Agent": "RealWorldMapBuilder/4.0"},
        )
    with urlopen(req, timeout=55) as resp:
        data = json.load(resp)
    if data.get("remark") or not data.get("elements"):
        sys.exit(data.get("remark") or "No mapped features in area")
    cache.write_text(json.dumps(data), encoding="utf8")
else:
    data = json.loads(source.read_text(encoding="utf-8-sig"))
if data.get("remark"):
    sys.exit(data["remark"])
bounds = g.box(-r, -r, r, r)
stats = dict(
    buildings=0,
    roads=0,
    estimated_widths=0,
    level_heights=0,
    default_heights=0,
    skipped=0,
)
roads = []
buildings = []
streets = g.Polygon()
meshes = []


def measure(tag):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:m)?\s*", tag or "")
    return float(m[1]) if m else 0


def parts(shape):
    if shape.geom_type == "Polygon" and shape.area > 0.001:
        yield g.orient_polygons(shape)
    elif hasattr(shape, "geoms"):
        for part in shape.geoms:
            yield from parts(part)


def emit(name, poly, z, solid=False):
    vertices = {}
    faces = []

    def idx(xy, h):
        v = (*xy, h)
        return vertices.setdefault(v, len(vertices))

    for tri in g.constrained_delaunay_triangles(poly).geoms:
        pts = list(g.orient_polygons(tri).exterior.coords)[:3]
        faces.append([idx(v, z) for v in pts])
        if solid:
            faces.append([idx(v, 0) for v in reversed(pts)])
    if solid:
        for ring in [poly.exterior, *poly.interiors]:
            for u, v in zip(ring.coords, ring.coords[1:]):
                faces.append([idx(u, 0), idx(v, 0), idx(v, z), idx(u, z)])
    if faces:
        meshes.append([name, list(vertices), faces])


nodes = {e["id"]: e for e in data["elements"] if e["type"] == "node"}
for el in data["elements"]:
    if el["type"] != "way":
        continue
    if "geometry" not in el and nodes:
        if any(n not in nodes for n in el.get("nodes", [])):
            stats["skipped"] += 1
            continue
        el["geometry"] = [nodes[n] for n in el.get("nodes", [])]
    t = el.get("tags", {})
    pts = [
        ((q["lon"] - a.lon) * xunit, (q["lat"] - a.lat) * yunit)
        for q in el.get("geometry", [])
        if q
    ]
    if len(pts) < 2 or el["type"] != "way":
        stats["skipped"] += 1
        continue
    if (
        t.get("building")
        and t["building"] != "no"
        and len(pts) >= 4
        and pts[0] == pts[-1]
    ):
        h = measure(t.get("height"))
        if not h:
            levels = measure(t.get("building:levels"))
            stats["level_heights" if levels else "default_heights"] += 1
            h = 3.2 * levels if levels else 6.4
        shape = g.make_valid(g.Polygon(pts)).intersection(bounds)
        for i, poly in enumerate(parts(shape)):
            emit(f"Building_{el['id']}_{i}", poly, h, True)
            buildings.append(
                (
                    f"Building_{el['id']}_{i}",
                    poly,
                    h,
                    (
                        "height"
                        if measure(t.get("height"))
                        else ("levels" if levels else "default")
                    ),
                )
            )
            stats["buildings"] += 1
    elif (
        t.get("highway")
        in (
            "motorway",
            "trunk",
            "primary",
            "secondary",
            "tertiary",
            "unclassified",
            "residential",
            "service",
            "living_street",
            "road",
            "pedestrian",
            "footway",
            "path",
            "cycleway",
            "motorway_link",
            "trunk_link",
            "primary_link",
            "secondary_link",
            "tertiary_link",
        )
        and t.get("tunnel", "no") == "no"
        and t.get("area") != "yes"
    ):
        width = measure(t.get("width"))
        if not width:
            stats["estimated_widths"] += 1
            width = 3.2 * measure(t.get("lanes")) or dict(
                service=3.5,
                footway=1.8,
                path=1.5,
                cycleway=2.5,
                primary=10,
                motorway=12,
            ).get(t["highway"], 6)
        roads.append(
            g.LineString(pts).buffer(width / 2, quad_segs=2, join_style="bevel")
        )
        stats["roads"] += 1
    else:
        stats["skipped"] += 1
if roads:
    streets = (
        g.union_all(roads, grid_size=0.01).intersection(bounds).simplify(q.tolerance)
    )
    for x in range(-r, r, a.tile):
        for y in range(-r, r, a.tile):
            box = g.box(x, y, x + a.tile, y + a.tile)
            if streets.intersects(box):
                for i, poly in enumerate(parts(streets.intersection(box))):
                    emit(f"Road_{x}_{y}_{i}", poly, 0.035)
from district import district

stats["environment"] = district(
    data,
    (a.lat, a.lon),
    (xunit, yunit),
    bounds,
    buildings,
    streets,
    emit,
    parts,
    meshes,
    out,
    a.tile,
    measure,
    a.quality,
    q.segments,
)
if not meshes and a.grid_lat is None:
    sys.exit("No usable features. Check location, source and OSM coverage.")
emit("Ground", bounds, 0)
stats.update(
    quality=a.quality,
    stage="base_map",
    center=[a.lat, a.lon],
    side_m=2 * r,
    source=source.name,
    osm_date=data.get("osm3s", {}).get("timestamp_osm_base"),
    objects=len(meshes),
    triangles=sum(len(f) - 2 for _, _, fs in meshes for f in fs),
)
tags_by_id = {str(el["id"]):el.get("tags",{}) for el in data["elements"] if el["type"]=="way"}
labels={}
for name,_,_ in meshes:
    tags=tags_by_id.get(name.split("_")[1],{}) if name.startswith("Building_") else {}
    row=surfaces.classify(name,tags=tags)
    if tags.get("roof:material"):
        row["roof"]=surfaces.classify("roof", tags={"material":tags["roof:material"]})
    labels[name]=row
surfaces.save(out,labels)
tmp = out / "geometry.json"
tmp.write_text(json.dumps(meshes), encoding="utf8")
subprocess.run(
    [
        a.blender,
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).with_name("export.py")),
        "--",
        str(out),
    ],
    check=True,
)
tmp.unlink()
quality.record(out, a.quality, road_tolerance_m=q.tolerance, tree_segments=q.segments)
stats["fbx_roundtrip"] = True
stats["elapsed_s"] = round(time.monotonic() - start, 2)
(out / "report.json").write_text(json.dumps(stats, indent=2), encoding="utf8")
(out / "CREDITS.txt").write_text(
    "Map data © OpenStreetMap contributors | https://www.openstreetmap.org/copyright | ODbL 1.0\n",
    encoding="utf8",
)
if a.quality == "high":
    (out / "DETAILS.md").write_text(
        """# High detail review

Base map only. Record each visible item, source, modeled state and gaps before final delivery.

| Review | Evidence | Status |
| --- | --- | --- |
| Actual subject, dimensions and footprint | | Pending |
| Front, side, rear, roof and support geometry | | Pending |
| Doors, windows, signs, lettering, ornaments | | Pending |
| Materials, UV seams, weathering and color | | Pending |
| Terrain, markings, street fixtures and vegetation | | Pending |
| Reference views, holdout and remaining gaps | | Pending |
| Optimized copy, scale and visual comparison | | Pending |
""",
        encoding="utf8",
    )
print(stats)

zones.publish_copy(a, out/"Map.blend")
