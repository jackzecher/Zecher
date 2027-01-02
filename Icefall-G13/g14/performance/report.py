"""Consolidate a complete paired run, rejecting missing or mixed builds."""
from pathlib import Path
import argparse
import json
from statistics import median

LABELS=("stock","test")


def read(path):
    return json.loads(path.read_text())


def collect(folder):
    result={"method":"Same loaded checkpoint, independent engines, four alternating advances, final reroute.",
            "scope":"Fixed meshes only. No full-history, game latency or map quality claim.",
            "pairs":[], "matches":0, "peak_KiB":0}
    for stage in (4,3,5,2):
        for seed in (281115,321492):
            runs=read(folder/f"pair-{seed}-{stage}.json")
            assert seed==runs["seed"] and stage==runs["stage"]
            assert len(runs["steps"])==4
            assert [s["order"][0] for s in runs["steps"]].count("test")==2
            for k in ("builds","compiler","python","numpy","scipy"):
                if k not in result:
                    result[k]=runs[k]
                if result[k]!=runs.pop(k):
                    raise ValueError("mixed builds or environments")
            result["peak_KiB"]=max(runs["peak_KiB"],result["peak_KiB"])
            result["matches"]+=sum(s["match"]["fields"] for s in runs["steps"])+runs["routed"]["fields"]
            # Keep step timings, field digests and the individual changed-kernel timings.
            for side in LABELS:
                times=runs["kernels"][side]["cpu"]
                runs["kernels"][side]={k:times[k] for k in ("drift","spread_pc","slides") if k in times}
            runs["kernels_cpu_s"]=runs.pop("kernels")
            result["pairs"].append(runs)
    for key in ("cpu","wall"):
        totals={side:sum(s[side][key] for r in result["pairs"] for s in r["steps"]) for side in LABELS}
        result[key+"_seconds"]=totals
        result[key+"_ratio"]=totals["stock"]/totals["test"]
    result["controls"]=read(folder/"controls.json")
    for unit in ("solver","drift"):
        data=read(folder/(unit+".json"))
        assert data["unit"]==unit and set(data["cases"])=={"281115","321492"}
        for v in data["cases"].values():
            samples=v["records"]
            assert all(not any(s["unequal_bit_patterns"]) for s in samples)
            v["median_cpu_s"]={k:median(s["cpu_s"] for s in samples if s["name"]==k)
                               for k in sorted(set(s["name"] for s in samples))}
        result[unit]=data
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    a=p.parse_args()
    print(json.dumps(collect(a.folder),indent=1))
