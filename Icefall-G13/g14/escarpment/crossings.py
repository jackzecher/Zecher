"""At which actual G13 lineaments could a supplied rear fracture be released?

All crossings of the structural input with dry native drainage edges are
examined. Supply is read after geometry and failure. No shape is stamped.
"""
import json
from math import atan, degrees, hypot, radians, tan
import resource
import numpy as np
from scipy.spatial import cKDTree
from census import options, SEEDS, state, solve, weight
from fabric import TRIALS
from mechanics import critical,resistance
from section_ops import Operators
from structure import context
from study import LONG,STRENGTHS,ALIGN,MIN_DIP,section,profile_test


def intersect(line,xy,delta):
    """Finite parabolic centerline versus directed segment x(t), 0 ≤ t < 1.

    p is distance along the chord from its center. A double tangent merely
    touches and is excluded. Coincident segments do not cross the trace.
    """
    x,y,L,angle,b = line
    along = np.array([np.cos(angle),np.sin(angle)])
    across = np.array([-along[1],along[0]])
    v = xy-np.array([x,y])
    p0,dp = v@along,delta@along
    c = v@across-b*(p0*p0/L-L/8.)
    a = -b*dp*dp/L
    h = delta@across-2.*b*p0*dp/L
    disc = h*h-4.*a*c
    valid = disc>0.
    root = -.5*(h+np.copysign(np.sqrt(np.maximum(disc,0.)),h))
    t1 = np.divide(c,root,out=np.full_like(c,np.inf),where=valid & (root!=0.))
    t2 = np.divide(root,a,out=np.full_like(c,np.inf),where=valid & (a!=0.))
    result = []
    for t in [t1,t2]:
        idx = np.flatnonzero((t>=0.)&(t<1.))
        if not len(idx):
            continue
        p = p0[idx]+t[idx]*dp[idx]
        keep = np.abs(p)<=L*.5
        idx,p = idx[keep],p[keep]
        u = 2*b*p/L
        normal = across[None,:]-u[:,None]*along
        k = np.abs((normal*delta[idx]).sum(axis=1))/(
                  np.hypot(1.,u)*np.hypot(*delta[idx].T))
        residual = c[idx]+t[idx]*(h[idx]+t[idx]*a[idx])
        if np.max(abs(residual),initial=0.)>1.e-7:
            raise ArithmeticError("centerline crossing residual")
        result.extend(zip(idx.tolist(),t[idx].tolist(),k.tolist()))
    return result


def census(lines,xy,r,selected):
    start = xy[selected]
    delta = xy[r[selected]]-start
    tree = cKDTree(start+.5*delta)
    half = .5*np.hypot(*delta.T).max()
    rows = []
    for j,line in enumerate(lines):
        x,y,L,angle,b = line
        # The complete bent trace is enclosed by a chord-aligned box.
        nodes = np.asarray(tree.query_ball_point([x,y],L*hypot(.5,b/8.)+half))
        if not len(nodes):
            continue
        for ii,t,k in intersect(line,start[nodes],delta[nodes]):
            rows.append((selected[nodes[ii]],t,k,j))
    rows = np.array(rows).reshape(-1,4)
    return rows[np.lexsort((rows[:,3],rows[:,1],rows[:,0]))]


def shifted(x,z,sed,t):
    """Move the origin exactly inside the first TIN edge without remeshing."""
    if len(x)<2 or not 0.<=t<1.:
        raise ValueError("unsupported origin")
    xx = x-t*x[1]
    zz,h = z.copy(),sed.copy()
    xx[0] = 0.
    zz[0] += t*(zz[1]-zz[0])
    h[0] += t*(h[1]-h[0])
    return xx,zz,h


def release(fabric,seed,a,ctx,out,key):
    dry = ctx["dry"] & ctx["crystalline"]
    r,z,xy,axis = a["r"],a["z"],a["xy"],ctx["tangent"]
    ids = np.flatnonzero(dry & dry[r])
    links = census(fabric,xy,r,ids)
    i = links[:,0].astype(int)
    t = links[:,1]
    normal = (1.-t[:,None])*axis[i]+t[:,None]*axis[r[i]]
    dip = ((xy[r[i]]-xy[i])*normal).sum(axis=1)/a["length"][i]
    align = dip/np.maximum(np.hypot(*normal.T),1.e-8)
    b = tan(radians(LONG[1]))*links[:,2]
    oriented = (dip>MIN_DIP)&(align>=ALIGN)
    tested = np.flatnonzero(oriented & (b>dip))
    blocks = []
    profiles = {}
    ops = Operators(out/"section.so")
    for begin in range(0,len(tested),4000):
        indices = tested[begin:begin+4000]
        batch = i[indices]
        rays = ops.rays(xy,ctx["tri"],batch,r[batch])
        for k,knots in zip(indices,rays):
            x,z0,sed,n = section(ctx,knots)
            if n<2:
                raise ArithmeticError("dry crossing missing")
            x,z0,sed = shifted(x,z0,sed,t[k])
            beta = degrees(atan(b[k]))
            w = critical(x[:n],z0[:n],dip[k],beta,*LONG[2:],25.,0.)
            if w is None:
                continue
            status = int(w.limit or "E" in w.capped)
            strengths = [resistance(w.volume,w.shear,w.d,p,c)[0] for _,p,c in STRENGTHS]
            blocks.append([k,w.volume,w.shear,w.d,w.p*w.b,w.t,status,*strengths])
            profiles[k] = (x,z0,sed,w)
    # The same output may be observed with different supply. Supply plays
    # no role in crossing location, slope, material or block selection.
    q = a["q"]
    donor = a["donor"][i]
    flow = q[i]>=.008
    supplied = flow & (donor>=0) & (q[donor]>=.008)
    grade = (z[i]-z[r[i]])/a["length"][i]
    blocks = np.array(blocks).reshape(-1,7+len(STRENGTHS))
    bk = blocks[:,0].astype(int)
    def stats(indices):
        ids = np.unique(i[indices])
        return dict(crossings=len(indices),links=weight(a,ids),
            over_008=int(flow[indices].sum()),donor_008=int(supplied[indices].sum()),
            over_03=int((q[i[indices]]>=.03).sum()),
            donor_03=int(np.sum((q[i[indices]]>=.03)&(donor[indices]>=0)&
                                (q[donor[indices]]>=.03))))
    result = dict(seed=seed,hypothesis=key,eligible=weight(a,ids),
        crossed=stats(np.arange(len(i))),aligned=stats(np.flatnonzero(oriented)),
        eligible_rear=stats(tested),daylight=stats(bk),weakplanes={},sections=[])
    for m,(name,phi,cohesion) in enumerate(STRENGTHS):
        failed = blocks[:,7+m]<1.
        result["weakplanes"][name] = dict(raw=stats(bk[failed]),
                            uncensored=stats(bk[failed & (blocks[:,6]==0)]))
    np.savez_compressed(out/f"crossings-{seed}-{key}.npz",intersections=links,
                        grade=grade,dip=dip,align=align,blocks=blocks)
    sel = bk[flow[bk]&(grade[bk]>0.)]
    if len(sel):
        nodes = i[sel]
        W,H,h = solve(q[nodes],a["fast"][nodes],grade[sel])
        width = W*np.sqrt(h/H)
        speed = q[nodes]/(width*h*2./3.)
        for j,k in enumerate(sel):
            x,z0,sed,w = profiles[k]
            tests = profile_test(ops,x,z0,sed,w,speed[j],grade[k],1.)
            donor_i = donor[k]
            row = dict(node=int(i[k]),line=int(links[k,3]),fraction=t[k],
                offset_m=t[k]*a["length"][i[k]],width=width[j],depth=h[j],
                speed=speed[j],slope=grade[k],q=q[i[k]],fast=a["fast"][i[k]],
                donor=int(donor_i),q_in=q[donor_i] if donor_i>=0 else 0.,
                head_sed=sed[0],dip=dip[k],rear_cos=links[k,2],dips_cos=align[k],
                rear_m=w.trace,toe_m=w.t,volume=w.volume,scarp_m=w.p*w.b,
                limit=bool(w.limit or "E" in w.capped),
                fs={name:resistance(w.volume,w.shear,w.d,p,c)[0]
                      for name,p,c in STRENGTHS},**tests)
            result["sections"].append(row)
    print(seed,key,len(links),len(tested),len(blocks),len(sel),flush=True)
    return result


def run(source,out,seed):
    provenance = json.loads((out/f"fabric-{seed}.json").read_text())
    if provenance["engine"]["max_deviation_from_engine"]>1.e-10:
        raise ArithmeticError("unverified lineament reconstruction")
    a = state(source,seed)
    ctx = context(source,seed,a)
    with np.load(out/f"fabric-{seed}.npz",allow_pickle=False) as f:
        for key in TRIALS:
            result = release(f[key],seed,a,ctx,out,key)
            result["input_sha256"] = a["identity"]
            result["maxrss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
            (out/f"crossings-{seed}-{key}.json").write_text(
                json.dumps(result,allow_nan=False,indent=2)+"\n")


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("mapped trace test uses original archived supply")
    for seed in SEEDS if args.seed is None else [args.seed]:
        run(args.source,args.out,seed)
