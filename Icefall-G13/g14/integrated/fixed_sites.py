"""Cross the two directional survey frames without substituting sites."""
import argparse
from pathlib import Path
import numpy as np
from audit import SEEDS,write,digest
from gauge import load,read
from fine_native import sample
from bearings import S,field,project,crop,mask,selftest,BANDS

def read_world(w,s,src):
    raw=w/'primary'/str(s)/'stage6.npz'
    d=read(src)
    terrain=d.get('terrain',d.get('source',{}).get('terrain'))
    if terrain!=digest(raw) or len(d['sites'])!=40:raise ValueError('survey')
    b=load(raw,keys=['xy','tri','f_bed'])
    return (b.xy,b.tri,b.f_bed),d

def measure(ground,xy):
    z=sample(*ground,*xy,S+240,1.)[0]
    g=field(z,120)
    sector,valid=mask(z,120)
    return g,np.where(valid&g[4],sector,-1),crop(z,120)

def totals(x):
    return dict(n=len(x),median=np.median(x,axis=0)) if len(x) else dict(n=0)

def gather(a):
    if not a:return dict(n=0)
    z=totals(np.concatenate(a))
    a.clear()
    return z

def exchange(grounds,reference,s,label):
    keys=[h+'_'+k for h in ('low','high') for k in BANDS]
    rows={k:[[] for _ in range(4)] for k in keys}
    sub={k:[] for k in keys}
    surveys=[]
    for n,point in enumerate(reference['sites']):
        xy=point['center_m']
        (a,m,z),(b,v,w)=[measure(g,xy) for g in grounds]
        old,new,parallel=project(a,a),project(b,b),project(b,a)
        use=(m==v)&(m>=0)
        record=dict(id=point['id'],center_m=xy,common=use.sum())
        for k,key in enumerate(keys):
            i,j=m==k,v==k
            p=i&use
            if (i if label=='earlier' else j).sum()!=point['counts'][k]:
                raise ArithmeticError('missing sites')
            l,r,q,d=rows[key]
            if i.any():l.append(old[i])
            if j.any():r.append(new[j])
            if p.any():
                values=np.stack((old[p],new[p],parallel[p]),axis=1)
                q.append(values)
                d.append((w-z)[p])
                med=np.median(values,axis=0)
                sub[key].append(med[1]-med[0])
        surveys.append(record)
        if n%10==9:print(s,label,n+1,flush=True)
    result={}
    for k,(l,r,q,d) in rows.items():
        rec=dict(earlier=gather(l),later=gather(r),both=gather(q),squares=len(sub[k]))
        old=reference['results'][k]
        if rec[label]['n']!=old['n']:raise ArithmeticError('frame weight')
        if old['n']:np.testing.assert_allclose(rec[label]['median'],old['median'][0],rtol=1.e-10,atol=1.e-13)
        if d:
            delta=np.concatenate(d)
            v=np.array(sub[k])
            rec.update(squares=len(v),bed_delta_m=np.percentile(delta,[10,50,90]),
                       abs_bed_delta_m=np.median(np.abs(delta)),
                       square_delta=np.percentile(v,[10,50,90],axis=0),
                       more=(v>0.).sum(0),less=(v<0.).sum(0))
            d.clear()
        result[k]=rec
    if sum(x['common'] for x in surveys)!=sum(r['both']['n'] for r in result.values()):
        raise ValueError('pixel counts')
    print(s,label,result['low_35-50'],flush=True)
    return dict(sites=surveys,bands=result)

def run(previous,next_,s,older,newer,out):
    selftest()
    a,p=read_world(previous,s,older)
    b,q=read_world(next_,s,newer)
    rec=dict(seed=s,earlier=digest(older),later=digest(newer),code=digest(Path(__file__)),
             axes=['across','along'],both_order=['earlier','later','later projected on earlier orientation'],
             percentiles=[10,50,90])
    for label,grid in [('earlier',p),('later',q)]:
        rec[label+'_frame']=exchange((a,b),grid,s,label)
    write(out,rec)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('previous',type=Path)
    p.add_argument('next_',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    for k in ['older','newer','out']:p.add_argument(k,type=Path)
    run(**vars(p.parse_args()))
