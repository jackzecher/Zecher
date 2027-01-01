"""Can river sections carry their assigned mean flow under G13's own friction rule? Read only.

ratio = sum(depth^(5/3)) across the delivered section / the same sum for the clear design section.
controls/capacity.py solves stage so this ratio is at least 1 at each control. Roughness and slope cancel.
Compared: sections at solved controls, and random positions drawn by channel length with a fixed seed.
Run from the repository root:  python Icefall-G13/g14/review/flow.py SEED OUTPUT.json [VIEWER.html]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
N, RNG, HALF = 40000, 20270102, 64
JS = r"""
([list, n]) => { const A = ISL.D.A, per = 2*n+1, out = [], chunk = Math.floor(8e5/per), L = (k, i, t) => A[k][i]+t*(A[k][i+1]-A[k][i]);
 for (let s = 0; s < list.length; s += chunk) { const part = list.slice(s, s+chunk), xy = new Float64Array(part.length*per*2); let k = 0;
  for (const [i, t] of part) { const u = A.rx[i+1]-A.rx[i], v = A.ry[i+1]-A.ry[i], d = Math.hypot(u, v), w = L('rw', i, t);
   for (let j = -n; j <= n; j++) { const c = w*j/n; xy[k++] = L('rx', i, t)-v/d*c; xy[k++] = L('ry', i, t)+u/d*c; } }
  const m = ISL.survey(xy, .05, [12800, 12800]);
  part.forEach(([i, t], q) => { const mean = L('rmean', i, t), bank = L('rbank', i, t); let have = 0, want = 0;
   for (let j = 0; j < per; j++) { const e = j && j < per-1 ? 1 : .5, h = m[4*(q*per+j)+2], u = (j-n)/n; if (!Number.isFinite(h)) throw Error('nonfinite');
    if (h > .004) have += e*h**(5/3); want += e*Math.max(0, mean-bank*u*u)**(5/3); }
   out.push(have/want); }); }
 return out; }
"""


def describe(r):
    return dict(sections=len(r), percentiles_1_5_25_50=[round(float(v), 3) for v in np.percentile(r, [1, 5, 25, 50])],
                below_90pct=round(float((r < .9).mean()), 4), below_50pct=round(float((r < .5).mean()), 4),
                below_10pct=round(float((r < .1).mean()), 4), dry=round(float((r == 0).mean()), 5))


def main(seed, target, viewer=ROOT / 'demo/Icefall-G13.html'):
    start = time.time()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(300000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
        a = p.evaluate("""()=>{const A=ISL.D.A,i=[];for(const [a,b] of ISL.D.h.rivers)for(let k=a;k<b-1;k++)i.push(k);
            return {i,d:i.map(k=>Math.hypot(A.rx[k+1]-A.rx[k],A.ry[k+1]-A.ry[k])),n:i.map(k=>A.ctlOffset[k+1]-A.ctlOffset[k]),q:i.map(k=>A.rq[k])}}""")
        i, d, n, q = (np.array(a[k]) for k in 'idnq')
        g = np.random.default_rng(RNG)
        edge = np.r_[0, np.cumsum(d)]
        pos = g.uniform(0, edge[-1], N)
        k = np.clip(np.searchsorted(edge, pos, 'right') - 1, 0, len(i) - 1)
        t = np.minimum(1, (pos - edge[k]) / d[k])
        ok = n[k] > 1
        tc = np.where(ok, g.integers(1, np.maximum(n[k], 2)) / n[k], 0)
        run = lambda kk, tt: np.array(p.evaluate(JS, [[[int(i[e]), float(f)] for e, f in zip(kk, tt)], HALF]))
        r, rc = run(k, t), run(k[ok], tc[ok])
        b.close()
    phase = (t * n[k]) % 1
    mid = (phase > .4) & (phase < .6)
    big = q[k] >= .03
    rep = dict(seed=seed, rng=RNG, at_solved_controls=describe(rc), at_random=describe(r), random_mid_interval=describe(r[mid]),
               random_over_30_Ls=describe(r[big]), random_under_30_Ls=describe(r[~big]), runtime_s=round(time.time() - start, 1))
    Path(target).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
