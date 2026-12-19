"""Blender-only renderer and game export. Use from fit.py."""

import bpy, sys, json, math, shutil
from mathutils import Vector, Matrix
from pathlib import Path

if not bpy.app.background:
    raise RuntimeError("Requires background Blender")
out = Path(sys.argv[-1])
job = json.loads((out / "scene.json").read_text())
if job["base"]:
    bpy.ops.wm.open_mainfile(filepath=job["base"], load_ui=False, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
if scene.unit_settings.scale_length != 1:
    raise ValueError("Use a metric working copy")
for name in job["replace"]:
    obj = scene.objects[name]
    if obj.type != "MESH":
        raise ValueError(name)
    bpy.data.objects.remove(obj, do_unlink=True)
mats = {}


def material(rgb=None):
    key = str(rgb)
    if key in mats:
        return mats[key]
    m = bpy.data.materials.new("FacadeAtlas" if not rgb else "Finish" + key)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    if rgb:
        m.diffuse_color = (
            *[
                ((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 3294.6
                for c in rgb
            ],
            1,
        )
        shader.inputs["Base Color"].default_value = m.diffuse_color
    else:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(out / "Atlas.png"))
        m.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
    mats[key] = m
    return m


added = []
for part in job["parts"]:
    name = part["name"]
    if name in scene.objects:
        raise ValueError("Duplicate name " + name)
    mesh = bpy.data.meshes.new(name)
    center = sum(map(Vector, part["vertices"]), Vector()) / len(part["vertices"])
    mesh.from_pydata([Vector(v) - center for v in part["vertices"]], [], part["faces"])
    if mesh.validate():
        raise ValueError("Bad mesh " + name)
    mesh.update()
    mesh.materials.append(material(part["color"]))
    if part["uv"]:
        mesh.materials.append(material())
        layer = mesh.uv_layers.new()
        for index, uv in part["uv"].items():
            face = mesh.polygons[int(index)]
            face.material_index = 1
            for li, xy in zip(face.loop_indices, uv):
                layer.data[li].uv = xy
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = center
    added.append(obj)
for w in job["wires"]:
    path = bpy.data.curves.new(w["name"], "CURVE")
    path.dimensions = "3D"
    path.bevel_depth = w.get("radius", 0.016)
    path.bevel_resolution = 0
    line = path.splines.new("POLY")
    n = 24
    line.points.add(n)
    for j, point in enumerate(line.points):
        t = j / n
        xyz = Vector(w["start"]).lerp(Vector(w["end"]), t)
        xyz.z -= 4 * t * (1 - t) * w.get("sag", 0.4)
        point.co = (*xyz, 1)
    path.materials.append(material(w.get("color", [40, 42, 44])))
    obj = bpy.data.objects.new(w["name"], path)
    scene.collection.objects.link(obj)
    added.append(obj)
bpy.context.view_layer.update()


def save(name):
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / name))


def select(group):
    bpy.ops.object.select_all(action="DESELECT")
    for o in group:
        o.select_set(True)
    bpy.context.view_layer.objects.active = group[0]


def stats():
    graph = bpy.context.evaluated_depsgraph_get()
    objects = [
        o.evaluated_get(graph) for o in scene.objects if o.type in ("MESH", "CURVE")
    ]
    meshes = [o.to_mesh() for o in objects]
    result = dict(
        objects=len(meshes),
        triangles=sum(len(m.loop_triangles) for m in meshes),
        slots=sum(len(m.materials) for m in meshes),
    )
    for obj in objects:
        obj.to_mesh_clear()
    return result


def render(prefix):
    # Work on a temporary scene so review settings never replace the source look.
    tmp = bpy.data.scenes.new("Check")

    for obj in scene.objects:
        if obj.type in ("MESH", "CURVE"):
            tmp.collection.objects.link(obj)
    cam = bpy.data.cameras.new("ReviewCamera")
    ob = bpy.data.objects.new("ReviewCamera", cam)
    tmp.collection.objects.link(ob)
    tmp.camera = ob
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_end = 20000
    tmp.render.engine = "CYCLES"
    tmp.cycles.samples = 2
    tmp.cycles.use_denoising = False
    tmp.view_settings.view_transform = "Standard"
    tmp.render.resolution_percentage = 100
    tmp.render.image_settings.file_format = "PNG"
    tmp.render.image_settings.color_mode = "RGB"
    overrides = []
    for m in {
        m
        for o in tmp.objects
        if o.type in ("MESH", "CURVE")
        for m in o.data.materials
        if m
    }:
        if not m.node_tree:
            continue
        nt = m.node_tree
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bs:
            continue
        target = next(
            n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output
        ).inputs["Surface"]
        old = target.links[0].from_socket if target.links else None
        emit = nt.nodes.new("ShaderNodeEmission")
        col = bs.inputs["Base Color"]
        if col.links:
            nt.links.new(col.links[0].from_socket, emit.inputs[0])
        else:
            emit.inputs[0].default_value = col.default_value
        nt.links.new(emit.outputs[0], target)
        overrides.append((nt, old, target, emit))
    for i, v in enumerate(job["views"]):
        tmp.render.resolution_x = v["w"]
        tmp.render.resolution_y = v["h"]
        if "width_m" in v:
            cam.type = "ORTHO"
            cam.ortho_scale = v["width_m"]
        else:
            cam.type = "PERSP"
            cam.lens = cam.sensor_width * v["f"] / v["w"]
        ob.matrix_world = (
            Matrix.Translation(Vector(v["eye"]))
            @ (Matrix(v["R"]).transposed() @ Matrix.Diagonal((1, -1, -1))).to_4x4()
        )
        tmp.render.filepath = str(out / f"{prefix}{i}.png")
        bpy.ops.render.render(scene=tmp.name, write_still=True)
    for nt, old, target, emit in overrides:
        nt.nodes.remove(emit)
        if old:
            nt.links.new(old, target)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.scenes.remove(tmp)
    bpy.data.cameras.remove(cam)


save("Editable.blend")
counts = {"editable": stats()}
render("edit")
curves = [o for o in added if o.type == "CURVE"]
if curves:
    for o, w in zip(curves, job["wires"]):
        # Piecewise approximation of the same parabolic cable, constrained by vertical error.
        n = min(24, max(2, math.ceil(math.sqrt(abs(w.get("sag", 0.4)) / 0.01))))
        o.data.splines.clear()
        line = o.data.splines.new("POLY")
        line.points.add(n)
        for j, point in enumerate(line.points):
            t = j / n
            xyz = Vector(w["start"]).lerp(Vector(w["end"]), t)
            xyz.z -= 4 * t * (1 - t) * w.get("sag", 0.4)
            point.co = (*xyz, 1)
    select(curves)
    bpy.ops.object.convert(target="MESH")
groups = {}
for obj in added:
    key = tuple(math.floor(x / job["tile"]) for x in obj.location[:2])
    groups.setdefault(key, []).append(obj)
for key, group in groups.items():
    if len(group) > 1:
        select(group)
        bpy.ops.object.join()
        bpy.context.object.name = "Static_" + str(key)
bpy.context.view_layer.update()
counts["game"] = stats()
render("game")
save("Game.blend")
expected = {
    o.name: (o.dimensions.copy(), o.location.copy(), bool(o.data.uv_layers))
    for o in scene.objects
    if o.type == "MESH"
}
bpy.ops.export_scene.fbx(
    filepath=str(out / "Game.fbx"),
    object_types={"MESH"},
    apply_scale_options="FBX_SCALE_UNITS",
    use_triangles=True,
    bake_anim=False,
    path_mode="COPY",
    embed_textures=True,
)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(out / "Game.fbx"))
assert len(expected) == len(bpy.context.scene.objects)
for o in bpy.context.scene.objects:
    dim, pos, uv = expected[o.name]
    assert (
        (o.dimensions - dim).length < 0.005
        and (o.location - pos).length < 0.005
        and (not uv or o.data.uv_layers)
    ), o.name
if any(p["uv"] for p in job["parts"]):
    assert any(
        im.has_data or im.packed_file or Path(bpy.path.abspath(im.filepath)).is_file()
        for im in bpy.data.images
        if "Atlas" in im.name
    )
counts["fbx_checked"] = True
(out / "counts.json").write_text(json.dumps(counts, indent=2))
