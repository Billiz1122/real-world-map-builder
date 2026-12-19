"""Prepare a standalone asset for placement. Run from rwm.py."""

import sys, argparse, json, math
from pathlib import Path
import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument("source", type=Path)
p.add_argument("out", type=Path)
p.add_argument(
    "--width",
    type=float,
    required=True,
    help="Measured full X span in meters after import",
)
p.add_argument(
    "--budget", type=int, default=None, help="Optional approximate triangle target"
)
p.add_argument("--quality", choices=("high", "medium", "low"), default="high")
a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
if not bpy.app.background or not a.width > 0 or not math.isfinite(a.width):
    p.error("Invalid import")
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=True)
if any(out.iterdir()):
    p.error("Use an empty output folder")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
if a.source.suffix.lower() == ".obj":
    bpy.ops.wm.obj_import(filepath=str(a.source.resolve()))
elif a.source.suffix.lower() == ".glb":
    bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()))
else:
    p.error("Use OBJ or GLB")
objects = [obj for obj in scene.objects if obj.type == "MESH"]
if not objects:
    raise RuntimeError("No meshes")
bpy.ops.object.select_all(action="DESELECT")
for obj in objects:
    transform = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = transform
    obj.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
if len(objects) > 1:
    bpy.ops.object.join()
obj = bpy.context.object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def normalize():
    bpy.context.view_layer.update()
    factor = a.width / obj.dimensions.x
    obj.scale = (factor,) * 3
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    coords = list(zip(*obj.bound_box))
    obj.location = Vector(
        [-(min(u) + max(u)) / 2 for u in coords[:2]] + [-min(coords[2])]
    )
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)


normalize()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Editable.blend"))
before = len(obj.data.loop_triangles)
if a.budget is None:
    a.budget = {
        "high": 0,
        "medium": max(1000, before // 2),
        "low": max(500, before // 5),
    }[a.quality]
if 0 < a.budget < before:
    mod = obj.modifiers.new("Simplify", "DECIMATE")
    mod.ratio = a.budget / before
    bpy.ops.object.modifier_apply(modifier=mod.name)
    normalize()
after = len(obj.data.loop_triangles)
uv = bool(obj.data.uv_layers)
images = [im for im in bpy.data.images if im.source == "FILE" and im.users]
if any(not im.packed_file for im in images):
    raise ValueError("Check missing texture files")
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Game.blend"))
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
bpy.context.view_layer.update()
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
assert abs(o.dimensions.x - a.width) < 0.005 and (not uv or o.data.uv_layers)
report = dict(
    quality=a.quality,
    width_m=a.width,
    source_triangles=before,
    game_triangles=after,
    images=len(images),
    uv=uv,
    fbx_roundtrip=True,
)
(out / "asset.json").write_text(json.dumps(report, indent=2))
print(report)
