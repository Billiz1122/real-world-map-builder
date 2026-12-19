"""Approximate street fixtures at tagged OSM nodes. No inferred placements."""

from collections import Counter
from math import cos, sin, radians, floor
from shapely import Point


def fixtures(nodes, xy, bounds, batches, tile, measure, level):
    counts = Counter()
    if level == "low":
        return {}
    for n in nodes.values():
        tags = n.get("tags", {})
        kind = next(
            (
                v
                for k, v in [
                    ("highway", "street_lamp"),
                    ("amenity", "bench"),
                    ("barrier", "bollard"),
                    ("amenity", "waste_basket"),
                    ("emergency", "fire_hydrant"),
                ]
                if tags.get(k) == v
            ),
            None,
        )
        if not kind or (level == "medium" and kind not in ("bench", "street_lamp")):
            continue
        x, y = xy(n)
        if not bounds.covers(Point(x, y)):
            continue
        counts[kind] += 1
        try:
            a = radians(float(tags.get("direction", 0)))
        except (TypeError, ValueError):
            a = 0
        if not (-100 < a < 100):
            a = 0

        def box(material, u, v, z, w, d, h):
            vs, fs = batches.setdefault(
                (material, floor(x / tile), floor(y / tile)), ([], [])
            )
            k = len(vs)
            for height in (z, z + h):
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                    r, t = u + i * w / 2, v + j * d / 2
                    vs.append(
                        (
                            x + r * cos(a) + t * sin(a),
                            y - r * sin(a) + t * cos(a),
                            height,
                        )
                    )
            for face in [
                (3, 2, 1, 0),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ]:
                fs.append([k + j for j in face])

        high = level == "high"
        if kind == "bench":
            for u in (-0.65, 0.65):
                box("Metal", u, 0, 0, 0.08, 0.37, 0.43)
                if tags.get("backrest") != "no":
                    box("Metal", u, -0.21, 0.42, 0.05, 0.05, 0.47)
            for j in range(4 if high else 1):
                box(
                    "Timber",
                    0,
                    -0.18 + 0.12 * j if high else 0,
                    0.43,
                    1.75,
                    0.106 if high else 0.46,
                    0.047,
                )
            if tags.get("backrest") != "no":
                for z in (0.62, 0.77):
                    box("Timber", 0, -0.17, z, 1.75, 0.04, 0.125)
        elif kind == "street_lamp":
            h = min(28, max(2, measure(tags.get("height")) or 6))
            box("Metal", 0, 0, 0, 0.11, 0.11, h)
            box("Metal", 0, 0.42, h - 0.09, 0.085, 0.85, 0.08)
            box("Metal", 0, 0.85, h - 0.16, 0.32, 0.53, 0.1)
            box("Lens", 0, 0.85, h - 0.21, 0.28, 0.48, 0.05)
            if high:
                box("Metal", 0, 0, 0, 0.225, 0.225, 0.64)
        elif kind == "bollard":
            box("Metal", 0, 0, 0, 0.135, 0.135, 0.81)
            box("Lens", 0, 0, 0.65, 0.142, 0.142, 0.08)
        elif kind == "waste_basket":
            box("Metal", 0, 0, 0, 0.38, 0.38, 0.77)
            box("Steel", 0, 0, 0.76, 0.43, 0.43, 0.06)
            box("Metal", 0, 0, 0.817, 0.3, 0.3, 0.01)
        elif kind == "fire_hydrant":
            box("Hydrant", 0, 0, 0, 0.23, 0.23, 0.76)
            box("Hydrant", 0, 0, 0.71, 0.31, 0.31, 0.1)
            box("Steel", 0, 0, 0.45, 0.51, 0.14, 0.14)
    return dict(counts)
