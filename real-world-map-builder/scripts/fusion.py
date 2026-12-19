"""Map footprint and north-up orthophoto registration for calibrated fit jobs."""
import itertools
import json

import cv2 as cv
import numpy as np


def pixels(xy, layer, shape):
    h,w = shape[:2]
    scale = float(layer["mpp"])
    center = np.asarray(layer["center"], float)
    if not np.isfinite(scale) or scale <= 0 or center.shape != (2,) or not np.isfinite(center).all():
        raise ValueError("Provide a finite XY center and positive metres per pixel")
    return (np.asarray(xy)-center)*[1/scale,-1/scale]+[w/2,h/2]


def metric(uv, layer, shape):
    h,w = shape[:2]
    return (np.asarray(uv)-[w/2,h/2])*[layer["mpp"],-layer["mpp"]]+layer["center"]


def rectangle(poly, anchor=None):
    pts = np.asarray(poly,np.float32).reshape(-1,2)
    if len(pts)<3 or not np.isfinite(pts).all():
        raise ValueError("Invalid map polygon")
    rect = cv.minAreaRect(pts)
    if min(rect[1])<=0 or cv.contourArea(pts)<.80*np.prod(rect[1]):
        raise ValueError("Split irregular footprints into rectangular parts")
    box = cv.boxPoints(rect).astype(float)
    if anchor is None:
        return box
    return min((box[list(order)] for order in itertools.permutations(range(4))),
               key=lambda q: np.linalg.norm(q-anchor))


def overlap(a,b):
    a,b = [cv.convexHull(np.float32(x)) for x in (a,b)]
    common = max(0.,cv.intersectConvexConvex(a,b)[0])
    return common/max(1e-8,cv.contourArea(a)+cv.contourArea(b)-common)


def match(image, guess, valid=None, binary=False):
    gray = cv.cvtColor(image,cv.COLOR_BGR2GRAY) if image.ndim==3 else image
    if binary:
        edge = (gray>127).astype(np.uint8)*255
    else:
        edge = cv.Canny(cv.GaussianBlur(gray,(3,3),0),30,90)
        edge = cv.morphologyEx(edge,cv.MORPH_CLOSE,np.ones((3,3),np.uint8))
    if valid is not None:
        edge[valid<128]=0
    best,score = None,0.
    for contour in cv.findContours(edge,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[0]:
        if cv.contourArea(contour)<64:
            continue
        try:
            q=rectangle(contour.reshape(-1,2)+.5,guess)
        except ValueError:
            continue
        value=overlap(q,guess)
        if value>score:
            best,score=q,value
    return best,score


def register(image, layer, valid=None):
    """Rectify a flat raster from matched ground controls, if supplied."""
    if "controls" not in layer:
        return image,valid
    cp=np.asarray(layer["controls"],float)
    if cp.ndim!=2 or cp.shape[1]!=4 or len(cp)<5 or not np.isfinite(cp).all():
        raise ValueError("Use 5+ noncollinear [east,north,u,v] controls")
    target=pixels(cp[:,:2],layer,image.shape)
    mat,_=cv.findHomography(cp[:,2:],target,0)
    if mat is None or not np.isfinite(mat).all() or np.linalg.matrix_rank(mat)<3:
        raise ValueError("Degenerate control layout")
    projected=cv.perspectiveTransform(cp[:,None,2:].copy(),mat)[:,0]
    error=np.linalg.norm(projected-target,axis=1)
    if not np.isfinite(error).all() or error.max()>3:
        raise ValueError("Control error exceeds three output pixels")
    size=image.shape[1::-1]
    if valid is not None:
        valid=cv.warpPerspective(valid,mat,size,flags=cv.INTER_NEAREST)
    return cv.warpPerspective(image,mat,size),valid


def compare_map(job,report,out):
    if "fusion" not in job:
        return
    data=json.loads((out/"fusion.json").read_text())
    for name,row in data.items():
        base=np.asarray(row["map_xy"])
        fitted=np.array(report[name]["vertices_xy"])
        row["fitted_map_iou"]=round(overlap(base,fitted),5)
        row["map_rmse_m"]=report[name]["map_rmse_m"]
    (out/"fusion.json").write_text(json.dumps(data,indent=2),encoding="utf8")


def prepare(job,root,read,corners,out):
    cfg=job["fusion"]
    layer=cfg["satellite"]
    img=read(layer["image"])
    h,w=img.shape[:2]
    mask=read(layer["mask"],0) if layer.get("mask") else np.full((h,w),255,np.uint8)
    if mask.shape!=(h,w):
        raise ValueError("Satellite mask must match the image")
    img,mask=register(img,layer,mask)
    footprint=cfg["map"]
    plan=read(footprint["image"],0) if footprint.get("image") else None
    if plan is not None:
        plan,_=register(plan,footprint)
    district={}
    if "district" in footprint:
        data=json.loads((root/footprint["district"]).read_text(encoding="utf-8-sig"))
        district={row["id"]:row for row in data["buildings"]}
    keep=np.zeros_like(mask)
    roof_index=len(job["views"])
    report={}
    overlay=img.copy()
    constraints={}
    for name, key in cfg["bindings"].items():
        part=job["parts"][name]
        initial=corners(np.asarray(part["box"],float))[:4,:2]
        if plan is not None:
            guess=pixels(initial,footprint,plan.shape)
            found,score=match(plan,guess,binary=footprint.get("binary",False))
            if score<.4:
                raise ValueError("Cannot identify map footprint for "+name)
            poly=metric(found,footprint,plan.shape)
        elif key in district:
            if district[key]["edge_crop"]:
                raise ValueError("Resolve cropped footprint "+key)
            poly=district[key]["footprint"]
        else:
            poly=footprint["polygons"][key]
        base=rectangle(poly,initial)
        if overlap(base,initial)<.35:
            raise ValueError("Map does not align with initial box for "+name)
        expected=pixels(base,layer,img.shape)
        if np.any(expected<0) or np.any(expected>=[w,h]):
            raise ValueError("Satellite crop misses footprint "+name)
        observed,score=match(img,expected,mask)
        row=dict(map_xy=base.tolist(),roof_iou=round(score,4),roof_used=False)
        report[name]=row
        cv.polylines(overlay,[np.int32(expected)],True,(240,165,0),2)
        constraints[name]=base
        visible=np.zeros_like(mask)
        cv.fillConvexPoly(visible,np.int32(expected),255)
        coverage=float((mask[visible>0]>127).mean()) if visible.any() else 0
        row["visible_fraction"]=round(coverage,4)
        if coverage<.65 or score<.65 or min(cv.minAreaRect(np.float32(expected))[1])<8:
            row["warning"]="Weak roof match. Check alignment, resolution and occlusion."
            continue
        if any(int(v)>=roof_index for v in part.get("points",{})):
            raise ValueError("Reserved overhead camera index")
        row.update(roof_used=True,roof_pixels=observed.tolist())
        part.setdefault("points",{})[str(roof_index)]={str(i+4):p.tolist() for i,p in enumerate(observed)}
        part.setdefault("paint",{})["roof"]=[roof_index]
        cv.fillConvexPoly(keep,np.int32(observed),255)
        cv.polylines(overlay,[np.int32(observed)],True,(0,220,100),1)
    if not report:
        raise ValueError("Bind at least one map feature")
    cv.imencode(".png",overlay)[1].tofile(out/"alignment.png")
    (out/"fusion.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    if np.any(keep):
        job["views"].append(dict(image=layer["image"],ortho=layer,
                                 registered=img, valid=cv.bitwise_and(keep,mask)))
    return constraints
