"""Prepare static scene copies in background Blender, keeping source files intact."""
import argparse
import json
import sys
from pathlib import Path
import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from game_profiles import profile, PROFILES

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("source",type=Path)
p.add_argument("out",type=Path)
p.add_argument("--target",required=True,choices=PROFILES,type=str.lower)
p.add_argument("--device",choices=["standard","mobile"],default="standard")
p.add_argument("--max-triangles",type=int)
p.add_argument("--ratio",type=float)
p.add_argument("--texture",type=int)
p.add_argument("--protect",nargs="+",default=[])
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
cfg=profile(a.target,a.device,a.max_triangles,a.ratio,a.texture)
src=a.source.resolve()
out=a.out.resolve()
if not bpy.app.background or not src.is_file() or out.exists():
    p.error("Use background mode, existing input and a new output directory")
bpy.ops.wm.read_factory_settings(use_empty=True)
kind=src.suffix.lower()
if kind==".blend":
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
elif kind==".fbx":
    bpy.ops.import_scene.fbx(filepath=str(src))
elif kind==".glb":
    bpy.ops.import_scene.gltf(filepath=str(src))
elif kind==".obj":
    bpy.ops.wm.obj_import(filepath=str(src))
else:
    p.error("Use static BLEND, FBX, GLB or OBJ")
out.mkdir(parents=True)
scene=bpy.context.scene
deps=bpy.context.evaluated_depsgraph_get()
work=[]
warnings=[]
for inst in deps.object_instances:
    obj=inst.object
    if obj.type=="ARMATURE" or (obj.type=="MESH" and obj.data.shape_keys):
        p.error("Static map assets only. Rigged or morph assets need a separate workflow")
    if obj.type not in ("MESH","CURVE","FONT","SURFACE") or obj.hide_render:
        continue
    if obj.animation_data or obj.parent and obj.parent.type=="ARMATURE":
        p.error("Animated assets require a separate workflow")
    mesh=bpy.data.meshes.new_from_object(obj,preserve_all_data_layers=True,depsgraph=deps)
    if not mesh.polygons:
        continue
    for index,slot in enumerate(obj.material_slots):
        if index<len(mesh.materials):
            mesh.materials[index]=slot.material.original if slot.material else None
    work.append((obj.name,mesh,inst.matrix_world.copy()))
if not work:
    p.error("No visible static meshes")
target=bpy.data.scenes.new("GameExport")
target.unit_settings.system="METRIC"
target.unit_settings.scale_length=scene.unit_settings.scale_length
bpy.context.window.scene=target
for other in list(bpy.data.scenes):
    if other!=target:
        bpy.data.scenes.remove(other)
bpy.context.view_layer.update()
images=set()
for _,mesh,_ in work:
    for mat in mesh.materials:
        if mat and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type=="TEX_IMAGE" and node.image:
                    images.add(node.image)
                if node.type in ("GROUP","TEX_NOISE","TEX_VORONOI","TEX_BRICK"):
                    warnings.append("Bake procedural materials before publishing: "+mat.name)
textures=[]
for i,im in enumerate(sorted(images,key=lambda x:x.name_full)):
    w,h=im.size
    if min(w,h)<=0 or im.source not in ("FILE","GENERATED"):
        raise ValueError("Missing or unsupported image "+im.name)
    cap=cfg["texture"]
    if cap and max(w,h)>cap:
        if im.library:
            raise ValueError("Optimize linked texture in its source tile first")
        scale=cap/max(w,h)
        im.scale(max(1,round(w*scale)),max(1,round(h*scale)))
        im.filepath_raw=str(out/f"Texture_{i:04d}.png")
        im.file_format="PNG"
        im.save()
        replacement=bpy.data.images.load(im.filepath_raw,check_existing=False)
        replacement.colorspace_settings.name=im.colorspace_settings.name
        replacement.alpha_mode=im.alpha_mode
        replacement.pack()
        im.user_remap(replacement)
    elif not im.packed_file:
        im.pack()
    textures.append(dict(name=im.name,source=[w,h],result=list(im.size)))

def bounds(mesh):
    return [fn(v.co[k] for v in mesh.vertices) for fn in (min,max) for k in range(3)]


def pieces(mesh,limit):
    if len(mesh.loop_triangles)<=limit:
        yield mesh
        return
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    low=bounds(mesh)
    axis=max(range(3),key=lambda i:low[i+3]-low[i])
    faces=sorted(bm.faces,key=lambda f:f.calc_center_median()[axis])
    mid=len(faces)//2
    children=[]
    for group in (faces[:mid],faces[mid:]):
        for f in bm.faces:
            f.tag=False
        for f in group:
            f.tag=True
        child=bm.copy()
        bmesh.ops.delete(child,geom=[f for f in child.faces if not f.tag],context="FACES")
        bmesh.ops.delete(child,geom=[v for v in child.verts if not v.link_faces],context="VERTS")
        part=bpy.data.meshes.new("Chunk")
        for material in mesh.materials:
            part.materials.append(material)
        child.to_mesh(part)
        child.free()
        if not 0<len(part.polygons)<len(faces):
            raise ValueError("Invalid mesh partition")
        children.append(part)
    bm.free()
    for part in children:
        yield from pieces(part,limit)


def signature(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return dict(triangles=len(o.data.loop_triangles),uv=bool(o.data.uv_layers),
                bounds=[fn(pt[k] for pt in pts) for fn in (min,max) for k in range(3)])


records=[]
expected={}
for i,(name,mesh,matrix) in enumerate(work):
    before=len(mesh.loop_triangles)
    original=mesh
    kept="unchanged"
    protected=any(term.casefold() in name.casefold() for term in a.protect)
    if before>1000 and cfg["ratio"]<1 and not protected:
        tmp=bpy.data.objects.new("Candidate",mesh)
        target.collection.objects.link(tmp)
        mod=tmp.modifiers.new("Game reduction","DECIMATE")
        mod.ratio=cfg["ratio"]
        mod.use_collapse_triangulate=True
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        reduced=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg),depsgraph=dg)
        bpy.data.objects.remove(tmp,do_unlink=True)
        old=bounds(mesh)
        area=sum(f.area for f in mesh.polygons)
        if (reduced.polygons and len(reduced.loop_triangles)<before
            and len(reduced.uv_layers)==len(mesh.uv_layers)
            and all(abs(x-y)<=max(.001,.005*(old[k%3+3]-old[k%3]))
                    for k,(x,y) in enumerate(zip(old,bounds(reduced))))
            and abs(sum(f.area for f in reduced.polygons)-area)<=.03*area):
            mesh=reduced
            kept="reduced"
        else:
            kept="reduction_rejected"
    names=[]
    for j,part in enumerate(pieces(mesh,cfg["max_triangles"])):
        obj=bpy.data.objects.new(f"Geo{i:06d}_{j:04d}",part)
        target.collection.objects.link(obj)
        obj.matrix_world=matrix
        obj["source_name"]=name
        names.append(obj.name)
    records.append(dict(source=name,triangles=before,decision=kept,outputs=names))
bpy.context.view_layer.update()
expected={o.name:signature(o) for o in target.objects}
if any(not 0<r["triangles"]<=cfg["max_triangles"] for r in expected.values()):
    raise ValueError("Triangle budget exceeded")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Game.blend"),compress=True)
bpy.ops.export_scene.fbx(filepath=str(out/"Game.fbx"),object_types={"MESH"},
    use_triangles=True,apply_scale_options="FBX_SCALE_UNITS",path_mode="COPY",
    embed_textures=True,bake_anim=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(out/"Game.fbx"))
bpy.context.view_layer.update()
actual={o.name:signature(o) for o in bpy.context.scene.objects if o.type=="MESH"}
if actual.keys()!=expected.keys():
    raise ValueError("Mesh list changed on import")
for key,r in actual.items():
    ref=expected[key]
    if (r["triangles"]!=ref["triangles"] or (ref["uv"] and not r["uv"])
        or max(abs(x-y) for x,y in zip(r["bounds"],ref["bounds"]))>.005):
        raise ValueError("FBX triangle, UV or bounds mismatch "+key)
loaded=[im for im in bpy.data.images if im.users and im.type=="IMAGE"]
if any(min(im.size)<=0 or (cfg["texture"] and max(im.size)>cfg["texture"]) for im in loaded):
    raise ValueError("Check exported texture dimensions")
if len(loaded)<len(images):
    warnings.append("Some source images did not round-trip. Inspect materials and bake before use.")
report=dict(profile=cfg,source_triangles=sum(r["triangles"] for r in records),
            game_triangles=sum(r["triangles"] for r in actual.values()),
            max_mesh_triangles=max(r["triangles"] for r in actual.values()),
            source_meshes=len(records),game_meshes=len(actual),textures=textures,
            imported_images=[list(im.size) for im in loaded],warnings=sorted(set(warnings)),
            fbx_geometry_verified=True,runtime_tested=False,objects=records)
(out/"optimization.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print({k:v for k,v in report.items() if k not in ("objects","textures")})
