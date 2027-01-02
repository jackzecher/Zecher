"""Compare saved G13 histories against an independently produced candidate.

With --generate BUILD, run that isolated build's unmodified standard plan before
comparing. Without --generate this program is strictly read-only. Only checkpoint
payloads, shape, dtype and order matter, never timestamps on ZIP members.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

for key in ("OMP_NUM_THREADS", "OMP_THREAD_LIMIT", "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np

SEEDS = (281115, 321492)
STEPS = (332, 482, 682, 762, 813, 865)
DATES = (-2700000., -1200000., -200000., -60000., -22000., 0.)
BASE = Path(__file__).resolve().parents[2]


def describe(f):
    fmt = np.lib.format
    version = fmt.read_magic(f)
    readers = {(1, 0): fmt.read_array_header_1_0, (2, 0): fmt.read_array_header_2_0}
    if version not in readers:
        raise ValueError(f"Unexpected NPY version {version}")
    shape, order, dtype = readers[version](f)
    if dtype.kind not in "fbiu" or any(s < 0 for s in shape):
        raise ValueError("Only dense numeric and boolean arrays are supported")
    return shape, order, dtype.str


def compare_archive(a, b, allow_same=False):
    if not allow_same and a.samefile(b):
        raise ValueError(f"Reference reused as candidate for {a.name}")
    ha, hb = hashlib.sha256(), hashlib.sha256()
    changed, nonfinite = {}, []
    with ZipFile(a) as left, ZipFile(b) as right:
        l, r = left.namelist(), right.namelist()
        if not l or len(l) != len(set(l)) or len(r) != len(set(r)):
            raise ValueError("Empty or duplicate archive members")
        for name in sorted(set(l) | set(r)):
            if name not in l or name not in r:
                changed[name] = "extra" if name in r else "missing"
                continue
            with left.open(name) as x, right.open(name) as y:
                p, q = describe(x), describe(y)
                ha.update(repr((name,p)).encode())
                hb.update(repr((name,q)).encode())
                if p != q:
                    changed[name] = {"reference":p,"candidate":q}
                    continue
                shape, order, typestr = p
                typ = np.dtype(typestr)
                width = typ.itemsize
                raw = np.dtype("V"+str(width))
                size = math.prod(shape)
                for start in range(0,size,131072):
                    length = min(size-start,131072)*width
                    a1, b1 = x.read(length), y.read(length)
                    if len(a1) != length or len(b1) != length:
                        raise ValueError(f"Truncated array {name}")
                    ha.update(a1)
                    hb.update(b1)
                    if typ.kind == "f" and not all(np.isfinite(np.frombuffer(v,typ)).all()
                                                  for v in (a1,b1)):
                        if name not in nonfinite:
                            nonfinite.append(name)
                    if a1 != b1:
                        diff = np.frombuffer(a1,raw) != np.frombuffer(b1,raw)
                        if name not in changed:
                            pos = int(np.argmax(diff))+start
                            ix = np.unravel_index(pos,shape,order="F" if order else "C")
                            changed[name] = {"first_index":list(map(int,ix)),"unequal":0}
                        changed[name]["unequal"] += int(diff.sum())
                if x.read(1) or y.read(1):
                    raise ValueError(f"Extra array payload {name}")
    report = dict(fields=len(l), matched=len(l)-len(set(l)&changed.keys()),
                  nonfinite=nonfinite, differences=changed)
    if sorted(l)==sorted(r) and all(isinstance(c,dict) and "unequal" in c for c in changed.values()):
        report.update(reference_sha256=ha.hexdigest(),candidate_sha256=hb.hexdigest())
    return report


def check(reference, output, seed, through=6, control=False):
    left, right = reference/str(seed), output/str(seed)
    original, trial = [json.loads((d/"timing.json").read_text()) for d in (left,right)]
    if any(x["seed"] != seed or x["profile"]!="standard" or x["relative_rain"]!=1.
           for x in (original,trial)):
        raise ValueError("Wrong seed, profile, or forcing")
    if len(original["physical_plan"])!=6 or trial["physical_plan"][:through]!=original["physical_plan"][:through]:
        raise ValueError("Changed geological plan")
    if min(len(x["stages"]) for x in (original,trial))<through:
        raise ValueError("Incomplete timing record")
    result = dict(seed=seed, through=through, advances=STEPS[through-1],
                  mode="self-control" if control else ("partial" if through<6 else "full"),
                  archives={}, mismatches=[])
    for stage in range(1,through+1):
        entry=trial["stages"][stage-1]
        if entry["stage"] != stage:
            raise ValueError("Out-of-order timing record")
        for suffix in (".npz","-hist.npz"):
            name=f"stage{stage}{suffix}"
            info=compare_archive(left/name,right/name,control)
            result["archives"][name]=info
            if info["differences"] or info["nonfinite"]:
                result["mismatches"].append(name)
        with np.load(right/f"stage{stage}.npz",allow_pickle=False) as z:
            steps=STEPS[stage-1]
            if (int(z["seed"])!=seed or int(z["step"])!=steps or
                float(z["t"])!=DATES[stage-1] or z["led"].shape[0]!=steps):
                result["mismatches"].append(f"stage{stage} metadata")
    if through==6:
        a,b=left/"littoral.csv",right/"littoral.csv"
        if not control and a.samefile(b):
            raise ValueError("Reference and candidate use the same solver ledger")
        original_csv,trial_csv=a.read_bytes(),b.read_bytes()
        if original_csv!=trial_csv or len(trial_csv.splitlines())!=866:
            result["mismatches"].append("littoral.csv")
        result["ledger"]={"reference_sha256":hashlib.sha256(original_csv).hexdigest(),
                          "candidate_sha256":hashlib.sha256(trial_csv).hexdigest()}
    result["totals"]={k:sum(r[k] for r in result["archives"].values()) for k in ("fields","matched")}
    result["observed_wall_s"]={k:float(x["stages"][through-1]["wall_s"])
                               for k,x in (("reference",original),("candidate",trial))}
    result["identical"]=not result["mismatches"]
    return result


def generate(build, output, seed):
    build=build.resolve()
    if build == BASE or (build/"run.py").read_bytes()!=(BASE/"run.py").read_bytes():
        raise ValueError("Use an isolated build with the unchanged run plan")
    if (output/str(seed)).exists():
        raise FileExistsError("Use a fresh candidate output directory for this seed")
    env=os.environ.copy()
    for key in ("MESH","LANDSO","ICE_DRIFT_MODE","PYTHONOPTIMIZE"):
        env.pop(key,None)
    cmd=[sys.executable,"-B",str(build/"run.py"),str(seed),"--folder",str(output.resolve()),
         "--profile","standard","--stage","6"]
    subprocess.run(cmd,cwd=build,env=env,stdout=sys.stderr,check=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("seed",type=int,choices=SEEDS)
    p.add_argument("--through",type=int,choices=range(1,7),default=6)
    group=p.add_mutually_exclusive_group()
    group.add_argument("--generate",type=Path,metavar="BUILD")
    group.add_argument("--self-control",action="store_true")
    a=p.parse_args()
    if a.generate:
        if a.through!=6 or not (a.reference/str(a.seed)/"stage6.npz").is_file():
            p.error("generation needs a complete reference and the entire plan")
        generate(a.generate,a.output,a.seed)
    report=check(a.reference,a.output,a.seed,a.through,a.self_control)
    print(json.dumps(report,indent=1))
    sys.exit(0 if report["identical"] else 1)
