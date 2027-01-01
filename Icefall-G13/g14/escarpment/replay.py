"""Independently reproduce the supplied 82.5 degree section cases with NumPy.

Reads released geometry and compares calculated proposals to the full run.
All strength, cover, bearing and flux exclusions stay visible. The trial
uses a hypothetical 25 degree discontinuity, never the bulk G13 strength.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from event import advance, first
from mechanics import critical, after, resistance

DEFAULT = Path(__file__).resolve().parent/"evidence"
SEEDS = [281115, 321492]


def read(path):
    return json.loads(path.read_text())


def expected(source,seed):
    with (source/f"sections-{seed}-original.csv").open() as f:
        full = {int(row["node"]):row for row in csv.DictReader(f)
                if row["geometry"]=="long"}
    with (source/"event.csv").open() as f:
        events = {int(row["node"]):row for row in csv.DictReader(f)
                  if int(row["seed"])==seed}
    included = {k for k,v in full.items() if min(float(v["q_in"]),float(v["q_out"]))>=.03}
    return full,events,included


def proposals(source,seed):
    saved = read(source/"audit.json")[f"{seed}-original"]
    contents = (source/f"inputs-{seed}.json").read_bytes()
    if hashlib.sha256(contents).hexdigest()!=saved["profile_sha256"]:
        raise ValueError("unexpected profile contents")
    data = json.loads(contents)
    original = read(source/"native.json")[f"{seed}-original"]
    if data["seed"]!=seed or data["input_sha256"]!=original["input_sha256"]:
        raise ValueError("unexpected provenance")
    full,events,include = expected(source,seed)
    nodes = [q["node"] for q in data["profiles"]]
    if len(set(nodes))!=len(nodes) or set(nodes)!=include or not include.issubset(events):
        raise ValueError("missing or unexpected mechanical section")
    for q in data["profiles"]:
        i = q["node"]
        check = events[i]
        a = full[i]
        x,z,h = [np.array(q[name],float) for name in ["x","rock","cover"]]
        n = q["n_rock"]
        d = q["dip"]
        source_keys = ["q_in","q_out","speed","slope_in","turn"]
        target_keys = source_keys+["d","head_sed"]
        if int(a["donor"])!=q["donor"]:
            raise ValueError("donor mismatch")
        np.testing.assert_allclose([q[k] for k in source_keys]+[d,h[0]],
                                   [float(a[k]) for k in target_keys],
                                   rtol=1.e-6,atol=1.e-8)
        # The proposal has no node, discharge, flight or target inputs.
        proposal = advance(x,z,h,d,82.5,50.,300.,25.,0.,.68,n)
        if proposal is None:
            raise ArithmeticError(f"lost weak-plane case at {i}")
        w = proposal.rupture
        nominal = resistance(w.volume,w.shear,d,35.,5000.)[0]
        # High-cohesion negative control. No mass can be released on
        # these same profiles and dip angles under this strong end member.
        strong = critical(x[:n],z[:n],d,82.5,50.,300.,35.,1.e8)
        if strong is None or strong.fs<1.:
            raise ArithmeticError("stable control lost")
        bx,bz = after(x,z,w)
        top = proposal.rock+proposal.deposit
        v,p = q["speed"],q["slope_in"]
        measured = [w.volume,nominal,first(bx,bz,v,0.),
                    first(proposal.x,top,v,0.),first(proposal.x,top,v,p)]
        saved = [check["volume"],check["fs"],a["bare"],check["height"],check["tangent"]]
        if None in measured or not all(saved):
            raise ArithmeticError("unresolved impact reached the reproduction sample")
        np.testing.assert_allclose(measured,np.array(saved,float),rtol=1.e-6,atol=1.e-7)
        if "+".join(proposal.limits)!=check["flags"]:
            raise ArithmeticError("boundary classification drift")
        limits = list(proposal.limits)
        if nominal>=1.:
            limits.append("stable35")
        if q["turn"]<np.cos(np.deg2rad(20.)):
            limits.append("turn")
        if h[0]>.02:
            limits.append("cover")
        if check["grid_censored"]=="True":
            limits.append("grid")
        yield dict(seed=seed,node=i,incident_l_s=q["q_in"]*1000.,
                   volume=w.volume,fs35=nominal,bare=measured[2],flat=measured[3],
                   tangent=measured[4],limits="+".join(limits) or "-")


def display(source):
    print("Island    Node    Q L/s     m³/m  FS35    Bare    Flat  Tangent   Exclusions")
    count = 0
    for sid in SEEDS:
        for r in proposals(source,sid):
            print("{seed}  {node:6}  {incident_l_s:7.1f} {volume:8.1f} {fs35:5.2f}"
                  " {bare:7.2f} {flat:7.2f} {tangent:8.2f}   {limits}".format(**r),flush=True)
            count+=1
    print(count,"conditional sections reproduced. Generated waterfall acceptance was not tested.")


if __name__=="__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--evidence",type=Path,default=DEFAULT)
    display(cmd.parse_args().evidence)
