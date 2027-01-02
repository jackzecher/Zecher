"""Post-census runout, azimuth and back-projection challenges.

Kept separate so no chosen supply, friction or view affects failure.
"""
import json
from math import tan, cos, radians, sqrt
import numpy as np
from census import options, SEEDS
from mechanics import Block, after, collapse, splash
from section_ops import Operators
from study import MU, ALIGN


DRY = {str(a):tan(radians(a)) for a in [32,35,37]}
COEFFICIENTS = {"reference":MU,**DRY,"mobile":.18}


def records(data, out, seed, supply="original"):
    """Ranges and block identities must reproduce the exact scan."""
    rows = json.loads((out/f"traces-{seed}-{supply}.json").read_text())
    rows = [q for q in rows if min(q["q_in"],q["q_out"])>=.008]
    with np.load(data/str(seed)/"stage6.npz",allow_pickle=False) as f:
        sed = f["f_sed"]
        rock = f["f_bed"]-sed
        xy,tri,rec = f["xy"],f["tri"],f["l_rec"]
    ops = Operators(out/"section.so")
    starts = np.array([q["node"] for q in rows],dtype=np.int32)
    for q,knots in zip(rows,ops.rays(xy,tri,starts,rec[starts])):
        x,a,b,t = knots
        ok = x<=q["sight_m"]+1.e-8
        def interp(z):
            return ((1.-t)*z[a]+t*z[b])[ok]
        x,z,h = x[ok],interp(rock),interp(sed)
        beta = radians(q["beta"])
        w = Block(tan(beta),q["d"],cos(beta)*q["rear_m"],q["toe_x"],
                  q["volume"],q["rear_m"],q["shear"],0.,
                  q["fs"]["weak"],q["limit"],q["cap"])
        if abs(x[-1]-q["sight_m"])>1.e-7 or abs(z[0]+h[0]-q["level"])>1.e-7:
            raise ArithmeticError("misregistered geometry")
        yield q,x,z-z[0],h,w,ops


def oblique(x,z,q):
    """Incoming-water bearing on a laterally unlimited hypothetical release."""
    k = min(1.,q["turn"])
    if k<=0.:
        return None,None
    # x is distance along the failed profile. The actual streamline travels
    # farther by 1/k to reach the same x, and spans a lateral offset as well.
    # Leave knots in the original coordinates. Dividing almost-coincident
    # toe/mesh points by k can round them to the same floating-point value.
    tangent = q["slope_in"]
    velocity = q["speed"]*sqrt((k*k+tangent*tangent)/(1.+tangent*tangent))
    hit = splash(x,z,velocity,tangent/k)
    if hit is None:
        return None,None
    # Symmetric centered strip wide enough to accommodate both jet margins.
    # The lobe at x=0 is itself wider when intersected obliquely.
    width = q["width"]/k+2.*(hit[0]/k)*sqrt(1.-k*k)
    return hit[1],width


def projection(x,z,knots,speed):
    """Compare a ballistic shot after point-sampling onto original knots."""
    points = knots[knots<=x[-1]]
    if len(points)<2:
        return None
    hit = splash(points,np.interp(points,x,z),speed)
    return hit[1] if hit else None


def accepted(q):
    return not q["limit"] and q["turn"]>=ALIGN and q["head_sed"]<=.02


def compare(data,out,seed):
    rows = []
    for q,x,z,h,w,ops in records(data,out,seed):
        xb,zb = after(x,z,w)
        v = q["speed"]
        b = splash(xb,zb,v)
        if b and abs(b[1]-q["bare"])>1.e-7:
            raise ArithmeticError("bare flight changed")
        row = dict(seed=seed,geometry=q["geometry"],node=q["node"],donor=q["donor"],
                   clean=accepted(q),flux=min(q["q_in"],q["q_out"]),
                   smooth=q["fs"]["smooth"]<1.,nominal=q["fs"]["nominal"]<1.,
                   bare=q["bare"],coarse_bare=projection(xb,zb,x,v),
                   bare_angled=oblique(xb,zb,q)[0],runout={})
        rows.append(row)
        if "rows" not in q:
            continue
        for label,mu in COEFFICIENTS.items():
            xx,zz,m = collapse(ops,x,z,h,w,.25,mu)
            hit = splash(xx,zz,v)
            fine = hit[1] if hit else None
            angle,width = oblique(xx,zz,q)
            valid = hit is not None and not (m["edge_affected"] or
                           m["head_buried"] or m["back_affected"])
            if label=="reference":
                old = q["rows"][-1]["height"]
                if ((fine is None)!=(old is None) or
                    (fine is not None and abs(fine-old)>1.e-7)):
                    raise ArithmeticError("reference flight changed")
            row["runout"][label] = dict(contact=fine,angle=angle,width=width,valid=valid,
                                         sampled=projection(xx,zz,x,v),
                                         talus_m=m["last_affected_m"],
                                         mass_error=m["change_error"])
    (out/f"probe-{seed}.json").write_text(json.dumps(rows,allow_nan=False)+"\n")
    print(seed,len(rows),flush=True)


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("the secondary sensitivity uses original archived supply")
    for seed in SEEDS if args.seed is None else [args.seed]:
        compare(args.source,args.out,seed)
