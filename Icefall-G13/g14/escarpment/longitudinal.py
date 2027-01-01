"""Breaks in channel grade, conditional on similar relief and contributing area.

Uses frozen B1 reference surfaces and G13 grids, no modeled discharge or
formation thresholds. Plan, selection and limitations are in PLAN.md.
"""
import csv
import json
import numpy as np
from terrain import B,DX,NOTICE,project,digest
from census import options,SEEDS


def profile(x,z):
    if x[0]!=-180 or x[-1]!=180 or not (
        (np.diff(x)>0).all() and (np.diff(z)<0).all()):
        raise ValueError("profile must be continuous and strictly descending")
    mid = np.interp(0.,x,z)
    # A 60 m window's endpoint loss is piecewise linear. Its maximum
    # occurs when either edge of the window coincides with a knot.
    start = np.unique(np.r_[x[x<=120.],x[x>=-120.]-60.])
    diff = np.interp(start,x,z)-np.interp(start+60.,x,z)
    up = (z[0]-mid)/180.
    down = (mid-z[-1])/180.
    delta = np.rad2deg(np.arctan(down)-np.arctan(up))
    return np.array([.5*(up+down),delta,abs(delta),max(diff)/(z[0]-z[-1])])


def frame(z):
    z = np.maximum(0.,z.astype(float))
    keep = B.ndi.binary_erosion(z>60.,structure=B.FULL8)
    keep[:16]=keep[-16:]=keep[:,:16]=keep[:,-16:]=False
    r,area,g = B.d8(z,DX)
    z,r,area,valid = z.ravel(),r.ravel(),area.ravel(),keep.ravel()
    tx = np.flatnonzero(r>=0)
    ranked = tx[np.lexsort((tx,-area[tx]))]
    targets,index = np.unique(r[ranked],return_index=True)
    donors = np.full(len(z),-1,int)
    donors[targets] = ranked[index]
    ids = np.flatnonzero(valid & (area>=.25) & (area<=2.) & (r>=0))
    w = 384
    def trace(nodes):
        at = ids
        xs = [np.zeros(len(ids))]
        zs = [z[ids]]
        ok = np.ones(len(ids),bool)
        for i in range(3):
            to = nodes[at]
            ok &= (to>=0)&valid[to]
            xs.append(xs[-1]+DX*np.hypot(at//w-to//w,at%w-to%w))
            zs.append(z[to])
            at = to
        return np.array(xs).T,np.array(zs).T,ok
    ux,uz,v1 = trace(donors)
    dx,dz,v2 = trace(r)
    rows = ids[v1&v2]
    out = []
    examples = []
    for i in np.flatnonzero(v1&v2):
        x = np.r_[-ux[i,3:0:-1],dx[i]]
        y = np.r_[uz[i,3:0:-1],dz[i]]
        xx = x.copy()
        xx[0],xx[-1] = -180.,180.
        zz = np.interp(xx,x,y)
        out.append(profile(xx,zz))
        examples.append((xx,zz))
    obs = np.array(out).reshape(-1,4)
    return dict(eligible=len(ids),upstream=int(v1.sum()),downstream=int(v2.sum()),
                paired=len(rows),ids=rows,w=dx[v1&v2,1],area=area[rows],
                grade=obs[:,0],angle=obs[:,1],magnitude=obs[:,2],span=obs[:,3],
                profiles=examples)


def categories(area,grade,fine):
    peaks = np.r_[np.arange(0.,.65,.1),.8,1.]
    if fine:
        peaks = np.sort(np.r_[peaks,.5*(peaks[1:]+peaks[:-1])])
    div = np.geomspace(.25,2.,7 if fine else 4)[1:-1]
    return np.searchsorted(peaks[1:],grade,side="right")*8+np.searchsorted(div,area,side="right")


def matched(a,b,fine=False,area=False):
    raw = [np.zeros(0),np.zeros(0)]
    bins = [np.zeros(0),np.zeros(0)]
    for i,group in enumerate([a,b]):
        bins[i] = categories(group["area"],group["grade"],fine)
        weight = group["w"]*(group["area"] if area else 1.)
        raw[i] = weight/weight.sum() if len(weight) else weight
    common = np.intersect1d(*bins)
    weights = [np.zeros_like(w) for w in raw]
    count = 0
    for code in common:
        parts = [ix==code for ix in bins]
        if min(m.sum() for m in parts)<10:
            continue
        mass = [w[m].sum() for w,m in zip(raw,parts)]
        for i,m in enumerate(parts):
            weights[i][m] = raw[i][m]*min(mass)/mass[i]
        count += 1
    if abs(weights[0].sum()-weights[1].sum())>1.e-10:
        raise ArithmeticError("weights out of balance")
    return count,weights


def summary(a,w):
    out = dict(samples=int(np.count_nonzero(w)),support=float(w.sum()))
    if not len(w) or w.sum()==0.:
        return out,None
    select = None
    use = np.flatnonzero(w>0.)
    for key in ["grade","angle","magnitude","span"]:
        v = a[key]
        order = use[np.argsort(v[use],kind="stable")]
        idx = order[np.searchsorted(np.cumsum(w[order]),np.array([.1,.5,.9])*w.sum())]
        for k,i in zip([10,50,90],idx):
            out[key+str(k)] = v[i]
        if key=="angle":
            select = idx[2]
    out["grade_mean"] = np.average(a["grade"],weights=w)
    out["steepens"] = np.average(a["angle"]>0.,weights=w)
    out["positive_degrees_mean"] = np.average(np.maximum(0.,a["angle"]),weights=w)
    return out,select


def run(data,out):
    controls = {}
    identity = digest(B.ROOT/"controls.npz")
    if identity!="2dffed26df4d07c43f81b528ef81203134f5ed0ebd52c9c561d1f9437d2056cf":
        raise ValueError("unexpected B1 archive")
    details = dict(notice=NOTICE,input_sha256=identity,support={},examples={})
    def record(key,f):
        meta = {k:f[k] for k in ["eligible","upstream","downstream","paired"]}
        w = f["w"]
        meta.update(km=w.sum()*.001,unmatched=summary(f,w/w.sum())[0])
        details["support"][key]=meta
    with np.load(B.ROOT/"controls.npz",allow_pickle=False) as f:
        for name in ["Milford","Doubtful","Clinton","Haast"]:
            controls[name] = frame(f[name])
            record(name,controls[name])
    rows=[]
    for seed in SEEDS:
        for key,z in project(data,seed):
            sim = frame(z)
            record(key,sim)
            for name,ref in controls.items():
                for method in ["coarse","fine","area"]:
                    n,weights = matched(sim,ref,method=="fine",method=="area")
                    for label,f,w in zip(["simulation","reference"],[sim,ref],weights):
                        stats,p = summary(f,w)
                        base = dict(phase=key,control=name,method=method,series=label,bins=n)
                        rows.append(dict(**base,**stats))
                        if (key.endswith("-0-0") and name=="Milford"
                            and method=="coarse" and p is not None):
                            x,y = f["profiles"][p]
                            details["examples"][str(seed)+"-"+label] = dict(
                                 row=int(f["ids"][p]//384),col=int(f["ids"][p]%384),
                                 angle=f["angle"][p],area=f["area"][p],
                                 x=x.tolist(),y=y.tolist())
            print(key,len(sim["w"]),flush=True)
    (out/"longitudinal.json").write_text(json.dumps(details,allow_nan=False,indent=2)+"\n")
    with (out/"longitudinal.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,list(dict.fromkeys(k for row in rows for k in row)),
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:f"{v:.7g}" if isinstance(v,float) else v for k,v in row.items()})


if __name__=="__main__":
    args = options()
    if args.seed or args.supply:
        raise ValueError("requires both development terrains and no discharge")
    run(args.source,args.out)
