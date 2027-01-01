"""Match observer outputs, including novel dry regressions. Reads only."""
import argparse, json, hashlib
from pathlib import Path
SEEDS=('281115','321492')
REF=Path(__file__).resolve().parents[2]/'evidence'/'controls'

def read(file):
    return json.loads(file.read_text())

def compact(source, seed, group):
    reference=read(REF/f'{seed}-between.json')
    wet=read(source/'surface.json')
    if wet['rng']!=20270104 or wet[seed]['all']['sections']!=20000:
        raise ValueError('unmatched surface sample')
    out={'route':group,'seed':seed,'surface':wet[seed]}
    if group=='baseline':
        out['screen']={k:v for k,v in reference.items() if k!='issues'}
        out['original_windows']=read(REF/f'{seed}-bypass.json')['summary']
        return out
    r=read(source/f'{seed}-paths.json')
    name='solution.html' if group=='coupled' else 'native.html'
    if r['sha256']!=hashlib.sha256((source/name).read_bytes()).hexdigest() or r['seed']!=seed:
        raise ValueError('different observer run')
    screen=r['screen']
    if screen['profiles']!=reference['profiles'] or screen['profiles129Dry']!=len(screen['issues']):
        raise ValueError('wrong coverage')
    def ids(cases):
        result={(x['i'],x['t']) for x in cases}
        if len(result)!=len(cases):raise ValueError('duplicate')
        return result
    a=ids(reference['issues'])
    b=ids(screen['issues'])
    if ids(r['bypass']['novel']['cases'])!=b-a or ids(r['bypass']['fixed']['cases'])!=a:
        raise ValueError('misaligned original or new tests')
    if group=='chord' and ids(r['bypass']['relocated']['cases'])!=a:raise ValueError('missing relocated')
    out.update(sha256=r['sha256'],browser=r['browser'],prior_dry_still_dry=len(a&b),
               prior_dry_now_wet=len(a-b),novel_dry=len(b-a),
               screen={k:v for k,v in screen.items() if k!='issues'})
    out['windows']={k:{'n':v['n'],'summary':v['summary'],
                'changes':{a:len(b) for a,b in v.get('changes',{}).items()}} for k,v in r['bypass'].items()}
    # Retain a compact locator for each new anomaly and all four results.
    out['novel_stencil_order']=['0.05m_4way','0.05m_8way','0.025m_4way','0.025m_8way']
    out['novel_i_t_path_bits']=[[c['i'],c['t'],''.join(str(int(c['test'][k]['any_path']))
        for k in out['novel_stencil_order'])] for c in r['bypass']['novel']['cases']]
    if group=='coupled':
        out['solve']=read(source/f'{seed}-solve.json')
    else:
        check=read(source/f'{seed}-compare.json')
        if check['viewer_sha256']!=r['sha256'] or check['route']!=group:raise ValueError('different geometry')
        out['transfer']=check
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--coupled',action='store_true')
    a=p.parse_args()
    rows=[]
    for seed in SEEDS:
        for g in (['coupled'] if a.coupled else ['baseline','curve','chord']):
            source=a.root/g/seed if g=='coupled' else a.root/seed/g
            r=compact(source,seed,g)
            rows.append(r)
            print(seed,g,r['surface']['all']['wall_over_5cm'],r['screen']['profiles129Dry'],
                  r.get('novel_dry'),[v['summary']['none_of_4_screens'] for v in r.get('windows',{}).values()])
    a.out.write_text(json.dumps(rows,indent=1,allow_nan=False)+'\n')
