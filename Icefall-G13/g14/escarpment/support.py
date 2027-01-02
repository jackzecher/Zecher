"""Use the archived G13 synthetic-year model to audit the incoming donors.

The source history is conditional on imposed weather and the archived G13
water system. No alternate aquifer discharge enters these simulations.
"""
from copy import deepcopy
import json
import os
import resource
from unittest.mock import patch

import numpy as np
from census import options, SEEDS, DEFAULT_OUT

# The engine resolves an absolute library path in preference to its own.
os.environ.setdefault("LANDSO", str((DEFAULT_OUT/"control.so").resolve()))
from validation import hydrograph as hydro


def longest(q, threshold):
    dry = np.r_[True,q<threshold,True]
    i = np.flatnonzero(dry)
    return int(np.max(np.diff(i))-1)


def route_summary(a, target):
    marked = np.zeros(a.n, bool)
    marked[target] = True
    dest, _ = hydro.condense(a.o,a.r,a.last["ocean"],marked,np.zeros(a.n))
    mask = dest>=0
    if abs(a.area[mask].sum()-a.up[target]) > 1.e-5:
        raise ArithmeticError("incomplete donor catchment")
    j = np.flatnonzero(mask)
    count = np.bincount(a.r[j[j!=target]],minlength=a.n)
    junctions = int(np.sum(count>1))
    # Longest source-to-gauge path in the full surface graph.
    _, dist = hydro.condense(a.o,a.r,a.last["ocean"],marked,a.last["len"])
    current = int(j[np.argmax(dist[j])])
    path = [current]
    while current != target:
        current = int(a.r[current])
        path.append(current)
    return dict(donor_nodes=int(len(j)),confluences=junctions,
                longest_length_m=float(a.last["len"][path[:-1]].sum()),
                longest_path=path)


def synthesize(data, seed, out):
    tracks = json.loads((out/f"traces-{seed}-original.json").read_text())
    native = json.loads((out/f"{seed}-original.json").read_text())
    candidates = {row["donor"] for row in tracks if row["q_in"]>=.008}
    observed = set()
    for key in ["engine","cumulative"]:
        lines = json.loads((out/f"crossings-{seed}-{key}.json").read_text())
        observed.update(q["donor"] for q in lines["sections"] if q["q_in"]>=.008)
    candidates.update(observed)
    for cut in [".008",".03",".1","1"]:
        v = native["cuts"][str(float(cut))]["nominal_max_m"]
        if v:
            candidates.add(v["donor"])
    stations = sorted(candidates)
    a = hydro.read(data/str(seed)/"stage6.npz")
    if not np.all(a.q[stations]>=.008):
        raise ArithmeticError("gage not in native river support")
    # Inject gauge IDs only. Use the original graph, routing, budgets and
    # source closures. Keep the three baseline controls and re-run their
    # daily flows independently below without the requested gauge list.
    gauges = [dict(site=str(i),node=i) for i in stations]
    with patch.object(hydro, "candidates", return_value=list(gauges)):
        graph = hydro.build(a,None)
    groups = hydro.units(a,graph)
    rain, temp, pet = hydro.weather()
    forcing = (rain,temp,pet)
    state = hydro.initial(graph,groups)
    warm = hydro.simulate(graph,groups,state,forcing)
    normal = hydro.simulate(graph,groups,deepcopy(state),forcing)
    none = hydro.simulate(graph,groups,deepcopy(state),(rain*0,temp,pet))
    dry = hydro.simulate(graph,groups,hydro.initial(graph,groups,empty=True),
                         (rain*0,temp,pet))
    if np.any(dry.out):
        raise ArithmeticError("empty experiment produced water")
    lake_area = hydro.collect(graph,graph.lakearea)
    lake_dead = hydro.collect(graph,graph.dead)
    lake_out = np.where(graph.lakearea>0,normal.out.sum(1),0.)
    # Only count a lake outlet when it is the first lake upstream of the
    # gauge on that path. Nested lake outlets would double charge delivery.
    incoming = np.zeros(graph.n)
    for k in range(graph.n):
        if graph.lakearea[k] > 0:
            incoming[k] = lake_out[k]
        if graph.down[k]>=0:
            incoming[graph.down[k]] += incoming[k]
    ledger = {}
    coarse = {}
    station_metrics = {}
    for i in stations:
        j = graph.index[i]
        Q = normal.q[j]
        v = hydro.summary(a,graph,normal,j)
        v.update(native_m3s=float(a.q[i]),basin_km2=float(a.up[i]*1.e-6),
                 main_lake_area_m2=float(lake_area[j]),lake_dead_m3=float(lake_dead[j]),
                 first_upstream_lake_release_m3=float(incoming[j]),
                 continuous_days_ge003=longest(Q,.03),continuous_days_ge01=longest(Q,.1),
                 days_ge01=int(np.sum(Q>=.1)),
                 shutoff_mean_m3s=float(none.q[j].mean()),
                 shutoff_last_week_m3s=float(none.q[j][-7:].mean()))
        station_metrics[str(i)] = v
        coarse[i] = Q.copy()
    for name,exp in [("warm",warm),("normal",normal),("shutoff",none),("empty",dry)]:
        ledger[name] = dict(max_error_m3=exp.max_error_m3,max_relative=exp.max_relative,
                            max_lake_error_m3=exp.max_lake_error_m3)
    other = hydro.build(a,None,include_screens=False)
    u = hydro.units(a,other)
    s = hydro.initial(other,u)
    hydro.simulate(other,u,s,forcing)
    alt = hydro.simulate(other,u,s,forcing)
    err = max(float(np.max(abs(alt.q[other.index[v["node"]]]-normal.q[
            graph.index[v["node"]]]))) for v in other.picks)
    if err>1.e-10:
        raise ArithmeticError("observer dependence")
    del alt,other,u,s,normal,warm,none,dry,state,groups
    fine = hydro.units(a,graph,res=2)
    f = hydro.initial(graph,fine)
    hydro.simulate(graph,fine,f,forcing)
    trial = hydro.simulate(graph,fine,f,forcing)
    for i in stations:
        Q = trial.q[graph.index[i]]
        station_metrics[str(i)]["daily_grouping_delta_m3s"] = float(np.max(abs(Q-coarse[i])))
        station_metrics[str(i)]["below003_days_change"] = int(np.sum(Q<.03)-np.sum(coarse[i]<.03))
    del fine,f,trial
    # Paths for every donor that either supplies the original search or
    # could be mistaken for a 30 m flight in any conditional experiment.
    selected = {row["donor"] for row in tracks if row["q_in"]>=.008 and (
        row["q_in"]>=.03 or (row["bare"] or 0)>=30 or any(
            (r["height"] or 0)>=30 for r in row.get("rows",[])))}
    selected.update(observed)
    selected.add(native["cuts"]["0.03"]["nominal_max_m"]["donor"])
    for i in sorted(selected):
        station_metrics[str(i)].update(route_summary(a,i))
    # Keep the low-flow donors even when the synthetic daily model has no
    # station. Creating a station below 0.008 m³/s changes the fixed graph.
    unmodeled = {q["donor"] for q in tracks if q["q_in"]<.008 and (
        (q["bare"] or 0)>=30 or any((r["height"] or 0)>=30 for r in q.get("rows",[])))}
    low = {}
    for i in sorted(unmodeled):
        mask,_ = hydro.condense(a.o,a.r,a.last["ocean"],np.arange(a.n)==i,
                                np.zeros(a.n))
        use = mask>=0
        runoff = float(a.last["run"][use]@a.area[use])
        if abs(runoff-a.last["Q"][i])>1.e-5:
            raise ArithmeticError("unrepresented donor supply mismatch")
        low[str(i)] = dict(**route_summary(a,i),
                           native_m3s=float(a.q[i]),basin_km2=float(a.up[i]*1.e-6),
                           native_runoff_m3yr=runoff,groundwater_m3=float(
                                a.f_gw[use]@a.area[use]),
                           lake_nodes=int(a.lake[use].sum()))
    result = dict(seed=seed, source="G13 synthetic forcing only",mean_flow_count=len(stations),
                  no_daily_gauge=low,
                  weather_seed=hydro.WEATHER_SEED,ledger=ledger,observer_error_m3s=err,
                  stations=station_metrics,
                  peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (out/f"supply-{seed}.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    print(seed,len(stations),result["peak_mib"],err,flush=True)


if __name__=="__main__":
    args = options()
    if args.supply:
        raise ValueError("synthetic-year audit supports the archived G13 system only")
    for seed in SEEDS if args.seed is None else [args.seed]:
        synthesize(args.source,seed,args.out)
