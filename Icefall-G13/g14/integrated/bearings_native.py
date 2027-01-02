"""Measure directional structure at the end of formation, before any soil response."""
import argparse,json
from pathlib import Path
import numpy as np
from audit import SEEDS,write,digest
from bearings import field,project,crop,mask,summary,selftest,COVER,BANDS,S
from fine_native import sample

def native(w,s,out,reference=None):
    selftest()
    p=w/'primary'/str(s)/'stage6.npz'
    q=w/'audits'/str(s)/'cover.npz'
    terrain=digest(p)
    with np.load(p) as b,np.load(q) as f:
        if terrain!=str(f['input_sha256']) or b['seed']!=s or b['t']!=0:raise ValueError('epoch')
        z,xy,tri,stock,forest=b['f_bed'],b['xy'],b['tri'],b['f_sed'],f['forest'].astype(float)
        sea=b['l_ocean']!=0
        wet=sea|(b['l_H']>0)|(b['l_mode']!=0)|(b['l_w']>z)
        area=np.where((z>5.)&~sea,b['area'],0.)
    sites=np.random.default_rng(7).choice(len(z),40,replace=False,p=area/area.sum())
    survey=[]
    parts=[[] for _ in range(2*len(BANDS))]
    for idx,i in enumerate(sites):
        center=np.clip(xy[i],xy.min(axis=0)+461.,xy.max(axis=0)-461.)
        def grid(a,width):
            raw,faces=sample(xy,tri,a,*center,S+2*width,1.)
            return raw,crop(faces,width)
        high,face=grid(z,161)
        low=crop(high,41)
        label,use=mask(low,120)
        data=[]
        for values,m in [(low,120),(high,161)]:
            view=field(values,m)
            use&=view[4]
            data.append(project(view,view))
        canopy=crop(grid(forest,1)[0],1)
        thick=crop(grid(stock,1)[0],1)
        classes=np.select([np.any(wet[tri[face]],axis=2),canopy>=.5,thick<.05],[0,1,2],default=3)
        counts=np.bincount(label[use],minlength=len(parts))
        survey.append(dict(id=i,center_m=center,counts=counts,keep=use.sum()))
        for k in np.flatnonzero(counts):
            sel=use&(label==k)
            parts[k].append((classes[sel].astype('u1'),np.stack([d[sel] for d in data],axis=1)))
        if (idx+1)%10==0:print(s,idx+1,flush=True)
    results={}
    for k,blocks in enumerate(parts):
        name=('high_' if k>=len(BANDS) else 'low_')+BANDS[k%len(BANDS)]
        if not blocks:
            results[name]=dict(n=0)
            continue
        c=np.concatenate([x[0] for x in blocks])
        data=np.concatenate([x[1] for x in blocks])
        r=summary(data)
        r['by_cover']={key:summary(data[c==v]) for v,key in enumerate(COVER)}
        if sum(t['n'] for t in r['by_cover'].values())!=len(data):raise ArithmeticError('coverage')
        r['squares']=len(blocks)
        results[name]=r
        parts[k]=[]
    if sum(x['n'] for x in results.values())!=sum(x['keep'] for x in survey):raise ValueError('partition')
    code=Path(__file__)
    rec=dict(seed=s,terrain=terrain,cover=digest(q),code=digest(code),projection=digest(code.with_name('bearings.py')),
             axes=['across','along'],cases=['opening','extended'],sites=survey,results=results)
    if reference is not None:
        ref=json.loads(reference.read_text())
        if ref['source']['terrain']!=terrain:raise ValueError('mismatched reference')
        for a,b in zip(survey,ref['sites'],strict=True):
            for key in a:np.testing.assert_array_equal(a[key],b[key])
        def compare(a,b):
            if a['n']!=b['n']:raise ValueError('support')
            if not a['n']:return
            for key in ['median','rms']:
                np.testing.assert_allclose(a[key],b[key][:2],rtol=1.e-11,atol=1.e-14)
            for key,t in a.get('by_cover',{}).items():compare(t,b['by_cover'][key])
        for k,v in results.items():compare(v,ref['results'][k])
        rec['checked_against']=digest(reference)
    print(s,results['low_35-50'].get('median'),flush=True)
    write(out,rec)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    p.add_argument('--reference',type=Path)
    native(**vars(p.parse_args()))
