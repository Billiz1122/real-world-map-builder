"""Audit material slots in a Blender master without changing its shaders."""
import argparse
import json
import sys
from pathlib import Path
import bpy
import bmesh

sys.path.insert(0,str(Path(__file__).resolve().parent))
import surfaces
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("source",type=Path)
p.add_argument("out",type=Path)
p.add_argument("--review",type=Path)
p.add_argument("--separate",action="store_true",help="Split reviewed static meshes by semantic material")
p.add_argument("--water-finish",action="store_true",help="Use a glossy surface for confirmed water only")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
if not bpy.app.background or a.source.suffix.lower()!=".blend" or not a.source.is_file():
    p.error("Use a Blender master")
a.out=a.out.resolve()
a.out.mkdir(parents=True,exist_ok=False)
overrides=json.loads(a.review.read_text(encoding="utf-8-sig")) if a.review else {}
bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()),load_ui=False,use_scripts=False)
rows=[]
seen=set()
changes={}
for instance in bpy.context.evaluated_depsgraph_get().object_instances:
    obj=instance.object.original
    if obj.type not in ("MESH","CURVE","FONT","SURFACE"):
        continue
    name=obj.get("source_name",obj.name)
    seen.add(name)
    labels=surfaces.describe(obj,overrides)
    seen.update(name+"#"+str(i) for i in range(len(labels)))
    rows.append(dict(object=obj.name,source=name,position=list(instance.matrix_world.translation),slots=labels))
    if not obj.library and not instance.is_instance:
        changes[obj]=labels
    if not obj.library:
        obj["rwm_slots"]=json.dumps(labels,ensure_ascii=False)
        if len(labels)==1:
            surfaces.annotate(obj,{k:v for k,v in labels[0].items() if k not in ("slot","name")})
if set(overrides)-seen:
    raise ValueError("Unmatched review names "+str(set(overrides)-seen))
for obj,labels in changes.items():
    groups={}
    for row in labels:
        key=row["kind"],row["material"]
        groups.setdefault(key,[]).append(row)
    if obj.type!="MESH" or not obj.data.materials:
        continue
    if a.water_finish:
        obj.data=obj.data.copy()
        for row in labels:
            if row["material"]!="water" or row["confidence"]!="high":
                continue
            slot=row["slot"]
            mat=obj.data.materials[slot]
            if not mat or not mat.node_tree:
                continue
            mat=mat.copy()
            shader=next((n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
            if shader:
                for k,v in (("Roughness",.13),("Metallic",0.),("IOR",1.333)):
                    if not shader.inputs[k].is_linked:
                        shader.inputs[k].default_value=v
                mat.name="Water_"+obj.name
                obj.data.materials[slot]=mat
                row["name"]=mat.name
                row["finish"]="water"
        obj["rwm_slots"]=json.dumps(labels,ensure_ascii=False)
    if not a.separate or len(groups)<2 or not any(k==obj.name or k.startswith(obj.name+"#") for k in overrides):
        continue
    if (obj.parent or obj.children or obj.animation_data or obj.constraints or obj.modifiers
            or obj.data.shape_keys or any(s.link!="DATA" for s in obj.material_slots)):
        raise ValueError("Split only standalone static meshes without modifiers: "+obj.name)
    before=len(obj.data.polygons)
    after=0
    pieces=[]
    for (kind,material),members in groups.items():
        slots=[r["slot"] for r in members]
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index not in slots],context="FACES")
        if not bm.faces:
            bm.free()
            continue
        mesh=bpy.data.meshes.new(obj.name+"_"+material)
        for slot in slots:
            mesh.materials.append(obj.data.materials[slot])
        for f in bm.faces:
            f.material_index=slots.index(f.material_index)
        bm.to_mesh(mesh)
        bm.free()
        part=bpy.data.objects.new(obj.name+"_"+material,mesh)
        for col in obj.users_collection:
            col.objects.link(part)
        part.matrix_world=obj.matrix_world.copy()
        part["rwm_slots"]=json.dumps([dict(r,slot=k) for k,r in enumerate(members)],ensure_ascii=False)
        surfaces.annotate(part,{k:v for k,v in members[0].items() if k not in ("slot","name")})
        after+=len(mesh.polygons)
        pieces.append(dict(object=part.name,kind=kind,material=material,original_slots=slots))
    if before!=after:
        raise ValueError("Face count changed during separation")
    for record in rows:
        if record["object"]==obj.name:
            record["pieces"]=pieces
    bpy.data.objects.remove(obj,do_unlink=True)
surfaces.save(a.out,rows)
lines=["# Water inspection", "",
       "Inspect the original photos and Blender views, including unlabeled areas. Check shoreline, containment, reflections, ripples and foam. Blue is not proof of water.",
       "Keep decorative water separate from bodies of water. Never change a whole mixed object by color.", ""]
for entry in rows:
    for slot in entry["slots"]:
        if slot["material"] in ("water","foam") or any(k in entry["source"].casefold() for k in ("marine","surf","wave","fountain","pool","water","น้ำ")):
            lines.append("- {}#{} · {} · {} · {}".format(entry["source"],slot["slot"],slot["kind"],slot["material"],slot["confidence"]))
(a.out/"WATER_REVIEW.md").write_text("\n".join(lines),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(a.out/"Classified.blend"),relative_remap=True,compress=True)
print("Classified",len(rows),"objects")
