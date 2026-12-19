"""Build a lightweight, linked city scene from tile-local assets."""
import bpy
import json
from pathlib import Path
import sys

root=Path(sys.argv[-1])
doc=json.loads((root/"city.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
for cell in doc["tiles"]:
    if cell["status"]!="base":
        continue
    folder=root/cell["id"]
    group=bpy.data.collections.new(cell["id"])
    sources=[(folder/"base"/"Map.blend",set(cell["replacements"]))]
    sources.extend((folder/d/"Editable.blend",set()) for d in cell["replacements"].values())
    for path,skip in sources:
        with bpy.data.libraries.load(str(path),link=True) as (src,dst):
            dst.objects=[n for n in src.objects if n not in skip]
        for obj in dst.objects:
            if obj and obj.type in ("MESH","CURVE","FONT"):
                group.objects.link(obj)
    inst=bpy.data.objects.new(cell["id"],None)
    inst.instance_type="COLLECTION"
    inst.instance_collection=group
    inst.location=cell["offset"]
    scene.collection.objects.link(inst)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.clip_end=200000
            area.spaces.active.region_3d.view_distance=max(doc["grid"]["cols"],doc["grid"]["rows"])*doc["grid"]["half"]*2.5
assert len(scene.objects)==doc["built"]
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(root/"City.blend"),relative_remap=True)
bpy.ops.file.make_paths_relative()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/"City.blend"))
bpy.ops.wm.open_mainfile(filepath=str(root/"City.blend"),load_ui=False)
assert len(bpy.context.scene.objects)==doc["built"]
assert all(o.instance_collection and len(o.instance_collection.objects) for o in bpy.context.scene.objects)
assert all(not lib.is_missing for lib in bpy.data.libraries)
