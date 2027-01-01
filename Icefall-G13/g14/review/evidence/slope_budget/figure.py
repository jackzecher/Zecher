"""budget.png from tables.json and published.csv.   Run in this folder:  python figure.py"""
import csv, json, statistics as st
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

INK, GREY = '#191919', '#666666'; plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': INK, 'axes.labelcolor': GREY, 'xtick.color': GREY, 'ytick.color': INK, 'axes.edgecolor': '#cccccc'})
Z = json.load(open('tables.json')); CL = ['5-15', '15-35', '35-50', '50+']; G = [('Soil making', ['creep'], '#257de0'), ('Slides', ['slides'], '#f47230'), ('Sea', ['coast13'], '#00b894'), ('Rivers and banks', ['fluvial13', 'lateral'], '#f2a600'), ('Debris flows', ['chutes'], '#ee7fac')]
fig = plt.figure(figsize=(11, 5.2), dpi=160); a = fig.add_axes([.17, .13, .42, .62]); b = fig.add_axes([.665, .13, .315, .62]); y = 0; ticks = []
for c in CL:
    for s in ('281115', '321492'):
        tot = 0; v = np.zeros(len(G))
        for e in Z[s]['stages'][2:]:   # the last 1.2 million years, weighted by volume
            x = e['step']['slopes'][c]; w = x['rock'] * x['mean_km2'] * (e['years'][1] - e['years'][0]); tot += w; v += w * np.array([sum(x['rock_share'].get(k, 0) for k in g[1]) for g in G])
        v = 100 * v / tot; left = 0
        for (n, _, col), x in zip(G, v):
            if x > .4: a.barh(y, x - .35, left=left, height=.78, color=col, linewidth=0)
            if x >= 9: a.text(left + x / 2, y, '%.0f' % x, ha='center', va='center', color='white' if col in ('#257de0',) else INK, fontsize=9.5)
            left += x
        ticks.append((y, s)); print(c, s, dict(zip([g[0] for g in G], v.round(1)))); y += 1
    a.text(-13, y - 1.5, c.replace('-', '–').replace('50+', 'over 50') + '°', ha='right', va='center', fontsize=11, fontweight='bold'); y += .55
a.set_yticks([t[0] for t in ticks], [t[1] for t in ticks], fontsize=8.5, color=GREY); a.invert_yaxis(); a.set_xlim(0, 100); a.set_xlabel('Percent of the rock removed, ice-free slopes, last 1.2 million years'); a.tick_params(length=0)
for q in ('top', 'right', 'left'): a.spines[q].set_visible(False)
h = [plt.Rectangle((0, 0), 1, 1, color=g[2]) for g in G]; fig.legend(h, [g[0] for g in G], loc='upper left', bbox_to_anchor=(.16, .835), ncol=5, frameon=False, fontsize=9, handlelength=1, handleheight=1, columnspacing=1.0)
P = [float(r['D_m2_per_ka']) for r in csv.DictReader(open('published.csv'))]; rng = np.random.default_rng(3); cx = {}
for p in sorted(P):   # stack dots that would overlap
    k = round(np.log10(p) * 11); cx[k] = cx.get(k, 0) + 1; b.scatter(p, .33 + .085 * cx[k], s=46, color=GREY, edgecolor='white', linewidth=1, zorder=3)
m = [x for s in Z for x in Z[s]['flux'] if x['cls'] == '15-35']; dc = [x['Dc_m2_per_ka'] for x in m]; dq = [x['D_that_gives_q'] for x in m]
for yy, v, n in ((.24, dc, 'Model, as set'), (.11, dq, 'Model, what the soil\non hand allows')): b.plot([min(v), max(v)], [yy, yy], color='#257de0', lw=7, solid_capstyle='butt', zorder=3); b.text(min(v) * .78, yy, n, ha='right', va='center', fontsize=9.5)
b.axvline(st.median(P), ymin=.34, ymax=.93, color=INK, lw=1, ls=(0, (3, 3))); b.text(st.median(P), .955, 'median %.0f' % st.median(P), ha='center', fontsize=9.5); b.text(1.05, .9, '27 published\nvalues, wetter\nplaces', fontsize=9.5, color=GREY, va='top')
b.set_xscale('log'); b.set_xlim(1, 160); b.set_ylim(0, 1); b.set_yticks([]); b.set_xticks([1, 3, 10, 30, 100], ['1', '3', '10', '30', '100']); b.minorticks_off(); b.set_xlabel('Transport coefficient, m² per 1,000 years')
for q in ('top', 'right', 'left'): b.spines[q].set_visible(False)
fig.text(.02, .935, 'On slopes of 15–35° most rock leaves as soil, and slides take little', fontsize=13.5, fontweight='bold'); fig.text(.02, .885, 'Three-repair histories, both seeds', fontsize=10, color=GREY); fig.text(.665, .835, 'The model sets creep at 2.4 to 4 times\nthe published median', fontsize=10, fontweight='bold', va='center')
fig.savefig('budget.png', facecolor='white'); print(min(dc), max(dc), min(dq), max(dq), min(dc) / st.median(P), max(dc) / st.median(P))
