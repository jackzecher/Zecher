"""How much of the bare ground on a finished island was made by the last step, and by which process? Loads stage6.npz, runs steps of the same length once more on that ground with the engine unchanged, and books bare ground around every call.
Run:  python laststep.py BUILD OUT.json STEP_YEARS NAME=FOLDER [NAME=FOLDER ...]      each folder holds stage6.npz. Nothing is written into the folders.
Two steps are run, because below 250 years the engine settles loose slopes and spreads beach and lake sand only in every second step. bare: land above sea level with under 5 cm of loose cover, percent of land.
lone: bare points whose neighbours are all covered, as a count. made and lost: bare ground that appears and disappears in the calls of one process, km2. inland: part of it more than one point away from the sea.
"""
import json, os, sys, tempfile
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ[k] = '1'
import numpy as np

MOVERS = 'fluvial13 dump lateral chutes slips creep slides repose coast13 mouths13 drift dunes spread_pc'.split()


class Books:
    def __init__(s, lib): s.lib, s.isl, s.rows = lib, None, []
    def __getattr__(s, k):
        f = getattr(s.lib, k)
        def call(*a):
            if k not in MOVERS: return f(*a)
            F = s.isl.f; b0 = F['sed'] < .05; r = f(*a); b1 = F['sed'] < .05; s.rows.append((k, b0, b1)); return r
        return call


def main(build, target, dt, *runs):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form
    lib, rep, dt = form.lib, {}, float(dt); tmp = tempfile.mkdtemp()
    for a in runs:
        n, d = a.split('='); bk = form.lib = Books(lib); I = form.Island.load(Path(d) / 'stage6.npz', Path(tmp) / n); bk.isl = I; I.shot = lambda: None
        M, A = I.mesh, I.mesh.area; row = np.repeat(np.arange(M.N), np.diff(M.p)); land = I.f['bed'] > 0; wet = ~land
        near = np.zeros(M.N, bool); near[row[wet[M.nb]]] = True; inl = land & ~near; T = A[land].sum()
        pct = lambda b: round(float(100 * A[b & land].sum() / T), 2)
        def lone(b): c = np.ones(M.N, bool); c[row[b[M.nb]]] = False; return int((b & c & inl).sum())
        e = rep[n] = dict(step_years=dt, land_km2=round(float(T / 1e6), 2), saved=dict(bare=pct(I.f['sed'] < .05), lone=lone(I.f['sed'] < .05)), steps=[]); I.t = -2 * dt; I.step -= 2
        for _ in range(2):
            bk.rows = []; number = I.step; I.advance(dt); q = {}
            for k, b0, b1 in bk.rows:
                x = q.setdefault(k, dict(made=0., lost=0., made_inland=0., lost_inland=0.)); g, l = land & b1 & ~b0, land & b0 & ~b1
                for m, c in (('made', g), ('lost', l)): x[m] += float(A[c].sum() / 1e6); x[m + '_inland'] += float(A[c & inl].sum() / 1e6)
            seq = [dict(call=k, bare_after=pct(b1), lone_after=lone(b1)) for k, b0, b1 in bk.rows]
            e['steps'].append(dict(number=number, before=dict(bare=pct(bk.rows[0][1]), lone=lone(bk.rows[0][1])), processes={k: {m: round(c, 3) for m, c in x.items()} for k, x in q.items()}, sequence=seq))
        print(n, 'saved', e['saved'])
        for s in e['steps']: print('  step', s['number'], 'before', s['before'], '|', ' '.join('%s %.1f/%d' % (c['call'], c['bare_after'], c['lone_after']) for c in s['sequence']))
        Path(target).write_text(json.dumps(rep, indent=1))
    form.lib = lib


if __name__ == '__main__':
    main(*sys.argv[1:])
