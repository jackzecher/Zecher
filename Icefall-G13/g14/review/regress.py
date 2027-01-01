"""What did a candidate make worse? Same river positions in the G13 viewer and a candidate viewer. Read only.

Positions are random along the channels with a fixed seed, so they do not line up with the candidate's solved sections.
  level  drawn water level at the centreline position, from the exported control table
  wall   largest drop from drawn water to adjacent lower dry ground, as in surface.py
Every worsening is counted, and the largest are listed with their locations.
Run from the repository root:  python Icefall-G13/g14/review/regress.py CANDIDATE.html OUTPUT.json [BASELINE.html] [SEED ...]
"""
import json, os, shutil, sys
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
import surface

ROOT = Path(__file__).resolve().parents[3]
N, RNG = 20000, 20270107
LEVEL = """list=>{const A=ISL.D.A;return list.map(([i,t])=>{const o=A.ctlOffset[i],n=A.ctlOffset[i+1]-o,j=Math.min(n-1,Math.floor(t*n)),f=t*n-j;
  return [(1-f)*A.ctlRise[o+j]+f*A.ctlRise[o+j+1],(1-t)*(A.rbank[i]-A.rmean[i])+t*(A.rbank[i+1]-A.rmean[i+1]),A.rq[i],A.rx[i]+t*(A.rx[i+1]-A.rx[i]),A.ry[i]+t*(A.ry[i+1]-A.ry[i])]})}"""
SEGS = "()=>{const A=ISL.D.A,i=[];for(const [a,b] of ISL.D.h.rivers)for(let k=a;k<b-1;k++)i.push(k);return {i,d:i.map(k=>Math.hypot(A.rx[k+1]-A.rx[k],A.ry[k+1]-A.ry[k]))}}"


def main(candidate, target, baseline=ROOT / 'demo/Icefall-G13.html', *seeds):
    seeds = seeds or ('281115', '321492')
    got, rep = {}, dict(rng=RNG, sections=N)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        for name, viewer in (('old', baseline), ('new', candidate)):
            p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
            p.set_default_timeout(300000)
            p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
            p.goto(Path(viewer).resolve().as_uri())
            p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
            for seed in seeds:
                p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
                a = p.evaluate(SEGS); i, d = np.array(a['i']), np.array(a['d'])
                edge = np.r_[0, np.cumsum(d)]
                pos = np.random.default_rng(RNG).uniform(0, edge[-1], N)
                k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1)
                sites = [[int(i[e]), float(min(1, (s - edge[e]) / d[e]))] for e, s in zip(k, pos)]
                got[name, seed] = np.array(p.evaluate(LEVEL, sites)), np.array(p.evaluate(surface.JS, dict(list=sites, h=surface.H))), sites
            p.close()
        b.close()
    for seed in seeds:
        (l0, w0, s0), (l1, w1, s1) = got['old', seed], got['new', seed]
        assert s0 == s1 and np.array_equal(l0[:, 1:], l1[:, 1:]), 'channel geometry differs'
        up, wall = l1[:, 0] - l0[:, 0], w1[:, 1] - w0[:, 1]
        bad0, bad1, over0, over1 = w0[:, 1] > .05, w1[:, 1] > .05, l0[:, 0] > l0[:, 1], l1[:, 0] > l1[:, 1]
        f = lambda m: round(float(np.mean(m)), 4)
        order = np.argsort(-wall)[:5]; high = np.argsort(-up)[:5]
        row = lambda e: dict(i=s0[e][0], t=round(s0[e][1], 5), x=round(float(l0[e, 3]), 2), y=round(float(l0[e, 4]), 2), mean_flow=round(float(l0[e, 2]), 4), level_change=round(float(up[e]), 3), wall_before=round(float(w0[e, 1]), 3), wall_after=round(float(w1[e, 1]), 3))
        rep[seed] = dict(level_raised_over_1cm=f(up > .01), level_raised_over_10cm=f(up > .1), level_lowered_over_1cm=f(up < -.01), level_change_percentiles_1_50_99_100=[round(float(v), 3) for v in np.percentile(up, [1, 50, 99, 100])],
                         wall_over_5cm=dict(before=f(bad0), after=f(bad1), new=f(~bad0 & bad1), cured=f(bad0 & ~bad1)), wall_grew_over_1cm=f(wall > .01), wall_shrank_over_1cm=f(wall < -.01),
                         over_design_bank=dict(before=f(over0), after=f(over1), new=f(~over0 & over1), cured=f(over0 & ~over1)), worst_wall_growth=[row(e) for e in order], largest_level_rise=[row(e) for e in high])
        print(seed, json.dumps(rep[seed], indent=1), flush=True)
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
