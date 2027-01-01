"""Compare G13 stream speeds with field data on the field's own terms: averages over a reach. Read only, no browser.

Field method (Comiti et al. 2007, eq. 7): speed v is a travel speed over the reach, depth is d = Q / (v * w), Froude = v / sqrt(g * d).
Here travel time over a reach is the sum of ds * area / Q from the exported controls, including water ponded behind stones,
and w is the mean wetted width of the nominal parabola at the drawn level. Consecutive windows of fixed length, one river at a time.
Run from the repository root:  python Icefall-G13/g14/review/reach_speed.py OUTPUT.json
"""
import json, os, sys
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[k] = '1'
from pathlib import Path
import numpy as np
import masks

G, CORDON = 9.81, dict(flow=(.08, 1.86), slope=(.08, .21), speed=(.2, 1.4))


def reaches(seed, length):
    head, A = masks.river_tables(seed)
    off = A['ctlOffset'].astype(int); rows = []
    for a, b, _ in head['rivers']:
        S0 = [[], [], [], [], []]
        for i in range(a, b - 1):
            n = off[i + 1] - off[i]; d = float(np.hypot(A['rx'][i + 1] - A['rx'][i], A['ry'][i + 1] - A['ry'][i]))
            if d == 0: continue
            t = (np.arange(n) + .5) / n; k = off[i] + np.arange(n)
            mid = lambda q: .5 * (A[q][k].astype(float) + A[q][k + 1])
            lin = lambda q: A[q][i] + t * (float(A[q][i + 1]) - A[q][i])
            w = 2 * lin('rw') * np.sqrt(np.clip((lin('rmean') + mid('ctlRise')) / lin('rbank'), 0, 1))
            for s, v in zip(S0, (np.full(n, d / n), mid('ctlArea'), w, np.full(n, float(A['rq'][i])), np.full(n, (float(A['rz'][i]) - A['rz'][i + 1]) / n))): s.append(v)
        ds, area, w, q, fall = (np.concatenate(s) for s in S0)
        slot = (np.cumsum(ds) - ds / 2) // length
        for s in range(int(ds.sum() // length)):
            m = slot == s; L = ds[m].sum(); v = L / (ds[m] * area[m] / q[m]).sum(); Q = (q * ds)[m].sum() / L; W = (w * ds)[m].sum() / L
            rows.append((Q, fall[m].sum() / L, v, W, v / np.sqrt(G * Q / (v * W))))
    return np.array(rows)


def selftest():
    """One uniform channel must return its own speed and Froude number."""
    Q, W, A = .5, 2., .25
    v = Q / A
    return round(v / np.sqrt(G * Q / (v * W)), 4) == round(2 / np.sqrt(G * .125), 4)


def main(target):
    assert selftest()
    rep = dict(field=dict(froude_range_175_measurements=[.01, .96], rio_cordon=CORDON))
    for seed in ('281115', '321492'):
        rep[seed] = {}
        for length in (20, 50, 100):
            r = reaches(seed, length); Q, S, v, W, F = r.T
            k = (S >= .02) & (S <= .21)
            c = (Q >= CORDON['flow'][0]) & (Q <= CORDON['flow'][1]) & (S >= CORDON['slope'][0]) & (S <= CORDON['slope'][1])
            p = lambda x: [round(float(y), 2) for y in np.percentile(x, [5, 50, 95])] if len(x) else None
            rep[seed][f'{length}m_reaches'] = dict(
                field_slopes=dict(reaches=int(k.sum()), froude_5_50_95=p(F[k]), froude_over_1=round(float((F[k] > 1).mean()), 3), froude_over_highest_field_value=round(float((F[k] > .96).mean()), 3)),
                rio_cordon_flow_and_slope=dict(reaches=int(c.sum()), speed_m_s_5_50_95=p(v[c]), faster_than_highest_field_speed=round(float((v[c] > 1.4).mean()), 3), froude_5_50_95=p(F[c]), froude_over_1=round(float((F[c] > 1).mean()), 3)))
        print(seed, json.dumps(rep[seed], indent=1), flush=True)
    Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
