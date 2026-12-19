import bpy, json, sys
from pathlib import Path
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Run via build.py in a fresh background process")
out = Path(sys.argv[-1])
sys.path.insert(0,str(Path(__file__).resolve().parent))
import surfaces
labels=json.loads((out/"materials.json").read_text(encoding="utf8")) if (out/"materials.json").exists() else {}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1
groups = {}
for key, rgb in {
    "Metal": (0.11, 0.14, 0.16),
    "Steel": (0.41, 0.43, 0.46),
    "Timber": (0.43, 0.21, 0.085),
    "Lens": (1, 0.93, 0.69),
    "Hydrant": (0.76, 0.055, 0.033),
    "Park": (0.18, 0.39, 0.14),
    "Water": (0.06, 0.29, 0.48),
    "Plaza": (0.52, 0.49, 0.45),
    "Trunk": (0.2, 0.1, 0.04),
    "Crown": (0.075, 0.28, 0.09),
    "Road": (0.115, 0.125, 0.14),
    "Building": (0.74, 0.67, 0.55),
    "Ground": (0.32, 0.42, 0.26),
}.items():
    col = bpy.data.collections.new(key)
    scene.collection.children.link(col)
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[
        "Base Color"
    ].default_value = (*rgb, 1)
    groups[key] = (col, mat)
for name, vertices, faces in json.loads((out / "geometry.json").read_text()):
    col, mat = groups[name.split("_")[0]]
    mesh = bpy.data.meshes.new(name)
    center = Vector(
        tuple(
            (max(v[k] for v in vertices) + min(v[k] for v in vertices)) / 2
            for k in range(3)
        )
    )
    mesh.from_pydata([Vector(v) - center for v in vertices], [], faces)
    if mesh.validate():
        raise ValueError("Invalid mesh " + name)
    mesh.update()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    if name in labels:
        surfaces.annotate(obj,labels[name])
    col.objects.link(obj)
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.clip_end = 15000
            space.region_3d.view_distance = (
                bpy.data.objects["Ground"].dimensions.x * 1.35
            )
            space.shading.color_type = "MATERIAL"
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(out / "Map.blend"))
assert "FINISHED" in bpy.ops.export_scene.fbx(
    filepath=str(out / "Map.fbx"),
    object_types={"MESH"},
    apply_scale_options="FBX_SCALE_UNITS",
    bake_anim=False,
    use_triangles=True,
)
expected = {o.name: (o.dimensions.copy(), o.location.copy()) for o in scene.objects}
sys.path.insert(0,str(Path(__file__).resolve().parent))
import surfaces
labels=json.loads((out/"materials.json").read_text(encoding="utf8")) if (out/"materials.json").exists() else {}
bpy.ops.wm.read_factory_settings(use_empty=True)
assert "FINISHED" in bpy.ops.import_scene.fbx(filepath=str(out / "Map.fbx"))
bpy.context.view_layer.update()
assert len(bpy.context.scene.objects) == len(expected)
for obj in bpy.context.scene.objects:
    size, location = expected[obj.name]
    if (obj.dimensions - size).length > 0.005 or (
        obj.location - location
    ).length > 0.005:
        raise ValueError("FBX transform mismatch " + obj.name)
print("FBX round trip passed", len(expected))
