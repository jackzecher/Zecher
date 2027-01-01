"""Run G13 and the candidate side by side, alternating execution order per step.

Both read the same closed checkpoint. Per-step timings include the stock Python
advance plus instrumentation but exclude import, initialization, fingerprinting
and final hydro(). These are fixed-mesh continuations, not full formation runs.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
import time
from replay import Probe, digest, take

HERE=Path(__file__).resolve().parent
SEEDS=(281115,321492)
DELTAS={2:5000.,3:1750.,4:750.,5:500.}
LABELS=("stock","test")


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def contents(d):
    files=sorted(f for f in (d/"engine").iterdir()
                 if f.suffix in (".cpp",".hpp",".py",".so"))
    return {f.name:sha(f) for f in files}


def module(path, tag):
    spec=importlib.util.spec_from_file_location("g14_"+tag,path/"engine"/"form.py")
    f=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f)
    f.lib=Probe(f.lib)
    return f


def state(obj,probe):
    fields=take(obj)
    for name in ("mass","rms"):
        fields["geology_"+name]=digest(obj.g[name])
    fields.update({"C_"+name:value for name,value in probe.events.items()})
    return fields


def check(a,b):
    changed=[k for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
    if changed:
        raise ArithmeticError("different bit patterns in "+repr(changed))
    return {"fields":len(a),
            "sha256":hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()}


def run(args):
    import numpy,scipy
    sys.path.insert(0,str(args.stock.resolve()/"engine"))
    modules={k:module(getattr(args,k).resolve(),k) for k in LABELS}
    assert modules["stock"].lib.native._handle!=modules["test"].lib.native._handle
    assert sha(args.stock/"engine/world.py")==sha(args.test/"engine/world.py")
    checkpoint=args.release/str(args.seed)/f"stage{args.stage}.npz"
    with tempfile.TemporaryDirectory(dir=args.out.parent) as td:
        objs={k:modules[k].Island.load(checkpoint,Path(td)/k) for k in LABELS}
        ref=objs["stock"]
        assert ref.seed==args.seed
        result=dict(seed=args.seed,nodes=ref.mesh.N,pitch=ref.pitch,
                    stage=args.stage,years=DELTAS[args.stage],start=ref.t,checkpoint_sha256=sha(checkpoint),
                    steps=[],builds={k:contents(getattr(args,k)) for k in LABELS},
                    python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,
                    compiler=subprocess.check_output([os.environ.get("CXX","g++"),"--version"],text=True).splitlines()[0])
        for i in range(args.steps):
            order=LABELS[::(-1 if (i+SEEDS.index(args.seed))%2 else 1)]
            row={"order":order}
            for k in order:
                probe=modules[k].lib
                probe.events.clear()
                c,t=time.process_time(),time.perf_counter()
                objs[k].advance(DELTAS[args.stage])
                row[k]=dict(wall=time.perf_counter()-t,cpu=time.process_time()-c)
            row["time_yr"]=ref.t
            row["residual"]=ref.led[-1][6]
            row["match"]=check(*(state(objs[k],modules[k].lib) for k in LABELS))
            print(args.seed,args.stage,i,order[0],row["match"]["fields"],
                  "fields match",*(f'{row[k]["cpu"]:.3f}' for k in LABELS),"CPU s",flush=True)
            result["steps"].append(row)
        result["kernels"]={k:dict(wall=modules[k].lib.wall.copy(),cpu=modules[k].lib.cpu.copy()) for k in LABELS}
        for k in LABELS:
            modules[k].lib.events.clear()
            objs[k].hydro()
            objs[k].log.close()
        result["routed"]=check(*(state(objs[k],modules[k].lib) for k in LABELS))
        result["peak_KiB"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock",type=Path)
    p.add_argument("test",type=Path)
    p.add_argument("release",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("seed",type=int,choices=SEEDS)
    p.add_argument("stage",type=int,choices=tuple(DELTAS))
    p.add_argument("--steps",type=int,default=4)
    a=p.parse_args()
    if a.steps<2 or a.steps%2!=0:
        p.error("run an even number of advances")
    if a.out.exists():
        p.error("refusing to overwrite an earlier result")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    result=run(a)
    a.out.write_text(json.dumps(result,indent=1)+"\n")
