"""Instrument a locked I1 restart without changing the archived states."""
from pathlib import Path
import argparse,json
from trial import grow,attach,SEEDS,write

def revisit(work,seed,series,start,through):
    if not 1<=start<through<=6:raise ValueError('clock')
    grow.grow(work,seed,series,restart=f'primary:{start}',through=through,observer=attach)
    out=work/series/str(seed)
    rows=[]
    for j in range(start+1,through+1):
        key=f'stage{j}.json'
        ref=json.loads((work/'primary'/str(seed)/key).read_text())
        test=json.loads((out/key).read_text())
        match={k:h==test['files'].get(k) for k,h in ref['files'].items()}
        rows.append(dict(stage=j,matches=match,sha256=test['files']))
    write(out/'replay.json',rows)
    if not all(all(r['matches'].values()) for r in rows):
        raise ArithmeticError('restart or instrumentation changed state')
    print('all output bytes reproduced',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('series')
    p.add_argument('start',type=int)
    p.add_argument('through',type=int)
    revisit(**vars(p.parse_args()))
