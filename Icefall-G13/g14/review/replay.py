"""Replay one captured spread_pc call with compiler and code variants, to separate the algorithm from the compiler. Read only.

Run:  python replay.py CALL.npz STOCK_ENGINE CANDIDATE_ENGINE WORK_FOLDER OUTPUT.json
Each variant is compiled in WORK_FOLDER from an unchanged copy of an engine folder, apart from the edit named here.
  inert     candidate source with its list of isolated rows always emptied: the new code is compiled but never acts
  nofuse    -ffp-contract=off for the whole library: no multiply and add merged into one rounding
  even      candidate, but when the number of isolated rows is odd the first one is kept, so the row count stays odd or even as in stock
  local     the same as nofuse, for spread_pc.hpp only
"""
import ctypes as ct, json, os, shutil, subprocess, sys, time
os.environ['OMP_NUM_THREADS'] = '1'
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

BASE = ['g++', '-std=c++17', '-O3', '-march=native', '-fno-math-errno', '-fopenmp', '-shared', '-fPIC']
ANCHOR = '        if(!isolated.empty()){'
INC = '#include "spread_pc.hpp"'
EVEN = '''        if(isolated.size()%2){
            const I keep=isolated.front(); isolated.erase(isolated.begin()); used=0;
            for(I a=0;a<n;a++)if(to[a]>=0||on[a]==keep)to[a]=used++;
        }
'''
LOCAL = '#pragma GCC push_options\n#pragma GCC optimize("fp-contract=off")\n' + INC + '\n#pragma GCC pop_options'


def build(work, name, source, flags=(), inert=False, local=False, even=False):
    d = work / name
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(source, d, ignore=shutil.ignore_patterns('*.so', '__pycache__', 'tmp*'))
    for on, file, old, new in ((even, 'spread_pc.hpp', ANCHOR, EVEN + ANCHOR), (inert, 'spread_pc.hpp', ANCHOR, '        isolated.clear();\n' + ANCHOR), (local, 'land.cpp', INC, LOCAL)):
        if on:
            s = (d / file).read_text(); assert s.count(old) == 1; (d / file).write_text(s.replace(old, new))
    subprocess.run([*BASE, *flags, 'land.cpp', '-o', 'land.so'], cwd=d, check=True)
    return name


def call(lib, z, repeat=5):
    f = ct.CDLL(str(lib)).spread_pc; best = 1e9
    for _ in range(repeat):
        a = [z[f'a{i}'].copy() for i in range(14)]
        args = [x.ctypes.data_as(ct.c_void_p) if x.ndim else (ct.c_int(int(x)) if x.dtype.kind == 'i' else ct.c_double(float(x))) for x in a]
        t = time.perf_counter(); r = f(*args); best = min(best, time.perf_counter() - t)
    return dict(code=r, bed=a[10], sed=a[11], report=a[13], seconds=best)


def main(npz, stock, cand, work, target):
    work = Path(work); work.mkdir(parents=True, exist_ok=True)
    with np.load(npz) as f: z = {k: f[k] for k in f.files}
    assert str(z['operation']) == 'spread_pc'
    off = ('-ffp-contract=off',)
    jobs = [('stock', stock), ('candidate', cand), ('inert', cand, (), True), ('stock-nofuse', stock, off), ('candidate-nofuse', cand, off),
            ('stock-local', stock, (), False, True), ('candidate-local', cand, (), False, True), ('even', cand, (), False, False, True)]
    with ThreadPoolExecutor(4) as pool: list(pool.map(lambda j: build(work, *j), jobs))
    out = {j[0]: call(work / j[0] / 'land.so', z) for j in jobs}
    for name, lib in (('stock', stock), ('candidate', cand)):                # the rebuilt copies must behave like the libraries that ran
        r = call(Path(lib) / 'land.so', z, 1); assert r['bed'].tobytes() == out[name]['bed'].tobytes()
    def against(a, b):
        p, q = out[a], out[b]; k = np.flatnonzero((p['bed'] != q['bed']) | (p['sed'] != q['sed']))
        return dict(nodes_different=len(k), largest_bed_difference_m=float(np.abs(p['bed'] - q['bed']).max()), largest_sediment_difference_m=float(np.abs(p['sed'] - q['sed']).max()), same_report=bool((p['report'] == q['report']).all()))
    moved = int((out['stock']['bed'] != z['a10']).sum())
    rep = dict(step=int(z['step']), nodes=int(z['a0']), nodes_moved_by_this_call=moved, compiler=subprocess.run(['g++', '--version'], capture_output=True, text=True).stdout.split('\n')[0], flags=' '.join(BASE[1:]),
               iterations={k: v['code'] for k, v in out.items()}, best_seconds={k: round(v['seconds'], 5) for k, v in out.items()}, solver_report_stock=[float(x) for x in out['stock']['report']],
               pairs={f'{a} vs {b}': against(a, b) for a, b in (('stock', 'candidate'), ('stock', 'inert'), ('stock', 'even'), ('inert', 'candidate'), ('stock-nofuse', 'candidate-nofuse'), ('stock-local', 'candidate-local'), ('stock', 'stock-nofuse'), ('stock', 'stock-local'))})
    print(json.dumps(rep, indent=1)); Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
