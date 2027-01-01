"""Why did native ground with frozen water levels dry sections that were wet in G13? Read only.

Input is the candidate's list of newly dry transects (segment, fraction). Each is resurveyed in the released G13 viewer with the
same 129 samples between the nominal banks. In carve(), the floor there is min(ground, design floor) plus stones, and the
stones do not depend on the ground. So any sample that was wet in G13 but dry on native ground must have had raster ground
below the design floor. That part is an identity: it checks this reading of the shader, it is not evidence about the terrain.
What it measures is how much extra depth the raster had supplied, which a fresh solve on native ground has to replace.
Run from the repository root:  python Icefall-G13/g14/review/novel.py FROZEN.json OUTPUT.json [VIEWER.html] [ROUTE]
"""
import json, os, shutil, sys
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
import masks
from banks import survey

ROOT, N = Path(__file__).resolve().parents[3], 64


def design(A, i, t, u):
    """Clear level and the design floor of carve() at cross positions u (positive = left bank), from the exported tables."""
    mix = lambda k: (1 - t) * A[k][i].astype(float) + t * A[k][i + 1]
    level, H, h, a = mix('rz'), mix('rbank'), mix('rmean'), mix('rbend')
    x = np.abs(u); s = np.where(u < 0, -a[:, None], a[:, None])
    v = 2 * (x - s) / (1 + np.sqrt(np.maximum(0, 1 - 4 * s * (x - s))))
    return level, (level - h)[:, None] + H[:, None] * v * v


def main(frozen, target, viewer=ROOT / 'demo/Icefall-G13.html', route='curve'):
    rows = {r['seed']: r['novel_i_t_path_bits'] for r in json.loads(Path(frozen).read_text()) if r['route'] == route}
    u, rep = np.arange(-N, N + 1) / N, dict(route=route)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or shutil.which('chromium'),
                               args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
        p = b.new_page(viewport={'width': 320, 'height': 390}, offline=True)
        p.set_default_timeout(300000)
        p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=f=>f.name==='frame'?0:o(f)")
        p.goto(Path(viewer).resolve().as_uri())
        p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready')
        for seed, cases in rows.items():
            p.evaluate('async s=>{if(String(ISL.D.id)!==s)await ISL.load(s);if(String(ISL.D.id)!==s)throw Error("wrong seed")}', seed)
            _, A = masks.river_tables(seed)
            i, t = np.array([c[0] for c in cases]), np.array([c[1] for c in cases], float)
            P = np.c_[A['rx'], A['ry']].astype(float); d = P[i + 1] - P[i]; L = np.hypot(*d.T)
            w = (1 - t) * A['rw'][i] + t * A['rw'][i + 1]
            left = np.c_[-d[:, 1], d[:, 0]] / L[:, None]
            xy = (P[i] + t[:, None] * d)[:, None] + (w[:, None] * u)[..., None] * left[:, None]
            bed, top, ground = np.moveaxis(survey(p, xy), -1, 0)
            depth = top - bed
            best = [design(A, i, t, s * u)[1] for s in (1, -1)]           # either sign of the bend
            wet = depth > .004
            sunk = [f - ground for f in best]
            row = np.arange(len(i)); deep = np.argmax(np.where(wet, depth, -1), 1)
            extra = np.maximum(sunk[0], sunk[1])[row, deep]
            rep[seed] = dict(newly_dry=len(i), wet_in_g13=int(wet.any(1).sum()), wet_samples=int(wet.sum()),
                             wet_samples_with_raster_below_design_floor=[int((s[wet] > 0).sum()) for s in sunk],
                             deepest_water_m_5_50_95=[round(float(v), 3) for v in np.percentile(depth[row, deep], [5, 50, 95])],
                             raster_below_design_floor_there_m_5_50_95=[round(float(v), 3) for v in np.percentile(extra, [5, 50, 95])],
                             mean_flow_m3s_5_50_95=[round(float(v), 4) for v in np.percentile(A['rq'][i], [5, 50, 95])])
            print(seed, json.dumps(rep[seed], indent=1), flush=True)
        b.close()
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
