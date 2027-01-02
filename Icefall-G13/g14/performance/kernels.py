"""Run paired G13/G14 unit timings at the full physical step duration.

drift: reuse G13's saved final mesh and recompute waves on that same bed.
solver: capture a real operator on the first advance from stage 4, preserving
all incoming fields, and alternate warmed stock and trial solver call order.
Only the original engine is allowed to advance the stock replay.
"""
import argparse
import ctypes as ct
from importlib.util import spec_from_file_location, module_from_spec
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
import replay  # establish one-thread environment before loading NumPy or form
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SEEDS = (281115,321492)


def snapshot(form, checkpoint, path):
    """All arguments are borrowed for the duration of the native call."""
    original = form.lib.spread_pc

    def capture(n, p, nb, L, fw, area, mob, pot, dt, limit, bed, sed, relax, book):
        def view(pointer):
            return np.ctypeslib.as_array(ct.cast(pointer, ct.POINTER(ct.c_double)), shape=(n,))

        assert n == obj.mesh.N and not path.exists()
        np.savez(path, dt=dt.value, limit=limit, relax=relax.value,
                 mob=view(mob), pot=view(pot), bed=view(bed), sed=view(sed),
                 **{k:getattr(obj.mesh,k) for k in ("p","nb","L","fw","area")})
        return original(n,p,nb,L,fw,area,mob,pot,dt,limit,bed,sed,relax,book)

    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        obj = form.Island.load(checkpoint,tmp)
        form.lib.spread_pc = capture
        try:
            obj.advance(750.)
        finally:
            form.lib.spread_pc = original
            obj.log.close()


def solver(fn, path, repeat):
    with np.load(path,allow_pickle=False) as data:
        state={k:data[k] for k in data.files}

    def ptr(value):
        assert value.flags.c_contiguous
        return value.ctypes.data_as(ct.c_void_p)

    n=len(state["bed"])
    args=[n,*(ptr(state[k]) for k in ("p","nb","L","fw","area","mob","pot")),
          ct.c_double(float(state["dt"])), int(state["limit"])]
    ref=None
    fields={k:replay.digest(v) for k,v in state.items()}
    runs=[]
    for turn in range(repeat):
        for key in (("test","stock") if turn%2 else ("stock","test")):
            b,s,book=state["bed"].copy(),state["sed"].copy(),np.zeros(8)
            call=[*args,ptr(b),ptr(s),ct.c_double(float(state["relax"])),ptr(book)]
            t,c=time.perf_counter(),time.process_time()
            ret=fn[key](*call)
            cpu,wall=time.process_time()-c,time.perf_counter()-t
            if ret<0 or book[3]>=book[4]:
                raise ArithmeticError((ret,book))
            if ref is None:
                ref=(b,s,book)
            actual=(b,s,book)
            diff=[int(np.count_nonzero(a.view("u8")!=r.view("u8"))) for a,r in zip(actual,ref)]
            runs.append(dict(turn=turn,name=key,cpu_s=cpu,wall_s=wall,
                             iterations=ret,unequal_bit_patterns=diff))
            print(path.name,runs[-1],flush=True)
            if ret!=ref[2][7] or any(diff):
                raise ArithmeticError((ret,ref[2],book))
    assert fields=={k:replay.digest(v) for k,v in state.items()}
    return dict(nodes=n,inputs=fields,output_sha256=list(map(replay.digest,ref)),
                book=ref[2].tolist(),records=runs)


def run(args):
    sys.path.insert(0,str(args.stock.resolve()/"engine"))
    import form
    trial=ct.CDLL(str(args.test.resolve()/"engine"/"land.so"))
    if args.unit=="drift":
        spec=spec_from_file_location("g13bench",BASE/"validation/drift/bench.py")
        bench=module_from_spec(spec)
        spec.loader.exec_module(bench)
        bench.BASE=args.release.resolve().parent
        assert args.release.resolve().name=="release"
        form.lib.trial=trial.drift
        form.lib.trial.restype=None
        form.lib.drift.restype=None
        return {seed:bench.measure(form,seed,args.repeat) for seed in SEEDS}
    fn={"stock":form.lib.spread_pc,"test":trial.spread_pc}
    records={}
    for seed in SEEDS:
        inp=args.release/str(seed)/"stage4.npz"
        key=replay.hashlib.file_digest(inp.open("rb"),"sha256").hexdigest()
        path=args.scratch/f"pcg-{seed}-{key}.npz"
        if not path.exists():
            snapshot(form,inp,path)
        records[seed]=solver(fn,path,args.repeat)
        records[seed]["source_sha256"]=key
    return records


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("unit",choices=("solver","drift"))
    p.add_argument("stock",type=Path)
    p.add_argument("test",type=Path)
    p.add_argument("release",type=Path)
    p.add_argument("scratch",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--repeat",type=int,default=2)
    a=p.parse_args()
    if a.repeat<2:
        p.error("at least one pair in each order")
    a.scratch.mkdir(parents=True,exist_ok=True)
    results=dict(unit=a.unit,cases=run(a),peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    with a.out.open("x") as f:
        json.dump(results,f,indent=2)
        f.write("\n")
