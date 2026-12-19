"""Keyless external agent. No Google API calls, no browser, no paid modes."""

import argparse, json, math, sys, os, tempfile
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener
from streetview import link, NoRedirect


def fetch(url, photo=False):
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc not in (
        "api.panoramax.xyz",
        "commons.wikimedia.org",
        "upload.wikimedia.org",
        "thumb.wikimedia.org",
        "panoramax.openstreetmap.fr",
        "panoramax.ign.fr",
        "panoramax.mapcomplete.org",
    ):
        raise ValueError("SOURCE_UNSUPPORTED")
    req = Request(
        url,
        headers={
            "User-Agent": "RealWorldMapBuilder/4.6 (+https://github.com/Billiz1122/real-world-map-builder)"
        },
    )
    with build_opener(NoRedirect()).open(req, timeout=12) as r:
        body = r.read(6_000_001)
        if len(body) > 6_000_000 or r.status != 200:
            raise ValueError("BAD_RESPONSE")
        if photo:
            if (
                r.headers.get_content_type() != "image/jpeg"
                or not body.startswith(b"\xff\xd8")
                or not body.endswith(b"\xff\xd9")
            ):
                raise ValueError("BAD_JPEG")
            return body
        return json.loads(body)


def query(lat, lon, heading=0, pitch=0, fov=70, radius=100, save=None, *, bounds_override=None):
    url = link(lat, lon, heading, pitch, fov)
    if not 1 <= radius <= 1000:
        raise ValueError("Invalid radius")
    result = dict(
        status="ERROR",
        google_maps_link=url,
        google_checked=False,
        source="Panoramax",
        subject_verified=False,
        photos=[],
    )
    dy = radius / 110000
    dx = dy / max(0.00001, math.cos(math.radians(lat)))
    bounds = (
        max(-180, lon - dx),
        max(-90, lat - dy),
        min(180, lon + dx),
        min(90, lat + dy),
    )
    bounds = bounds_override or bounds
    api = "https://api.panoramax.xyz/api/search?" + urlencode(
        dict(bbox=",".join(map(str, bounds)), limit=50)
    )
    try:
        items = fetch(api)["features"]
        if not isinstance(items, list):
            raise ValueError
        result["page_size"] = len(items)
        for feat in items:
            a, b = feat["geometry"]["coordinates"][:2]
            d = math.hypot((a - lon) * math.cos(math.radians(lat)), b - lat) * 111195
            if not math.isfinite(d) or d > radius:
                continue
            p = feat["properties"]
            assets = feat["assets"]
            result["photos"].append(
                dict(
                    id=feat["id"],
                    lat=b, lon=a,
                    fov=(p.get("pers:interior_orientation") or {}).get("field_of_view"),
                    meters=round(d, 2),
                    date=p.get("datetime"),
                    heading=p.get("view:azimuth"),
                    author=p.get("geovisio:producer"),
                    license=p.get("license"),
                    license_url=next(
                        (
                            l["href"]
                            for l in feat.get("links", [])
                            if l["rel"] == "license"
                        ),
                        None,
                    ),
                    url=assets.get("sd", {}).get("href"),
                )
            )
        result["photos"].sort(key=lambda p: p["meters"])
        result.update(
            status="FOUND" if result["photos"] else "NO_MATCH", sample_limit=50
        )
    except Exception:
        result.update(status="SEARCH_FAILED", photos=[])
        return result
    if save and result["photos"]:
        result["capture"] = "NO_SUPPORTED_IMAGE"
        for p in result["photos"]:
            if not (
                p["author"]
                and p["url"]
                and p["license"] in ("CC-BY-SA-4.0", "CC-BY-4.0", "CC0-1.0")
                and p["license_url"]
            ):
                continue
            try:
                img = fetch(p["url"], True)
            except Exception:
                result["capture"] = "IMAGE_UNAVAILABLE"
                continue
            out = Path(save)
            out.mkdir(parents=True, exist_ok=False)
            (out / "credit.json").write_text(json.dumps(p, indent=2), encoding="utf8")
            (out / "photo.jpg").write_bytes(img)
            result["capture"] = "SAVED"
            break
    return result


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lat", type=float)
    parser.add_argument("lon", type=float)
    for k, v in dict(heading=0, pitch=0, fov=70, radius=100).items():
        parser.add_argument("--" + k, type=float, default=v)
    parser.add_argument(
        "--save", help="New folder for one licensed Panoramax image and credit"
    )
    parser.add_argument("--report", type=Path, help="New JSON file")
    a = vars(parser.parse_args(args))
    report = a.pop("report")
    if report and report.exists():
        parser.error("Report exists")
    if a["save"] and Path(a["save"]).exists():
        parser.error("Output folder exists")
    try:
        r = query(**a)
    except (OSError, ValueError):
        r = {"status": "INVALID_INPUT_OR_IO"}
    body = json.dumps(r, indent=2)
    if report:
        with report.open("x", encoding="utf8") as f:
            f.write(body)
    elif sys.stdout:
        print(body)
    return (
        0
        if r["status"] in ("FOUND", "NO_MATCH")
        and (not a["save"] or r.get("capture") == "SAVED")
        else 2
    )


def desktop():
    root = Path(sys.executable).resolve().parent
    cfg = root / "location.json"
    try:
        a = json.loads(cfg.read_text(encoding="utf-8-sig"))
        dest = Path(tempfile.mkdtemp(prefix="StreetFree-", dir=root))
        r = query(
            float(a["lat"]),
            float(a["lon"]),
            float(a.get("heading", 0)),
            float(a.get("pitch", 0)),
            float(a.get("fov", 70)),
            float(a.get("radius", 100)),
            dest / "image" if a.get("save") is True else None,
        )
    except Exception:
        dest = Path(tempfile.mkdtemp(prefix="StreetFree-", dir=root))
        r = {"status": "CHECK_LOCATION_JSON"}
    if "google_maps_link" in r:
        (dest / "Street View.url").write_text("[InternetShortcut]\nURL=" + r["google_maps_link"] + "\n", encoding="ascii")
    (dest / "result.json").write_text(json.dumps(r, indent=2), encoding="utf8")
    return 0 if r["status"] in ("FOUND", "NO_MATCH") else 2


if __name__ == "__main__":
    sys.exit(
        desktop() if getattr(sys, "frozen", False) and len(sys.argv) == 1 else main()
    )
