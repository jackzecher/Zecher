"""Draw three sections per island from feasible.py output, picked by rule and not by eye. Read only.

  typical   failing with the lower side open to dry ground, mean flow at least 30 L/s, at the median height short
  worst     the same group, largest height short
  join      failing where another channel joins on the lower side, at the median height short
Run:  python feasible_plot.py OUTPUT.png STEM VIEWER.html SEED [STEM VIEWER.html SEED ...]
"""
import csv, gzip, io, os, shutil, sys
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from banks import survey

INK, GREY, BLUE, ORANGE, AQUA = '#191919', '#666666', '#257de0', '#f47230', '#00b894'


def main(target, *jobs):
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'text.color': INK, 'axes.labelcolor': GREY, 'xtick.color': GREY, 'ytick.color': GREY})
    jobs = [jobs[j:j + 3] for j in range(0, len(jobs), 3)]; fig, axes = plt.subplots(len(jobs), 3, figsize=(12, 3.3 * len(jobs) + .5), dpi=160, facecolor='white', squeeze=False); u = np.linspace(-3, 3, 361)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        for row, (stem, viewer, seed) in zip(axes, jobs):
            A = list(csv.DictReader(io.StringIO(gzip.decompress(Path(stem + '.csv.gz').read_bytes()).decode()))); A = {k: np.array([float(r[k]) for r in A]) for k in A[0]}
            short = A['need'] - A['crest']; bad = short > .05; dry = np.flatnonzero(bad & (A['standing_water'] == 0) & (A['joining_channel'] == 0) & (A['mean_flow'] >= .03)); join = np.flatnonzero(bad & (A['joining_channel'] == 1)); mid = lambda k: k[np.argsort(short[k])[len(k) // 2]]
            p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True); p.set_default_timeout(600000)
            p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
            p.goto(Path(viewer).resolve().as_uri()); p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready'); p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s)}', seed)
            for ax, name, k in zip(row, ('Typical failure', 'Worst failure', 'Beside a joining channel'), (mid(dry), dry[np.argmax(short[dry])], mid(join))):
                off = A['half_width'][k] * u; v = survey(p, np.stack((A['x'][k] - A['ty'][k] * off, A['y'][k] + A['tx'][k] * off), -1)) - A['clear_level'][k]; bed, top = v[:, 0], v[:, 1]; wet = top - bed > .004
                ax.fill_between(off, bed, top, where=wet, color=BLUE, alpha=.3, lw=0); ax.plot(off, np.where(wet, top, np.nan), color=BLUE, lw=2); ax.plot(off, bed, color=INK, lw=1.2)
                ax.axhline(A['need'][k], color=ORANGE, lw=1.5, ls=(0, (5, 2))); ax.axhline(A['crest'][k], color=AQUA, lw=1.5, ls=(0, (2, 2)))
                for s in (-1, 1): ax.axvline(s * A['half_width'][k], color='#d9d9d9', lw=1, zorder=0)
                ax.set_title(f"{name}\n{seed} · segment {int(A['i'][k])} · {A['mean_flow'][k] * 1000:.0f} L/s · {short[k] * 100:.0f} cm short", fontsize=9, loc='left')
                for s in ('top', 'right'): ax.spines[s].set_visible(False)
                for s in ('left', 'bottom'): ax.spines[s].set_color('#d9d9d9')
                ax.tick_params(length=0); ax.set_xlabel('metres across the channel'); print(seed, name, {q: round(float(A[q][k]), 3) for q in ('i', 't', 'half_width', 'mean_flow', 'need', 'crest', 'cross_slope', 'grade', 'low_ground_drop')})
            row[0].set_ylabel('metres above clear-water level'); p.close()
        b.close()
    fig.legend(handles=[Line2D([], [], color=INK, lw=1.2, label='bed with stones'), Line2D([], [], color=BLUE, lw=2, label='water, new level'), Line2D([], [], color=ORANGE, lw=1.5, ls=(0, (5, 2)), label='level that carries the flow'),
                        Line2D([], [], color=AQUA, lw=1.5, ls=(0, (2, 2)), label='lower side crest'), Line2D([], [], color='#d9d9d9', lw=1, label='nominal banks')], loc='lower center', ncol=5, frameon=False)
    fig.tight_layout(rect=(0, .35 / (3.3 * len(jobs) + .5), 1, 1)); fig.savefig(target)


if __name__ == '__main__':
    main(*sys.argv[1:])
