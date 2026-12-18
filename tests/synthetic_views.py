import numpy as np, cv2 as c
from pathlib import Path
import sys

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=False)
rng = np.random.default_rng(11)
planes = []
for x, y, z, w, h in [
    (0, 0, 6, 8, 6),
    (-0.85, 0, 4.8, 1.35, 1.5),
    (0.65, 0.35, 4.2, 1.25, 1.15),
    (0.3, -0.7, 4.6, 1, 0.7),
]:
    tex = rng.integers(45, 225, (512, 512, 3), dtype=np.uint8)
    for i in range(240):
        c.circle(
            tex,
            tuple(rng.integers(0, 512, 2)),
            int(rng.integers(3, 17)),
            tuple(map(int, rng.integers(0, 255, 3))),
            -1,
        )
    planes.append(
        (
            tex,
            np.float32(
                [
                    [x - w / 2, y - h / 2, z],
                    [x + w / 2, y - h / 2, z],
                    [x + w / 2, y + h / 2, z],
                    [x - w / 2, y + h / 2, z],
                ]
            ),
        )
    )
for i in range(14):
    im = np.zeros((600, 800, 3), np.uint8)
    for tex, world in planes:
        q = world - [i * 0.115 - 0.75, np.sin(i * 0.65) * 0.19, 0]
        uv = np.float32(q[:, :2] / q[:, 2:] * 790 + [400, 300])
        M = c.getPerspectiveTransform(
            np.float32([[0, 0], [511, 0], [511, 511], [0, 511]]), uv
        )
        c.warpPerspective(tex, M, (800, 600), im, borderMode=c.BORDER_TRANSPARENT)
    c.imwrite(str(out / f"{i:03}.png"), im)
