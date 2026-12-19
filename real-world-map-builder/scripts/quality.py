"""Quality presets for new jobs. Explicit per-job values take precedence."""

from dataclasses import dataclass, asdict
import json


@dataclass(frozen=True)
class Preset:
    seconds: float
    limit: int
    size: int
    scan: int
    level: int
    views: int
    texture: int
    pixels_per_m: int
    face_limit: int
    passes: int
    texture_passes: int
    sources: int
    tolerance: float
    segments: int
    shape: int
    paint: int


PRESETS = {
    "high": Preset(
        0.5, 240, 2048, 3200, 0, 6, 4096, 128, 2048, 12, 5, 5, 0.02, 12, 256, 2048
    ),
    "medium": Preset(
        1, 80, 1024, 2000, 1, 4, 2048, 64, 1024, 10, 2, 3, 0.08, 8, 192, 1024
    ),
    "low": Preset(2, 36, 640, 1280, 2, 3, 1024, 32, 512, 5, 1, 2, 0.18, 5, 128, 512),
}


def add(parser):
    parser.add_argument(
        "--quality",
        choices=PRESETS,
        default="high",
        help="Default high. Select medium or low only on request.",
    )


def record(out, level, **settings):
    report = dict(quality=level, settings=settings)
    (out / "quality.json").write_text(json.dumps(report, indent=2), encoding="utf8")


def describe(level):
    return dict(quality=level, **asdict(PRESETS[level]))
