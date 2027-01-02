"""Publish a bounded, rerunnable evidence set. No writes to the islands."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import numpy as np
from census import DEFAULT_OUT,SEEDS
from study import ALIGN
from fabric import TRIALS


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def num(x):
    if isinstance(x,(float,np.float64)):
        return f"{x:.7g}"
    if isinstance(x,bool):
        return int(x)
    return x


def table(path,records):
    with path.open("w",newline="") as f:
        keys = list(dict.fromkeys(k for row in records for k in row))
        w = csv.DictWriter(f,keys,lineterminator="\n")
        w.writeheader()
        for row in records:
            w.writerow({k:num(v) for k,v in row.items()})


def write(path,o):
    path.write_text(json.dumps(o,indent=2,allow_nan=False)+"\n")


def read(path):
    return json.loads(path.read_text())


def robust(q):
    return not q["limit"] and not q["censored"] and q["turn"]>=ALIGN and q["head_sed"]<=.02


def section_metrics(q):
    levels = q.get("rows",[])
    resolved = len(levels)==3 and all(r["height"] is not None for r in levels)
    row = {k:q[k] for k in ["geometry","node","donor","q_in","q_out","quick",
                 "depth","width","speed","slope_in","turn","head_sed","bearing_cos",
                 "d","beta","rear_m","toe_x","volume","shear","plane_drift_m",
                 "bend_deg","cap","limit","censored","initial","bare"]}
    row.update(smooth_fs=q["fs"]["smooth"],nominal_fs=q["fs"]["nominal"],
               clean=robust(q),resolved=resolved)
    if levels:
        row.update(edge=any(t["edge_affected"] for t in levels),
                   buried=any(t["head_buried"] for t in levels),
                   reverse=any(t["back_affected"] for t in levels))
        for t in levels:
            l = str(t["dx"])
            row["range_"+l] = t["range"]
            row["drop_"+l] = t["height"]
            row["tangent_"+l] = t["tangent"]
        if resolved:
            # Same 2-D, fixed launch by construction. These are necessary
            # landing tolerances only. Do not imply a resolution test of
            # formation, scarp identity, direction, or flowing-water contact.
            h = [r["height"] for r in levels]
            x = [r["range"] for r in levels]
            row["bounds"] = (bool(np.ptp(h)<=2. and np.ptp(x)<=5. and
                         np.ptp(h)<=.1*min(h)) if min(h)>0. else None)
    return row


def inventory(source,destination,seed,supply,tables,main):
    tag = f"{seed}-{supply}"
    archive = read(source/f"{tag}.json")
    report = read(source/f"study-{tag}.json")
    rows = read(source/f"traces-{tag}.json")
    if (archive["input_sha256"]!=report["input_sha256"]
        or archive["supply"]!=supply or report["seed"]!=seed):
        raise ArithmeticError("provenance mismatch")
    main["native"][tag] = archive
    checks = {}
    for key,vals in report["failures"].items():
        f = source/f"blocks-{tag}-{key}.npy"
        original = source/f"blocks-{seed}-original-{key}.npy"
        data = np.load(f,allow_pickle=False)
        if digest(f)!=digest(original):
            raise ArithmeticError("failure geometry depends on supply")
        checks[key] = dict(n=len(data),sha256=digest(f))
        for strength,v in vals.items():
            row = dict(seed=seed,supply=supply,geometry=key,strength=strength,
                       trials=len(data),failures=v["any"]["all"]["n"])
            for cut,bin in v["uncensored"].items():
                row.update({cut+"_"+k:value for k,value in bin.items()})
            for k in ["exposed","rear_limit","base_limit"]:
                row[k] = v[k]
            for k in ["scarp_m","volume_m3_per_m"]:
                for index,y in zip(["min","median","p95","max"],v[k]):
                    row[k+"_"+index] = y
            tables["blocks"].append(row)
    for key,vals in report["trajectories"].items():
        geometry,strength,cut = key.split("-")
        row = dict(seed=seed,supply=supply,geometry=geometry,strength=strength,
                   threshold=cut)
        for stage,details in vals.items():
            row.update({stage+"_"+k:v for k,v in details.items()})
        tables["flights"].append(row)
    records = [section_metrics(q) for q in rows]
    table(destination/f"sections-{tag}.csv",records)
    tests = [r for q in rows for r in q.get("rows",[])]
    def passing(k):
        return sum(r.get(k) is True for r in records)
    main["audit"][tag] = dict(
        eligible=report["eligible"],blocks=checks,sections=len(records),
        resolved_three=passing("resolved"),clean=passing("clean"),
        edge=passing("edge"),buried=passing("buried"),reverse=passing("reverse"),
        bounds=passing("bounds"),latched=passing("limit"),
        over30_any=sum(any((t["height"] or 0.)>=30. for t in q.get("rows",[])) for q in rows),
        over30_all=sum(bool(q.get("rows")) and all((t["height"] or 0.)>=30.
                        for t in q.get("rows",[])) for q in rows),
        max_trial_volume_error_m3_per_m=max(abs(r["volume_error"]) for r in tests),
        max_slide_volume_error_m3_per_m=max(abs(r["change_error"]) for r in tests),
        min_potential_minus_friction_m3=min(
            r["potential"]-r["friction"] for r in tests),
        max_release_volume_m3_per_m=max(q["volume"] for q in rows),trials=len(tests))


def compression(source,seed):
    with (source/f"archive-{seed}.csv").open() as f:
        runs = list(csv.DictReader(f))
    def index(r):
        return str(r["node"])+"-"+r["geometry"]
    controls = [index(r) for r in runs if r["storage"]=="native"]
    for mode in ["native","shear","50mm","10mm","1mm"]:
        data = [r for r in runs if r["storage"]==mode]
        if not data or [index(r) for r in data]!=controls:
            raise ValueError("reconstruction comparison lacks a control")
        share = [float(r["n_stored"])/float(r["n_full"]) for r in data]
        row = dict(seed=seed,storage=mode,n=len(data),
                   median_fraction=np.median(share),
                   input_knots=sum(int(r["n_full"]) for r in data),
                   stored_knots=sum(int(r["n_stored"]) for r in data))
        for key in ["dz_m","delta_rock_m2","delta_mass_m2","delta_moment_m3",
                    "delta_energy_m3","support_swaps","flat_change","pitch_change"]:
            valid = [r for r in data if r[key]]
            worst = max(valid,key=lambda d:abs(float(d[key])))
            row["max_abs_"+key] = abs(float(worst[key]))
            row["where_"+key] = index(worst)
        for key in ["flat","pitch"]:
            row[key+"_unresolved_before"] = sum(r[key]=="" for r in data)
            row[key+"_changed"] = " ".join(index(r) for r in data
                                        if int(r[key+"_state_changed"]))
        row["support_swaps"] = sum(int(r["support_swaps"]) for r in data)
        yield row


def extensions(source,destination,seed,tables,main):
    tables["reconstruction"].extend(compression(source,seed))

    with (source/f"material-{seed}.csv").open() as raw:
        rows = list(csv.DictReader(raw))
    archive = read(source/f"traces-{seed}-original.json")
    nodes = [q["node"] for q in archive if q["geometry"]=="long" and min(
             q["q_in"],q["q_out"])>=.008]
    if nodes != [int(r["node"]) for r in rows]:
        raise ValueError("material sample changed")
    tables["material"].extend(rows)
    history = read(source/f"supply-{seed}.json")
    details = {}
    for k,q in history.pop("stations").items():
        r = dict(seed=seed,node=k)
        r.update({v:w for v,w in q.items() if not isinstance(w,(list,dict))})
        r.update(q["source_outflow_m3"])
        tables["supply"].append(r)
        if "longest_path" in q:
            details[k] = q
    history["selected"] = details
    (destination/f"donors-{seed}.json").write_text(
        json.dumps(history,separators=(",",":"),allow_nan=False)+"\n")
    main["fabric"][str(seed)] = read(source/f"fabric-{seed}.json")
    for trial in TRIALS:
        path = source/f"crossings-{seed}-{trial}.json"
        trace = read(path)
        for r in trace.pop("sections"):
            row = dict(seed=seed,trial=trial)
            row.update({k:v for k,v in r.items() if k not in ["rows","fs"]})
            for key,fs in r["fs"].items():
                row[key+"_fs"] = fs
            for step in r.get("rows",[]):
                l = str(step["dx"])
                for metric in ["height","range","tangent","change_error"]:
                    row[metric+"_"+l] = step[metric]
            tables["lineaments"].append(row)
        main["fabric"][f"{seed}-{trial}"] = trace
    rows = read(source/f"probe-{seed}.json")
    for q in rows:
        r = {k:v for k,v in q.items() if k!="runout"}
        for key,m in q["runout"].items():
            r.update({key+"_"+k:v for k,v in m.items()})
        tables["mobility"].append(r)
    trials = read(source/f"lateral-{seed}.json")["rows"]
    for q in trials:
        for width in [2,10,50,100]:
            tests = [q["widths"][f"{width}-{v}"] for v in [1.,.5,.25]]
            f = tests[-1]
            row = dict(seed=seed,node=q["node"],donor=q["donor"],flux=q["flux"],
                       incoming_cos=q["kin"],dip=q["along_dip"],width=width,
                       status=f["status"],status1=tests[0]["status"],
                       status05=tests[1]["status"])
            row.update({k:v for k,v in f.items() if k!="status" and not isinstance(v,dict)})
            for name in ["smooth","nominal"]:
                if name in f:
                    row.update({name+"_"+k:v for k,v in f[name].items()})
                if all(name in t for t in tests):
                    row[name+"_fs_range"] = np.ptp([t[name]["base"] for t in tests])
                    row[name+"_v_span_m3"] = np.ptp([t["volume_m3"] for t in tests])
            tables["lateral"].append(row)
    erosion = read(source/f"erosion-{seed}.json")
    for k,trial in erosion.items():
        if not isinstance(trial,dict):
            continue
        for group,v in trial["cohorts"].items():
            row = dict(seed=seed,exponent=k.split("-")[0],dt=k.split("-")[1],
                       group=group,total_m3=trial["released_m3"],
                       pending_m3=trial["pending_m3"],relative_error=trial["balance_relative"])
            for name,w in v.items():
                if isinstance(w,dict):
                    row.update({name+"_"+field:a for field,a in w.items()})
                elif isinstance(w,list):
                    levels = ["p05","p50","p95"] if name.startswith("p05") else ["p50","p95","max"]
                    row.update({name.split("_",3)[-1]+"_"+field:a for field,a in zip(levels,w)})
                else:
                    row[name]=w
            tables["incision"].append(row)
    main["audit"][f"{seed}-incision-off-m3"] = erosion["disabled"]


def check_edges(source):
    """A partial boundary run must never masquerade as complete evidence."""
    def rows(name):
        with (source/name).open() as f:
            return list(csv.DictReader(f))
    numerics = rows("boundary.csv")
    solved = rows("event.csv")
    groups = {str(k) for k in SEEDS}
    cases = [(q["kind"],q["index"]) for q in numerics if q["kind"] in groups]
    if cases!=[(q["seed"],q["node"]) for q in solved] or not cases:
        raise ValueError("boundary recheck incomplete")
    if len(rows("grid-checks.csv"))!=40 or len(numerics)-len(solved)!=168:
        raise ValueError("missing manufactured controls")
    for k in SEEDS:
        trace = read(source/f"traces-{k}-original.json")
        full = [q["node"] for q in trace if q["geometry"]=="long" and min(q["q_in"],q["q_out"])>=.008]
        if full!=[int(q["node"]) for q in solved if int(q["seed"])==k]:
            raise ValueError("long section census changed")


def save(source,destination):
    check_edges(source)
    destination.mkdir(parents=True,exist_ok=True)
    tables = {k:[] for k in ["reconstruction","blocks","flights","mobility","lateral","supply","incision","lineaments","material"]}
    main = dict(native={},audit={},fabric={})
    for seed in SEEDS:
        for supply in ["original","alternative"]:
            inventory(source,destination,seed,supply,tables,main)
        extensions(source,destination,seed,tables,main)
        main["audit"][f"{seed}-original"]["profile_sha256"] = digest(source/f"inputs-{seed}.json")
    for k,v in tables.items():
        if k=="mobility":
            for seed in SEEDS:
                table(destination/f"mobility-{seed}.csv",[r for r in v if r["seed"]==seed])
        else:
            table(destination/(k+".csv"),v)
    for k,v in main.items():
        write(destination/(k+".json"),v)
    for name in ["flume.json","section.png","transfer.json","terrain.json",
                 "profiles.png","longitudinal.csv","longitudinal.json",
                 "event.csv","boundary.csv","grid-checks.csv","inputs-281115.json","inputs-321492.json"]:
        shutil.copyfile(source/name,destination/name)
    for f in sorted(destination.iterdir()):
        print(f.name,f.stat().st_size)
        if f.stat().st_size>150000:
            raise ValueError("split artifact before publishing")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=DEFAULT_OUT)
    p.add_argument("--destination",type=Path)
    args=p.parse_args()
    save(args.out,args.destination or args.out/"release")
