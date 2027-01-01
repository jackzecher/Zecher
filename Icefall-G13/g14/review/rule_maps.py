"""Draws the relief of the finished islands side by side, without and with a wave rule. Read only.
Run:  python rule_maps.py OUT.png "TITLE LEFT" "TITLE RIGHT" LEFT.npz RIGHT.npz [LEFT.npz RIGHT.npz ...]      one pair per row, all at the sea level of today
Grid of 40 m by nearest point, lit from the northwest, heights as they are. Ice is not drawn.
"""
import sys
from pathlib import Path
import numpy as np


def grid(f, cell=40.):
    from scipy.spatial import cKDTree
    z = np.load(f, allow_pickle=True); xy, b = z['xy'], z['f_bed']; lo, hi = xy.min(0), xy.max(0); x, y = np.arange(lo[0] + cell / 2, hi[0], cell), np.arange(lo[1] + cell / 2, hi[1], cell); X, Y = np.meshgrid(x, y)
    return b[cKDTree(xy).query(np.c_[X.ravel(), Y.ravel()])[1]].reshape(X.shape), (lo[0] / 1e3, hi[0] / 1e3, lo[1] / 1e3, hi[1] / 1e3), str(int(z['seed'])), float(z['area'][b > 0].sum() / 1e6)


def main(out, left, right, *files):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.colors import LightSource, LinearSegmentedColormap, Normalize
    G = [grid(f) for f in files]; n = len(G) // 2; top = 1000.; land = LinearSegmentedColormap.from_list('land', ['#e6ead9', '#c5cba6', '#a39a72', '#7d6a50', '#5b4a3c']); fig, ax = plt.subplots(n, 2, figsize=(10.5, 5.1 * n + .7), squeeze=False, layout='constrained', facecolor='white'); sun = LightSource(315, 40)
    wet = [(g[0] > 0) for g in G]; r = [np.flatnonzero(np.any([w.any(k) for w in wet], 0)) for k in (1, 0)]
    for i, (b, e, seed, km2) in enumerate(G):
        a = ax[i // 2, i % 2]; dx = (e[1] - e[0]) * 1e3 / b.shape[1]; c = land(Normalize(0, top)(b))[..., :3]; c = sun.shade_rgb(c, np.maximum(b, 0), blend_mode='soft', vert_exag=2, dx=dx, dy=dx); s = np.clip(-b / 200, 0, 1)[..., None]; c = np.where(b[..., None] > 0, c, (1 - s) * np.array([.83, .89, .93]) + s * np.array([.62, .72, .80]))
        a.imshow(c, origin='lower', extent=e, interpolation='nearest'); m = .8; a.set_xlim(e[0] + r[1][0] * dx / 1e3 - m, e[0] + r[1][-1] * dx / 1e3 + m); a.set_ylim(e[2] + r[0][0] * dx / 1e3 - m, e[2] + r[0][-1] * dx / 1e3 + m); a.set_xticks([]); a.set_yticks([])
        for k in a.spines.values(): k.set_visible(False)
        a.set_title(f'{left if i % 2 == 0 else right}\nIsland {seed}, {km2:.0f} km² of land', fontsize=11, loc='left', color='#222222')
        if i == 0: x0, y0 = a.get_xlim()[0] + 1, a.get_ylim()[0] + .9; a.plot([x0, x0 + 5], [y0, y0], color='#222222', lw=2); a.text(x0, y0 + .25, '5 km', fontsize=9, color='#222222')
    q = fig.colorbar(plt.cm.ScalarMappable(Normalize(0, top), land), ax=ax, orientation='horizontal', shrink=.4, aspect=35, pad=.02); q.set_label('Height above today\'s sea, m', fontsize=9); q.outline.set_visible(False); q.ax.tick_params(labelsize=9); fig.savefig(out, dpi=150); print(out)


if __name__ == '__main__': main(*sys.argv[1:])
