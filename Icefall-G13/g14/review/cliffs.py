"""Where are the cliffs, and do any rivers cross them? Read only. Companion to falls_audit.py.

Every pair of neighbouring 10 m ground samples with a drop of 30 m or more, its foot elevation, and its distance to
the nearest exported channel (8 L/s and up) and nearest channel at 30 L/s or more. Describes the map; sets no target.
Run from the repository root:  python Icefall-G13/g14/review/cliffs.py OUTPUT.json [VIEWER.html] [SEED ...]
"""
import json, os, shutil, sys, time
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree
from playwright.sync_api import sync_playwright
import falls_audit as F

ROOT = Path(__file__).resolve().parents[3]


def main(target, viewer=ROOT / 'demo/Icefall-G13.html', *seeds):
    rep = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(600000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        for seed in seeds or ('281115', '321492'):
            start = time.time()
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
            rows = []
            for j in range(0, 2560, 256):
                rows.append(np.array(p.evaluate("""j0=>{const xy=new Float64Array(2560*256*2);let k=0;for(let j=j0;j<j0+256;j++)for(let i=0;i<2560;i++){xy[k++]=10*i+5;xy[k++]=10*j+5}
                    const m=ISL.survey(xy,10,[12800,12800],true),r=[];for(let i=0;i<m.length;i+=4)r.push(Math.round(m[i+2]*100)/100);return r}""", j), 'f4').reshape(256, 2560))
            z = np.vstack(rows)
            a = p.evaluate("""()=>{const A=ISL.D.A,o={i:[],q:[],x:[],y:[],z:[]};for(const [a,b] of ISL.D.h.rivers)for(let k=a;k<b-1;k++){o.i.push(k);o.q.push(A.rq[k]);o.x.push([A.rx[k],A.rx[k+1]]);o.y.push([A.ry[k],A.ry[k+1]]);o.z.push([A.rz[k],A.rz[k+1]])}return o}""")
            q, x, y, rz = (np.array(a[c]) for c in 'qxyz')
            f = np.linspace(0, 1, 9)
            pts = np.stack((x[:, :1] + (x[:, 1:] - x[:, :1]) * f, y[:, :1] + (y[:, 1:] - y[:, :1]) * f), -1)
            trees = dict(any_channel=cKDTree(pts.reshape(-1, 2)), over_30_Ls=cKDTree(pts[q >= .03].reshape(-1, 2)))
            L = []
            for axis in (0, 1):
                d = np.abs(np.diff(z, axis=axis))
                jj, ii = np.nonzero(d >= 30)
                n = (jj + 1, ii) if axis == 0 else (jj, ii + 1)
                hi, lo = np.maximum(z[jj, ii], z[n]), np.minimum(z[jj, ii], z[n])
                L.append(np.c_[(ii + n[1]) * 5 + 5, (jj + n[0]) * 5 + 5, d[jj, ii], lo, hi])
            L = np.vstack(L); L = L[L[:, 4] > 0]
            mask = np.zeros(z.shape, bool)
            mask[np.clip((L[:, 1] / 10).astype(int), 0, 2559), np.clip((L[:, 0] / 10).astype(int), 0, 2559)] = True
            groups = label(mask, np.ones((3, 3)))[1]
            out = dict(pairs=len(L), separate_cliffs=int(groups), foot_below_10m=int((L[:, 3] < 10).sum()), foot_below_sea=int((L[:, 3] < 0).sum()),
                       drop_percentiles_50_90_100=[round(float(v), 1) for v in np.percentile(L[:, 2], [50, 90, 100])])
            for name, tree in trees.items():
                d = tree.query(L[:, :2])[0]
                out['distance_to_' + name] = dict(within_10m=int((d <= 10).sum()), within_20m=int((d <= 20).sum()), median_m=round(float(np.median(d)), 1), nearest_m=round(float(d.min()), 1))
            # Streams of 8 to 30 L/s, below the original observer's supply limit, with the same launch rule.
            small = np.flatnonzero(q < .03); dd = np.hypot(x[small, 1] - x[small, 0], y[small, 1] - y[small, 0])
            launches = [[a['i'][k], (j + .5) / m] for k, m in zip(small, np.ceil(dd).astype(int)) for j in range(m)]
            r = []
            for g in range(0, len(launches), 20000):
                r += p.evaluate(F.JS, dict(angles=(0,), scales=(1.,), fixed=(3.,), reach=F.REACH, ds=F.DS, px=.25, launches=launches[g:g + 20000]))
            r = np.array(r); wet = r[:, 0] > 0; e = int(np.argmax(np.where(wet, np.abs(r[:, 2]), 0)))
            k = a['i'].index(launches[e][0]); t = launches[e][1]
            out['streams_8_to_30_Ls'] = dict(launches=len(r), best_height=round(float(abs(r[e, 2])), 2), at=dict(i=launches[e][0], t=round(t, 5), x=round(float(x[k, 0] + t * (x[k, 1] - x[k, 0])), 2), y=round(float(y[k, 0] + t * (y[k, 1] - y[k, 0])), 2), mean_flow=round(float(q[k]), 4), speed=round(float(r[e, 1]), 2)),
                                             over_10m=int((np.abs(r[wet, 2]) >= 10).sum()), best_height_at_3m_s=round(float(np.abs(r[wet, 4]).max()), 2))
            fall = rz[:, 0] - rz[:, 1]; s = int(np.argmax(fall))
            out['largest_single_segment_fall'] = dict(i=a['i'][s], fall_m=round(float(fall[s]), 2), length_m=round(float(np.hypot(*(np.diff(c[s])[0] for c in (x, y)))), 2), mean_flow=round(float(q[s]), 4))
            best = L[np.argsort(-L[:, 2])[:5]]
            out['largest'] = [dict(x=float(v[0]), y=float(v[1]), drop=round(float(v[2]), 1), foot=round(float(v[3]), 1), top=round(float(v[4]), 1), to_channel_m=round(float(trees['any_channel'].query(v[:2])[0]), 1)) for v in best]
            out['runtime_s'] = round(time.time() - start, 1)
            rep[seed] = out
            print(seed, json.dumps(out, indent=1), flush=True)
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
