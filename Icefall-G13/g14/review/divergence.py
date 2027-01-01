"""Find the first operation where two builds of the engine disagree, from the same start. Read only.

  python divergence.py trace BUILD_FOLDER OUTPUT.json SEED LAST_STEP
  python divergence.py capture BUILD_FOLDER OUTPUT.npz SEED CALL      saves the inputs of one call, counted as in trace
  python divergence.py compare A.json B.json [OUTPUT.json]
trace runs the build's own standard plan, unchanged, and fingerprints every array passed to every compiled operation, before and
after the call. It stops after LAST_STEP. compare walks both records in order. Operations that exist in only one build are
skipped, so a replaced Python step shows up as a different input to the next shared operation. Only contents after the call are
compared: output arrays start as leftover memory, and an input that differs still differs afterwards. Always compare stock with
stock first; that control must find nothing.
"""
import json, os, sys, time, zlib
for k in ('OMP_NUM_THREADS', 'OMP_THREAD_LIMIT', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[k] = '1'
import ctypes as ct
from pathlib import Path
import numpy as np


class Done(Exception): pass


class Pointer(ct.c_void_p):
    """An ordinary address that remembers its array."""


def trace(build, target, seed, last, only=None):
    build = Path(build).resolve(); sys.path[:0] = [str(build), str(build / 'engine')]
    import run, form
    rows, box, real = [], {}, form.lib

    def v(a):
        p = Pointer(a.ctypes.data); p.array = a
        return p

    def crc(a): return zlib.crc32(np.ascontiguousarray(a).view(np.uint8).reshape(-1)) if a.size else 0

    class Spy:
        def __getattr__(s, name):
            f = getattr(real, name)

            def call(*args):
                step = box['island'].step if 'island' in box else -1
                if step > last: raise Done
                arrays = [a.array for a in args if isinstance(a, Pointer)]
                if only is not None:
                    if len(rows) == only:
                        np.savez(target, operation=name, step=step, **{f'a{i}': a.array if isinstance(a, Pointer) else getattr(a, 'value', a) for i, a in enumerate(args)})
                        raise Done
                    rows.append(None); return f(*args)
                before = [crc(a) for a in arrays]; r = f(*args)
                rows.append([step, name, before, [crc(a) for a in arrays], repr(r)])
                return r
            s.__dict__[name] = call
            return call
    form.v, form.lib = v, Spy()
    folder = Path(target).with_suffix('.run')
    box['island'] = o = form.Island(int(seed), folder, log=False)
    o.say = lambda *a: None
    try:
        o.run(run.PLAN[0])
    except Done: pass
    if only is not None: return
    Path(target).write_text(json.dumps(dict(build=build.name, seed=int(seed), calls=rows)))
    print(build.name, 'calls', len(rows), 'last step', rows[-1][0], flush=True)


def compare(a, b, target=None):
    A, B = (json.loads(Path(p).read_text()) for p in (a, b))
    both = {r[1] for r in A['calls']} & {r[1] for r in B['calls']}
    x, y = ([r for r in t['calls'] if r[1] in both] for t in (A, B))
    out = dict(a=A['build'], b=B['build'], shared_calls=min(len(x), len(y)), only_in_one=sorted({r[1] for r in A['calls'] + B['calls']} - both), first=None)
    for n, (p, q) in enumerate(zip(x, y)):
        if p[:2] != q[:2] or p[3:] != q[3:]:
            out['first'] = dict(call=n, step=p[0], operation=p[1], other_operation=q[1], occurrence_in_step=sum(r[:2] == p[:2] for r in x[:n]) + 1, returned=[p[4], q[4]])
            if p[:2] == q[:2]:
                changed = [i for i, (u, w) in enumerate(zip(p[3], q[3])) if u != w]
                out['first'].update(arrays_already_different=[i for i in changed if p[2][i] != q[2][i]], arrays_computed_differently=[i for i in changed if p[2][i] == q[2][i]])
            break
    print(json.dumps(out, indent=1))
    if target: Path(target).write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    job, a = sys.argv[1], sys.argv[2:]
    if job == 'trace': trace(*a[:3], int(a[3]))
    elif job == 'capture': trace(*a[:3], 10**9, int(a[3]))
    else: compare(*a)
