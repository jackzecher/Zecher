"""Draw two measured cross sections from the viewer: one at the tightest row of its stress.py window,
one at the dry break itself. The limit quoted is for the whole 2.4 m window.

Run from the repository root:  python Icefall-G13/g14/review/section.py OUTPUT.png [VIEWER.html]
"""
import os, shutil, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from playwright.sync_api import sync_playwright
import stress

SITES = [('281115', 26147, .58102, 'Blocked even with 5 cm more head', True), ('281115', 14303, .1476, 'Dry, but the flow is not ruled out', False)]
ROW = """([i,t,h,K])=>{const A=ISL.D.A,u=A.rx[i+1]-A.rx[i],v=A.ry[i+1]-A.ry[i],d=Math.hypot(u,v),xy=[];
 for(let l=-K;l<=K;l++)xy.push(A.rx[i]+t*u-v/d*l*h,A.ry[i]+t*v+u/d*l*h);const m=ISL.survey(xy,.05,[12800,12800]),z=[],w=[];
 for(let l=0;l<=2*K;l++){z.push(m[4*l]);w.push(m[4*l+2])}return {z,w,half:A.rw[i]*(1-t)+A.rw[i+1]*t,x:A.rx[i]+t*u,y:A.ry[i]+t*v}}"""


def main(target, viewer=stress.ROOT / 'demo/Icefall-G13.html'):
    plt.rcParams.update({'font.size': 9, 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#666666'})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=160, facecolor='white')
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(120000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        for ax, (seed, i, t, title, tightest) in zip(axes, SITES):
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s)}', seed)
            r = p.evaluate(stress.JS, dict(list=[[i, t]], half=stress.HALF, h=stress.H))[0]
            wi, wt = r['worst'] if tightest else (i, t)
            half = p.evaluate('([i,t])=>ISL.D.A.rw[i]*(1-t)+ISL.D.A.rw[i+1]*t', [i, t])
            K = int(np.ceil(3 * half / stress.H))
            s = p.evaluate(ROW, [wi, wt, stress.H, K])
            x, z, w = np.arange(-K, K + 1) * stress.H, np.array(s['z']), np.array(s['w'])
            base = r['head']
            lo = (z - base).min() - .05
            if (w > .004).any():
                ax.fill_between(x, z - base, np.maximum(z + w, z) - base, where=w > .004, color='#257de0', lw=0, label='Water as drawn')
            ax.fill_between(x, lo, z - base, color='#e4e2dd', lw=0)
            ax.plot(x, z - base, color='#666666', lw=1.5, label='Bed and stones')
            ax.axhline(0, color='#f47230', lw=2, label='Highest possible level')
            for e in (-s['half'], s['half']):
                ax.axvline(e, color='#b5b5b5', lw=1, ls=(0, (3, 3)))
            ax.text(s['half'] + .06, .31, 'nominal bank', color='#666666', fontsize=8, va='top', bbox=dict(facecolor='white', edgecolor='none', pad=1.5))
            ax.set(ylim=(lo, .32), xlim=(x[0], x[-1]), xlabel='Distance across channel, m', ylabel='Height above or below that level, m')
            ax.set_title(f"{title}\nseed {seed}, x {s['x']:.1f}, y {s['y']:.1f}: needs {r['q']*1000:.0f} L/s, window limit {r['lo'][0]*1000:.0f} L/s", loc='left', fontsize=9.5, color='#191919')
            ax.spines[['top', 'right']].set_visible(False)
            ax.spines[['left', 'bottom']].set_color('#d5d5d5')
            print(seed, i, t, 'worst row', wi, round(wt, 4), 'flow', r['q'], 'bound', r['lo'], 'wet samples', int((w > .004).sum()))
        b.close()
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3, frameon=False)
    fig.tight_layout(rect=(0, .07, 1, 1))
    fig.savefig(target)


if __name__ == '__main__':
    main(*sys.argv[1:])
