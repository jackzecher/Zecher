"""Is the soil cover of a finished island continuous or broken into spots? Compares histories of one seed with a standard group. Read only, needs stage6.npz.
Run:  python patches.py OUT.json STANDARD[,STANDARD ...] NAME=FOLDER [NAME=FOLDER ...]
Land above sea level, measured on the native mesh. bare: under 5 cm of loose cover. thin: at most 3 cm, thick: at least 15 cm, the limits GPT uses in C3.
lone: points whose neighbours are all on the other side of 5 cm, at least two points from the sea. breaks: neighbour pairs with one thin and one thick end, percent of all pairs on land.
covered patches: connected ground with at least 5 cm. main patch: share of all covered ground that belongs to the largest one. by height: bare ground below 200 m, from 200 to 600 m and above 600 m, percent of that band.
mass error: largest relative error of any step of the whole history, from the ledger. seconds: whole history, single run on a shared machine, so only large differences mean something.
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def book(d):
    with np.load(d + '/stage6.npz') as z: A, g, s, p, nb, led = (z[k] for k in ('area', 'f_bed', 'f_sed', 'p', 'nb', 'led'))
    N = len(A); a = np.repeat(np.arange(N), np.diff(p)); L = g > 0; T = A[L].sum(); near = np.zeros(N, bool); near[a[~L[nb]]] = True; inl = L & ~near; bare = s < .05
    def lone(b): c = np.ones(N, bool); c[a[b[nb]]] = False; return int((b & c & inl).sum())
    e = (a < nb) & L[a] & L[nb]; thin, thick = s <= .03, s >= .15; i, j = a[e], nb[e]; c = e & ~bare[a] & ~bare[nb]; cov = L & ~bare
    _, lab = connected_components(coo_matrix((np.ones(c.sum(), 'i1'), (a[c], nb[c])), shape=(N, N)), directed=False); w = np.bincount(lab[cov], A[cov], minlength=lab.max() + 1)
    q = lambda x, b: 100 * A[x & b].sum() / A[b].sum(); t = Path(d) / 'timing.json'; sec = [x['wall_s'] for x in json.loads(t.read_text())['stages']] if t.exists() else [np.nan]
    return {'bare %': q(bare, L), 'thin %': q(thin, L), 'thick %': q(thick, L), 'lone bare': lone(bare), 'lone covered': lone(~bare & L), 'breaks %': 100 * ((thin[i] & thick[j]) | (thick[i] & thin[j])).sum() / len(i), 'covered patches': int((w > 0).sum()), 'main patch %': 100 * w.max() / w.sum(),
            'bare under 200 m %': q(bare, L & (g < 200)), 'bare 200 to 600 m %': q(bare, L & (g >= 200) & (g < 600)), 'bare over 600 m %': q(bare, L & (g >= 600)), 'mean loose m': (s * A)[L].sum() / T, 'loose, million m3': (s * A)[L].sum() / 1e6, 'median loose m': float(np.median(s[L])), 'mass error e-9': 1e9 * np.abs(led[:, 6]).max(), 'seconds': sec[-1]}


def main(target, std, *runs):
    S = [book(d) for d in std.split(',')]; R = {a.split('=')[0]: book(a.split('=')[1]) for a in runs}; rep = {}
    print('%-22s %9s %9s %9s |' % ('', 'lowest', 'middle', 'highest') + ''.join('%15s' % n for n in R))
    for k in S[0]:
        x = [float(s[k]) for s in S]; rep[k] = dict(standard=[min(x), float(np.median(x)), max(x)], **{n: float(r[k]) for n, r in R.items()})
        print('%-22s %9.2f %9.2f %9.2f |' % (k, *rep[k]['standard']) + ''.join('%14.2f%s' % (r[k], '*' if not min(x) <= r[k] <= max(x) else ' ') for r in R.values()))
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
