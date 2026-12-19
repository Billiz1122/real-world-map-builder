"""Local environment layers and per-building capture plan, all in the base ENU frame."""

import json, math
from pathlib import Path
import shapely as g


def district(
    data,
    origin,
    scale,
    bounds,
    buildings,
    streets,
    emit,
    parts,
    meshes,
    out,
    tile,
    measure,
    level="high",
    segments=12,
):
    lat, lon = origin
    sx, sy = scale
    nodes = {n["id"]: n for n in data["elements"] if n["type"] == "node"}

    def xy(n):
        return ((n["lon"] - lon) * sx, (n["lat"] - lat) * sy)

    zones = {"Water": [], "Park": [], "Plaza": []}
    trees = []
    for el in data["elements"]:
        t = el.get("tags", {})
        if el["type"] == "node" and t.get("natural") == "tree":
            x, y = xy(el)
            if bounds.covers(g.Point(x, y)):
                trees.append((x, y, measure(t.get("height")) or 5))
        if el["type"] != "way":
            continue
        key = None
        if t.get("natural") == "water" or t.get("waterway") == "riverbank":
            key = "Water"
        elif (
            t.get("leisure") in ("park", "garden")
            or t.get("landuse") in ("grass", "forest", "meadow")
            or t.get("natural") in ("wood", "grassland")
        ):
            key = "Park"
        elif t.get("amenity") == "parking" or (
            t.get("highway") == "pedestrian" and t.get("area") == "yes"
        ):
            key = "Plaza"
        if not key:
            continue
        geom = el.get("geometry") or [nodes.get(k) for k in el.get("nodes", [])]
        if len(geom) < 4 or not all(geom):
            continue
        pts = list(map(xy, geom))
        if pts[0] == pts[-1]:
            zones[key].extend(parts(g.make_valid(g.Polygon(pts)).intersection(bounds)))
    obstacles = g.union_all([streets] + [p for _, p, _, _ in buildings])
    occupied = obstacles
    summary = {}
    for key, items in zones.items():
        shape = g.union_all(items).difference(occupied)
        summary[key + "_m2"] = round(shape.area, 2)
        for i, poly in enumerate(parts(shape)):
            emit(f"{key}_{i}", poly, 0.015)
        occupied = occupied.union(shape)
        if key == "Water":
            obstacles = obstacles.union(shape)
    batches = {}
    from details import fixtures

    summary["fixture_proxies"] = fixtures(
        nodes, xy, bounds, batches, tile, measure, level
    )
    count = 0
    for x, y, h in trees:
        if obstacles.intersects(g.Point(x, y)):
            continue
        count += 1
        # Tree proxies, grouped by material and tile.
        for key, rings in (
            ("Trunk", [(0, 0.025), (0.6, 0.02)]),
            ("Crown", [(0.34, 0.19), (0.64, 0.29), (0.94, 0.11)]),
        ):
            verts, faces = batches.setdefault(
                (key, math.floor(x / tile), math.floor(y / tile)), ([], [])
            )
            start = len(verts)
            for z, r in rings:
                for i in range(segments):
                    t = i * math.tau / segments
                    verts.append(
                        (x + h * r * math.cos(t), y + h * r * math.sin(t), z * h)
                    )
            for j in range(len(rings) - 1):
                k = start + segments * j
                for i in range(segments):
                    a, b = k + i, k + (i + 1) % segments
                    faces.append([a, b, b + segments, a + segments])
            faces.append(list(range(len(verts) - segments, len(verts))))
            faces.append(list(reversed(range(start, start + segments))))
    for (key, x, y), (verts, faces) in batches.items():
        meshes.append([f"{key}_{x}_{y}", verts, faces])
    summary["mapped_tree_proxies"] = count
    plan = []
    for name, poly, h, source in buildings:
        ring = list(g.orient_polygons(poly).exterior.coords)
        shots = []
        for a, b in zip(ring, ring[1:]):
            length = math.dist(a, b)
            if (
                length < 1
                or bounds.boundary.distance(
                    g.Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                )
                < 0.01
            ):
                continue
            bearing = math.degrees(math.atan2(a[1] - b[1], b[0] - a[0])) % 360
            shots.append([round(length, 2), round(bearing, 1)])
        plan.append(
            dict(
                id=name,
                height_m=h,
                height_source=source,
                edge_crop=bool(poly.intersects(bounds.boundary)),
                xy=[poly.centroid.x, poly.centroid.y],
                footprint=ring,
                facades=sorted(shots, reverse=True),
            )
        )

    lines = [
        "# Capture plan",
        "",
        "Camera compass bearings look toward each facade. Choose accessible viewpoints and check visibility on site. Capture overlapping left, center and right views plus a scale reference. Cropped edges are incomplete.",
        "",
    ]
    from html import escape

    r = bounds.bounds[2]
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-r} {-r} {2*r} {2*r}">',
        f'<rect x="{-r}" y="{-r}" width="{2*r}" height="{2*r}" fill="#f2efe4"/>',
    ]

    def draw(poly, fill, stroke="none"):
        path = " ".join(
            "M" + " ".join(f"{x:.2f},{-y:.2f}" for x, y in ring.coords) + " Z"
            for ring in [poly.exterior, *poly.interiors]
        )
        svg.append(
            f'<path fill-rule="evenodd" d="{path}" fill="{fill}" stroke="{stroke}" stroke-width=".25"/>'
        )

    for key, fill in [("Park", "#bcd4a0"), ("Water", "#9ad5ee"), ("Plaza", "#d3cebd")]:
        for p in zones[key]:
            draw(p, fill)
    for p in parts(streets):
        draw(p, "#abb2bb")
    for n, (b, (_, poly, _, _)) in enumerate(zip(plan, buildings), 1):
        pt = poly.representative_point()
        b["number"] = n
        svg.append("<g><title>" + escape(b["id"]) + "</title>")
        draw(poly, "#976439" if b["edge_crop"] else "#24495b", "#f9fcff")
        svg.append(
            f'<text x="{pt.x}" y="{-pt.y}" font-size="{min(4,r/26)}" fill="white" text-anchor="middle" dominant-baseline="central">{n}</text></g>'
        )
    svg.append(
        f'<text x="{-r*.98}" y="{r*.98}" font-size="{r/38}" fill="#203141" stroke="white" stroke-width="{r/200}" paint-order="stroke">N ↑   © OpenStreetMap contributors · openstreetmap.org/copyright</text></svg>'
    )
    (out / "plan.svg").write_text("".join(svg), encoding="utf8")
    for b in plan:
        lines.append(
            "## "
            + str(b["number"])
            + " · "
            + b["id"]
            + " ("
            + b["height_source"]
            + (", edge crop" if b["edge_crop"] else "")
            + ")"
        )
        lines.extend(
            f"- [ ] {length} m edge, look {bearing} deg"
            for length, bearing in b["facades"]
        )
    (out / "SHOTS.md").write_text("\n".join(lines), encoding="utf8")
    (out / "district.json").write_text(
        json.dumps(dict(center=origin, buildings=plan, environment=summary), indent=2),
        encoding="utf8",
    )
    return summary
