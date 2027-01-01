"""One side of a paired continuation, intended for an isolated process on Linux.

Read native G13 checkpoints, use the same mesh before and after, and fingerprint
all live fields, routing and ledger arrays after every advance and final reroute.
The same checkpoint may be reused across clean processes. Never write into it.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import tempfile
import time

for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
             "OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OMP_THREAD_LIMIT"):
    os.environ[name] = "1"
os.environ.pop("LANDSO", None)
sys.dont_write_bytecode = True
import numpy as np


def digest(a):
    arr = np.ascontiguousarray(a)
    if arr.dtype.hasobject:
        raise TypeError(arr.dtype)
    if np.issubdtype(arr.dtype, np.floating) and not np.isfinite(arr).all():
        raise ValueError("non-finite state")
    h = hashlib.sha256(str((arr.dtype, arr.shape)).encode())
    h.update(arr.view("u1"))
    return h.hexdigest()


def take(obj):
    state = {}
    for prefix, group in (("f_", obj.f), ("l_", obj.last)):
        for key, val in group.items():
            state[prefix + key] = digest(val)
    for key in ("xy", "area", "p", "nb", "tri", "L", "fw", "rim"):
        state["mesh_" + key] = digest(getattr(obj.mesh, key))
    for key in ("H", "R", "rainN", "expo", "led", "diffusion", "step", "t",
                "pitch", "icebook", "till", "slipped", "drifted", "blown", "gale",
                "esea", "us", "step_reversed", "final_reversed"):
        val = getattr(obj, key, None)
        if val is not None:
            state[key] = digest(val)
    for key in ("T", "wind"):
        for j, val in enumerate(getattr(obj, key, ())):
            state[f"{key}_{j}"] = digest(val)
    return state


class Probe:
    """Record times and checksum the small, raw C ledgers before Python reads them."""
    count = {"drift": 8, "slides": 8, "spread_pc": 8, "coast13": 0, "mouths13": 8,
             "yield13": 9, "glacier": 8, "dunes": 8, "dump": 8}

    def __init__(self, native):
        self.native = native
        self.events = {}
        self.wall = {}
        self.cpu = {}

    def __getattr__(self, name):
        target = getattr(self.native, name)

        def call(*args):
            t, c = time.perf_counter(), time.process_time()
            result = target(*args)
            self.cpu[name] = self.cpu.get(name, 0.) + time.process_time() - c
            self.wall[name] = self.wall.get(name, 0.) + time.perf_counter() - t
            if name == "fluvial13":
                for k, pos, n in (("fluvial13", 21, 8), ("floodlog", -1, 6)):
                    assert isinstance(args[pos], ctypes.c_void_p)
                    self.events[k] = digest(np.frombuffer(ctypes.string_at(args[pos], n*8), dtype="f8"))
            if self.count.get(name):
                # Last argument except for specific documented signatures.
                arg = {"slides": 23, "yield13": -3, "glacier": -2}.get(name, -1)
                assert isinstance(args[arg], ctypes.c_void_p)
                self.events[name] = digest(np.frombuffer(ctypes.string_at(
                    args[arg], self.count[name]*8), dtype="f8"))
            return result

        setattr(self, name, call)
        return call


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("engine", type=Path)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--years", type=float, required=True)
    p.add_argument("--steps", type=int, default=3)
    p.add_argument("--detailed", action="store_true")
    a = p.parse_args()
    if not 0 < a.steps or not 0 < a.years:
        p.error("a positive step count and interval are required")
    engine = a.engine.resolve()
    sys.path.insert(0, str(engine))
    import form

    a.destination.parent.mkdir(parents=True, exist_ok=True)
    with a.checkpoint.open("rb") as source:
        source_id = hashlib.file_digest(source, "sha256").hexdigest()
    with tempfile.TemporaryDirectory(dir=a.destination.parent) as dest:
        obj = form.Island.load(a.checkpoint, dest)
        probe = form.lib = Probe(form.lib)
        report = dict(seed=obj.seed, checkpoint=a.checkpoint.name, input_sha256=source_id,
                      years=a.years, nodes=obj.mesh.N, pitch=obj.pitch, start=obj.t,
                      steps=[], build=engine.parent.name)
        if a.detailed:
            import cProfile, pstats
            profile = cProfile.Profile()
        for i in range(a.steps):
            probe.events.clear()
            if a.detailed:
                profile.enable()
            t, c = time.perf_counter(), time.process_time()
            obj.advance(a.years)
            cpu, wall = time.process_time() - c, time.perf_counter() - t
            if a.detailed:
                profile.disable()
            state = take(obj)
            state.update({"C_" + k: v for k, v in probe.events.items()})
            report["steps"].append(dict(t=obj.t, cpu=cpu, wall=wall,
                                        fields=state, residual=obj.led[-1][6]))
            print(a.checkpoint.parent.name, a.checkpoint.name, obj.t, round(cpu, 3),
                  round(wall, 3), "s", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, "KiB",
                  flush=True)
        report["kernels_cpu"] = dict(probe.cpu)
        report["kernels_wall"] = dict(probe.wall)
        if a.detailed:
            with a.destination.with_suffix(".profile").open("w") as report_file:
                pstats.Stats(profile, stream=report_file).strip_dirs().sort_stats(
                    "cumtime").print_stats(60)
        obj.hydro()
        report["routed"] = take(obj)
        obj.log.close()
    report["peak_KiB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    a.destination.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
