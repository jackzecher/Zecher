"""Census of archived G13 land links and exact first contact on routed sections.

No shape edits, station selection or viewer dependence. Q in archives is in
m³/yr. A directed link and its upstream donor can have different Q.
"""
import argparse
import hashlib
import json
import resource
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from connected.sections import solve

YEAR = 3.156e7
G = 9.80665
SEEDS = (281115, 321492)
DEFAULT_DATA = ROOT / "release"
DEFAULT_OUT = ROOT / "runs" / "g14-escarpment"


def state(source, seed, alternative=None):
    with np.load(source / str(seed) / "stage6.npz", allow_pickle=False) as f:
        if f["seed"] != seed or f["t"] != 0 or f["pitch"] != 20:
            raise ValueError("need final 20 m G13 development archive")
        z, r, area, ocean = f["f_bed"], f["l_rec"], f["area"], f["l_ocean"].astype(bool)
        all_q, fast, mode = f["l_Q"] / YEAR, f["l_Qfast"] / YEAR, f["l_mode"]
        xy, length, order = f["xy"], f["l_len"], f["l_ord"]
        instant = f["l_run"] * area / YEAR
        instant[ocean] = 0
        # G13 final routing treats traces no thicker than 5 m as ice free.
        H = f["l_H"]
        ice = np.where(H > 5., H, 0.)
        water = np.maximum.reduce([f["l_w"], z + ice, np.where(ocean, 0., z)])
    q = all_q
    with (source / str(seed) / "stage6.npz").open("rb") as stream:
        identity = hashlib.file_digest(stream,"sha256").hexdigest()
    local = instant
    if alternative is not None:
        with np.load(alternative / f"{seed}-new.npz", allow_pickle=False) as f:
            q = f["Q"] / YEAR
            if "input_sha256" in f and str(f["input_sha256"]) != identity:
                raise ValueError("alternative belongs to a different terrain")
            if "Qfast" in f:
                fast = f["Qfast"] / YEAR
            local = ((f["fast"]+f["returns"])/YEAR if
                     "fast" in f and "returns" in f else None)
    if q.shape != area.shape or not np.isfinite(q).all() or (q < 0).any():
        raise ValueError("invalid supply")
    # Check the graph independently of stored Q using all original local terms.
    n = z.size
    pos = np.empty_like(r)
    pos[order] = np.arange(n)
    links = np.flatnonzero(~ocean)
    if (pos[r[links]] >= pos[links]).any() or (r[ocean] != np.flatnonzero(ocean)).any():
        raise ValueError("unsupported receiver graph")
    err = np.max(abs(all_q - instant - np.bincount(
        r[links], all_q[links], minlength=n)))
    if err > 1e-8:
        raise ValueError(f"archived discharge residual {err}")
    model_err = None
    if local is not None:
        model_err = float(np.max(abs(q-local-np.bincount(r[links],q[links],minlength=n))))
        if not np.isfinite(model_err) or model_err>1.e-8:
            raise ValueError(f"surface discharge residual {model_err}")
    if np.max(np.abs(np.linalg.norm(xy[r[links]]-xy[links], axis=1)-length[links])) > 1e-6:
        raise ValueError("link mismatch")
    # Largest incident upstream flux, deterministic tie break by node index.
    donor = np.full(n, -1, dtype=np.int32)
    ranked = links[np.lexsort((links, q[links]))]
    # No repeated scatter destinations for the final assignment.
    towards, first = np.unique(r[ranked[::-1]], return_index=True)
    donor[towards] = ranked[::-1][first]
    return dict(z=z, q=q, r=r, donor=donor, length=length, area=area, xy=xy,
                land=(~ocean) & (mode == 0), ocean=ocean, mode=mode,
                fast=fast, water=water, ice=ice, order=order,
                sup_error=float(err), local_error=model_err, identity=identity,
                archive=alternative is None)


def launch(a, ids):
    """Nominal donor speed from G13 parabolic Manning closure, plus sensitivity.

    Do not infer a launch speed for a standing, non-ascending or ice-covered
    approach. Nominal velocity along the approach treated as horizontal is
    favorable. The tangent case retains its downward component.
    """
    j = a["donor"][ids]
    z, q, fast = a["z"], a["q"], a["fast"]
    slope = (z[j] - z[ids]) / a["length"][j]
    ok = ((j >= 0) & a["land"][j] & a["land"][ids] & (slope > 0)
          & (a["water"][j] <= z[j]+1.e-6) & (a["water"][ids] <= z[ids]+1.e-6)
          & (q[j] > 0) & (fast[j] >= 0) & (fast[j] <= q[j]+1.e-10))
    speed = np.zeros(ids.size)
    depth = speed.copy()
    width = speed.copy()
    fr = speed.copy()
    jv = j[ok]
    W, H, h = solve(q[jv], np.minimum(q[jv], fast[jv]), slope[ok])
    w = W * np.sqrt(h / H)
    depth[ok], width[ok] = h, w
    speed[ok] = q[jv] / (2*w*h/3)
    fr[ok] = speed[ok] / np.sqrt(G*2*h/3)
    # Hager scaling in Lamb & Dietrich (2009), Eq. 6. Not a discharge check.
    factor = np.ones(ids.size)
    k = ok & (fr > 1.)
    factor[k] += .4 / fr[k]**2
    k = ok & ~k
    factor[k] = 1.4/fr[k]**(2./3.)
    return dict(valid=ok, q_in=np.where(j >= 0, q[j], 0.),
                fast_in=np.where(j >= 0, fast[j], 0.),
                donor=j, slope_in=np.where(ok, slope, 0.), U=speed,
                width=width, depth=depth, Fr=fr, U_brink=speed*factor)


def contacts(a, ids, speed, pitch):
    """First crossing of a downward jet with a continuous piecewise-linear chain.

    Downward loss D, range x, pitch tangent p and horizontal velocity Ux.
    Separation = D(x) - p*x - g*x²/(2*Ux²). On each linear segment this
    concave quadratic is positive until its last root. End when the bed wins.
    Report which contacts occur on the first segment. Later ones follow the chain.
    """
    z, water, length, r = a["z"], a["water"], a["length"], a["r"]
    z0 = z[ids]
    c = G * (1.+pitch*pitch) / (2.*np.where(speed > 0, speed, 1.)**2)
    out = np.zeros(ids.size)
    dist = out.copy()
    complete = np.zeros(ids.size, bool)
    first = complete.copy()
    ix = np.flatnonzero(speed > 0)
    j, x = ids[ix], np.zeros(ix.size)
    for step in range(100):
        if not ix.size:
            break
        k = r[j]
        dx = length[j]
        xx = x + dx
        s = (water[j] - water[k])/dx
        g0 = z0[ix] - water[j] - x * (pitch[ix] + c[ix]*x)
        rate = s - pitch[ix] - 2.*c[ix]*x
        g1 = g0 + dx*(rate-c[ix]*dx)
        hit = g1 <= 0
        h = ix[hit]
        # Quadratic in distance from current link, larger root.
        t = (rate[hit]+np.sqrt(np.maximum(0.,rate[hit]**2 +
                 4.*c[h]*np.maximum(0.,g0[hit]))))/(2.*c[h])
        if ((t > dx[hit]+1e-6) | (t < -1e-6)).any():
            raise ArithmeticError("contact outside segment")
        dist[h] = x[hit]+t
        out[h] = dist[h]*(pitch[h]+c[h]*dist[h])
        complete[h] = True
        first[h] = step == 0
        keep = ~hit & a["land"][k] & (water[k] <= z[k]+1.e-6)
        j, x, ix = k[keep], xx[keep], ix[keep]
    return out, dist, complete, first


def clearance(a, ids, target=30., limit=1000.):
    """Minimum horizontal speed for target clearance, chain length <= limit.

    On linear segments x²/D(x) is convex where loss D>0. Its maximum lies
    at a knot or the crossing, so a finite raster step is unnecessary.
    """
    z, w, length, r = a["z"], a["water"], a["length"], a["r"]
    z0 = z[ids]
    required = np.full(ids.size, np.inf)
    at40 = np.full(ids.size, np.nan)
    ix = np.flatnonzero(a["land"][ids] & (w[ids] <= z0+1.e-6))
    j, x = ids[ix], np.zeros(ix.size)
    bound = x.copy()
    for _ in range(300):
        if not ix.size:
            break
        k = r[j]
        xx = x + length[j]
        d0, d1 = z0[ix]-w[j], z0[ix]-w[k]
        cross40 = (x < 40.) & (xx >= 40.)
        at40[ix[cross40]] = (d0+(d1-d0)*(40.-x)/length[j])[cross40]
        reached = (d1 >= target) & (d0 < target)
        part = np.divide(target-d0, d1-d0, out=np.ones(ix.size), where=reached)
        lastx = x+part*length[j]
        lastd = np.where(reached, target, d1)
        b = np.divide(.5*G*lastx**2, lastd, out=np.full(ix.size,np.inf), where=lastd>0)
        bound = np.maximum(bound, b)
        hit = reached & (lastx <= limit)
        required[ix[hit]] = np.minimum(required[ix[hit]], np.sqrt(bound[hit]))
        keep = a["land"][k] & (w[k] <= z[k]+1.e-6) & (xx < limit)
        keep &= ((xx < 40.) | (~reached & (d1 > 0) & ~np.isfinite(required[ix])))
        ix, j, x, bound = ix[keep], k[keep], xx[keep], bound[keep]
    return required, at40


def weight(a, ids):
    x, q = a["length"][ids], a["q"][ids]
    return dict(n=int(ids.size), km=round(x.sum()/1.e3, 6),
                q_km_m3s=round(q@x/1.e3, 8))


def measure(a):
    z, r, q = a["z"], a["r"], a["q"]
    ids = np.flatnonzero(a["land"] & (q >= .008))
    approach = launch(a, ids)
    u, ub, s = approach["U"], approach["U_brink"], approach["slope_in"]
    p = np.zeros_like(u)
    req, d40 = clearance(a, ids)
    h, x, hit, first = contacts(a, ids, u, p)
    ha, xa, hit_a, _ = contacts(a, ids, ub, p)
    ht, xt, hit_t, _ = contacts(a, ids, u, s)
    d = z-z[r]
    metrics = dict(nodes=z.size, archive_balance_m3s=a["sup_error"],
                   surface_balance_m3s=a["local_error"], input_sha256=a["identity"],
                   supply="original" if a["archive"] else "alternative",
                   all_land=weight(a, np.flatnonzero(a["land"])),
                   all_land_30=weight(a, np.flatnonzero(a["land"] & (d >= 30))),
                   cuts={})
    for cut in [.008, .03, .1, 1.]:
        k = q[ids] >= cut
        valid = k & approach["valid"]
        rich = valid & (approach["q_in"] >= cut)
        def weighted(mask):
            return weight(a, ids[k & mask])
        def maximum(y, eligible=valid):
            if not eligible.any():
                return None
            i = np.argmax(np.where(eligible,y,-np.inf))
            return dict(node=int(ids[i]), value=float(y[i]))
        clear = rich & np.isfinite(req)
        mx = maximum(h, rich & hit)
        if mx:
            im = np.searchsorted(ids,mx["node"])
            mx.update({key:float(approach[key][im]) for key in
                       ["q_in","fast_in","slope_in","width","depth","U","Fr"]})
            mx.update(range_m=float(x[im]), first=bool(first[im]),
                      donor=int(approach["donor"][im]))
        metrics["cuts"][str(cut)] = dict(
            total=weighted(k), loss30_1link=weighted(d[ids]>=30.),
            loss30_in40=weighted(d40>=30.), loss40_known=weighted(np.isfinite(d40)),
            S_max=maximum(d[ids]/a["length"][ids], k),
            valid_approach=weighted(valid), donor_at_cut=weighted(rich),
            reaches30_in1km=weighted(clear),
            max_speed_ratio=maximum(u/req, clear),
            min_speed_needed_mps=maximum(-req, clear),
            contact=weighted(rich & hit), first_segment=weighted(rich & first),
            flight30=weighted(rich & hit & (h>=30)),
            favorable_flight30=weighted(valid & hit_a & (ha>=30)),
            nominal_max_m=mx, tangent_max_m=maximum(ht, rich & hit_t),
            favorable_max_m=maximum(ha, valid & hit_a),
            source_weak_max_m=maximum(h, valid & ~rich & hit))
        row = metrics["cuts"][str(cut)]["min_speed_needed_mps"]
        if row is not None:
            row["value"] *= -1
    return metrics, dict(ids=ids, req=req, loss40=d40, flight=h,
                         dist=x, hit=hit, first=first, **approach)


def options():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=DEFAULT_DATA)
    ap.add_argument("--supply", type=Path)
    ap.add_argument("--seed", type=int, choices=SEEDS)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    return args


def main():
    args = options()
    for seed in SEEDS if args.seed is None else [args.seed]:
        a = state(args.source, seed, args.supply)
        metrics, stats = measure(a)
        tag = f"{seed}-{metrics['supply']}"
        (args.out / f"{tag}.json").write_text(
            json.dumps(metrics, indent=2, allow_nan=False)+"\n")
        np.savez_compressed(args.out / f"{tag}.npz", **stats)
        print(tag, metrics["cuts"]["0.03"])
        print("peak MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        del a


if __name__ == "__main__":
    main()
