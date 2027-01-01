"""Independent recomputation of the stored G13 wet masks. Reads only evidence/controls and demo/data.

Shares no code with controls/bypass.py: connectivity is a plain breadth-first search.
Run from the repository root:  python Icefall-G13/g14/review/masks.py [output.json]
"""
import base64, gzip, json, struct, sys
from collections import deque
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / 'Icefall-G13/evidence/controls'
SEEDS = ('281115', '321492')


def river_tables(seed):
    """Decode only the float32 river arrays embedded in the delivered viewer."""
    text = b''
    for part in (1, 2):
        raw = (ROOT / f'demo/data/{seed}-{part}.js').read_bytes()
        text += raw[raw.index(b'+= "') + 4:raw.rindex(b'"')]
    data = gzip.decompress(base64.b64decode(text))
    n = struct.unpack('<I', data[:4])[0]
    head, body, pos, out = json.loads(data[4:4 + n]), data[4 + n:], 0, {}
    for f in head['fields']:
        size = int(np.prod(f['shape'])) * {'d8': 1, 'd16': 2, 'f4': 4}[f['enc']]
        if f['enc'] == 'f4':
            out[f['name']] = np.frombuffer(body[pos:pos + size], '<f4').reshape(f['shape'])
        pos += size
    return head, out


def flood(mask, starts, diagonal):
    """Cells reachable from starts through wet cells."""
    near = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diagonal:
        near += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    seen = np.zeros_like(mask)
    todo = deque(c for c in starts if mask[c])
    for c in todo:
        seen[c] = True
    while todo:
        r, c = todo.popleft()
        for dr, dc in near:
            a, b = r + dr, c + dc
            if 0 <= a < mask.shape[0] and 0 <= b < mask.shape[1] and mask[a, b] and not seen[a, b]:
                seen[a, b] = True
                todo.append((a, b))
    return seen


def classify(mask, half, step, diagonal):
    """Does water entering the 2.4 m window upstream leave it at all, and by which side?"""
    R, C = mask.shape
    inner = np.abs(np.arange(C) - C // 2) * step <= half + 1e-8
    top = flood(mask, [(0, c) for c in range(C)], diagonal)
    bank = flood(mask, [(0, c) for c in np.flatnonzero(inner)], diagonal)
    end = flood(mask, [(R - 1, c) for c in range(C)], diagonal)
    return dict(any_path=bool(top[-1].any()), inner_path=bool(bank[-1][inner].any()),
                leaves_side=bool(top[:, 0].any() or top[:, -1].any()),
                both_sides_reach_edge=bool((top[:, 0].any() and end[:, 0].any()) or (top[:, -1].any() and end[:, -1].any())),
                dry_rows=int((~mask.any(1)).sum()), dry_rows_inner=int((~mask[:, inner].any(1)).sum()),
                upstream_reach_m=round(float(np.flatnonzero(top.any(1)).max(initial=-1)) * step - 1.2, 3))


def main():
    report = {}
    for seed in SEEDS:
        head, A = river_tables(seed)
        issues = json.loads((EV / f'{seed}-between.json').read_text())['issues']
        stored = json.loads((EV / f'{seed}-bypass.json').read_text())
        bank = np.load(EV / f'{seed}-bypass.npz')
        # How many control intervals does each exported segment have?
        seg = np.concatenate([np.arange(a, b - 1) for a, b, _ in head['rivers']])
        off = np.r_[A['ctlOffset'], len(A['ctlRise'])].astype(int)
        n = np.diff(off)[seg]
        length = np.hypot(A['rx'][seg + 1] - A['rx'][seg], A['ry'][seg + 1] - A['ry'][seg])
        on = {t: (n * t) % 1 == 0 for t in (.25, .5, .75)}
        flagged_on = [float(np.diff(off)[q['i']] * q['t']) % 1 == 0 for q in issues]
        cases, mismatch = [], 0
        for k, q in enumerate(issues):
            full, rec = bank[str(k)], {}
            for name, step, m in (('0.05m', .05, full[::2, ::2]), ('0.025m', .025, full)):
                for diag in (False, True):
                    key = f'{name}_{8 if diag else 4}way'
                    rec[key] = classify(m, q['w'], step, diag)
                    old = stored['cases'][k]['test'][key]
                    mismatch += old['any_path'] != rec[key]['any_path']
                    mismatch += old['bank_to_bank_along_flow'] != rec[key]['inner_path']
            any_ = [v['any_path'] for v in rec.values()]
            cases.append(dict(k=k, i=q['i'], t=q['t'], x=q['x'], y=q['y'], w=q['w'], q=q['q'],
                              verdict='all' if all(any_) else 'none' if not any(any_) else 'mixed', test=rec))
        none = [c for c in cases if c['verdict'] == 'none']
        fine = '0.025m_8way'
        total = int(3 * len(seg))
        insample = int(sum(v.sum() for v in on.values()))
        report[seed] = dict(
            masks=len(cases), disagreements_with_stored=int(mismatch),
            all=sum(c['verdict'] == 'all' for c in cases), mixed=sum(c['verdict'] == 'mixed' for c in cases), none=len(none),
            none_but_water_exits_side=sum(c['test'][fine]['leaves_side'] for c in none),
            none_and_both_ends_reach_same_side=sum(c['test'][fine]['both_sides_reach_edge'] for c in none),
            none_with_fully_dry_row=sum(c['test'][fine]['dry_rows'] > 0 for c in none),
            network_km=round(float(length.sum()) / 1000, 2), mean_segment_m=round(float(length.mean()), 2),
            control_spacing_m=[round(float(v), 3) for v in np.percentile(length / n, [0, 50, 100])],
            quarter_tests=total, tests_on_a_solved_control=insample, share=round(insample / total, 4),
            flags=len(issues), flags_on_a_solved_control=int(sum(flagged_on)),
            dry_rate_on_control=sum(flagged_on) / insample, dry_rate_off_control=(len(issues) - sum(flagged_on)) / (total - insample),
            cases=cases)
        print(seed, json.dumps({k: v for k, v in report[seed].items() if k != 'cases'}, indent=1))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
