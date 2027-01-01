"""How much of the shore is backed by high ground? Read only, from a saved stage, on a grid of 30 m by nearest point.
Run:  python sea_cliffs.py BUILD STATE.npz SEA [STATE.npz SEA ...]
Shore: land cells next to the sea that is connected to the edge of the map. For each, the highest ground within 150 m. Prints the number of shore cells and the share with ground at least 10, 30 and 60 m above the sea there, and the area of land below 50 m with a slope under 10 percent over 60 m. Ice counts as ground below it. This is a plain measure of height near the shore. It does not tell how a cliff formed.
"""
import json, sys
from pathlib import Path
import numpy as np


def measure(f, sea, cell=30.):
    from scipy.ndimage import binary_dilation, label, maximum_filter
    from scipy.spatial import cKDTree
    z = np.load(f, allow_pickle=True); xy, bed = z['xy'], z['f_bed'] if 'f_bed' in z.files else z['bed']; lo, hi = xy.min(0), xy.max(0); gx, gy = np.arange(lo[0] + cell / 2, hi[0], cell), np.arange(lo[1] + cell / 2, hi[1], cell); X, Y = np.meshgrid(gx, gy)
    b = bed[cKDTree(xy).query(np.c_[X.ravel(), Y.ravel()], workers=1)[1]].reshape(X.shape) - sea; n, _ = label(b <= 0); edge = np.unique(np.r_[n[0], n[-1], n[:, 0], n[:, -1]]); wet = np.isin(n, edge[edge > 0]); land = ~wet
    shore = land & binary_dilation(wet); r = int(round(150 / cell)); y, x = np.ogrid[-r:r + 1, -r:r + 1]; top = maximum_filter(np.where(land, b, -1e9), footprint=x * x + y * y <= r * r)[shore]; g = np.hypot(*np.gradient(b, 2 * cell / 2)); flat = land & (b < 50) & (g < .1)
    return dict(shore_cells=int(shore.sum()), **{f'over_{h}_m_pct': round(float(100 * (top >= h).mean()), 2) for h in (10, 30, 60)}, low_gentle_km2=round(float(flat.sum() * cell ** 2 / 1e6), 2))


if __name__ == '__main__':
    a = sys.argv[2:]
    for f, s in zip(a[::2], a[1::2]): print(Path(f).parent.parent.name, Path(f).parent.name, Path(f).stem, json.dumps(measure(f, float(s))), flush=True)
