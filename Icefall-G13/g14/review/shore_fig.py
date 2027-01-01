"""Chart for SHORE_TURNS.md from evidence/shore_turns/runs.json: rock taken by waves against the length of a turn.   Run:  python shore_fig.py RUNS.json OUT.png"""
import json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

INK, SOFT, GRID = '#191919', '#666666', '#e6e6e6'
SERIES = (('own', 'Sea level of each date', '#257de0', {1: 't-own1', 2: 't-own2', 4: 't-own4', 8: 't-own25000', 16: 't-own16', 32: 't-own32', 64: 't-own64'}), ('still', 'Sea level held for the step', '#f47230', {2: 't-still2', 4: 't-still4', 8: 't-still25000', 16: 't-still16'}))


def main(runs, out):
    R = json.load(open(runs)); plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK, 'axes.labelcolor': SOFT, 'xtick.color': SOFT, 'ytick.color': SOFT}); fig, ax = plt.subplots(1, 2, figsize=(9.6, 4.5), sharey=True)
    for a, (seed, r) in zip(ax, R.items()):
        for key, name, c, runs_ in SERIES:
            p = [(25000 / n, r[k]['waves_rock']) for n, k in runs_.items() if k in r]; a.plot(*zip(*p), color=c, lw=2, marker='o', ms=8, mec='white', mew=1.5, zorder=3, label=name)
            for i in ((0, -1) if key == 'own' else (-1,)): a.annotate('%.0f' % p[i][1], p[i], xytext=(0, 9 if key == 'own' else -17), textcoords='offset points', ha='center', fontsize=9.5)
        a.set_xscale('log'); a.set_xlim(33000, 290); a.set_ylim(0, 185); t = [25000, 12500, 6250, 3125, 1562.5, 781.25, 390.625]; a.set_xticks(t); a.set_xticklabels(['25,000', '12,500', '6,250', '3,125', '1,560', '780', '390'], fontsize=9); a.minorticks_off(); a.grid(axis='y', color=GRID, lw=.8); a.set_axisbelow(True); a.tick_params(length=0)
        for s in ('top', 'right', 'left'): a.spines[s].set_visible(False)
        a.spines['bottom'].set_color('#bbbbbb'); a.set_title('Island ' + seed, loc='left', fontsize=11, color=INK); a.set_xlabel('Length of a turn, years')
    ax[0].set_ylabel('Rock taken by waves, km³'); ax[1].legend(frameon=False, loc='upper right', fontsize=9.5)
    fig.suptitle('Shorter turns of waves and debris take less rock, and the change halves each time', x=.065, ha='left', fontsize=12.5, fontweight='bold'); fig.text(.065, .895, 'First 8.3 million years, steps of 25,000 years, one run per point', fontsize=10, color=SOFT); fig.tight_layout(rect=(0, 0, 1, .9)); fig.savefig(out, dpi=150)


if __name__ == '__main__': main(*sys.argv[1:])
