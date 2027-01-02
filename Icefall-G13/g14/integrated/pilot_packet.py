"""Join independent P1 observations only by the full terrain and survey identities."""
import argparse,json
from pathlib import Path
from audit import digest,SEEDS
from gauge import read
from observe_draw import ROSTER,TASKS
from frequencies import classify

NAMES={'grid':'screens','paired':'pair','habitat':'cover'}
KEYS={'sites':'input','state':'input','grid':'file_sha256','cover':'input_sha256',
      'fine':'source','summits':'terrain','valleys':'terrain'}

def check_archive(w,s):
    f=w/'primary'/str(s)
    start=read(f/'start.json')
    if start['seed']!=s or start['model']!='I5' or start['restart'] is not None:raise ValueError('model')
    meta=[read(f/f'stage{i}.json') for i in range(1,7)]
    raw=digest(f/'stage6.npz')
    if meta[-1]['files']['stage6.npz']!=raw:raise ValueError('raw')
    if [r['step'] for r in meta]!=[332,482,682,762,813,865] or meta[-1]['time']!=0:raise ValueError('dates')
    finish=read(f/'finished.json') if s in ROSTER else None
    if finish:
        if finish['seed']!=s or finish['state']!=raw or finish['start']!=digest(f/'start.json'):
            raise ValueError('identities')
        for i in range(1,7):
            if finish['stages'][str(i)]!=digest(f/f'stage{i}.json'):raise ValueError('stage record')
        if finish['trace']!=digest(f/'steps.jsonl'):raise ValueError('trace')
        source=Path(__file__).resolve().parent
        if (start['draw']['driver']!=digest(source/'draw.py') or
            start['draw']['protocol']!=digest(source/'p1/lock.json')):raise ValueError('protocol')
        if tuple(start['draw']['seeds'])!=ROSTER:raise ValueError('roster')
    return dict(seed=s,raw=raw,stages=meta,finish=finish,model=start['model'])

def packet(w,s):
    a=w/'audits'/str(s)
    out=check_archive(w,s)
    raw=out['raw']
    sha={}
    missing=[]
    for key in [*KEYS,'pair']:
        p=a/('screens.json' if key=='grid' else key+'.json')
        if not p.exists():
            missing.append(key)
            continue
        q=read(p)
        if key in KEYS and q[KEYS[key]]!=raw:raise ValueError((key,'different state'))
        if 'seed' in q and q['seed']!=s:raise ValueError((key,'seed'))
        if key=='grid':
            if digest(a/'supports.npz')!=q['support_sha256']:raise ValueError('grids')
            q['flow'].pop('outlets',None)
        if key=='pair':
            if q['support']!=out['grid']['support_sha256']:raise ValueError('support')
            for name in ('any_pair','largest_pair'):
                item=q['survey'][name]
                if item and item['dry_route']:item['dry_route'].pop('path_rc',None)
        sha[key]=digest(p)
        out[key]=q
    path=w/'supply'
    mobile=path/f'{s}-new.npz'
    extra=path/f'{s}.json'
    if extra.exists():
        u=read(extra)
        if u['input_sha256']!=raw:raise ValueError('supply')
        if 'new' in u:
            out['annual']=u['new']
            sha['mobile']=digest(mobile)
        sha['supply']=digest(extra)
    if 'annual' not in out:missing.append('annual')
    out['iterations']=[read(q) for q in sorted(path.glob(f'{s}-trial*.json'))]
    if 'valleys' in out:
        v=out['valleys']
        if v['mobile']!=sha['mobile'] or v['peaks']!=sha['summits'] or v['cover']!=digest(a/'cover.npz'):
            raise ValueError('drainage inputs')
    out['unavailable']=missing
    out['observer_hashes']=sha
    out['classification']=classify(out)
    out['packet_code']=digest(Path(__file__))
    return out

def run(w,s,out):
    result=packet(w,s)
    content=json.dumps(result,allow_nan=False,separators=(',',':'))+'\n'
    with out.open('x') as f:f.write(content)
    print(s,len(content),digest(out),result['classification'],result['unavailable'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=ROSTER+SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
