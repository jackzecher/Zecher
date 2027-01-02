"""Conservative geometry handoff for a piecewise-linear 1-D compact deposit.

The substrate is immutable during storage. No hydraulic, site, seed or
feature data enter retain(). Distances are horizontal metres. A section
is a stack of remaining rock plus the nonnegative transported thickness.
"""
import csv
import numpy as np
from mechanics import after,collapse,splash


def weights(x):
    """Area under each linear hat and its centroid, including end hats."""
    d = np.diff(x)
    area = .5*(np.r_[0.,d]+np.r_[d,0.])
    centroid = (x+np.r_[x[0],x[:-1]]+np.r_[x[1:],x[-1]])/3.
    return area,centroid


def moments(x,h):
    a,c = weights(x)
    return float(a@h),float((a*c)@h)


def interval(x,h,tol):
    """Minimize storage greedily subject to conservation and monotonicity.

    Endpoints preserve contacts with neighboring intervals. Two interior
    hat coefficients solve the area and horizontal first moment. Reject
    proposals outside local bounds. Subdivide by sample index on failure.
    """
    if len(x)<=4:
        return x,h
    if np.all(h==h[0]):
        return x[[0,-1]],h[[0,-1]]
    length = x[-1]-x[0]
    u = (x-x[0])/length
    loc = np.array([0,len(x)//3,2*len(x)//3,len(x)-1])
    v = u[loc]
    a,c = weights(v)
    M,F = moments(u,h)
    # The two unknowns are the areas of the inner linear hats.
    z = h[loc].copy()
    M -= a[0]*h[0]+a[-1]*h[-1]
    F -= a[0]*h[0]*c[0]+a[-1]*h[-1]*c[-1]
    if c[2]-c[1]>1.e-13 and min(a[1],a[2])>1.e-13:
        m2 = (F-c[1]*M)/(c[2]-c[1])
        z[1],z[2] = (M-m2)/a[1],m2/a[2]
        # Preserve monotone order and wet support, with no negative depth.
        if (np.all(np.diff(z)*np.sign(h[-1]-h[0])>=0.) and h[-1]!=h[0]
                and min(z[1:3])>0. and np.max(abs(np.interp(u,v,z)-h))<=tol):
            return x[loc],z
    k = len(x)//2
    xa,ha = interval(x[:k+1],h[:k+1],tol)
    xb,hb = interval(x[k:],h[k:],tol)
    return np.r_[xa[:-1],xb],np.r_[ha[:-1],hb]


def retain(x,h,rock_knots,tol):
    """Keep mandatory rock contacts, newly exposed edges, and local extrema."""
    if (len(x)<2 or h.shape!=x.shape or not (np.isfinite(x).all() and
            np.isfinite(h).all()) or min(h)<0. or min(np.diff(x))<=0. or tol<0.):
        raise ValueError("invalid mass, coordinates or tolerance")
    ids = np.searchsorted(x,rock_knots)
    if np.any(ids>=len(x)) or np.any(x[ids]!=rock_knots):
        raise ValueError("missing a mandatory basal contact")
    # Wet and dry neighbors survive as a pair. Also hold any interior
    # extremum, including both ends of a plateau between rising slopes.
    ix = np.flatnonzero(np.diff(h>0.))
    sign = np.sign(np.diff(h))
    turn = 1+np.flatnonzero(np.diff(sign))
    key = np.unique(np.r_[0,ids,ix,ix+1,turn,len(x)-1])
    pieces = [interval(x[i:j+1],h[i:j+1],tol) for i,j in zip(key,key[1:])]
    xx = np.concatenate([p[0][:-1] for p in pieces]+[x[-1:]])
    hh = np.concatenate([p[1][:-1] for p in pieces]+[h[-1:]])
    y = np.interp(x,xx,hh)
    residual = np.abs(np.array(moments(x,y-h)))
    ref = np.array(moments(x,h))
    if (np.any((h>0.)!=(y>0.)) or min(hh)<0. or
        np.any(residual>2.e-11*np.maximum(ref,1.)) or np.max(abs(h-y))>tol+1.e-10):
        raise ArithmeticError("support, vertical bound, mass or first moment changed")
    return xx,hh


def potential(x,rock,h):
    """Potential over unit width, divided by the unit weight, m³."""
    # Integral of two linears by Simpson quadrature, additive over knots.
    y = rock+.5*h
    mid = (h[:-1]+h[1:])*(y[:-1]+y[1:])
    return float(np.dot(np.diff(x),h[:-1]*y[:-1]+mid+h[1:]*y[1:])/6.)


def measure(data,out,seed):
    from probe import records
    from study import MU
    for q,x,z,h,w,ops in records(data,out,seed):
        if not q.get("rows"):
            continue
        xx,surf,ledger = collapse(ops,x,z,h,w,.25,MU)
        xb,zb = after(x,z,w)
        rock = np.interp(xx,xb,zb)
        mobile = surf-rock
        floor = np.unique(np.r_[xb[xb<xx[-1]],xx[-1]])
        native = np.unique(np.r_[x[x<xx[-1]],xx[-1]])
        pre = moments(xx,mobile)
        energy = potential(xx,rock,mobile)
        fixed = dict(seed=seed,node=q["node"],geometry=q["geometry"],
                     censor=int(q["censored"] or q["limit"]),n_full=len(xx),
                     released=w.volume,deposit=pre[0],moment=pre[1],potential=energy)
        shots = {}
        for mode in ["native","shear","50mm","10mm","1mm"]:
            if mode in ("native","shear"):
                xe = native if mode=="native" else floor
                he = np.interp(xe,xx,mobile)
            else:
                xe,he = retain(xx,mobile,floor,int(mode[:-2])*.001)
            base = np.interp(xe,xb,zb)
            mass,first = moments(xe,he)
            # Include unintended change in substrate. Exact on union
            # because all output knots are present in the original mesh.
            bed_shift = np.interp(xx,xe,base)-rock
            err = np.interp(xx,xe,he)-mobile
            top = base+he
            extent = float(np.max(abs(err+bed_shift)))
            for label,pitch in [("flat",0.),("pitch",q["slope_in"])]:
                ref = splash(xx,surf,q["speed"],pitch)
                obs = splash(xe,top,q["speed"],pitch)
                shots[label] = None if ref is None else ref[1]
                shots[label+"_change"] = None if ref is None or obs is None else obs[1]-ref[1]
                shots[label+"_state_changed"] = int((ref is None)!=(obs is None))
            yield dict(**fixed,storage=mode,n_stored=len(xe),dz_m=extent,
                       delta_rock_m2=moments(xx,bed_shift)[0],
                       delta_mass_m2=mass-pre[0],delta_moment_m3=first-pre[1],
                       delta_energy_m3=potential(xe,base,he)-energy,
                       support_swaps=int(np.count_nonzero(((err+mobile)>0.)!=(mobile>0.))),
                       **shots)


def run(data,out):
    from census import SEEDS
    for seed in SEEDS:
        rows = list(measure(data,out,seed))
        with (out/f"archive-{seed}.csv").open("w",newline="") as f:
            w = csv.DictWriter(f,list(rows[0]),lineterminator="\n")
            w.writeheader()
            for row in rows:
                w.writerow({k:f"{v:.9g}" if isinstance(v,float) else v for k,v in row.items()})
        print(seed,len(rows),flush=True)


if __name__=="__main__":
    from census import options
    args = options()
    if args.supply or args.seed:
        raise ValueError("both development seeds using the archived supply")
    run(args.source,args.out)
