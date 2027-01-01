"""Registered illumination, native graph and two soil states. No fabricated channels."""
from pathlib import Path
import json,sys,hashlib,base64,gzip
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'basin'))
from relief import light,ramp,Field

def encode(a):
    return base64.b64encode(a).decode()

def render(dest,stem,field,bed,sed,water):
    z=field(bed).astype('f4')
    ocean=field(water)>=.5
    terrain=np.where(ocean,0.,z)
    sun=light(terrain,10,-1,33.)
    sky=light(terrain,10,1,56.)
    strength=(sun*.79+sky*.21)
    bathy=ramp(z[ocean],[-450,-110,-18,-1],[(8,27,42),(14,45,65),(19,71,82),(28,102,104)])
    bathy*=light(z,10,-1,36.)[ocean,None]*.35+.65
    for tag in ('relief','mantle'):
        if tag=='relief':
            rgb=ramp(z,[0,65,230,530,875,1200,1600,2400],
                [(119,155,135),(143,167,137),(175,182,140),(195,184,153),
                 (186,158,130),(203,189,164),(218,220,211),(240,244,243)])
        else:
            # Continuous in depth including exact zero. Keep shadows weaker.
            x=field(sed).astype('f4')
            rgb=ramp(x,[0,.03,.15,.50,1.,3.,10.],
                     [(81,65,77),(121,89,86),(195,130,96),(231,194,129),
                      (194,197,128),(102,173,133),(39,127,123)])
        rgb*=strength[...,None] if tag=='relief' else (.55+.45*strength[...,None])
        rgb[ocean]=bathy
        Image.fromarray(np.uint8(np.clip(rgb+.5,0.,255.))).save(dest/f'{stem}-{tag}.webp',quality=94,method=4)
    print('lit',stem,flush=True)

def pack(release,dest,seed):
    raw=release/str(seed)/'stage6.npz'
    reference=HERE.parent/'regolith/evidence'
    info=json.loads((reference/f'{seed}-fresh.json').read_text())['flow']
    trial=json.loads((reference/f'{seed}-trial.json').read_text())
    with np.load(raw) as f:
        xy=f['xy'];tri=f['tri'];area=f['area']
        old=dict(bed=f['f_bed'],sed=f['f_sed'],marine=f['l_ocean'],rec=f['l_rec'],Q=f['l_Q'])
    with np.load(dest/f'{seed}.npz') as f:new=dict(f)
    for k,ref in [('sed','final_sed'),('bed','final_bed')]:
        assert hashlib.sha256(new[k].tobytes()).hexdigest()==trial[ref]
    x=xy-19200.
    n=len(x)
    fields=[old,new]
    union=np.zeros(n,bool)
    ends=[]
    for v in fields:
        land=v['marine']==0
        union[land]=True
        union[v['rec'][land]]=True
        p=v['rec'].copy()
        for _ in range(30):
            e=p[p]
            if np.array_equal(e,p):break
            p=e
        else:raise ValueError('loop')
        assert v['marine'][p].all()
        ends.append(p)
    ids=np.flatnonzero(union)
    assert np.max(abs(x[union]))<12800.
    rank=np.full(n,-1,'i4')
    rank[ids]=np.arange(len(ids))
    def column(a):return np.diff(a.astype('<i4'),prepend=np.int32(0)).astype('<i4')
    def metric(a):return column(np.rint(a*1000))
    entries=[column(ids),metric(x[ids,0]),metric(x[ids,1])]
    for v in fields:
        R=rank[v['rec'][ids]]
        sea=v['marine'][ids]>0
        assert np.all(R[~sea]>=0) and np.all(v['Q'][ids[~sea]]>=0)
        # A marine endpoint has no terrestrial onward path.
        R[sea]=-1
        rate=v['Q'][ids]/3.156e7
        f32=rate.astype('<f4')
        assert np.array_equal(rate>=.03,f32>=float(.03))
        entries.extend([metric(v['bed'][ids]),metric(v['sed'][ids]),
                        np.where(sea,-n,R-rank[ids]).astype('<i4'),f32])
    both=(old['marine']==0)&(new['marine']==0)
    diff=np.linalg.norm(x[ends[0]]-x[ends[1]],axis=1)
    delta=new['bed']-old['bed']
    flags=(diff>250.)&both
    assert np.abs(area[flags].sum()/1e6-info['shifted_250m_km2'])<1.e-10
    assert np.max(np.abs(delta[both]))==info['peak_bed_m']
    common=np.minimum(old['Q'],new['Q'])/3.156e7
    def best(a,mask):
        assert mask.any()
        return int(np.argmax(np.where(mask,a,-np.inf)))
    watch=[best(common,flags),best(diff,both),best(abs(delta),both),best(abs(old['sed']-new['sed']),both),
           best(common,both&~flags)]
    samples=[]
    for i in watch+list(np.random.default_rng(168).choice(np.flatnonzero(both),63,replace=False)):
        item=dict(id=int(i),outlet_m=float(diff[i]),branches=[])
        for v,end in zip(fields,ends):
            p=int(i)
            points=0
            length=0.
            while not v['marine'][p]:
                j=int(v['rec'][p])
                length+=np.linalg.norm(x[j]-x[p])
                points+=1
                p=j
                assert points<n
            assert p==end[i]
            item['branches'].append([p,points,length,float(v['bed'][i]),float(v['sed'][i])])
        samples.append(item)
    data=b''.join([a.tobytes() for a in entries]+[np.packbits(flags[ids],bitorder='little').tobytes()])
    meta=dict(seed=seed,n=len(ids),count=n,watch=watch,stats=info,sha=hashlib.sha256(data).hexdigest(),
              left=hashlib.sha256(raw.read_bytes()).hexdigest(),right=trial['final_bed'])
    (dest/f'{seed}-controls.json').write_text(json.dumps(samples,indent=1)+'\n')
    (dest/f'{seed}-index.json').write_text(json.dumps(meta,indent=1)+'\n')
    (dest/f'{seed}-graph').write_text(encode(gzip.compress(data,compresslevel=4,mtime=0)))
    print(seed,len(ids),watch,flush=True)
    field=Field(xy,tri,origin=6400.,n=2560,dx=10.)
    for j,v in enumerate(fields):render(dest,f'{seed}-{j}',field,v['bed'],v['sed'],v['marine'])

if __name__=='__main__':pack(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
