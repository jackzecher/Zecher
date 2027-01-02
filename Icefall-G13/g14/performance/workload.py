"""Read the existing release logs and cached solver inputs. No solver calls."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
from statistics import median

for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import numpy as np
from replay import digest


def layers(a,b,n):
    depth=[0]*n
    for i,j in zip(a.tolist(),b.tolist()):
        depth[j]=max(depth[j],depth[i]+1)
    widths=np.bincount(depth)
    return dict(count=len(widths),maximum_width=int(max(widths)),
                median_width=float(np.median(widths)),
                rows_at_width_ge_64=int(widths[widths>=64].sum()))


def topology(file,case):
    book=case["book"]
    # Reconstruct exactly the first-encounter order used by spread_pc.
    with np.load(file,allow_pickle=False) as z:
        keys=("p","nb","area","mob","pot","bed","sed","dt")
        fields=[z[k] for k in keys]
        if any(digest(v)!=case["inputs"][k] for k,v in zip(keys,fields)):
            raise ValueError("Cached operator differs from the measured one")
        p,nb,A,mob,pot,bed,sed,dt=fields
    start=(mob>.03)&(mob*dt>.05*A)&(sed>1.e-4)
    src=np.repeat(np.arange(len(start),dtype="i4"),np.diff(p))
    first=np.full(len(A),len(nb)+len(A)+1,dtype="i4")
    first[start]=(p[:-1]+np.arange(len(A),dtype="i4"))[start]
    e=np.flatnonzero(start[src]).astype("i4")
    np.minimum.at(first, nb[e], src[e]+e+1)
    n=int((first<=len(nb)+len(A)).sum())
    idx=np.full(len(A),-1,dtype="i4")
    idx[np.argsort(first)[:n]]=np.arange(n,dtype="i4")
    land=pot+bed
    mobile=(mob>0)&(sed>1.e-4)
    ok=(idx[src]>=0)&(idx[nb]>=0)
    ok&=((land[src]>=land[nb])&mobile[src])|((land[nb]>=land[src])&mobile[nb])
    i,j=idx[src[ok]],idx[nb[ok]]
    used=np.bincount(i,minlength=n)>0
    count=int(used.sum())
    mask=i<j
    if n!=book[0] or len(i)!=book[1] or 2*mask.sum()!=len(i):
        raise ValueError("Graph disagrees with native solve")
    remap=np.cumsum(used)-1
    a,b=remap[i[mask]],remap[j[mask]]
    order=np.argsort(a)
    return dict(assigned=n,isolated=n-count,remaining=count,directed=len(i),
                forward=layers(a[order],b[order],count),
                backward=layers(b[order[::-1]],a[order[::-1]],count))


def analyze(ref,cache,records,seed):
    root=ref/str(seed)
    data=json.loads((root/"timing.json").read_text())
    with (root/"littoral.csv").open() as f:
        ledger=list(csv.DictReader(f))
    counters=Counter()
    stages=[]
    last=0.
    begin=0
    for stage,end in zip(data["stages"],(332,482,682,762,813,865),strict=True):
        elapsed=stage["wall_s"]-last
        k=stage["kernel_times"]
        counters.update(k)
        rows=ledger[begin:end]
        stages.append(dict(stage=stage["stage"],elapsed_s=elapsed,
                           outside_kernel_timers_s=elapsed-sum(k.values()),
                           median_degree=median(float(r["directed"])/max(float(r["active"]),1.) for r in rows),
                           active_times_iterations=sum(int(float(r["active"]))*int(float(r["iterations"])) for r in rows)))
        last=stage["wall_s"]
        begin=end
    if begin!=len(ledger):
        raise ValueError("Unexpected solver ledger length")
    case=records["cases"][str(seed)]
    source_id=case["source_sha256"]
    narrow=topology(cache/f"pcg-{seed}-{source_id}.npz",case)
    return dict(stages=stages,elapsed_s=last,kernel_s=dict(counters.most_common()),
                outside_kernel_timers_s=last-sum(counters.values()),
                excluding_top_three_s=last-sum(counters[k] for k in ("drift","spread_pc","slides")),
                stage4_continuation_graph=narrow)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("reference","cache","solver_report"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    reports=json.loads(a.solver_report.read_text())
    print(json.dumps({s:analyze(a.reference,a.cache,reports,s) for s in (281115,321492)},indent=1))
