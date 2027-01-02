"""One-way dry event proposal, isolated from discharge and terrain generation.

initial rock + loose debris -> critical plane strain release -> retained
compact deposit over actual scar. The candidate state is observational
when unsupported. No unresolved section should be propagated to terrain.
"""
from dataclasses import dataclass
import csv
import json
import numpy as np
from archive import moments
from continuous import settle,extent
from mechanics import Block,after,collapse,critical,splash


@dataclass(frozen=True)
class Event:
    x: np.ndarray
    rock: np.ndarray
    deposit: np.ndarray
    rupture: Block
    ledger: dict
    limits: tuple


def release(x,rock,cover,rupture,mu,*,boundary=extent):
    """Move precisely the unstable stock. Retain the floor's contact knots."""
    if (x.ndim!=1 or x.shape!=rock.shape or x.shape!=cover.shape or min(cover)<0.
            or min(np.diff(x))<=0. or x[0]!=0. or x[-1]<rupture.t):
        raise ValueError("invalid section geometry")
    xb,zb = after(x,rock,rupture)
    mobile = np.interp(xb,x,rock+cover)-zb
    if min(mobile)<-1.e-7:
        raise ArithmeticError("rock exceeds surface")
    X,h,ledger = settle(xb,zb,np.maximum(0.,mobile),mu,boundary=boundary)
    base = np.interp(X,xb,zb)
    ledger["rock_loss"] = float(np.trapezoid(np.interp(X,x,rock)-base,X))
    ledger["deposit_gain"] = moments(X,h)[0]-moments(x,cover)[0]
    if max(abs(ledger[k]-rupture.volume) for k in ["rock_loss","deposit_gain"])>1.e-6:
        raise ArithmeticError("rupture, depletion and deposit differ")
    # Boundary flags compare against the unfailed mobile layer.
    xc,hc,_ = settle(x,rock,cover,mu,boundary=boundary)
    common = np.union1d(xc,X)
    changed = abs(np.interp(common,X,h)-np.interp(common,xc,hc))>1.e-7
    z = np.interp(common,X,base+h)
    loose = np.interp(common,X,h)
    reverse = (np.diff(z)>mu*np.diff(common)+1.e-7) & (loose[1:]>1.e-7)
    flags = (("pinched",rupture.limit),("truncated","E" in rupture.capped),
             ("terminal",changed[-1]),("head",h[0]>1.e-7),
             ("reverse",np.any(reverse & (changed[1:]|changed[:-1]))))
    return Event(X,base,h,rupture,ledger,tuple(label for label,active in flags if active))


def advance(x,rock,cover,d,beta,rear,basal,phi,cohesion,mu,n_rock,*,boundary=extent):
    """Return None for an intact state, else a budgeted trial state.

    x in horizontal metres from the upstream end, heights in metres,
    d = apparent dip tangent, beta and phi in degrees, cohesion in Pa,
    rear and basal persistence in metres, mu = deposit friction. n_rock
    counts consecutive knots supporting the proposed geological unit.
    Evaluate only after independently establishing fracture and direction.
    """
    if not isinstance(n_rock,(int,np.integer)) or n_rock<2 or n_rock>len(x):
        raise ValueError("unknown rock continuity")
    if (x.ndim!=1 or x.shape!=rock.shape or x.shape!=cover.shape or x[0]!=0.
            or not np.all(np.isfinite(np.r_[x,rock,cover,d,beta,rear,basal,phi,cohesion,mu]))
            or min(np.diff(x))<=0. or min(cover)<0. or cohesion<0.
            or not 0.<=phi<90. or mu<0.):
        raise ValueError("invalid section or strength")
    w = critical(x[:n_rock],rock[:n_rock],d,beta,rear,basal,phi,cohesion)
    if w is None or w.fs>=1.:
        return None
    return release(x,rock,cover,w,mu,boundary=boundary)


def first(x,z,speed,pitch):
    hit = splash(x,z,speed,pitch)
    return hit[1] if hit else None


def source_sections(data,out,seed):
    from census import state as terrain
    from section_ops import Operators
    from structure import context, orientation
    from study import ALIGN,LONG,MIN_DIP,section
    # Rebuild from the unmodified geometry. Select the same diagnostic
    # population, never read a pre-computed scarp location or bed offset
    # into the mechanical proposal. A comparison row cannot silently vanish.
    cov = json.loads((out/f"traces-{seed}-original.json").read_text())
    rows = [q for q in cov if q["geometry"]==LONG[0] and min(q["q_in"],q["q_out"])>=.008]
    a = terrain(data,seed)
    ctx = context(data,seed,a)
    ops = Operators(out/"section.so")
    orig = np.asarray([q["node"] for q in rows],np.int32)
    _,dip,alignment = orientation(a["xy"],a["r"],ctx["tangent"])
    for i,q,knots in zip(orig,rows,ops.rays(a["xy"],ctx["tri"],orig,a["r"][orig]),strict=True):
        x,z,h,n = section(ctx,knots)
        z = z-z[0]
        if (alignment[i]<ALIGN or dip[i]<=MIN_DIP or abs(x[-1]-q["sight_m"])>1.e-7):
            raise ArithmeticError("registered section lost")
        yield q,x,z,h,float(dip[i]),n,ops,a["identity"]


def compare(data,out,seed):
    from study import LONG,MU
    for q,x,z,h,dip,n,ops,_ in source_sections(data,out,seed):
        state = advance(x,z,h,dip,*LONG[1:],25.,0.,MU,n)
        if state is None:
            raise ArithmeticError("failure not reproduced")
        w = state.rupture
        if max(abs(w.trace-q["rear_m"]),abs(w.t-q["toe_x"]),
               abs(w.volume-q["volume"]),abs(w.fs-q["fs"]["weak"]))>1.e-6:
            raise ArithmeticError("inconsistent rupture")
        surface = state.rock+state.deposit
        flat = first(state.x,surface,q["speed"],0.)
        pitch = first(state.x,surface,q["speed"],q["slope_in"])
        row = dict(seed=seed,node=q["node"],q_in=q["q_in"],fs=q["fs"]["nominal"],
                   volume=w.volume,grid_censored=q["censored"],
                   flags="+".join(state.limits),knots=len(state.x),
                   height=flat,tangent=pitch,**state.ledger)
        xb,zb = after(x,z,w)
        for result in q.get("rows",[]):
            dx = result["dx"]
            y,top,_ = collapse(ops,x,z,h,w,dx,MU)
            wet = top-np.interp(y,xb,zb)
            hit = first(y,top,q["speed"],0.)
            if ((hit is None)!=(result["height"] is None)
                or (hit is not None and abs(hit-result["height"])>1.e-7)):
                raise ArithmeticError("grid result changed")
            # A slope violation on the reconstructed surface can occur
            # even when all original finite-volume tests passed.
            gain = -np.diff(top)-MU*np.diff(y)
            moving = (gain>1.e-7)&(np.maximum(wet[1:],wet[:-1])>1.e-7)
            knots = np.union1d(y,state.x[state.x<y[-1]])
            diff = np.interp(knots,y,top)-np.interp(knots,state.x,surface)
            metric = dict(grid=hit,tangent_grid=result["tangent"],
                          maximum_difference=float(max(abs(diff))),
                          supercritical_m=float(np.sum(np.diff(y)[moving])),
                          excess_m=float(max(gain[moving],default=0.)))
            row.update({k+"_"+str(dx):v for k,v in metric.items()})
        yield row


def table(path,rows):
    with path.open("w",newline="") as f:
        keys = list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(f,keys,lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:f"{v:.8g}" if isinstance(v,float) else v for k,v in row.items()})


if __name__=="__main__":
    from census import SEEDS,options
    from test_continuous import comparisons
    args = options()
    if args.supply or args.seed:
        raise ValueError("both original development terrains required")
    rows = []
    for sid in SEEDS:
        rows.extend(compare(args.source,args.out,sid))
        print(sid,len(rows),flush=True)
    table(args.out/"event.csv",rows)
    checks = [dict(index=i,n60=v[0],n240=v[1],n960=v[2])
              for i,v in enumerate(comparisons())]
    table(args.out/"grid-checks.csv",checks)
