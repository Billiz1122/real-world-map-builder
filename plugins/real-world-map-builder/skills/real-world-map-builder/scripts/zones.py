"""Partition whole meshes by world position and measured geometry cost."""
import argparse
from pathlib import Path
import subprocess


def partition(records, triangle_limit, mesh_limit, span):
    if triangle_limit < 1 or mesh_limit < 1 or not 0 < span < float("inf"):
        raise ValueError("Positive zone budgets required")
    if not records:
        return []
    if any(row["triangles"] > triangle_limit for row in records.values()):
        raise ValueError("A mesh exceeds the zone budget")
    def center(key, axis):
        b=records[key]["bounds"]
        return (b[axis]+b[axis+3])/2

    def cut(keys):
        cost=sum(records[k]["triangles"] for k in keys)
        widths=[max(center(k,i) for k in keys)-min(center(k,i) for k in keys) for i in (0,1)]
        if len(keys)<=mesh_limit and cost<=triangle_limit and max(widths)<=span:
            return [sorted(keys)]
        axis=widths.index(max(widths))
        keys=sorted(keys,key=lambda k:(center(k,axis),k))
        prefix=0
        best=float("inf")
        for i in range(1,len(keys)):
            prefix+=records[keys[i-1]]["triangles"]
            gap=center(keys[i],axis)-center(keys[i-1],axis)
            score=abs(prefix/cost-.5)+abs(i/len(keys)-.5)-.3*gap/max(.001,widths[axis])
            if score<best:
                best,split=score,i
        return cut(keys[:split])+cut(keys[split:])
    return cut(sorted(records))


def options(p):
    p.add_argument("--zone-triangles",type=int)
    p.add_argument("--zone-meshes",type=int)
    p.add_argument("--zone-span",type=float,help="Maximum XY span of object centers in metres")


def add_target(p):
    p.add_argument("--target",type=str.lower,choices=["roblox","unity","unreal","godot"])
    p.add_argument("--device",choices=["standard","mobile"],default="standard")
    options(p)


def publish_copy(args, master):
    if not args.target:
        return
    master=Path(master).resolve()
    if not master.is_file():
        raise ValueError("Missing Blender master")
    folder=master.parent/args.target
    version=1
    while folder.exists():
        version+=1
        folder=master.parent/f"{args.target}-{version}"
    cmd=[args.blender,"-b","--factory-startup","--disable-autoexec","--python-exit-code","1",
         "-P",str(Path(__file__).with_name("optimize.py")),"--",str(master),str(folder),
         "--target",args.target,"--device",args.device]
    for option in ("zone_triangles","zone_meshes","zone_span"):
        val=getattr(args,option)
        if val is not None:
            cmd.extend(["--"+option.replace("_","-"),str(val)])
    subprocess.run(cmd,check=True)
    print("Game copy:",folder)
