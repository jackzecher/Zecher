"""Post-event material test. Freeze every candidate before reading resistance.

Sample G13 rock at elevation of the proposed shear surface, never a hand-picked
layer or catchment. Dry force balance compares basal support only, no assigned
strength or frequency of discontinuities. This is separate from G13 slides.
"""
import csv
import gc
import json
import resource

import numpy as np
from census import options, SEEDS
from engine.world import Geology
from mechanics import GAMMA
from section_ops import Operators
from structure import Bearings


def weight(d,area,ds,thickness,phi,c):
    """Resistance components relative to driving force, all loads are dry.

    First use constant normal stress along the base, then distribute that
    same resultant in proportion to overburden. Ignore moments, sides and
    support on the rear fracture in both cases.
    """
    if (d <= 0. or area <= 0. or min(ds) <= 0. or min(thickness)<-1.e-7
            or min(phi)<0. or min(c)<0.):
        raise ValueError("nonphysical block state")
    depth = np.maximum(0.,thickness)
    load = np.dot(depth,ds)
    if load <= 0.:
        raise ValueError("vanishing overburden")
    shear = GAMMA*area*d/np.hypot(1.,d)
    cohesive = np.dot(ds,c)/shear
    uniform = np.dot(ds,phi)/(d*ds.sum())
    weighted = np.dot(ds*depth,phi)/(d*load)
    return dict(c=cohesive,total=cohesive+uniform,overburden=cohesive+weighted)


def trapezoid(x):
    """Positive weights for a sorted one-dimensional trapezoidal quadrature."""
    dx = np.diff(x)
    return .5*(np.r_[0.,dx]+np.r_[dx,0.])


def assess(geometry,xy,z,cum,x,b,d,p,t,area,step):
    # Quadrature includes all original knots lying on the sliding plane.
    run = t-p
    L = run*np.hypot(1.,d)
    xi = np.unique(np.r_[np.linspace(p,t,int(np.ceil(L/step))+1),x[(x>p)&(x<t)]])
    ds = trapezoid(xi)*np.hypot(1.,d)
    plane = z[0]-b*p-d*(xi-p)
    thickness = np.interp(xi,x,z)-plane
    normal = xy[1]-xy[0]
    centers = xy[0]+xi[:,None]*normal/np.linalg.norm(normal)
    g = geometry.at(centers)
    _,c,cover = geometry.rock(g,plane,np.interp(xi,x,cum))
    # G13 form.py and land.cpp. Same scalar law evaluated beneath the
    # actual terrain. None of these calculations modifies geology.
    mu = (1.01*np.where(cover,.73,1.06)*g["rms"]/
        (1.+.35*g["damage"]+.35*np.minimum(g["corr"],1.)+.16*g["units"]))
    H = z[0]-plane[-1]
    relief = 1.-np.exp(-H/150.)
    weak = np.tan(np.arctan(.88*mu)-np.arctan(.125))*.8*.68
    result = dict(shear_m=L,drop_m=H,cover_m=ds[cover].sum(),
                  mean_cohesion_kPa=ds@c/L/1000.,mean_mu=ds@mu/L)
    for group,m,h in [("bulk",mu,c),("height",(.68+.32*relief)*mu,(.15+.85*relief)*c),
                      ("lower",weak,.15*c)]:
        calc = weight(d,area,ds,thickness,m,h)
        result.update({group+"_"+k:v for k,v in calc.items()})
    return result


def scan(data,out,seed):
    tracks = json.loads((out/f"traces-{seed}-original.json").read_text())
    rows = [q for q in tracks if min(q["q_in"],q["q_out"])>=.008
            and q["geometry"]=="long"]
    # Fine rock fields use a separate stream. Allocate after temporary
    # tectonic arrays and fault surfaces have been released.
    geo = Bearings(seed)
    geo.faults = []
    geo.noise = None
    gc.collect()
    Geology.fine(geo,np.random.default_rng([seed,8]))
    with np.load(data/str(seed)/"stage6.npz",allow_pickle=False) as f:
        z = f["f_bed"]-f["f_sed"]
        xy,tri,r,cum = f["xy"],f["tri"],f["l_rec"],f["f_cum"]
    src = np.array([q["node"] for q in rows])
    ops = Operators(out/"section.so")
    result = []
    for q,(x,a,c,k) in zip(rows,ops.rays(xy,tri,src,r[src])):
        i = q["node"]
        p = q["rear_m"]*np.cos(np.deg2rad(q["beta"]))
        b = np.tan(np.deg2rad(q["beta"]))
        d = q["d"]
        t = q["toe_x"]
        def sample(v):
            return (1.-k)*v[a]+k*v[c]
        bed = sample(z)
        # Check geometry against the independently collected failure.
        xx = np.unique(np.r_[x[x<t],p,t])
        area = np.trapezoid(np.interp(xx,x,bed)-bed[0]+np.minimum(xx*b,xx*d+p*(b-d)),xx)
        if abs(area-q["volume"])>1.e-5:
            raise ArithmeticError("changing the material altered failure geometry")
        levels = [assess(geo,xy[[i,r[i]]],bed,sample(cum),x,b,d,p,t,area,h)
                  for h in (1.,.5,.25)]
        metrics = levels[-1]
        ranges = {k+"_range":np.ptp([v[k] for v in levels])
                  for k in metrics if k.endswith(("_total","_overburden"))}
        result.append(dict(seed=seed,node=i,flux=min(q["q_in"],q["q_out"]),
                       limit=int(q["limit"]),censored=int(q["censored"]),
                       mean_stress_kPa=GAMMA*area/np.hypot(1.,d)/q["shear"]/1000.,
                       **metrics,**ranges))
    print(seed,len(result),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
          flush=True)
    return result


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("basal shear exercise uses original archive")
    for seed in SEEDS if args.seed is None else [args.seed]:
        result = scan(args.source,args.out,seed)
        with (args.out/f"material-{seed}.csv").open("w",newline="") as f:
            w = csv.DictWriter(f,list(result[0]),lineterminator="\n")
            w.writeheader()
            for row in result:
                w.writerow({k:f"{v:.8g}" if isinstance(v,float) else v
                            for k,v in row.items()})
