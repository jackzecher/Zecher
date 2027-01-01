"""low.jpg: kinds of gentle low ground on both islands.   Run:  python figure.py FOLDER_WITH_low-SEED.npz"""
import sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation
sys.path.insert(0, '../..'); from hill_ledger import slope

INK, GREY = '#191919', '#666666'; plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK}); C = [('New: under the sea in the last 20,000 years', '#257de0'), ('Raised: under the sea in the last 135,000 years', '#00b894'), ('Fill: 5 m or more of loose ground', '#f2a600'), ('Thin: less than 5 m', '#f47230')]
fig, ax = plt.subplots(1, 2, figsize=(11.6, 7.1), dpi=150); fig.subplots_adjust(left=.01, right=.99, top=.83, bottom=.02, wspace=.02); px = 30.
for s, a in zip(('281115', '321492'), ax):
    z = np.load(f'{sys.argv[1]}/low-{s}.npz'); xy, tri, b, sd, dry = z['xy'], z['tri'], z['bed'].astype(float), z['sed'], z['x_dry']; land = (z['ocean'] == 0) & (b > 0); lake = z['mode'] == 2
    lo, hi = xy[land].min(0) - 500, xy[land].max(0) + 500; side = max(hi - lo); mid = (lo + hi) / 2; n = int(side / px); gx = mid[0] - side / 2 + (np.arange(n) + .5) * px; gy = mid[1] - side / 2 + (np.arange(n) + .5) * px; X, Y = np.meshgrid(gx, gy); T = Triangulation(xy[:, 0], xy[:, 1], tri); I = lambda q: np.ma.filled(LinearTriInterpolator(T, q.astype(float))(X, Y), np.nan)
    h, L = I(b), I(land) > .5; g = I(slope(xy, tri, b)); dy, dx = np.gradient(h, px); sh = np.clip((.55 * (-dx * -.7 - dy * .7) + .75) / np.sqrt(1 + dx ** 2 + dy ** 2), 0, 1); im = np.ones((n, n, 3)) * np.array([.93, .95, .97]); im[L] = (.62 + .36 * sh[L])[:, None]
    low = L & (h < 200) & (g < 8) & (I(lake) < .5); q = I(np.minimum(dry, 3e5)); kind = np.select([q < 2e4, q < 1.35e5, I(sd) >= 5], [0, 1, 2], 3)
    for i, (_, c) in enumerate(C): m = low & (kind == i); im[m] = np.array(matplotlib.colors.to_rgb(c)) * (.55 + .5 * sh[m])[:, None]; im = np.clip(im, 0, 1)
    im[L & (I(lake) >= .5)] = (.55, .62, .68); a.imshow(im, origin='lower', extent=(gx[0], gx[-1], gy[0], gy[-1]), interpolation='bilinear'); a.axis('off'); a.text(.03, .97, s, transform=a.transAxes, fontsize=12, fontweight='bold', va='top'); x0, y0 = gx[0] + .05 * side, gy[0] + .04 * side; a.plot([x0, x0 + 5000], [y0, y0], color=INK, lw=2); a.text(x0 + 2500, y0 + .012 * side, '5 km', ha='center', fontsize=9)
fig.text(.015, .95, sys.argv[2] if len(sys.argv) > 2 else 'Gentle ground below 200 m', fontsize=14.5, fontweight='bold'); fig.text(.015, .915, 'Under 8 degrees and below 200 m, today. Everything else is grey.', fontsize=10, color=GREY)
fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, c in C], [n for n, _ in C], loc='upper left', bbox_to_anchor=(.008, .9), ncol=4, frameon=False, fontsize=9, handlelength=1, handleheight=1, columnspacing=1.2)
fig.savefig('low.jpg', facecolor='white', pil_kwargs=dict(quality=88))
