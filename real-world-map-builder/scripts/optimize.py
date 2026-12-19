"""Prepare static scene copies in background Blender, keeping source files intact."""
import argparse
import json
import sys
from pathlib import Path
import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import zones
import surfaces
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
zones.options(p)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
cfg=profile(a.target,a.device,a.max_triangles,a.ratio,a.texture)
mobile=a.device=="mobile"
def job_limit(value, fallback):
    if value is not None and value<=0:
        p.error("Zone limits must be positive")
    return fallback if value is None else value
budget=job_limit(a.zone_triangles,150000 if mobile else 300000)
max_objects=job_limit(a.zone_meshes,100 if mobile else 180)
span=job_limit(a.zone_span,180 if mobile else 280)
if budget<32:
    p.error("Use at least 32 triangles per zone")
cfg["max_triangles"]=min(budget,cfg["max_triangles"])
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
semantics=[]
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
    semantics.append(surfaces.describe(obj.original))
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
if a.target=="roblox":
    import visual_check
    frame=visual_check.capture(work,out,"Master")
local_mats={}
local_images={}
for _,mesh,_ in work:
    for idx,mat in enumerate(mesh.materials):
        if not mat or not mat.library:
            continue
        if mat not in local_mats:
            clone=mat.copy()
            local_mats[mat]=clone
            if clone.node_tree:
                for node in clone.node_tree.nodes:
                    if node.type=="TEX_IMAGE" and node.image and node.image.library:
                        old=node.image
                        if old not in local_images:
                            local_images[old]=old.copy()
                            if not old.packed_file:
                                local_images[old].filepath=bpy.path.abspath(old.filepath, library=old.library)
                        node.image=local_images[old]
        mesh.materials[idx]=local_mats[mat]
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
    kept="unchanged"
    protected=any(term.casefold() in name.casefold() for term in a.protect)
    if a.target=="roblox":
        protected |= name.lower().startswith(("ground","road_","water_","plaza_","park_","building_"))
        protected |= any(t in name.lower() for t in ("letter","text_","glyph","logo","ป้าย","อักษร"))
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
        obj["rwm_slots"]=json.dumps(semantics[i],ensure_ascii=False)
        names.append(obj.name)
    records.append(dict(source=name,triangles=before,decision=kept,outputs=names))
bpy.context.view_layer.update()
surfaces.save(out,[dict(source=row["source"],outputs=row["outputs"],slots=semantics[i])
                   for i,row in enumerate(records)])
expected={o.name:signature(o) for o in target.objects}
if any(not 0<r["triangles"]<=cfg["max_triangles"] for r in expected.values()):
    raise ValueError("Triangle budget exceeded")
# Preserve the exact optimized world-space geometry for round-trip checks.
from mathutils.kdtree import KDTree
import numpy as np

def world_points(o):
    xyz=np.empty((len(o.data.vertices),3),dtype=np.float32)
    o.data.vertices.foreach_get("co",xyz.ravel())
    m=np.asarray(o.matrix_world,dtype=np.float64)
    return xyz@m[:3,:3].T+m[:3,3]

points={o.name:world_points(o) for o in target.objects}
groups=zones.partition(expected,budget,max_objects,span)
manifest=dict(origin=[0,0,0],coordinate_frame="Blender XYZ, Z up",unit_m=target.unit_settings.scale_length,
              triangle_budget=budget,mesh_budget=max_objects,center_span=span,zones=[])
bpy.ops.wm.save_as_mainfile(filepath=str(out/"Game.blend"),compress=True)
bpy.ops.object.select_all(action="DESELECT")
for i,names in enumerate(groups):
    filename="Game.fbx" if len(groups)==1 else f"Zone_{i:04d}.fbx"
    for key in names:
        target.objects[key].select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(out/filename),object_types={"MESH"},
        use_selection=True,use_triangles=True,apply_scale_options="FBX_SCALE_UNITS",
        path_mode="COPY",embed_textures=True,bake_anim=False)
    for key in names:
        target.objects[key].select_set(False)
    bounds=[fn(expected[k]["bounds"][j] for k in names)
            for j,fn in enumerate((min,min,min,max,max,max))]
    manifest["zones"].append(dict(file=filename,meshes=names,bounds=bounds,
         triangles=sum(expected[k]["triangles"] for k in names),translation=[0,0,0]))
bpy.ops.wm.read_factory_settings(use_empty=True)
for zone in manifest["zones"]:
    bpy.ops.import_scene.fbx(filepath=str(out/zone["file"]))
    bpy.context.view_layer.update()
    if set(zone["meshes"])!={o.name for o in bpy.context.selected_objects if o.type=="MESH"}:
        raise ValueError("Zone import mismatch "+zone["file"])
actual={o.name:signature(o) for o in bpy.context.scene.objects if o.type=="MESH"}
if actual.keys()!=expected.keys():
    raise ValueError("Mesh list changed on import")
for key,r in actual.items():
    ref=expected[key]
    if (r["triangles"]!=ref["triangles"] or (ref["uv"] and not r["uv"])
        or max(abs(x-y) for x,y in zip(r["bounds"],ref["bounds"]))>.005):
        raise ValueError("FBX triangle, UV or bounds mismatch "+key)
def deviation(left,right):
    tree=KDTree(len(left))
    for i,xyz in enumerate(left):
        tree.insert(xyz,i)
    tree.balance()
    return max(tree.find(v)[2] for v in right)

max_error=0.
for obj in bpy.context.scene.objects:
    if obj.type!="MESH":
        continue
    old,new=points.pop(obj.name),world_points(obj)
    if old.shape==new.shape and np.array_equal(old,new):
        continue
    max_error=max(max_error,deviation(old,new),deviation(new,old))
if max_error>.005:
    raise ValueError("World position deviation exceeds 5 mm")
manifest["max_vertex_deviation_m"]=max_error
manifest["verified_in_blender"]=True
(out/"zones.json").write_text(json.dumps(manifest,indent=2))
loaded=[im for im in bpy.data.images if im.users and im.type=="IMAGE"]
if any(min(im.size)<=0 or (cfg["texture"] and max(im.size)>cfg["texture"]) for im in loaded):
    raise ValueError("Check exported texture dimensions")
if any(not im.packed_file for im in loaded):
    warnings.append("Some image files are external. Pack and recheck before distribution.")
if len(loaded)<len(images):
    warnings.append("Some source images did not round-trip. Inspect materials and bake before use.")
visual={}
if a.target=="roblox":
    visual_check.capture([(o.name,o.data,o.matrix_world.copy()) for o in bpy.context.scene.objects
                          if o.type=="MESH"],out,"Reimport",frame)
    visual=visual_check.compare(out)
    if any(v["silhouette_iou"]<.98 or v["linear_rgb_mae"]>.05 for v in visual.values()):
        warnings.append("Visual mismatch. Inspect previews, protect details or bake before delivery.")
    (out/"Roblox-import.txt").write_text(
        "Import each FBX once with identical scale and axes. Use scene position and scene origin pivot. "
        "Do not recenter files individually. All offsets are already included. Check materials, "
        "scale and seams in Studio before publishing. See zones.json and optimization.json.",encoding="utf8")
report=dict(visual=visual,profile=cfg,zone_files=len(groups),max_vertex_deviation_m=max_error,source_triangles=sum(r["triangles"] for r in records),
            game_triangles=sum(r["triangles"] for r in actual.values()),
            max_mesh_triangles=max(r["triangles"] for r in actual.values()),
            source_meshes=len(records),game_meshes=len(actual),textures=textures,
            imported_images=[list(im.size) for im in loaded],warnings=sorted(set(warnings)),
            fbx_geometry_verified=True,runtime_tested=False,objects=records)
(out/"optimization.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print({k:v for k,v in report.items() if k not in ("objects","textures")})
