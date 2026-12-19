"""Fit metric parts to measured image landmarks and fuse masked facade photos."""

import argparse, json, math, shutil, subprocess, warnings
from pathlib import Path
import quality
import zones
import fusion
import cv2 as cv
import numpy as np
from scipy.optimize import least_squares

p = argparse.ArgumentParser()
p.add_argument("job", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--blender", default=shutil.which("blender") or "")
quality.add(p)
zones.add_target(p)
a = p.parse_args()
q = quality.PRESETS[a.quality]
root = a.job.resolve().parent
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=True)
if any(out.iterdir()):
    p.error("Choose a fresh output directory")
job = json.loads(a.job.read_text(encoding="utf-8-sig"))
import provenance
sources = list(job["views"])
if any("ortho" in v or "registered" in v for v in sources):
    p.error("Use fusion.satellite for orthographic views")
if "fusion" in job:
    sources.append(job["fusion"]["satellite"])
provenance.carry([(root / v["image"]).resolve() for v in sources], out, ["analysis", "texture"])

for key in ("pixels_per_m", "face_limit", "passes", "texture_passes"):
    job.setdefault(key, getattr(q, key))


def read(path, mode=1):
    im = cv.imdecode(np.fromfile(root / path, np.uint8), mode)
    if im is None:
        raise ValueError(path)
    return im


def save(path, img):
    cv.imencode(".png", img)[1].tofile(out / path)


def corners(b):
    x, y, z, w, d, h, yaw = b
    t = np.deg2rad(yaw)
    c, s = np.cos(t), np.sin(t)
    return (
        np.array(
            [
                [-1, -1, 0],
                [1, -1, 0],
                [1, 1, 0],
                [-1, 1, 0],
                [-1, -1, 1],
                [1, -1, 1],
                [1, 1, 1],
                [-1, 1, 1],
            ]
        )
        * [w / 2, d / 2, h]
    ) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + [x, y, z]


sides = dict(
    front=[0, 1, 5, 4],
    right=[1, 2, 6, 5],
    back=[2, 3, 7, 6],
    left=[3, 0, 4, 7],
    roof=[4, 5, 6, 7],
    base=[3, 2, 1, 0],
)
constraints = fusion.prepare(job, root, read, corners, out) if "fusion" in job else {}
views = []
for v in job["views"]:
    img = v["registered"] if "registered" in v else read(v["image"])
    h, w = img.shape[:2]
    mask = read(v["mask"], 0) if v.get("mask") else np.full((h, w), 255, np.uint8)
    if mask.shape != (h, w):
        raise ValueError("mask must match photo")
    if "ortho" in v:
        layer = v["ortho"]
        views.append(dict(img=img, mask=v["valid"], eye=[*layer["center"], 10000],
                          R=np.diag([1,-1,-1]).tolist(), f=1, w=w, h=h, hold=False,
                          ortho=layer, width_m=w*layer["mpp"]))
        continue
    f = v["f"]
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]], float)
    if "control" in v:
        cp = np.array(v["control"], float)
        if len(cp) < 6 or np.linalg.matrix_rank(cp[:, :3] - cp[0, :3]) < 3:
            raise ValueError("Use 6+ noncoplanar controls")
        ok, rv, tv = cv.solvePnP(cp[:, :3].copy(), cp[:, 3:].copy(), K, None)
        if not ok:
            raise ValueError("Camera resection failed")
        R = cv.Rodrigues(rv)[0]
        C = -R.T @ tv.ravel()
        pr = (cp[:, :3] - C) @ R.T @ K.T
        err = np.linalg.norm(pr[:, :2] / pr[:, 2:] - cp[:, 3:], axis=1)
        if max(err) > job.get("calibration_px", 4) or min(pr[:, 2]) <= 0:
            raise ValueError(f"Check controls: {err}")
    else:
        C = np.array(v["eye"], float)
        z = np.array(v["target"]) - C
        z /= np.linalg.norm(z)
        x = np.cross(z, [0, 0, 1])
        x /= np.linalg.norm(x)
        R = np.array([x, np.cross(z, x), z])
    if not np.isfinite(R).all() or f <= 0:
        raise ValueError("Invalid camera")
    views.append(
        dict(
            img=img,
            mask=mask,
            P=K @ R,
            eye=C.tolist(),
            R=R.tolist(),
            f=f,
            w=w,
            h=h,
            hold=bool(v.get("holdout")),
        )
    )
train = [i for i, v in enumerate(views) if not v["hold"]]
street = [i for i in train if "ortho" not in views[i]]
for v in views:
    if v["hold"] and any(
        np.linalg.norm(np.subtract(v["eye"], views[i]["eye"])) < 1e-5
        or np.array_equal(v["img"], views[i]["img"]) for i in train
    ):
        raise ValueError("Use an independent camera and photo for validation")
if len({tuple(views[i]["eye"]) for i in street}) < 2:
    raise ValueError("Need two distinct fitting cameras")


def project(i, xyz):
    v = views[i]
    if "ortho" in v:
        return fusion.pixels(xyz[:, :2], v["ortho"], v["img"].shape)
    q = (xyz - v["eye"]) @ v["P"].T
    if np.min(q[:, 2]) <= 0:
        raise ValueError("Landmarks must be in front of camera")
    return q[:, :2] / q[:, 2:]


report = {}
parts = []
patches = []
for name, obj in job.get("parts", {}).items():
    init = np.array(obj["box"], float)
    if min(init[3:6]) <= 0:
        raise ValueError(name)
    obs = {
        int(i): {int(k): xy for k, xy in pts.items()}
        for i, pts in obj.get("points", {}).items()
    }
    active = obj.get("fit", [0, 1, 3, 4, 5, 6] if obs else [])

    def residual(b, ids):
        return np.array(
            [
                q
                for i in ids
                if i in obs
                for q in project(i, corners(b)[list(obs[i])])
                - np.array(list(obs[i].values()))
            ]
        ).reshape(-1, 2)

    def metrics(b):
        return {
            i: round(float(np.sqrt(np.mean(np.sum(residual(b, [i]) ** 2, axis=1)))), 4)
            for i in obs
        }

    def joint(b):
        r = residual(b, train).ravel()
        if name in constraints:
            delta = corners(b)[:4,:2] - constraints[name]
            sigma = float(job["fusion"]["map"].get("sigma_m", .25))
            if not 0 < sigma < 1000:
                raise ValueError("Invalid map uncertainty")
            r = np.concatenate([r, delta.ravel()/sigma])
        return r

    b = init.copy()
    log = [metrics(b)]
    if active:
        if len(set(obs) & set(street)) < 2:
            raise ValueError(name + " needs landmarks in 2 training photos")

        def expand(x):
            val = init.copy()
            val[active] = x
            return val

        low = np.array([-np.inf] * 3 + [0.001] * 3 + [-np.inf])[active]
        for _ in range(min(12, job.get("passes", 10))):
            sol = least_squares(
                lambda x: joint(expand(x)),
                b[active],
                bounds=(low, np.inf),
                loss="soft_l1",
                f_scale=2,
                max_nfev=10,
            )
            if np.linalg.matrix_rank(sol.jac) < len(active):
                raise ValueError(name + " underdetermined; lock unobserved parameters")
            candidate = expand(sol.x)
            improvement = np.linalg.norm(joint(b)) - np.linalg.norm(joint(candidate))
            if improvement <= 0:
                break
            b = candidate
            log.append(metrics(b))
            if improvement < 0.01:
                break
    xyz = corners(b)
    part = dict(
        name=name,
        vertices=xyz.tolist(),
        faces=list(sides.values()),
        color=obj.get("color", [175, 170, 160]),
        uv={},
    )
    parts.append(part)
    report[name] = dict(box=b.tolist(), landmark_rmse_px=log, textures={})
    if name in constraints:
        report[name]["vertices_xy"] = xyz[:4,:2].tolist()
        report[name]["map_rmse_m"] = float(np.sqrt(np.mean(np.sum(
            (xyz[:4,:2]-constraints[name])**2, axis=1))))
    for side, ids in obj.get("paint", {}).items():
        face = xyz[sides[side]]
        u, e = face[1] - face[0], face[3] - face[0]
        size = np.array([np.linalg.norm(u), np.linalg.norm(e)]) * job.get(
            "pixels_per_m", 64
        )
        W, H = np.clip(
            np.rint(size * min(1, job.get("face_limit", 1024) / max(size))), 8, 2048
        ).astype(int)
        dst = np.float32([[0, H - 1], [W - 1, H - 1], [W - 1, 0], [0, 0]])
        if ids == "auto":
            ranked = []
            normal = np.cross(u, e)
            for i in train:
                v = views[i]
                if "ortho" in v:
                    continue
                ray = v["eye"] - face.mean(axis=0)
                cosine = np.dot(normal, ray) / max(
                    1e-10, np.linalg.norm(ray) * np.linalg.norm(normal)
                )
                if cosine < 0.20:
                    continue
                try:
                    src = project(i, face).astype(np.float32)
                except ValueError:
                    continue
                area = abs(cv.contourArea(src))
                if area < 16:
                    continue
                check = cv.getPerspectiveTransform(
                    src, np.float32([[0, 63], [63, 63], [63, 0], [0, 0]])
                )
                coverage = (
                    cv.warpPerspective(v["mask"], check, (64, 64)) >= 254
                ).mean()
                if coverage < 0.15:
                    continue
                ranked.append((coverage * cosine * np.sqrt(area), i))
            ids = [i for _, i in sorted(ranked, reverse=True)[: q.sources]]
        if not ids:
            report[name]["textures"][side] = dict(coverage=0, sources=[])
            continue
        samples = []
        for i in ids:
            if i not in train:
                raise ValueError("Do not paint from validation photos")
            v = views[i]
            if np.dot(np.cross(u, e), v["eye"] - face[0]) <= 0:
                raise ValueError(name + " back-facing " + side)
            src = project(i, face).astype(np.float32)
            if abs(cv.contourArea(src)) < 16:
                raise ValueError("Insufficient texture resolution")
            M = cv.getPerspectiveTransform(src, dst)
            pix = cv.warpPerspective(v["img"], M, (int(W), int(H))).astype(float)
            valid = cv.warpPerspective(v["mask"], M, (int(W), int(H))) >= 254
            pix[~valid] = np.nan
            samples.append(pix)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            tex = np.nanmedian(samples, axis=0)
        missing = np.isnan(tex[:, :, 0])
        tex[missing] = part["color"][::-1]
        tex = tex.astype(np.uint8)
        report[name]["textures"][side] = dict(
            coverage=float(1 - missing.mean()), sources=ids
        )
        patches.append((part, list(sides).index(side), tex, dst))
# Recover freeform rooflines, curbs and architectural outlines from independent rays.
for name, obj in job.get("meshes", {}).items():
    if name in report:
        raise ValueError("Duplicate part")
    verts = []
    errors = []
    for point in obj["vertices"]:
        if isinstance(point, list):
            verts.append(point)
            errors.append(None)
            continue
        ids = [i for i in street if str(i) in point]
        if len(ids) < 2:
            raise ValueError("Need 2 rays per vertex")
        rays = []
        for i in ids:
            v = views[i]
            d = np.linalg.solve(v["P"], [*point[str(i)], 1])
            d /= np.linalg.norm(d)
            rays.append(np.eye(3) - np.outer(d, d))
        if np.linalg.cond(sum(rays)) > 10000:
            raise ValueError("Use wider camera baseline")
        initial = np.linalg.solve(
            sum(rays), sum(m @ views[i]["eye"] for i, m in zip(ids, rays))
        )

        def loss(x):
            return np.concatenate(
                [project(i, x[None, :])[0] - point[str(i)] for i in ids]
            )

        result = least_squares(loss, initial, loss="soft_l1")
        verts.append(result.x.tolist())
        errors.append(float(np.max(np.linalg.norm(result.fun.reshape(-1, 2), axis=1))))
    report[name] = dict(max_error_px=errors)
    parts.append(
        dict(
            name=name,
            vertices=verts,
            faces=obj["faces"],
            color=obj.get("color", [140, 135, 130]),
            uv={},
        )
    )
atlas = None
if patches:
    gap = 6
    N = 128
    while N <= 4096:
        x = y = row = 0
        layout = []
        for part, k, tex, dst in sorted(patches, key=lambda t: -t[2].shape[0]):
            h, w = tex.shape[:2]
            if x + w + gap * 2 > N:
                x = 0
                y += row
                row = 0
            if w + gap * 2 > N or y + h + gap * 2 > N:
                break
            layout.append((part, k, tex, dst, x, y))
            x += w + gap * 2
            row = max(row, h + gap * 2)
        if len(layout) == len(patches):
            break
        N *= 2
    else:
        raise ValueError(
            "Split into smaller jobs to keep texture detail within 4096 px"
        )
    atlas = np.zeros((N, N, 3), np.uint8)
    for part, k, tex, dst, x, y in layout:
        tile = cv.copyMakeBorder(tex, gap, gap, gap, gap, cv.BORDER_REPLICATE)
        atlas[y : y + tile.shape[0], x : x + tile.shape[1]] = tile
        uv = (dst + [x + gap + 0.5, y + gap + 0.5]) / N
        uv[:, 1] = 1 - uv[:, 1]
        part["uv"][k] = uv.tolist()
    save("Atlas.png", atlas)
fusion.compare_map(job,report,out)
payload = dict(
    parts=parts,
    views=[{k: v[k] for k in ("eye", "R", "f", "w", "h", "hold", "width_m") if k in v} for v in views],
    base=str((root / job["base"]).resolve()) if job.get("base") else None,
    replace=job.get("replace", []),
    tile=job.get("tile", 64),
    wires=job.get("wires", []),
)
(out / "scene.json").write_text(json.dumps(payload), encoding="utf8")
(out / "fit.json").write_text(json.dumps(report, indent=2), encoding="utf8")


def evaluate(folder):
    subprocess.run(
        [
            a.blender,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).with_name("review.py")),
            "--",
            str(folder),
        ],
        check=True,
    )
    scores = []
    for i, v in enumerate(views):
        orig = v["img"]
        base = read(folder / f"edit{i}.png")
        final = read(folder / f"game{i}.png")
        valid = v["mask"] > 127
        if not valid.any():
            raise ValueError("No visible comparison region")
        diff = cv.absdiff(orig, final)
        heat = cv.applyColorMap(diff.max(axis=2), cv.COLORMAP_INFERNO)
        heat[~valid] = 0
        save(folder / f"compare{i}.png", np.hstack([orig, final, heat]))
        regions = {}
        for label, (x, y, w, h) in job["views"][i].get("regions", {}).items():
            roi = diff[y : y + h, x : x + w][valid[y : y + h, x : x + w]]
            if len(roi) == 0:
                raise ValueError("Empty region " + label)
            regions[label] = float(roi.mean())
        scores.append(
            dict(
                regions=regions,
                view=i,
                source="satellite" if "ortho" in v else "street",
                holdout=v["hold"],
                photo_mae=float(diff[valid].mean()),
                optimization_mae=float(cv.absdiff(base, final)[valid].mean()),
            )
        )
    (folder / "scores.json").write_text(json.dumps(scores, indent=2), encoding="utf8")
    print(scores)
    if max(s["optimization_mae"] for s in scores) > job.get("max_opt_mae", 1):
        sys.exit("Optimize changed appearance; inspect before delivery")

    return float(np.mean([sc["photo_mae"] for sc in scores if not sc["holdout"]]))


history = []
best = None
for iteration in range(
    1 + min(5, max(0, job.get("texture_passes", 2))) if patches else 1
):
    folder = out / f"round{iteration}"
    folder.mkdir()
    shutil.copy(out / "scene.json", folder)
    if patches:
        save(folder / "Atlas.png", atlas)
    score = evaluate(folder)
    history.append(score)
    if best is not None and score >= min(history[:-1]) - 0.001:
        break
    best = folder
    if not patches:
        break
    # Back-project residuals only within measured, unmasked face interiors.
    renders = {i: read(folder / f"game{i}.png") for i in train}
    changed = False
    for part, k, tex, dst, x, y in layout:
        side = list(sides)[k]
        face = np.asarray(part["vertices"])[sides[side]]
        h, w = tex.shape[:2]
        updates = []
        for i in report[part["name"]]["textures"][side]["sources"]:
            v = views[i]
            M = cv.getPerspectiveTransform(project(i, face).astype(np.float32), dst)
            delta = v["img"].astype(np.float32) - renders[i].astype(np.float32)
            correction = cv.warpPerspective(delta, M, (w, h))
            valid = cv.warpPerspective(v["mask"], M, (w, h)) >= 254
            correction[~valid] = np.nan
            updates.append(correction)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            step = np.nan_to_num(np.nanmedian(updates, axis=0))
        step[:2] = 0
        step[-2:] = 0
        step[:, :2] = 0
        step[:, -2:] = 0
        if np.max(abs(step)) < 1:
            continue
        changed = True
        region = atlas[y + gap : y + gap + h, x + gap : x + gap + w]
        region[:] = np.clip(np.rint(region + 0.5 * np.clip(step, -12, 12)), 0, 255)
    if not changed:
        break
for path in best.iterdir():
    if path.is_file():
        shutil.copy2(path, out / path.name)
    elif path.is_dir():
        shutil.copytree(path, out / path.name)
(out / "iterations.json").write_text(
    json.dumps(dict(train_mae=history, best=best.name), indent=2)
)

quality.record(
    out,
    a.quality,
    pixels_per_m=job["pixels_per_m"],
    face_limit=job["face_limit"],
    passes=min(12, job["passes"]),
    texture_passes=min(5, job["texture_passes"]),
    auto_sources=q.sources,
    rounds=len(history),
    best=best.name,
)
findings = []
if a.quality == "high":
    for name, obj in job.get("parts", {}).items():
        missing = [
            side
            for side in ("front", "left", "right", "back", "roof")
            if side not in obj.get("paint", {})
        ]
        if missing:
            findings.append(
                name
                + " lacks photo textures on "
                + ", ".join(missing)
                + ". Verify visibility, material and occlusion."
            )
    if len(street) < 3:
        findings.append("Only two training views. Check depth and hidden details.")

if constraints:
    for label, entry in json.loads((out/"fusion.json").read_text()).items():
        if entry["fitted_map_iou"] < .8:
            findings.append(label + " fitted footprint differs from the map. Verify registration.")
        if entry.get("warning"):
            findings.append(label + " " + entry["warning"])
for name, part in report.items():
    for side, details in part.get("textures", {}).items():
        if details["coverage"] < 0.95:
            findings.append(
                f"{name} {side}: only {details['coverage']:.1%} observed. Inspect gaps or add views."
            )
    for i, error in part.get("landmark_rmse_px", [{}])[-1].items():
        if error > 3:
            findings.append(
                f"{name} view {i}: {error} px RMSE. Recheck pose and corners."
            )
    if any(value and value > 3 for value in part.get("max_error_px", [])):
        findings.append(name + " has uncertain triangulated vertices.")
scores = json.loads((out / "scores.json").read_text())
if not any(row["holdout"] for row in scores):
    findings.append("No independent validation view.")
for row in scores:
    for label, error in row["regions"].items():
        if error > 10:
            findings.append(
                f"View {row['view']} {label}: {error:.2f} MAE. Inspect local mismatch."
            )
if not findings:
    findings = [
        "No threshold flags. Inspect renders for structural and lighting errors."
    ]
(out / "REVIEW.md").write_text(
    "# Visual review queue\n\n" + "\n".join("- " + f for f in findings), encoding="utf8"
)

zones.publish_copy(a, out/"Editable.blend")
