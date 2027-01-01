"""Test independent algebraic and iterative free-boundary searches.

Only the prefix solver differs. Both still share the same static closure,
interior deposits, paper assumptions, release and verification code.
"""
import csv
import time

import numpy as np

from continuous import extent,extent_bisect,settle
from event import advance,first,source_sections


def irregular():
    rng = np.random.default_rng(351103)
    for i in range(40):
        x = np.r_[0.,np.sort(rng.uniform(.05,5.95,8)),6.]
        r = rng.normal(size=len(x))
        mu = rng.uniform(.12,1.)
        h = np.maximum(0.,rng.normal(.2,.65,len(x)))
        yield "irregular",i,x,r,h,mu
    rng = np.random.default_rng(79417)
    for i in range(32):
        x = np.r_[0.,np.cumsum(rng.uniform(.1,1.8,11))]
        mu = rng.uniform(.1,.9)
        z = rng.normal(size=len(x))
        h = np.maximum(0.,rng.normal(.1,.75,len(x)))
        yield "weak",i,x,1.e-8*z-mu*x,h,mu
        crest = np.zeros_like(x)
        crest[1::2] = rng.uniform(.25,2.,len(x)//2)
        stock = np.zeros_like(x)
        stock[0] = rng.uniform(.01,10.)
        yield "barriers",i,x,crest-mu*x,stock,mu
        h[3:7] = np.array([.1,1.,1.,.1])
        yield "rising",i,x,z,h,mu
        q = np.unique(np.r_[x,np.nextafter(x[3],x[4])])
        yield "near",i,q,np.interp(q,x,z),np.interp(q,x,h),mu


def summary(kind,index,fn):
    row = dict(kind=kind,index=index)
    cases = {}
    for name,method in [("iterative",extent_bisect),("algebra",extent)]:
        start = time.process_time()
        try:
            cases[name] = fn(method)
        except (ValueError,ArithmeticError,RuntimeWarning) as e:
            row[name+"_failure"] = type(e).__name__+" "+str(e)
        row[name+"_cpu_s"] = time.process_time()-start
    if len(cases)==2:
        ax,ah,af,az,at,ac = cases["algebra"]
        bx,bh,bf,bz,bt,bc = cases["iterative"]
        support = np.union1d(ax,bx)
        delta = np.interp(support,ax,ah)-np.interp(support,bx,bh)
        row.update(max_depth_m=max(abs(delta)),integrated_depth_m2=np.trapezoid(abs(delta),support),
                   work_m3=abs(af-bf),head_m=abs(az-bz),pitch_m=abs(at-bt),
                   flags_changed=int(ac!=bc))
    return row


def fixtures():
    for name,i,x,z,h,mu in irregular():
        def solve(method):
            X,H,meta = settle(x,z,h,mu,boundary=method)
            return X,H,meta["cost"],0.,0.,None
        yield summary(name,i,solve)


def compare(data,out,seed):
    from study import LONG,MU
    for q,x,z,h,dip,n,ops,_ in source_sections(data,out,seed):
        def trial(method):
            state = advance(x,z,h,dip,*LONG[1:],25.,0.,MU,n,boundary=method)
            surface = state.rock+state.deposit
            flat = first(state.x,surface,q["speed"],0.)
            pitch = first(state.x,surface,q["speed"],q["slope_in"])
            return state.x,state.deposit,state.ledger["cost"],flat,pitch,state.limits
        yield summary(seed,q["node"],trial)


def write(path,data):
    with path.open("w",newline="") as f:
        names = list(dict.fromkeys(k for row in data for k in row))
        w = csv.DictWriter(f,names,lineterminator="\n")
        w.writeheader()
        for row in data:
            w.writerow({k:f"{v:.8g}" if isinstance(v,float) else v for k,v in row.items()})


def check(rows):
    for row in rows:
        if (row.get("max_depth_m",np.inf)>1.e-6 or row["integrated_depth_m2"]>1.e-5
            or row["work_m3"]>1.e-4 or row["flags_changed"]
            or max(row["head_m"],row["pitch_m"])>1.e-6):
            raise ArithmeticError(f"methods differ at {row}")


if __name__=="__main__":
    from census import SEEDS,options
    cfg = options()
    if cfg.seed or cfg.supply:
        raise ValueError("both original development terrains required")
    rows = list(fixtures())
    write(cfg.out/"boundary.csv",rows)
    print("fixtures",len(rows),flush=True)
    for seed in SEEDS:
        rows.extend(compare(cfg.source,cfg.out,seed))
        write(cfg.out/"boundary.csv",rows)
        print(seed,len(rows),flush=True)
    check(rows)
