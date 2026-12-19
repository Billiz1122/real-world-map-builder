"""Resume city tiles on a common metric grid. Never infer completion from camera count."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

import quality
import zones


def grid(lat, lon, cols, rows, half):
    phi = math.radians(lat)
    sx = 111412.84*math.cos(phi)-93.5*math.cos(3*phi)+.118*math.cos(5*phi)
    sy = 111132.92-559.82*math.cos(2*phi)+1.175*math.cos(4*phi)
    cells = []
    for j in range(rows):
        for i in range(cols):
            x, y = (2*i+1-cols)*half, (2*j+1-rows)*half
            cells.append(dict(id=f"T{j:04d}_{i:04d}", offset=[x,y,0],
                              center=[lat+y/sy, lon+x/sx]))
    return cells, sx, sy


def split(data, a, sx, sy):
    nodes = {e["id"]: e for e in data["elements"] if e["type"]=="node"}
    buckets = [[] for _ in range(a.rows*a.cols)]
    for el in data["elements"]:
        if el["type"] == "way":
            geom = el.get("geometry") or [nodes.get(k) for k in el.get("nodes", [])]
            if not geom or not all(geom):
                if el.get("tags",{}).get("building") or el.get("tags",{}).get("highway"):
                    raise ValueError("Incomplete way geometry in source")
                continue
            el = dict(type="way", id=el["id"], tags=el.get("tags",{}),
                      geometry=[dict(lat=n["lat"],lon=n["lon"]) for n in geom])
            pad = 24
        elif el["type"]=="node" and el.get("tags"):
            geom, pad = [el], 0
            el = {k:el[k] for k in ("type","id","lat","lon","tags")}
        else:
            continue
        xs = [(n["lon"]-a.lon)*sx for n in geom]
        ys = [(n["lat"]-a.lat)*sy for n in geom]
        def span(values, count):
            start = math.floor(((min(values)-pad)/a.half+count)/2)
            stop = math.floor(((max(values)+pad)/a.half+count)/2)
            return range(max(0,start),min(count, stop+1))
        for j in span(ys,a.rows):
            for i in span(xs,a.cols):
                buckets[j*a.cols+i].append(el)
    return buckets


def write(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,indent=2),encoding="utf8")
    tmp.replace(path)


def run(path, command):
    with path.open("ab") as log:
        return subprocess.run(list(map(str,command)),stdout=log,stderr=subprocess.STDOUT).returncode


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("lat",type=float)
    p.add_argument("lon",type=float)
    p.add_argument("out",type=Path)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--cols",type=int,required=True)
    p.add_argument("--rows",type=int,required=True)
    p.add_argument("--half",type=int,default=150)
    p.add_argument("--limit",type=int)
    p.add_argument("--resume",action="store_true")
    p.add_argument("--open-panos",action="store_true")
    p.add_argument("--local",type=Path)
    p.add_argument("--jobs",type=Path)
    p.add_argument("--blender",default=shutil.which("blender"))
    quality.add(p)
    zones.add_target(p)
    a=p.parse_args()
    if not (abs(a.lat)<84 and abs(a.lon)<179 and 20<=a.half<=600 and
            1<=a.cols and 1<=a.rows and a.cols*a.rows<=10000 and
            max(a.cols,a.rows)*a.half<=30000 and (a.limit is None or a.limit>0)):
        p.error("Use 1..10000 tiles up to 60 km across and half-width 20..600 m")
    if not a.blender:
        p.error("Set --blender")
    root=a.out.resolve()
    here=Path(__file__).resolve().parent
    cells,sx,sy=grid(a.lat,a.lon,a.cols,a.rows,a.half)
    raw=a.source.read_bytes()
    key=dict(center=[a.lat,a.lon],cols=a.cols,rows=a.rows,half=a.half,
             quality=a.quality,osm_sha256=hashlib.sha256(raw).hexdigest(),
             open_panos=a.open_panos,local=hashlib.sha256(a.local.read_bytes()).hexdigest() if a.local else None)
    if a.resume:
        if json.loads((root/"grid.json").read_text())!=key:
            p.error("Source or grid changed. Choose a new folder")
    else:
        root.mkdir(parents=True,exist_ok=False)
        write(root/"grid.json",key)
    data=json.loads(raw)
    if data.get("remark") or not data.get("elements"):
        p.error("Missing or incomplete OSM input")
    buckets=split(data,a,sx,sy)
    state=dict(grid=key,tiles=cells,stage="base_map",survey_requested=bool(a.open_panos or a.local))
    prior={}
    if a.resume and (root/"city.json").is_file():
        prior={c["id"]: c.get("replacements",{}) for c in json.loads((root/"city.json").read_text())["tiles"]}
    count=0
    for cell, elements in zip(cells,buckets):
        folder=root/cell["id"]
        folder.mkdir(exist_ok=True)
        base=folder/"base"
        ready=all((base/file).is_file() for file in ("Map.blend","Map.fbx","district.json","report.json"))
        if not ready:
            if a.limit and count>=a.limit:
                cell["status"]="pending"
                continue
            count+=1
            source=folder/"osm.json"
            write(source,dict(elements=elements))
            work=folder/f"build-{time.time_ns()}"
            cmd=[sys.executable,here/"build.py",*cell["center"],a.half,work,"--source",source,
                 "--grid-lat",a.lat,"--blender",a.blender,"--quality",a.quality]
            if run(folder/"build.log",cmd):
                cell["status"]="build_failed"
                continue
            work.rename(base)
        cell["status"]="base"
        cell["offset_m"]=cell["offset"]
        shots=folder/"survey"
        if state["survey_requested"] and not (shots/"summary.json").exists():
            work=folder/f"photos-{time.time_ns()}"
            cmd=[sys.executable,here/"rwm.py","survey",*cell["center"],work,"--radius",
                 math.ceil(a.half*1.43),"--roads",folder/"osm.json","--size",quality.PRESETS[a.quality].size]
            if a.local:
                cmd+=["--local",a.local.resolve()]
            if a.open_panos:
                cmd+=["--open-panos"]
            result=run(folder/"survey.log",cmd)
            if (work/"summary.json").exists():
                work.rename(shots)
            cell["survey_exit"]=result
        sources=[]
        if (shots/"summary.json").is_file():
            report=json.loads((shots/"summary.json").read_text())
            cell["survey"]=dict(images=report["images"],positions=report["positions"],
                                open_coverage=report["open_coverage"],
                                incomplete=bool(report["limited"] or report["skipped"] or report["open_coverage"]=="INCOMPLETE"))
            sources=json.loads((shots/"sources.json").read_text())
        queue=[]
        replacements=prior.get(cell["id"],{}).copy()
        for b in json.loads((base/"district.json").read_text())["buildings"]:
            name=b["id"]
            x,y=b["xy"]
            candidates=[]
            for row in sources:
                u=(row["lon"]-cell["center"][1])*sx-x
                v=(row["lat"]-cell["center"][0])*sy-y
                d=math.hypot(u,v)
                if 1<d<=100:
                    candidates.append(dict(pano=row["sha256"],distance_m=round(d,1),
                                           heading=round(math.degrees(math.atan2(-u,-v))%360,1)))
            item=dict(id=name,edge_crop=b["edge_crop"],status="needs_review" if candidates else "missing_views",
                      candidates=sorted(candidates,key=lambda c:c["distance_m"]))
            if name in replacements:
                item["status"]="fitted_review_required"
            if a.jobs:
                job=a.jobs/cell["id"]/(name+".json")
                if job.is_file():
                    payload=json.loads(job.read_text(encoding="utf-8-sig"))
                    digest=hashlib.sha256(job.read_bytes())
                    inputs=list(payload["views"])
                    if "fusion" in payload:
                        inputs.extend([payload["fusion"]["map"],payload["fusion"]["satellite"]])
                    for v in inputs:
                        for k in ("image","mask","district"):
                            if v.get(k):
                                photo=job.parent/v[k]
                                digest.update(photo.read_bytes())
                                credit=photo.parent/"CREDITS.json"
                                if credit.exists():
                                    digest.update(credit.read_bytes())
                    dest=folder/(name+"-"+digest.hexdigest()[:16])
                    if not (dest/"REVIEW.md").is_file():
                        work=folder/f"fit-{time.time_ns()}"
                        cmd=[sys.executable,here/"fit.py",job,work,"--blender",a.blender,"--quality",a.quality]
                        if run(folder/(name+".log"),cmd)==0:
                            work.rename(dest)
                    if (dest/"REVIEW.md").is_file():
                        item["status"]="fitted_review_required"
                        replacements[name]=dest.name
                        if (dest/"fusion.json").exists():
                            entries=json.loads((dest/"fusion.json").read_text())
                            item["roof_matches"]=sum(r["roof_used"] for r in entries.values())
                            item["map_parts"]=len(entries)
                    else:
                        item["status"]="fit_failed"
            queue.append(item)
        write(folder/"details.json",queue)
        cell.update(buildings=len(queue),replacements=replacements,
                    missing=sum(item["status"]=="missing_views" for item in queue),
                    fit_errors=sum(item["status"]=="fit_failed" for item in queue))
        print(cell["id"],len(queue),"building parts",len(replacements),"fitted",flush=True)
    state["built"]=sum(c["status"]=="base" for c in cells)
    state["fitted"]=sum(len(c.get("replacements",{})) for c in cells)
    write(root/"city.json",state)
    if state["built"]:
        cmd=[a.blender,"-b","--factory-startup","--disable-autoexec","--python-exit-code","1",
             "-P",here/"city_scene.py","--",root]
        if run(root/"scene.log",cmd):
            p.error("Scene assembly failed. Check scene.log")
    (root/"CREDITS.txt").write_text("Map data © OpenStreetMap contributors https://www.openstreetmap.org/copyright\nKeep per-tile source and photo credits with derivatives.\n",encoding="utf8")
    if state["built"]!=len(cells) or any(c["fit_errors"] or (state["survey_requested"] and
            c.get("survey",{}).get("incomplete",True)) for c in cells):
        return 2
    zones.publish_copy(a, root/"City.blend")
    return 0


if __name__=="__main__":
    sys.exit(main())
