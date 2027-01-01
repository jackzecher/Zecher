"""Same-light hillshades of final states, one panel each, same area and scale. Read only. A picture for orientation, not a measurement.

Bed only, with sea and standing water in flat blue and ice left out. Light from the northwest at 38 degrees, no vertical exaggeration.
Run:  python twins_map.py G13_ROOT OUTPUT.png TITLE=STATE_FOLDER [TITLE=STATE_FOLDER ...]
"""
import os, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main(root, target, *jobs):
    root = Path(root).resolve(); os.environ.setdefault('NUMBA_CACHE_DIR', str(Path(target).resolve().parent / 'numba')); sys.path.insert(0, str(root / 'validation'))
    from measure import Field
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': '#191919'})
    panels = []
    for job in jobs:
        title, folder = job.split('=', 1)
        with np.load(Path(folder) / 'stage6.npz') as a:
            f = Field(a['xy'], a['tri']); b = a['f_bed']; z = f(b); wet = (f((a['l_ocean'] == 1).astype(float)) > .5) | (f((a['l_mode'] == 2).astype(float)) > .5)
        step = 20.; down, gx = np.gradient(z, step); gy = -down; az, alt = np.radians(315), np.radians(38)       # Field returns 20 m cells, north row first
        light = (np.sin(alt) + np.cos(alt) * (-gx * np.sin(az) - gy * np.cos(az))) / np.sqrt(1 + gx ** 2 + gy ** 2); shade = np.clip(.15 + .85 * light, 0, 1)
        panels.append((title, np.where(wet[..., None], np.array([.72, .82, .9]), shade[..., None] * np.array([.99, .97, .93])), wet, float(z.max()), step))
    land = np.any([~w for _, _, w, _, _ in panels], 0); r, c = np.flatnonzero(land.any(1)), np.flatnonzero(land.any(0)); pad = int(600 / panels[0][4]); box = np.s_[max(0, r[0] - pad):r[-1] + pad, max(0, c[0] - pad):c[-1] + pad]
    h, w = panels[0][1][box].shape[:2]; fig, axes = plt.subplots(1, len(panels), figsize=(4.2 * len(panels), 4.2 * h / w + .55), dpi=160, facecolor='white', squeeze=False)
    for ax, (title, im, _, top, step) in zip(axes[0], panels):
        ax.imshow(im[box], interpolation='antialiased'); ax.set_title(f'{title}\nhighest point {top:,.0f} m', fontsize=10, loc='left'); ax.axis('off')
    x = .04 * w; axes[0][0].plot([x, x + 5000 / panels[0][4]], [.96 * h] * 2, color='#191919', lw=2); axes[0][0].text(x, .945 * h, '5 km', fontsize=9)
    fig.tight_layout(); fig.savefig(target)


if __name__ == '__main__':
    main(*sys.argv[1:])
