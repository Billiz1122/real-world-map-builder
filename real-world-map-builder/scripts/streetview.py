"""Print a Google Maps panorama link. No network access or image capture."""
import argparse
from urllib.parse import urlencode


def link(lat, lon, heading, pitch, fov):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and 0 <= heading <= 360
            and -90 <= pitch <= 90 and 10 <= fov <= 100):
        raise ValueError("Invalid coordinates or camera settings")
    return "https://www.google.com/maps/@?" + urlencode(dict(
        api=1, map_action="pano", viewpoint=f"{lat},{lon}",
        heading=heading, pitch=pitch, fov=fov))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lat", type=float)
    p.add_argument("lon", type=float)
    p.add_argument("--heading", type=float, required=True)
    p.add_argument("--pitch", type=float, default=0)
    p.add_argument("--fov", type=float, default=70)
    print(link(**vars(p.parse_args())))
