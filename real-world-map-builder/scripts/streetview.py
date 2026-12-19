"""Non-interactive Street View client. No browser, desktop, cache or key in argv."""

import argparse, asyncio, base64, hashlib, hmac, json, math, os, sys, time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler

BASE = "https://maps.googleapis.com/maps/api/streetview"


class Failure(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def link(lat, lon, heading, pitch, fov):
    if not (
        -90 <= lat <= 90
        and -180 <= lon <= 180
        and 0 <= heading <= 360
        and -90 <= pitch <= 90
        and 10 <= fov <= 100
    ):
        raise ValueError("Invalid coordinates or camera settings")
    return "https://www.google.com/maps/@?" + urlencode(
        dict(
            api=1,
            map_action="pano",
            viewpoint=f"{lat},{lon}",
            heading=heading,
            pitch=pitch,
            fov=fov,
        )
    )


def request(params, metadata):
    key = os.getenv("GOOGLE_STREETVIEW_API_KEY") or os.getenv("GOOGLE_MAPS_API_KEY")
    if not key or not key.strip():
        raise Failure("KEY_MISSING")
    path = (
        ("/metadata" if metadata else "")
        + "?"
        + urlencode(dict(params, key=key.strip()))
    )
    secret = os.getenv("GOOGLE_MAPS_URL_SIGNING_SECRET")
    if secret:
        try:
            sig = hmac.new(
                base64.b64decode(secret, altchars=b"-_", validate=True),
                ("/maps/api/streetview" + path).encode(),
                hashlib.sha1,
            ).digest()
            path += "&signature=" + base64.urlsafe_b64encode(sig).decode()
        except Exception:
            raise Failure("INVALID_SIGNING_SECRET") from None
    for attempt in range(2 if metadata else 1):
        try:
            with build_opener(NoRedirect()).open(BASE + path, timeout=10) as r:
                limit = 65536 if metadata else 4194304
                data = r.read(limit + 1)
                if r.status != 200 or len(data) > limit:
                    raise Failure("BAD_RESPONSE")
                if metadata:
                    if r.headers.get_content_type() != "application/json":
                        raise Failure("BAD_METADATA")
                    return json.loads(data)
                if (
                    r.headers.get_content_type() != "image/jpeg"
                    or not data.startswith(b"\xff\xd8")
                    or not data.endswith(b"\xff\xd9")
                ):
                    raise Failure("BAD_IMAGE")
                return data
        except Failure:
            raise
        except HTTPError as e:
            e.close()
            if e.code not in (500, 502, 503, 504) or attempt or not metadata:
                raise Failure("HTTP_" + str(e.code)) from None
        except OSError:
            if attempt or not metadata:
                raise Failure("NETWORK_ERROR") from None
        except Exception:
            raise Failure("BAD_RESPONSE") from None
        time.sleep(0.4)


def inspect_view(lat, lon, heading, pitch=0, fov=70, max_distance=25, view=False, *, include_position=False):
    link(lat, lon, heading, pitch, fov)
    if not 0 < max_distance <= 50:
        raise ValueError("max distance must be in (0,50]")
    m = request({"location": f"{lat},{lon}"}, True)
    if not isinstance(m, dict):
        raise Failure("BAD_METADATA")
    status = m.get("status")
    if status != "OK":
        raise Failure(
            status
            if status
            in (
                "ZERO_RESULTS",
                "NOT_FOUND",
                "OVER_QUERY_LIMIT",
                "REQUEST_DENIED",
                "INVALID_REQUEST",
                "UNKNOWN_ERROR",
            )
            else "BAD_METADATA"
        )
    try:
        pid = m["pano_id"]
        a, b = m["location"]["lat"], m["location"]["lng"]
        if (
            not isinstance(pid, str)
            or not pid.strip()
            or not (-90 <= a <= 90 and -180 <= b <= 180)
        ):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise Failure("BAD_METADATA") from None
    rad = math.radians
    d = 12742000 * math.asin(
        min(
            1,
            math.sqrt(
                math.sin(rad(a - lat) / 2) ** 2
                + math.cos(rad(lat))
                * math.cos(rad(a))
                * math.sin(rad(b - lon) / 2) ** 2
            ),
        )
    )
    if d > max_distance:
        raise Failure("TOO_FAR")
    meta = dict(
        status="OK",
        pano_id=pid,
        date=m.get("date"),
        distance_m=round(d, 2),
        copyright=m.get("copyright"),
        subject_verified=False,
    )
    if include_position:
        meta["position"] = (a, b)
    if not view:
        return meta, None
    return meta, request(
        dict(
            pano=pid,
            size="640x640",
            heading=heading,
            pitch=pitch,
            fov=fov,
            return_error_code="true",
        ),
        False,
    )


async def background(*args, **kwargs):
    return await asyncio.to_thread(inspect_view, *args, **kwargs)


def main(args=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lat", type=float)
    p.add_argument("lon", type=float)
    p.add_argument("--heading", type=float, required=True)
    p.add_argument("--pitch", type=float, default=0)
    p.add_argument("--fov", type=float, default=70)
    p.add_argument("--max-distance", type=float, default=25)
    g = p.add_mutually_exclusive_group()
    g.add_argument(
        "--check", action="store_true", help="Check coverage and distance only"
    )
    g.add_argument(
        "--view",
        action="store_true",
        help="One potentially billable JPEG to a transient display pipe",
    )
    a = p.parse_args(args)
    try:
        if not a.check and not a.view:
            print(link(a.lat, a.lon, a.heading, a.pitch, a.fov))
            return 0
        if a.view:
            import stat

            if not stat.S_ISFIFO(os.fstat(sys.stdout.fileno()).st_mode):
                raise Failure("DISPLAY_PIPE_REQUIRED")
        meta, data = inspect_view(
            a.lat, a.lon, a.heading, a.pitch, a.fov, a.max_distance, a.view
        )
        print(json.dumps(meta), file=sys.stderr if a.view else sys.stdout)
        if data:
            sys.stdout.buffer.write(data)
        return 0
    except (Failure, ValueError, OSError) as e:
        print(
            json.dumps(
                dict(status=str(e) if isinstance(e, Failure) else "INVALID_INPUT_OR_IO")
            ),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
