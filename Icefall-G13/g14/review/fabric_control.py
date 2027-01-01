"""Control for the F1 fracture test: stock fracture lengths, but fewer fractures, so that mean damage equals that of F1.

F1 (g14/fabric) changes the length distribution and, as a side effect, removes most of the damaged rock. This build changes only the amount. Every random draw stays as in
stock. The fracture loop then uses only the first M of the 4,200 fractures, which are in random order. M is found by bisection on the mean of the input damage field, before
any erosion. Nothing about the finished island is used. Writes only into a disposable build folder.
Run:  python fabric_control.py STOCK_BUILD F1_BUILD CONTROL_BUILD SEED        CONTROL_BUILD is a copy of STOCK_BUILD
"""
import hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

LOOP = 'for x0,y0,L,t,b in zip(cx,cy,ln,th,bend):'


def geology(text, seed, folder):
    f = Path(folder) / f'_world_{hashlib.sha256(text.encode()).hexdigest()[:12]}.py'; f.write_text(text)
    try:
        spec = importlib.util.spec_from_file_location(f.stem, f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m.Geology(seed)
    finally: f.unlink()


def main(stock, f1, out, seed):
    seed = int(seed); base = (Path(stock) / 'engine/world.py').read_text(); case = (Path(f1) / 'engine/world.py').read_text(); target = Path(out) / 'engine/world.py'
    assert base.count(LOOP) == 1 and target.read_text() == base, 'CONTROL_BUILD must be an untouched copy of STOCK_BUILD'
    cut = lambda m: base.replace(LOOP, f'for x0,y0,L,t,b in zip(cx[:{m}],cy[:{m}],ln[:{m}],th[:{m}],bend[:{m}]):'); mean = lambda g: float(g.corr.mean())
    a, b = geology(base, seed, out), geology(case, seed, out); want = mean(b); lo, hi = 0, 4200
    while hi - lo > 1:
        mid = (lo + hi) // 2; lo, hi = (mid, hi) if mean(geology(cut(mid), seed, out)) < want else (lo, mid)
    m = min((lo, hi), key=lambda m: abs(mean(geology(cut(m), seed, out)) - want)); c = geology(cut(m), seed, out)
    same = [k for k in a.keys if k != 'corr' and np.array_equal(getattr(a, k), getattr(c, k))]; assert len(same) == len(a.keys) - 1, 'another field changed'
    target.write_text(cut(m)); pc = lambda g: [round(float(v), 4) for v in np.percentile(g.corr, [50, 90, 99, 99.9])]
    print(json.dumps(dict(seed=seed, fractures_used=m, mean_damage=dict(stock=mean(a), f1=want, control=mean(c)), damage_50_90_99_999=dict(stock=pc(a), f1=pc(b), control=pc(c)),
                          land_grid_share_over_half=dict(stock=float((a.corr > .5).mean()), f1=float((b.corr > .5).mean()), control=float((c.corr > .5).mean())), identical_fields=same, world_sha256=hashlib.sha256(target.read_bytes()).hexdigest()), indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
