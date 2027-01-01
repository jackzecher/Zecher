"""Sums up the traces of grade_steps.py: which share of the links turned uphill, and which process did it last. Read only.
Run:  python grade_table.py OUT.json NAME-SEED=FOLDER_WITH_grade.json [...]
mean: mean over the steps of the share of water-weighted links that end the step uphill. pooled: the same share of the water of all steps together. Shares in percent.
last: links whose last turn uphill was made by that process, as a share of all links that end uphill. earlier: every process before the waves.
"""
import json, sys
from pathlib import Path

LATE = dict(waves='coast13', mouths='mouths13', spreading='spread_pc')


def table(f):
    r = json.loads(Path(f).read_text()); R = [x for x in r['rows'] if x['water'] > 0]; W = sum(x['water'] for x in R); L = {k: v[0] for k, v in r['last_made'].items()}; T = sum(L.values())
    pool = lambda Q: 100 * sum(x['end'] * x['water'] for x in Q) / sum(x['water'] for x in Q); last = {k: 100 * L.get(p, 0) / T for k, p in LATE.items()}; last['earlier'] = 100 - sum(last.values())
    return dict(steps=len(R), links=sum(x['links'] for x in R), links_uphill=sum(x['links_end'] for x in R), mean_pct=100 * sum(x['end'] for x in R) / len(R), pooled_pct=pool(R), pooled_without_last_step_pct=pool(R[:-1]), last_pct=last, fate=r['fate'], options=r['options'])


if __name__ == '__main__':
    out = {n: table(Path(d) / 'grade.json') for n, d in (a.split('=') for a in sys.argv[2:])}; Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
    for n, q in out.items(): print('%-14s' % n, 'mean %.1f pooled %.1f without last step %.1f |' % (q['mean_pct'], q['pooled_pct'], q['pooled_without_last_step_pct']), {k: round(v) for k, v in q['last_pct'].items()}, q['links'], q['links_uphill'])
