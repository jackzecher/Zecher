"""Frozen-geometry sensitivity of the existing G13 debris-flow operator.

Replays the actual C++ kernel on a copy. No changes to G13. This isolated
operator test never evolves a second island or deposits the outgoing stock.
"""
import ctypes as ct
import json
import resource
import numpy as np
from census import state, weight, options, SEEDS
from section_ops import ptr


def tested(lib, a, ua, sed, k, dt, exponent):
    z0, r, q = a["z"],a["r"],a["q"]
    z, s, pending, cut = z0.copy(),sed.copy(),np.zeros_like(q),np.zeros_like(q)
    area = a["area"]
    ocean = a["ocean"].astype("u1")
    reported = 0.
    for _ in range(int(400./dt)):
        reported += lib.chutes(len(r),ptr(r),ptr(a["length"]),ptr(a["order"]),
                    ptr(area),ptr(ua),ptr(ocean),ptr(a["mode"]),ptr(k),
                    dt,ptr(z),ptr(s),ptr(pending),ptr(cut),6.e4,1.e5,exponent)
    removed = float((z0-z)@area)
    err = float(max(abs(removed-pending.sum()),abs(removed-reported),
                    abs(removed-cut@area))/max(1.,removed))
    if (np.min(cut)<-1.e-6 or np.min(s)<-1.e-6
        or np.max(abs(z0-z-cut))>1.e-6 or err>1.e-8):
        raise ArithmeticError("failed bed or volume balance")
    d0 = z0-z0[r]
    d1 = z-z[r]
    control = dict(released_m3=removed, pending_m3=float(pending.sum()),
                   balance_relative=err, cohorts={})
    for label, selection in [
        ("all",np.ones(len(q),bool)),
        ("very_little",q<.008), ("search",q>=.03), ("higher",q>=.1)]:
        # Conditional attribution of incision to indices in the pre-run
        # group. Use positive incision at origin and signed link-drop change.
        k0 = a["land"] & selection
        e = k0 & (d0/a["length"]>=.5)
        if not e.any():
            continue
        rock = np.maximum(0.,cut[e]-sed[e])
        control["cohorts"][label] = dict(
            steep=weight(a,np.flatnonzero(e)),
            active=weight(a,np.flatnonzero(e & (cut>1.e-6))),
            p50_p95_max_cut_m=np.percentile(cut[e],[50,95,100]).tolist(),
            p50_p95_max_rock_cut_m=np.percentile(rock,[50,95,100]).tolist(),
            median_ua_km2=float(np.median(ua[e])*1.e-6),
            p05_p50_p95_loss_reduction_m=np.percentile((d0-d1)[e],[5,50,95]).tolist(),
            decline_share=float(np.mean((d1<d0-1.e-6)[e])),
            before30=int(np.sum(k0 & (d0>=30.))),
            after30=int(np.sum(k0 & (d1>=30.))))
    return control


def compare(data, seed, out):
    a = state(data,seed)
    lib = ct.CDLL(str((out/"control.so").resolve()))
    v,d,i = ct.c_void_p,ct.c_double,ct.c_int
    lib.chutes.argtypes = [i]+[v]*8+[d]+[v]*4+[d]*3
    lib.chutes.restype = d
    lib.sample.argtypes = [i,v,i,d,v,v]
    lib.sample.restype = None
    lib.accum.argtypes = [i,v,v,v,v]
    lib.accum.restype = None
    n = a["r"].size
    if any(a[name].dtype!=np.int32 for name in ["r","order"]):
        raise ValueError("archive integer ABI mismatch")
    ua = np.empty(n)
    area = a["area"]*(~a["ocean"])
    lib.accum(n,ptr(a["r"]),ptr(a["order"]),ptr(area),ptr(ua))
    with np.load(data/str(seed)/"stage6.npz",allow_pickle=False) as f:
        sed,K,R = f["f_sed"],f["l_K"],np.ascontiguousarray(f["R"],np.float64)
    if (R.ndim!=2 or R.shape[1]!=R.shape[0] or sed.dtype!=np.float64 or
        any(a[name].dtype!=np.float64 for name in ["xy","length","area","z"])
        or a["mode"].dtype!=np.uint8):
        raise ValueError("archive ABI mismatch")
    # Last stored K, present-surface vegetation at zero sea level and
    # present climate. Do not interpret as the state at the preceding t0.
    rain = np.empty(n)
    lib.sample(n,ptr(a["xy"]),len(R),38400./len(R),ptr(R),ptr(rain))
    veg = 1./(1.+np.exp(np.clip((a["z"]-960.)/70.,-40,40))) * np.clip(rain/1.2,0.,1.)
    low = 1./(1.+np.exp(np.clip((a["z"]-1560.)/90.,-40,40)))
    veg = np.maximum(veg,.6*low*np.clip(rain/1.2,0.,1.))
    k = 1.6e-3*np.minimum(K,5.)*(1.-.6*veg)
    control = tested(lib,a,ua,sed,0.*k,400.,1.)
    if control["released_m3"]!=0.:
        raise AssertionError("zero erodibility still causes erosion")
    results = {f"{power}-{dt}":tested(lib,a,ua,sed,k,float(dt),power)
               for power in [1.,.15] for dt in [400,200,100]}
    results["disabled"] = control["released_m3"]
    results["maxrss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (out/f"erosion-{seed}.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")
    print(seed,results["1.0-400"]["cohorts"]["search"],flush=True)


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("chutes has no discharge argument")
    for seed in SEEDS if args.seed is None else [args.seed]:
        compare(args.source,seed,args.out)
