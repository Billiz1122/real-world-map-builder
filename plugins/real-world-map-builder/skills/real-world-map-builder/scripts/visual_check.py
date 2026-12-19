"""Render source and reassembled exports under identical neutral lighting."""
import bpy
from mathutils import Vector
import numpy as np


def capture(work, out, prefix, frame=None):
    tmp=bpy.data.scenes.new("VisualCheck")
    temp_objects=[]
    low=Vector((1e12,)*3)
    high=-low
    for name,mesh,transform in work:
        o=bpy.data.objects.new("Audit",mesh)
        tmp.collection.objects.link(o)
        o.matrix_world=transform
        temp_objects.append(o)
        if frame is None:
            for xyz in o.bound_box:
                v=transform@Vector(xyz)
                for i in range(3):
                    low[i]=min(low[i],v[i])
                    high[i]=max(high[i],v[i])
    if frame is None:
        frame=(tuple((low+high)/2),max(.1,(high-low).length))
    center,scale=frame
    world=bpy.data.worlds.new("Neutral")
    world.use_nodes=True
    world.node_tree.nodes.get("Background").inputs[0].default_value=(1.,1.,1.,1.)
    tmp.world=world
    cam=bpy.data.cameras.new("Compare")
    ob=bpy.data.objects.new("Compare",cam)
    tmp.collection.objects.link(ob)
    tmp.camera=ob
    cam.type="ORTHO"
    cam.ortho_scale=scale*1.01
    cam.clip_end=scale*5
    cam.clip_start=.001
    tmp.render.engine="CYCLES"
    tmp.cycles.samples=12
    tmp.cycles.use_denoising=True
    tmp.cycles.denoiser="OPENIMAGEDENOISE"
    tmp.cycles.max_bounces=1
    tmp.view_settings.view_transform="Standard"
    tmp.render.resolution_x=640
    tmp.render.resolution_y=640
    tmp.render.resolution_percentage=100
    tmp.render.image_settings.file_format="PNG"
    tmp.render.image_settings.color_mode="RGBA"
    tmp.render.film_transparent=True
    for label,direction in (("front",(.28,-1,.25)),("aerial",(-.35,.65,1.1))):
        delta=Vector(direction).normalized()*scale*2
        ob.location=Vector(center)+delta
        ob.rotation_euler=(-delta).to_track_quat("-Z","Y").to_euler()
        tmp.render.filepath=str(out/f"{prefix}-{label}.png")
        bpy.ops.render.render(scene=tmp.name,write_still=True)
    for o in temp_objects+[ob]:
        bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.scenes.remove(tmp)
    bpy.data.worlds.remove(world)
    bpy.data.cameras.remove(cam)
    return frame


def compare(out):
    result={}
    for label in ("front","aerial"):
        arrays=[]
        for prefix in ("Master","Reimport"):
            im=bpy.data.images.load(str(out/f"{prefix}-{label}.png"),check_existing=False)
            arr=np.empty(len(im.pixels),dtype=np.float32)
            im.pixels.foreach_get(arr)
            arrays.append(arr.reshape(-1,4))
            bpy.data.images.remove(im)
        a,b=arrays
        va,vb=a[:,3]>.5,b[:,3]>.5
        union=va|vb
        if not union.any():
            raise ValueError("Empty review render")
        result[label]=dict(silhouette_iou=float((va&vb).sum()/union.sum()),
                           linear_rgb_mae=float(np.abs(a[union,:3]-b[union,:3]).mean()))
    return result
