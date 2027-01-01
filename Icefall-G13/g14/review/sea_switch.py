"""What does the jump of the sea curve at 2.7 million years ago do to the last step of stage 1? Asked for by GPT.
Run:  python sea_switch.py BUILD SEED OUT end|before [options of steps.py]      then  python sea_switch.py compare OUT_END OUT_BEFORE
end: as the model has it, the last step of 25,000 years closes at the new level, -78.1 m. before: the level at exactly that date is taken one year earlier, -19.0 m, for the sea and for the cold index that is made from it. Everything up to step 331 and all random draws are the same.
Writes last.json with the books of the last step. compare measures both grounds at the same two levels. Engine files are not changed.
"""
import json, sys
from pathlib import Path
import numpy as np


def run(build, seed, out, kind, *opt):
    sys.path.insert(0, str(Path(build).resolve() / 'engine')); import form, world, steps
    sea, seen, books = world.sealevel, [], []
    if kind == 'before': world.sealevel = lambda t, *a: sea(t - 1., *a) if np.ndim(t) == 0 and abs(t + 2.7e6) < .5 else sea(t, *a)
    class Books(steps.Books):
        def __init__(s, *a): super().__init__(*a); books.append(s)
    steps.Books = Books; go = form.Island.advance
    def advance(s, dt):
        was = {k: list(v) for k, v in books[-1].sum.items()}; r = go(s, dt)
        if s.step == 332: seen.append(dict(step=int(s.step), year=float(s.t), sea_used=float(world.sealevel(s.t)), cold_used=float(world.cold(s.t)), exported_km3=float(r[4] / 1e9), ice_cut_km3=float(r[19] / 1e9), mass_error=float(r[6]), rock_km3={k: round(v[0] - was.get(k, [0, 0, 0])[0], 5) for k, v in books[-1].sum.items()}))
        elif s.step == 331: np.save(Path(out) / 'before.npy', s.f['bed'])
        return r
    form.Island.advance = advance; steps.main(build, seed, out, '25000', *opt); assert len(seen) == 1, len(seen); (Path(out) / 'last.json').write_text(json.dumps(dict(seed=int(seed), kind=kind, options=opt, **seen[0]), indent=1))


def compare(a, b):
    A, B = [np.load(Path(x) / 'stage1.npz', allow_pickle=True) for x in (a, b)]; p, q = [np.load(Path(x) / 'before.npy') for x in (a, b)]; area = A['area']; out = dict(same_ground_before_the_last_step=bool(np.array_equal(p, q)), same_mesh=bool(np.array_equal(A['xy'], B['xy'])), books=[json.loads((Path(x) / 'last.json').read_text()) for x in (a, b)]); d = B['f_bed'] - A['f_bed']
    for name, s in (('-78.1', A), ('-19.0', B)):
        z = float(name); out[f'at_{name}_m'] = {k: dict(land_km2=round(float(area[x['f_bed'] > z].sum() / 1e6), 2), mean_height_m=round(float(np.average(x['f_bed'][x['f_bed'] > z] - z, weights=area[x['f_bed'] > z])), 2)) for k, x in (('end', A), ('before', B))}
    for k, x in (('end', A), ('before', B)): h = x['H']; i = h > 5; out[f'ice_{k}'] = dict(area_km2=round(float(area[i].sum() / 1e6), 3), volume_km3=round(float((h * area)[i].sum() / 1e9), 4), thickest_m=round(float(h.max()), 1))
    m = (A['f_bed'] > -78.2) | (B['f_bed'] > -78.2); w = np.abs(d[m]); out['ground_difference_m'] = dict(points=int(m.sum()), median=round(float(np.median(w)), 2), p95=round(float(np.percentile(w, 95)), 2), largest=round(float(w.max()), 1), volume_km3=round(float((np.abs(d) * area)[m].sum() / 1e9), 3)); return out


if __name__ == '__main__':
    if sys.argv[1] == 'compare': r = compare(*sys.argv[2:4]); (Path(sys.argv[3]) / 'switch.json').write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))
    else: run(*sys.argv[1:])
