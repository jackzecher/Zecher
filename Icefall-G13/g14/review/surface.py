"""Is the drawn water surface physically possible across the channel? Read only.

Random sections by channel length, sampled every 2.5 cm to two nominal half-widths per side (the widest the viewer draws
a channel). Two things are measured between neighbouring samples:
  step  both wet, but their water levels differ. Water 2.5 cm apart should be almost level.
  wall  one wet and one dry, with the dry ground lower than the water beside it, so nothing holds the water up.
Run from the repository root:  python Icefall-G13/g14/review/surface.py OUTPUT.json [VIEWER.html] [SEED ...]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
N, RNG, H = 20000, 20270104, .025
JS = r"""
({list, h}) => { const A = ISL.D.A, out = []; let batch = [], size = 0;
 const flush = () => { const xy = new Float64Array(size*2); let k = 0;
  for (const s of batch) for (let l = -s.K; l <= s.K; l++) { xy[k++] = s.x-s.ty*l*h; xy[k++] = s.y+s.tx*l*h; }
  const m = ISL.survey(xy, .05, [12800, 12800]); let o = 0;
  for (const s of batch) { let step = 0, wall = 0, wallIn = 0, wallAt = 0, wet = 0;
   for (let c = 0; c <= 2*s.K; c++) { const a = o+4*c; if (!Number.isFinite(m[a]+m[a+2])) throw Error('nonfinite'); const wa = m[a+2] > .004; if (wa) wet++; if (!c) continue;
     const b = a-4, wb = m[b+2] > .004, ta = m[a]+m[a+2], tb = m[b]+m[b+2], off = Math.max(Math.abs(c-s.K), Math.abs(c-1-s.K))*h;
     if (wa && wb) step = Math.max(step, Math.abs(ta-tb));
     else if (wa !== wb) { const v = wa ? ta-m[b] : tb-m[a]; if (v > wall) { wall = v; wallAt = off/s.w; } if (off <= s.w) wallIn = Math.max(wallIn, v); } }
   out.push([step, wall, wallIn, wallAt, wet, s.over]); o += 4*(2*s.K+1); } batch = []; size = 0; };
 for (const [i, t] of list) { const u = A.rx[i+1]-A.rx[i], v = A.ry[i+1]-A.ry[i], d = Math.hypot(u, v), w = A.rw[i]*(1-t)+A.rw[i+1]*t, K = Math.ceil(2*w/h)+2;
  const co = A.ctlOffset[i], cn = A.ctlOffset[i+1]-co, cj = Math.min(cn-1, Math.floor(t*cn)), cf = t*cn-cj;
  // Stage above G13's design bank: same comparison as additional_nodes_above_bank in controls/capacity.py.
  const over = (1-cf)*A.ctlRise[co+cj]+cf*A.ctlRise[co+cj+1] > (A.rbank[i]-A.rmean[i])*(1-t)+(A.rbank[i+1]-A.rmean[i+1])*t ? 1 : 0;
  batch.push({over, x: A.rx[i]+t*u, y: A.ry[i]+t*v, tx: u/d, ty: v/d, w, K}); size += 2*K+1; if (size > 7e5) flush(); }
 if (size) flush(); return out; }
"""


def describe(r):
    if not len(r):
        return dict(sections=0)
    share = lambda c, v: round(float((r[:, c] > v).mean()), 4)
    return dict(sections=len(r), stage_above_design_bank=share(5, .5), step_over_1cm=share(0, .01), step_over_5cm=share(0, .05), step_over_10cm=share(0, .1),
                wall_over_1cm=share(1, .01), wall_over_5cm=share(1, .05), wall_over_10cm=share(1, .1),
                wall_between_nominal_banks_over_5cm=share(2, .05), largest_step_m=round(float(r[:, 0].max()), 3), largest_wall_m=round(float(r[:, 1].max()), 3))


def main(target, viewer=ROOT / 'demo/Icefall-G13.html', *seeds):
    rep = dict(rng=RNG, viewer=Path(viewer).name)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(300000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        for seed in seeds or ('281115', '321492'):
            start = time.time()
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
            a = p.evaluate("""()=>{const A=ISL.D.A,R=ISL.D.h.rivers,o={i:[],d:[],q:[],b0:[],b1:[]};
              const g=k=>Math.atan2(A.ry[k+1]-A.ry[k],A.rx[k+1]-A.rx[k]),turn=(x,y)=>{const e=Math.abs(x-y)%(2*Math.PI);return Math.min(e,2*Math.PI-e)*180/Math.PI};
              for(const [a,b,c] of R)for(let k=a;k<b-1;k++){o.i.push(k);o.d.push(Math.hypot(A.rx[k+1]-A.rx[k],A.ry[k+1]-A.ry[k]));o.q.push(A.rq[k]);
                o.b0.push(k>a?turn(g(k),g(k-1)):-1);o.b1.push(k<b-2?turn(g(k),g(k+1)):-1)} return o}""")
            i, d, q, b0, b1 = (np.array(a[k]) for k in ('i', 'd', 'q', 'b0', 'b1'))
            edge = np.r_[0, np.cumsum(d)]
            pos = np.random.default_rng(RNG).uniform(0, edge[-1], N)
            k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1)
            t = np.minimum(1, (pos - edge[k]) / d[k])
            r = np.array(p.evaluate(JS, dict(list=[[int(i[e]), float(f)] for e, f in zip(k, t)], h=H)))
            near = np.minimum(t, 1 - t) * d[k]
            bend = np.where(t < .5, b0[k], b1[k])
            out = dict(all=describe(r), over_30_Ls=describe(r[q[k] >= .03]), middle_of_segment=describe(r[near > 3]),
                       within_1m_of_bend_over_30deg=describe(r[(near < 1) & (bend > 30)]), within_1m_of_bend_under_10deg=describe(r[(near < 1) & (bend >= 0) & (bend < 10)]),
                       within_1m_of_river_end_or_junction=describe(r[(near < 1) & (bend < 0)]))
            wall = r[r[:, 1] > .05]
            out['position_of_walls_over_5cm_in_half_widths'] = np.histogram(wall[:, 3], [0, .5, .95, 1.05, 1.5, 1.95, 2.1])[0].tolist()
            order = np.argsort(-r[:, 0] * (q[k] >= .03))[:5]
            out['largest_steps_over_30_Ls'] = [dict(i=int(i[k[e]]), t=round(float(t[e]), 5), step=round(float(r[e, 0]), 3), mean_flow=float(q[k[e]])) for e in order]
            out['runtime_s'] = round(time.time() - start, 1)
            rep[seed] = out
            print(seed, json.dumps(out), flush=True)
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
