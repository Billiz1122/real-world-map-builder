"""Bang Saen Beach study. Approximate map alignment © OpenStreetMap contributors.
https://www.openstreetmap.org/copyright • ODbL. Buildings, props and colors are illustrative.
Local +X runs southeast along shore. Local +Y points inland. One unit is one meter.
"""

import bpy, random, math, json, sys
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi

if not bpy.app.background or "--" not in sys.argv:
    raise RuntimeError("Run in a fresh background Blender with -- OUTPUT_FOLDER")
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.unit_settings.system = "METRIC"
rng = random.Random(412)
R = rng.uniform
pick = rng.choice
mats = {}


def mat(h):
    if h not in mats:
        m = bpy.data.materials.new("BS_" + h)
        m.use_nodes = True
        c = tuple((v / 255) ** 2.2 for v in bytes.fromhex(h)) + (1,)
        m.diffuse_color = c
        shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = c
        shader.inputs["Roughness"].default_value = 0.74
        mats[h] = m
    return mats[h]


batches = {}


def geo(key, color, verts, faces):
    v, f, ids = batches.setdefault(key, ([], [], []))
    k = len(v)
    v.extend(verts)
    f.extend([tuple(j + k for j in face) for face in faces])
    ids.extend([color] * len(faces))


def face(key, col, *pts):
    geo(key, col, pts, [list(range(len(pts)))])


def box(k, c, x, y, z, w, d, h):
    geo(
        k,
        c,
        [
            (x + a * w / 2, y + b * d / 2, z + i * h)
            for i in (0, 1)
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ],
        [
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ],
    )


def rod(k, c, a, b, r, r2=None, n=6):
    a, b = Vector(a), Vector(b)
    l = (b - a).normalized()
    u = l.orthogonal().normalized()
    v = l.cross(u)
    pts = [
        p + (u * cos(i * 2 * pi / n) + v * sin(i * 2 * pi / n)) * rr
        for p, rr in [(a, r), (b, r if r2 == None else r2)]
        for i in range(n)
    ]
    geo(
        k,
        c,
        pts,
        [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        + [tuple(reversed(range(n))), tuple(range(n, 2 * n))],
    )


def surface(k, c, y1, y2, z1, z2):
    face(k, c, (-118, y1, z1), (118, y1, z1), (118, y2, z2), (-118, y2, z2))


# Interpolated cross-shore offsets from the local OSM coastline and road ways
surface("Map_Sand", "e5c18c", -33, -24, 0.02, 1)
surface("Map_Sand", "ffdfa5", -24, 12, 1, 1)
surface("Map_Inland", "8cac70", 12, 85, 1, 1)
surface("Map_Promenade", "d2bba2", 12, 31, 1.04, 1.04)
surface("Map_Asphalt", "535969", 32.3, 46.7, 1.08, 1.08)
surface("Map_Paving", "d6c7af", 46.7, 51, 1.08, 1.08)
for x1, x2, y1, y2 in [(-118, -80, 16.2, 16.9), (-80, 118, 16.9, 14.2)]:
    face(
        "Map_Walk",
        "edcfaa",
        (x1, y1 - 2, 1.09),
        (x2, y2 - 2, 1.09),
        (x2, y2 + 2, 1.09),
        (x1, y1 + 2, 1.09),
    )
for j, y in enumerate([12, 30.9, 32.1, 46.7, 50.8]):
    box("Detail_Kerb", "ebe1cf", 0, y, 1, 236, 0.28, 0.24)
box("Detail_Kerb", "80995b", 0, 31.55, 1, 236, 1.2, 0.13)
for y in [33, 46, 39.35, 39.65]:
    box(
        "Detail_Road",
        "fff1c4" if y in [33, 46] else "efbf56",
        0,
        y,
        1.09,
        236,
        0.11,
        0.008,
    )
for x in range(-115, 116, 7):
    for y in [36.1, 42.9]:
        box("Detail_Road", "f8f2e4", x, y, 1.095, 3, 0.13, 0.01)
for x in [-78, 56]:
    for i in range(14):
        box("Detail_Road", "f0eee4", x, 33 + i, 1.112, 3.5, 0.48, 0.015)
for x in range(-110, 116, 23):
    for y in [31.5, 48.6]:
        rod("Detail_Lights", "324250", (x, y, 1), (x, y, 7), 0.095, 0.055)
        box("Detail_Lights", "3b4b54", x, y - 0.65, 7, 0.18, 1.5, 0.11)
        box("Detail_Lights", "ffeac5", x, y - 1.1, 6.9, 0.26, 0.7, 0.1)
# low-poly shallow water, irregular foam lines
colors = [
    "146388",
    "196e92",
    "1b7b9a",
    "278ca3",
    "299ba9",
    "36adb5",
    "48bdbc",
    "64caca",
    "83d4c7",
    "9ddacc",
    "afe5d4",
    "c8ebd4",
]
for i, c in enumerate(colors):
    y = -105 + 6 * i
    surface("Detail_Water", c, y, y + 6, 0, 0)
for i, y in enumerate([-34, -38, -43, -52, -65, -78, -96]):

    def wave(x):
        return (
            y + 0.58 * sin(x * 0.16 + i) + 0.3 * sin(x * 0.52 + i) + 0.13 * cos(x * 1.1)
        )

    for j in range(-118, 118):
        if i and sin(j * 0.19 + i) < -0.18:
            continue
        z = 0.035
        w = R(0.12, 0.77) / (1 + i * 0.27)
        face(
            "Detail_Surf",
            "f6fff6",
            (j, wave(j), z),
            (j + 1, wave(j + 1), z),
            (j + 1, wave(j + 1) + w, z),
            (j, wave(j) + w, z),
        )
for _ in range(490):
    x, y = R(-116, 116), R(-104, -34)
    face(
        "Detail_Glint",
        pick(["cbefea", "b2eae1", "87d2d3"]),
        (x, y, 0.02),
        (x + R(0.22, 1.9), y, 0.02),
        (x + 0.2, y + R(0.04, 0.23), 0.02),
    )


def palm(x, y, h):
    k = "Detail_Palm_" + str(int((x + 120) // 30))
    dx, dy = R(-1.6, 1.6), R(-1.4, 0.3)
    p = Vector((x, y, 1))
    for i in range(1, 5):
        t = i / 4
        q = Vector((x + dx * t, y + dy * t * t, 1 + h * t))
        rod(
            k,
            "88654b" if i % 2 else "a57f57",
            p,
            q,
            0.255 - t * 0.08,
            0.24 - t * 0.09,
            7,
        )
        p = q
    for j in range(12):
        a = j * 2.4 + dx
        d = Vector((cos(a), sin(a), 0))
        side = Vector((-sin(a), cos(a), 0))
        length = R(2.6, 4.6)
        rise = R(-1.65, 1.7)
        col = pick(["497e36", "639941", "397147", "76a44b", "34694a"])

        def pt(t):
            return p + d * t * length + Vector((0, 0, rise * t + sin(t * pi) * 1.08))

        for i in range(5):
            u, v = i / 5, (i + 1) / 5
            for sign in [-1, 1]:

                def wing(t, w):
                    return pt(t) + side * sign * w + d * 0.25 - Vector((0, 0, w * 0.46))

                face(
                    k,
                    col,
                    *(
                        [
                            pt(u),
                            pt(v),
                            wing(v, 0.08 + 0.43 * sin(v * pi)),
                            wing(u, 0.08 + 0.42 * sin(u * pi)),
                        ]
                        if sign == 1
                        else [
                            pt(v),
                            pt(u),
                            wing(u, 0.08 + 0.42 * sin(u * pi)),
                            wing(v, 0.08 + 0.43 * sin(v * pi)),
                        ]
                    )
                )


for y in [8, 22.7, 55]:
    for x in range(-113, 115, 9 if y != 55 else 14):
        if abs(x + 106) < 3 and y == 55:
            continue
        palm(x + R(-1.4, 1.4), y + R(-1, 1), R(6, 11.8))
for j, x in enumerate(range(-111, 115, 5)):
    if j % 9 in [0, 8]:
        continue
    for row in range(3):
        k = "Detail_Shade_" + str(j // 6)
        y = -14 + row * 5.6 + R(-0.3, 0.3)
        color = ["d85848", "269ea1", "327bb1", "efa43a", "3677ab"][j // 9]
        h = R(3.1, 3.43)
        rod(k, "bd9260", (x, y, 1), (x, y, h + 0.3), 0.045, n=5)
        for i in range(12):

            def edge(m):
                return (
                    x + 2.09 * cos(m * pi / 6),
                    y + 2.09 * sin(m * pi / 6),
                    h - 0.25,
                )

            face(
                k, color if i % 2 else "fff4d9", (x, y, h + 0.45), edge(i), edge(i + 1)
            )
            face(
                k, color if i % 2 else "fff4d9", (x, y, h + 0.42), edge(i + 1), edge(i)
            )
        for dx in [-0.67, 0.67]:
            xx = x + dx
            box(k, "f7f1d8", xx, y - 0.58, 1.26, 0.67, 1.3, 0.09)
            for o in [-0.29, 0.29]:
                box(k, "926444", xx + o, y - 0.5, 1, 0.055, 1.28, 0.27)
                rod(
                    k, "976546", (xx + o, y, 1.31), (xx + o, y + 0.46, 2.04), 0.035, n=4
                )
            face(
                k,
                color,
                (xx - 0.28, y, 1.34),
                (xx + 0.28, y, 1.34),
                (xx + 0.28, y + 0.46, 2.02),
                (xx - 0.28, y + 0.46, 2.02),
            )
# illustrative setback buildings and hospitality pavilions
for i, x in enumerate([-91, -58, -24, 10, 47, 74, 101]):
    k = "Inferred_Facade_" + str(i)
    w = [24, 30, 30, 29, 21, 24, 24][i]
    y = 70 if i < 4 else 59
    floors = pick([3, 4, 5]) if i < 4 else pick([2, 3])
    h = floors * 3.4
    box(k, "f4e3c7", x, y + 6, 1, w, 12, h)
    box(k, "b76647", x, y + 6, h + 1, w + 0.9, 12.8, 0.38)
    for f in range(floors):
        z = 1 + f * 3.4
        box(k, "e5d7c2", x, y - 0.63, z + 0.12, w + 0.35, 1.52, 0.22)
        for q in range(int(w / 3)):
            xx = x - w / 2 + 1.65 + q * 3
            box(k, "396171", xx, y - 0.08, z + 0.34, 2.38, 0.17, 2.42)
            box(k, "ead6b7", xx, y - 0.19, z + 0.34, 0.085, 0.08, 2.42)
            box(k, "597677", xx, y - 1.26, z + 0.33, 2.57, 0.1, 0.87)
            box(k, "fff6d7", xx, y - 1.26, z + 1.17, 2.6, 0.13, 0.075)
for j, x in enumerate(range(-109, 114, 18)):
    if j % 4 == 1:
        continue
    k = "Detail_Kiosk"
    box(k, "ad7448", x, 26, 1.05, 3.6, 2, 1)
    for xx in [x - 1.7, x + 1.7]:
        for y in [25.1, 26.9]:
            box(k, "795237", xx, y, 2, 0.11, 0.11, 1.35)
    box(k, "d55936" if j % 2 else "267c81", x, 26, 3.32, 4.2, 2.8, 0.25)
for x in [-106, 30]:
    box("Detail_Paths", "b7ac98", x, 58, 1.045, 5, 18, 0.08)
for x in [-92, -57, -23, 10]:
    box("Detail_Paths", "d8c8aa", x, 60, 1.04, 3, 19, 0.05)
box("Detail_Paths", "c9b599", -38, 66, 1.015, 138, 3, 0.04)
for x in [47, 74, 101]:
    box("Detail_Paths", "d8c8aa", x, 55, 1.04, 3, 8, 0.05)
groups = {}
for key, (verts, faces, ids) in batches.items():
    name = key.split("_")[0]
    if name not in groups:
        groups[name] = bpy.data.collections.new(name)
        s.collection.children.link(groups[name])
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata(verts, [], faces)
    if mesh.validate():
        raise ValueError(key)
    colors = list(dict.fromkeys(ids))
    for col in colors:
        mesh.materials.append(mat(col))
    for f, col in zip(mesh.polygons, ids):
        f.material_index = colors.index(col)
    obj = bpy.data.objects.new(key, mesh)
    groups[name].objects.link(obj)
bpy.context.view_layer.update()
s.world = bpy.data.worlds.new("Tropical daylight")
s.world.color = (0.67, 0.82, 1.0)
s.world.use_nodes = True
nt = s.world.node_tree
bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.56, 0.72, 1.0, 1)
bg.inputs[1].default_value = 0.48
ray = nt.nodes.new("ShaderNodeLightPath")
sky = nt.nodes.new("ShaderNodeBackground")
sky.inputs[0].default_value = (0.27, 0.67, 1.0, 1)
sky.inputs[1].default_value = 1.35
mix = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(ray.outputs[0], mix.inputs[0])
nt.links.new(bg.outputs[0], mix.inputs[1])
nt.links.new(sky.outputs[0], mix.inputs[2])
nt.links.new(
    mix.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_WORLD").inputs[0]
)
bpy.ops.object.light_add(type="SUN", location=(0, 0, 80))
light = bpy.context.object
light.rotation_euler = Vector((0.53, 0.37, -1)).to_track_quat("-Z", "Y").to_euler()
light.data.energy = 4
light.data.angle = 0.115
s.render.engine = "CYCLES"
s.cycles.samples = 8
s.cycles.use_denoising = True
s.render.resolution_percentage = 100
s.render.resolution_x = 1440
s.render.resolution_y = 810
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
bpy.ops.object.camera_add()
cam = bpy.context.object
s.camera = cam
cam.data.clip_end = 1500


def render(name, loc, target, lens):
    cam.location = loc
    cam.rotation_euler = (
        (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.lens = lens
    s.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)


s.render.resolution_x = 1080
render("Beach-After", (-35, -17.35, 3.34), (10, -12, 4.33), 30)
render("Walk-After", (-72, 16.85, 2.57), (0, 15.8, 4.6), 24)
s.render.resolution_x = 1440
render("Promenade", (-51, -22, 4.1), (-12, 1, 3.8), 32)
render("BangSaen", (-96, -102, 72), (0, 0, 1), 46)
s.render.filepath = "//BangSaen.png"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 170
            area.spaces.active.shading.color_type = "MATERIAL"
expected = {o.name: o.dimensions.copy() for o in s.objects if o.type == "MESH"}
stats = dict(
    meshes=len(expected),
    triangles=sum(len(o.data.loop_triangles) for o in s.objects if o.type == "MESH"),
    materials=len(mats),
)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "BangSaen.blend"))
bpy.ops.export_scene.fbx(
    filepath=str(out / "BangSaen.fbx"),
    object_types={"MESH"},
    use_triangles=True,
    apply_scale_options="FBX_SCALE_UNITS",
    bake_anim=False,
)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(out / "BangSaen.fbx"))
bpy.context.view_layer.update()
assert len(bpy.context.scene.objects) == len(expected)
for o in bpy.context.scene.objects:
    assert (o.dimensions - expected[o.name]).length < 0.005, o.name
stats["fbx_dimensions_verified"] = True
(out / "report.json").write_text(json.dumps(stats, indent=2))
print(stats)
