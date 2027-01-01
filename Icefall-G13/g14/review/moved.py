"""Which process takes the rock when another takes less. Compares finished histories of one seed with a standard group. Read only, needs stage6.npz.
Run:  python moved.py OUT.json STANDARD[,STANDARD ...] NAME=FOLDER [NAME=FOLDER ...]
rock: rock still standing under the whole model area, corrected for uplift. The start and the uplift are the same for one seed, so more rock standing is less rock removed by all processes together.
river, slides, ice: net lowering booked by the engine. sea: net change by all shore processes, loose material included. All km3 over the whole model area. Soil making is not booked in finished histories.
rock type: land today by the erosion multiplier K of the ground at the surface, km2. ice_km2: ground that ever had over 50 m of ice, above sea today.
"""
import json, sys
import numpy as np

CUT = (0, .5, 1, 2, 4, 1e9)


def book(d):
    with np.load(d + '/stage6.npz') as z:
        A, g, s, K = (z[k] for k in ('area', 'f_bed', 'f_sed', 'l_K')); F = {k: z['f_' + k] for k in ('river', 'slid', 'glac', 'marine', 'cum', 'icemax')}
    v = lambda x: float((x * A).sum() / 1e9); L = g > 0
    r = dict(rock=v(g - s - F['cum']), river=v(F['river']), slides=v(F['slid']), ice=v(F['glac']), sea=v(F['marine']), uplift=v(F['cum']), loose_all=v(s), loose_land=float((s * A)[L].sum() / 1e9), land_km2=float(A[L].sum() / 1e6), volume_above_sea=float((g * A)[L].sum() / 1e9), ice_km2=float(A[L & (F['icemax'] > 50)].sum() / 1e6))
    for a, b in zip(CUT, CUT[1:]): r['K %g to %g' % (a, b) if b < 1e9 else 'K over %g' % a] = float(A[L & (K >= a) & (K < b)].sum() / 1e6)
    return r


def main(target, std, *runs):
    S = [book(d) for d in std.split(',')]; R = {a.split('=')[0]: book(a.split('=')[1]) for a in runs}; rep = {}
    print('%-18s %9s %9s | change from the middle of the standard group' % ('', 'lowest', 'highest')); print(' ' * 40 + ''.join('%14s' % n for n in R))
    for k in S[0]:
        x = [s[k] for s in S]; m = float(np.median(x)); rep[k] = dict(standard=[min(x), m, max(x)], **{n: r[k] for n, r in R.items()})
        print('%-18s %9.2f %9.2f |' % (k, min(x), max(x)) + ''.join('%+13.2f%s' % (r[k] - m, '*' if not min(x) <= r[k] <= max(x) else ' ') for r in R.values()))
    json.dump(rep, open(target, 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:])
