"""Can the two projected failure planes exist over a finite width?

Freeze orientation and intercept once, then challenge them on the native
triangulation. Pressureless lateral joints, dry basal Coulomb resistance.
All rows are conditional diagnostic trials. No mass is moved on the map.
"""
import json
from math import cos, radians, sqrt, tan
import resource
import numpy as np
from scipy.spatial import cKDTree
from census import options, SEEDS, state
from mechanics import GAMMA, resistance, splash
from structure import context

WIDTHS = (2,10,50,100)
DY = (1.,.5,.25)


def section(x,z,safe,b,d,p):
    """Return [area, basal length, rear length, toe x, usable, x of rear].

    Use only the solid connected to the plane intersection. The outer graph
    is linear between TIN intersections. Stop on first daylight on each side.
    """
    x,z = np.asarray(x),np.asarray(z)
    j = np.searchsorted(x,p)
    if j==0 or j==len(x) or b<=d:
        return None
    if x[j]!=p:
        z = np.insert(z,j,np.interp(p,x,z))
        safe = np.insert(safe,j,safe[j] and safe[j-1])
        x = np.insert(x,j,p)
    cut = z + np.minimum(b*x,d*x+(b-d)*p)
    if cut[j]<=1.e-8:
        return None
    hit = np.flatnonzero(cut<=1.e-8)
    idx = np.searchsorted(hit,j)
    if idx==0 or idx==len(hit):
        return None
    i,k = hit[idx-1],hit[idx]
    west = x[i]+(x[i+1]-x[i])*(-cut[i])/(cut[i+1]-cut[i])
    east = x[k-1]+(x[k]-x[k-1])*cut[k-1]/(cut[k-1]-cut[k])
    length = (east-p)*np.hypot(1.,d)
    rear = (p-west)*np.hypot(1.,b)
    volume = np.trapezoid(np.r_[0.,cut[i+1:k],0.],np.r_[west,x[i+1:k],east])
    if min(length,rear,volume)<=0.:
        return None
    return volume,length,rear,east,float(np.all(safe[i:k+1])),west


def profile(points,z,edges,mask,y,b,d,p):
    """Intersect the native TIN with one line in a local dip frame."""
    left,right = edges.T
    y0,y1 = points[left,1],points[right,1]
    cross = ((y0>y)!=(y1>y))
    j,k = left[cross],right[cross]
    f = (y-points[j,1])/(points[k,1]-points[j,1])
    x = points[j,0]+f*(points[k,0]-points[j,0])
    h = z[j]+f*(z[k]-z[j])
    safe = mask[j]&mask[k]
    order = np.argsort(x)
    # Coincident edge intersections identify the same 3D point. Preserve
    # structural eligibility only if all surrounding edges support it.
    x,h,safe = x[order],h[order],safe[order]
    if len(x)<2:
        return None
    distinct = np.r_[True,np.diff(x)>1.e-8]
    valid = np.logical_and.reduceat(safe,np.flatnonzero(distinct))
    return section(x[distinct],h[distinct],valid,b,d,p)


def neighborhood(tree,xy,p,nb,i,long):
    """All edges crossing a 500 m radius disc, given an edge-length bound."""
    use = np.array(tree.query_ball_point(xy[i],500.),int)
    n = np.diff(p)[use]
    starts = np.repeat(use,n)
    ix = np.repeat(p[use]-np.cumsum(n)+n,n)+np.arange(n.sum())
    ends = nb[ix]
    at = np.column_stack([starts,ends])
    at = at[starts<ends]
    if long.size:
        delta = xy[long]-xy[i]
        near = ((delta.min(axis=1)<=360.) & (delta.max(axis=1)>=-360.)).all(axis=1)
        at = np.unique(np.vstack([at,long[near]]),axis=0)
    return at


def stability(area,basal,sides,d,phi,c):
    """Finite strip FS. Return positive lateral resistance margin in Pa."""
    fs,_ = resistance(area,basal,d,phi,c)
    drive = GAMMA*area*d/np.hypot(1.,d)
    return dict(base=fs,side_5kPa=fs+5000.*sides/drive,
                side_50kPa=fs+50000.*sides/drive,
                side_needed_pa=max(0.,(1.-fs)*drive/sides))


def span(rows,dy,d):
    if any(t is None for t in rows):
        return dict(status="no_joint_or_no_daylight")
    vals = np.array(rows)
    v,l,r,t,ok,pos = vals.T
    longest = float(np.max(l))
    deep = float(np.max(r))
    failures = []
    if np.min(ok)<1.:
        failures.append("substrate")
    if longest>300.+1.e-6:
        failures.append("basal")
    if deep>50.+1.e-6:
        failures.append("rear")
    if failures:
        return dict(status="+".join(failures),max_rear_m=deep,max_basal_m=longest)
    mass = np.trapezoid(v,dx=dy)
    basal = np.trapezoid(l,dx=dy)
    sides = v[0]+v[-1]
    return dict(status="daylight",volume_m3=mass,basal_m2=basal,
                edge_m2=sides,nearest_toe_m=float(min(t)),max_basal_m=longest,
                max_rear_m=deep,rear_range_m=np.ptp(pos),
                smooth=stability(mass,basal,sides,d,30.,0.),
                nominal=stability(mass,basal,sides,d,35.,5000.))


def extend(q,tree,ctx,ptr,nb,long):
    i = q["node"]
    xy = ctx["xy"]
    axis = ctx["tangent"][i]
    n = axis/np.linalg.norm(axis)
    e = np.array([-n[1],n[0]])
    k = q["bearing_cos"]
    # Preserve the original section geometry. x is now measured normal
    # to strike, beta is the apparent dip in the diagnostic section.
    d = q["d"]/k
    b = tan(radians(q["beta"]))/k
    p = q["rear_m"]*cos(radians(q["beta"]))*k
    if abs(d-np.linalg.norm(axis))>1.e-7:
        raise ArithmeticError("changed orientation")
    seq,ii = np.unique(neighborhood(tree,xy,ptr,nb,i,long),return_inverse=True)
    edges = ii.reshape(-1,2)
    rock = ctx["rock"][seq]-ctx["rock"][i]
    mask = ctx["dry"][seq]&ctx["crystalline"][seq]
    points = (xy[seq]-xy[i])@np.column_stack([n,e])
    step = min(DY)
    N = int(max(WIDTHS)/step/2)
    rows = [profile(points,rock,edges,mask,j*step,b,d,p) for j in range(-N,N+1)]
    out = {}
    for width in WIDTHS:
        m = int(width/step/2)
        for dy in DY:
            subset = rows[N-m:N+m+1:int(dy/step)]
            out[f"{width}-{dy}"] = span(subset,dy,d)
    # Bare-rock centerline only. Truncate before any sampled toe. Center
    # trajectory keeps incoming azimuth and dip. Width bound is necessary,
    # not sufficient, for a finite-width stream to have free passage.
    vec = xy[i]-xy[q["donor"]]
    inc = min(1.,vec@n/np.linalg.norm(vec))
    for key,f in out.items():
        if f["status"]!="daylight" or inc<=0.:
            continue
        t = f["nearest_toe_m"]
        xx = np.array([0.,p,t])
        zz = -np.minimum(b*xx,d*xx+(b-d)*p)
        hit = splash(xx/inc,zz,q["speed"],q["slope_in"])
        if hit:
            f.update(bare_m=hit[1],width_needed_m=q["width"]/inc+
                     2.*hit[0]*sqrt(1.-inc*inc))
    return dict(node=i,donor=q["donor"],flux=min(q["q_in"],q["q_out"]),
                kin=inc,along_dip=d,widths=out)


def run(data,out,seed):
    rows = json.loads((out/f"traces-{seed}-original.json").read_text())
    a = state(data,seed)
    ctx = context(data,seed,a)
    tree = cKDTree(ctx["xy"])
    with np.load(data/str(seed)/"stage6.npz",allow_pickle=False) as f:
        ptr,nb = f["p"],f["nb"]
    # The survey rectangle needs x in [-100,350] and |y| <= 50 m.
    # Restrict x to those bounds for any accepted rear or base, and
    # supplement each disc with any longer edges touching the survey box.
    long = []
    for begin in range(0,len(a["z"]),50000):
        stop = min(begin+50000,len(a["z"]))
        ii = np.repeat(np.arange(begin,stop),np.diff(ptr[begin:stop+1]))
        jj = nb[ptr[begin]:ptr[stop]]
        v = a["xy"][ii]-a["xy"][jj]
        keep = (np.hypot(*v.T)>140.) & (ii<jj)
        long.append(np.column_stack([ii[keep],jj[keep]]))
    long = np.vstack(long)
    data = [extend(q,tree,ctx,ptr,nb,long) for q in rows if
            q["geometry"]=="long" and min(q["q_in"],q["q_out"])>=.008]
    result = dict(seed=seed,rows=data,
                  peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (out/f"lateral-{seed}.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    print(seed,len(data),result["peak_mib"],flush=True)


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("the finite-width study uses the original archive")
    for seed in SEEDS if args.seed is None else [args.seed]:
        run(args.source,args.out,seed)
