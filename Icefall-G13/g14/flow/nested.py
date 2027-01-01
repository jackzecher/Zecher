"""Compare every generated table on common and staggered longitudinal stations."""
import hashlib,sys,json
from pathlib import Path
import numpy as np
from survey import unpack

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def take(t,i):
    y=np.floor(i).astype(int)
    return t[y]+(i-y)*(t[y+1]-t[y])

def query(meta,a,ref):
    hd,r=ref
    if meta['rivers']!=hd['rivers']:raise ValueError('not paired')
    for k in ['rx','ry','rz','rw','rbank','rbend','rmean','rq']:
        np.testing.assert_array_equal(a[k],r[k])
    m=r['ctlOffset'].astype(np.int64);p=a['ctlOffset'].astype(np.int64)
    if not(np.array_equal(m,r['ctlOffset']) and np.array_equal(p,a['ctlOffset'])):raise ValueError('offset')
    keep=np.ones(len(p)-1,bool)
    for x,y,_ in hd['rivers']:
        if y<len(p):keep[y-1]=False
    seg=np.flatnonzero(keep)
    n=np.diff(m)[seg]
    if n.min()<1:raise ValueError('spacing')
    rows=np.repeat(seg,n)
    k=np.arange(len(rows))-np.repeat(n.cumsum()-n,n)
    answers=[]
    for f in [0.,.3819660112501051]:
        t=(k+f)/np.diff(m)[rows]
        i=p[rows]+t*np.diff(p)[rows]
        area=take(a['ctlArea'],i)
        if area.min()<=0.:raise ValueError('nonpositive')
        rel=take(a['ctlRise'],i)
        depth=rel+take(a['rmean'],rows+t)
        bank=take(a['rbank'],rows+t)
        half=take(a['rw'],rows+t)
        speed=a['rq'][rows]/area
        answers.append((rel,speed,depth-bank,half))
    return answers

def compare(control,now):
    blocks={}
    for label,c,u in zip(('control','stagger'),control,now,strict=True):
        x,y,a,b=c
        z,w,f,g=u
        np.testing.assert_array_equal(b,g)
        def percent(t):return [float(v) for v in np.percentile(t,[0,5,50,95,100])]
        blocks[label]=dict(count=len(z),delta_stage_m=percent(z-x),delta_speed_mps=percent(w-y),
                nominal_width_m=percent(2.*g),over_five_cm=int(sum(abs(z-x)>.05)),
                newly_over=int(((f>0)&(a<=0)).sum()),no_longer_over=int(((f<=0)&(a>0)).sum()),
                n_over=int((f>0).sum()),reference_over=int((a>0).sum()))
    return blocks

def evaluate(root,seed):
    meta,_,r=unpack(root/'base'/f'{seed}.bin')
    ref=(meta,r)
    control=query(meta,r,ref)
    out={};prefix=set()
    for panels in (24,12):
        prev=None
        for k in (1,5,10,20):
            d=root/f'solve-{k}-{panels}-receiver'
            sub=d/f'eval-{seed}'
            obs=json.loads((sub/f'{seed}-paths.json').read_text())
            if obs['sha256']!=digest(sub/'candidate.html'):raise ValueError('viewer')
            cfg=json.loads((d/f'{seed}-solve.json').read_text())
            if (cfg['seed'],cfg['subdivisions'],cfg['panels'])!=(seed,k,panels):raise ValueError('config')
            prefix.add(cfg['checks']['frozen_prefix_sha256'])
            if len(prefix)>1:raise ValueError('data mismatch')
            hd,raw,a=unpack(d/f'{seed}.bin')
            now=query(hd,a,ref)
            screen={x:y for x,y in obs['screen'].items() if x!='issues'}
            row=dict(viewer=obs['sha256'],screen=screen,solve=cfg,novel=obs['novel'],
                     compared_to_G13=compare(control,now),windows={})
            for w in ['fixed','novel']:
                v=obs['bypass'][w]
                row['windows'][w]={key:val for key,val in v.items() if key!='cases'}
                row['windows'][w]['coordinates']=[(v['i'],v['t']) for v in v['cases'] if
                    not all(c['any_path'] for c in v['test'].values())]
            if prev:row['compared_to_previous']=compare(prev,now)
            prev=now
            out[f'{k}x{panels}']=row
            print(seed,k,panels,screen['profiles129Dry'],row['novel'],v['n'],
                  row['windows']['fixed']['summary']['none_of_4_screens'],
                  row['windows']['fixed']['summary']['all_4_screens_any'],
                  row['compared_to_G13']['stagger']['over_five_cm'],
                  row['compared_to_G13']['stagger']['n_over'],flush=True)
            del raw,a
    return out

if __name__=='__main__':
    root=Path(sys.argv[1])
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    for seed in [281115,321492]:
        x=evaluate(root,seed)
        (dest/f'{seed}-nested.json').write_text(json.dumps(x,allow_nan=False,indent=1)+'\n')
