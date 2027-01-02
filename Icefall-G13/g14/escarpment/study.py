"""Directional gravity release study on two archived development terrains.

For each admissible section, solve physical failure before inspecting supply.
No changes are made to the islands. This is a one-event dry upper bracket.
"""
import json
from math import cos, radians, tan
import resource
import time
import numpy as np
from census import options, state, SEEDS, launch, weight
from mechanics import critical, collapse, splash, after, resistance
from section_ops import Operators
from structure import context, orientation

# Conditional hypotheses, not sampled probabilities or placements.
SHORT = ("short",82.5,10.,10.)
LONG = ("long",82.5,50.,300.)
GEOMETRIES = [SHORT,LONG,("low",80.,50.,300.),("high",85.,50.,300.)]
STRENGTHS = [("weak",25.,0.),("smooth",30.,0.),("nominal",35.,5000.),
             ("bridged",35.,50000.),("corridor",38.,0.),("intact",50.,0.)]
MU = .68
ALIGN = cos(radians(20.))
MIN_DIP = tan(radians(25.))


def section(ctx, knots):
    x, a, b, t = knots
    interp = lambda f: (1.-t)*f[a] + t*f[b]
    # Conservative censoring, stop before a triangle touches a masked
    # vertex. Airborne height at a right-censored end is not an impact.
    dry = ctx["dry"][a] & ctx["dry"][b]
    supported = dry & ctx["crystalline"][a] & ctx["crystalline"][b]
    def end(mask):
        q = np.flatnonzero(~mask)
        return int(q[0]) if q.size else x.size
    i = end(dry)
    return x[:i],interp(ctx["rock"])[:i],interp(ctx["sed"])[:i],end(supported)


def domains(ctx,a):
    xi = ctx["dry"] & ctx["crystalline"]
    possible = xi & xi[a["r"]]
    direction,d,cosine = orientation(ctx["xy"],a["r"],ctx["tangent"])
    _,dm,cm = orientation(ctx["xy"],a["r"],ctx["material"])
    domain = possible & (d>MIN_DIP) & (cosine>=ALIGN)
    material = possible & (dm>MIN_DIP) & (cm>=ALIGN)
    return dict(domain=domain,material=material,possible=possible,
                d=d,dm=dm,cos=cosine,dir=direction)


def jet(x,z,U,p):
    h = splash(x,z,U,p)
    return None if h is None else h[1]


def profile_test(ops,x,z,sed,block,speed,pitch,donor_turn):
    xx,zz = after(x,z,block)
    result = dict(bare=jet(xx,zz,speed,0.),
                  initial=jet(x,z+sed,speed,0.),
                  turn=float(donor_turn))
    if block.t > int(x[-1]):
        result.update(censored=True)
        return result
    # 1, 0.5 and 0.25 m transport cells, exact source and failed geometry.
    rows = []
    for dx in [1.,.5,.25]:
        arc,top,meta = collapse(ops,x,z-z[0],sed,block,dx,MU)
        hit = splash(arc,top,speed)
        tan_hit = splash(arc,top,speed,pitch)
        rows.append(dict(dx=dx,head=top[0],**meta,
                         height=hit[1] if hit else None,
                         range=hit[0] if hit else None,
                         tangent=tan_hit[1] if tan_hit else None))
    ok = all(not (t["edge_affected"] or t["head_buried"] or t["back_affected"])
             and t["height"] is not None for t in rows)
    result.update(censored=not ok,rows=rows)
    return result


def percentile(x):
    if len(x)==0:
        return []
    return [round(float(v),6) for v in np.percentile(x,[0,50,95,100])]


def study(source, seed, out, alternative=None):
    tic = time.monotonic()
    a = state(source,seed,alternative)
    ctx = context(source,seed,a)
    ops = Operators(out/"section.so")
    f = domains(ctx,a)
    ids = np.flatnonzero(f["domain"] | f["material"])
    print(seed,len(ids),"structural candidates",round(time.monotonic()-tic,2),flush=True)
    total = {key:[] for key in [g[0] for g in GEOMETRIES]+["original_frame"]}
    shots = []
    selected = np.flatnonzero(a["land"] & (a["q"]>=.008))
    ref = np.full(len(a["z"]),-1,dtype=np.int32)
    ref[selected] = np.arange(len(selected))
    src = launch(a,selected)
    for start in range(0,len(ids),4000):
        batch = ids[start:start+4000]
        rays = ops.rays(ctx["xy"],ctx["tri"],batch,a["r"][batch])
        for i,knots in zip(batch,rays):
            x,z,sed,n = section(ctx,knots)
            if n<2:
                continue
            for name,beta,rear,base in GEOMETRIES+[("original_frame",*LONG[1:])]:
                m = name=="original_frame"
                if not f["material" if m else "domain"][i]:
                    continue
                d = f["dm" if m else "d"][i]
                w = critical(x[:n],z[:n],d,beta,rear,base,25.,0.)
                if w is None:
                    continue
                status = int("E" in w.capped or w.limit)
                total[name].append((i,w.volume,w.shear,d,w.p*w.b,w.t,
                                    status,int("R" in w.capped),int("B" in w.capped)))
                j = ref[i]
                if j<0 or not src["valid"][j] or m:
                    continue
                donor = src["donor"][j]
                turn = f["dir"][donor]@f["dir"][i]
                tests = profile_test(ops,x,z,sed,w,src["U"][j],
                                     src["slope_in"][j],turn)
                strength = {key:resistance(w.volume,w.shear,d,p,c)[0]
                            for key,p,c in STRENGTHS}
                # Challenge the frozen tangent over the predicted rupture.
                # The integrated grade drift is a diagnostic, not a correction.
                _,left,right,fraction = knots
                vec = ctx["tangent"]
                along = (1.-fraction)*(vec[left]@f["dir"][i]) + fraction*(vec[right]@f["dir"][i])
                check = np.unique(np.r_[x[x<w.t],w.t])
                local_d = np.interp(check,x,along[:x.size])
                bend = np.degrees(np.arctan(local_d)-np.arctan(w.d))
                drift = np.cumsum(.5*np.diff(check)*(local_d[:-1]+local_d[1:]-2.*w.d))
                shots.append(dict(geometry=name,node=int(i),donor=int(donor),
                    xy_m=(ctx["xy"][i]-19200.).tolist(),
                    level=float(z[0]+sed[0]),sight_m=float(x[-1]),
                    plane_drift_m=float(np.max(np.abs(drift))),
                    bend_deg=float(np.max(np.abs(bend))),
                    q_out=a["q"][i],q_in=src["q_in"][j],quick=src["fast_in"][j],
                    speed=src["U"][j],slope_in=src["slope_in"][j],
                    width=src["width"][j],depth=src["depth"][j],
                    head_sed=sed[0],bearing_cos=f["cos"][i],
                    d=w.d,beta=beta,limit=bool(status),cap=w.capped,
                    rear_m=w.trace,toe_x=w.t,volume=w.volume,shear=w.shear,
                    fs=strength,**tests))
    result = dict(seed=seed,input_sha256=a["identity"],
                  supply="original" if alternative is None else "alternative",
                  eligible={},failures={},trajectories={})
    def weights(ids):
        return {"all":weight(a,ids),
                "below_008":weight(a,ids[a["q"][ids]<.008]),
                "above_008":weight(a,ids[a["q"][ids]>=.008]),
                "above_03":weight(a,ids[a["q"][ids]>=.03]),
                "above_10":weight(a,ids[a["q"][ids]>=.1])}
    for key in ["possible","domain","material"]:
        result["eligible"][key] = weights(np.flatnonzero(f[key]))
    tag = f"{seed}-{result['supply']}"
    for name,records in total.items():
        data = np.array(records).reshape(-1,9)
        np.save(out/f"blocks-{tag}-{name}.npy",data)
        nodes = data[:,0].astype(int)
        stab = {}
        for key,p,c in STRENGTHS:
            passed = np.array([resistance(A,L,d,p,c)[0]<1.
                               for A,L,d in data[:,1:4]],dtype=bool)
            active = passed & (data[:,6]==0)
            stab[key] = dict(any=weights(nodes[passed]),
                             uncensored=weights(nodes[active]),
                             exposed=int(np.sum(ctx["sed"][nodes[active]]<=.02)),
                             rear_limit=int(data[active,7].sum()),
                             base_limit=int(data[active,8].sum()),
                             scarp_m=percentile(data[active,4]),
                             volume_m3_per_m=percentile(data[active,1]))
        result["failures"][name] = stab
        if name=="original_frame":
            continue
        for cut in [.008,.03,.1]:
            group = [q for q in shots if q["geometry"]==name and
                     q["q_out"]>=cut and q["q_in"]>=cut]
            for key,p,c in STRENGTHS:
                failed = [q for q in group if q["fs"][key]<1.]
                robust = [q for q in failed if not q["censored"] and not q["limit"]
                          and q["head_sed"]<=.02 and q["turn"]>=ALIGN]
                def extremes(group):
                    vals = [q for q in group if "rows" in q and q["rows"][-1]["height"] is not None]
                    peak = max(vals,key=lambda q:q["rows"][-1]["height"]) if vals else None
                    return dict(n=len(group),resolved=len(vals),
                        largest_bare_m=max((q["bare"] for q in group
                                          if q["bare"] is not None),default=None),
                        largest_m=peak["rows"][-1]["height"] if peak else None,
                        node=peak["node"] if peak else None,
                        largest_tangent_m=max((q["rows"][-1]["tangent"] for q in vals
                                            if q["rows"][-1]["tangent"] is not None),default=None),
                        flight30=sum(q["rows"][-1]["height"]>=30. for q in vals))
                result["trajectories"][f"{name}-{key}-{cut}"] = dict(
                    possible=extremes(failed),screened=extremes(robust))
    (out/f"traces-{tag}.json").write_text(json.dumps(shots,allow_nan=False)+"\n")
    result["maxrss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    result["seconds"] = round(time.monotonic()-tic,3)
    (out/f"study-{tag}.json").write_text(json.dumps(result,allow_nan=False,indent=2)+"\n")
    print(seed, "sliding sections", len(total["long"]),"trajectories",len(shots),
          "MiB",result["maxrss_mib"],"seconds",result["seconds"],flush=True)


if __name__=="__main__":
    args = options()
    for seed in SEEDS if args.seed is None else [args.seed]:
        study(args.source,seed,args.out,args.supply)
