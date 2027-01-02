"""Opposite-bank observations on the layered development histories, never on the trial set."""
from pathlib import Path
import argparse,sys
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
from gauge import load,read
from audit import SEEDS,YEAR,digest,write
from sheetbuild import identify

OFFSETS=np.arange(100.,501.,20.)
def path(b,q):
    nonsea=b.l_ocean==0
    end=nonsea&~nonsea[b.l_rec]
    if not end.any():raise ValueError('no outlet')
    outlet=int(np.where(end,q,-1).argmax())
    donors=np.full(len(q),-1,dtype=int)
    idx=np.flatnonzero(nonsea)
    order=idx[np.lexsort((idx,-q[idx],b.l_rec[idx]))]
    main=order[np.r_[True,np.diff(b.l_rec[order])!=0]]
    donors[b.l_rec[main]]=main
    ids=[outlet]
    while donors[ids[-1]]>=0:
        ids.append(donors[ids[-1]])
        if len(ids)>len(q):raise ArithmeticError('river cycle')
    return np.array(ids),np.r_[0.,np.cumsum(b.l_len[ids[1:]])]

def units(ids,code):
    valid=code>=0
    pair=valid[1:]&(code[1:]==code[:-1])&(ids[1:]!=ids[:-1])
    return dict(any=sorted(set(code[valid])),adjacent=sorted(set(code[1:][pair])))

def bank(tree,b,xy,side,z,open_air,crystal):
    d,i=tree.query(xy+OFFSETS[:,None]*side)
    codes=np.select([d>20.,~open_air[i],b.f_bed[i]<z+10.,b.f_sed[i]>=.05],
                    [-5,-4,-3,-2],default=crystal[i])
    return dict(nodes=i,code=codes,**units(i,codes))

def compare(rows,key):
    complete=[r for r in rows if r.get('left',{}).get(key) and r['right'][key]]
    a=[];ctrl=[];paired=[];which=[];n=0
    for r in complete:
        left=set(r['left'][key])
        common=sorted(left.intersection(r['right'][key]))
        r.setdefault('shared',{})[key]=common
        a.append(len(common))
        others=[len(left.intersection(t['right'][key])) for t in rows if
                abs(t['length_m']-r['length_m'])>=1000. and t.get('right',{}).get(key)]
        if others:
            n+=len(others)
            ctrl.append([sum(x>=k for x in others)/len(others) for k in (1,2)])
            paired.append([len(common)>=k for k in (1,2)])
            which.append(r['node'])
    return dict(both=len(a),at_least_one=sum(x>=1 for x in a),at_least_two=sum(x>=2 for x in a),
           direct_and_control=len(ctrl),station_ids=which,alternatives=n,
           direct=np.mean(paired,axis=0) if ctrl else None,shifted=np.mean(ctrl,axis=0) if ctrl else None)

def stations(b,q,crystal):
    ids,d=path(b,q)
    tree=cKDTree(b.xy)
    open_air=(b.l_ocean==0)&(b.l_mode!=1)&(b.l_w<=b.f_bed+b.l_H)
    nearest=lambda a:ids[np.abs(d-a).argmin()]
    rows=[]
    for target in np.arange(250.,d[-1]-100.+1.e-9,250.):
        k=int(np.abs(d-target).argmin())
        i=ids[k]
        r=dict(target_m=target,length_m=d[k],node=i,q_Ls=q[i]*1000.,xy=b.xy[i])
        rows.append(r)
        if not open_air[i] or q[i]<.03:
            r['skip']='inundated or ice' if not open_air[i] else 'low flow'
            continue
        chord=b.xy[nearest(d[k]-100.)]-b.xy[nearest(d[k]+100.)]
        if np.linalg.norm(chord)==0.:
            r['skip']='no direction'
            continue
        left=np.array([-chord[1],chord[0]])/np.linalg.norm(chord)
        for name,ray in [('left',left),('right',-left)]:
            r[name]=bank(tree,b,b.xy[i],ray,b.f_bed[i],open_air,crystal)
    counts=Counter(r.get('skip','retained') for r in rows)
    codes=Counter(int(min(x,0)) for r in rows if 'left' in r for side in ('left','right') for x in r[side]['code'])
    return dict(outlet=ids[0],length_m=d[-1],total=len(rows),exclusions=dict(counts),samples=dict(codes),
                any=compare(rows,'any'),adjacent=compare(rows,'adjacent'),stations=rows)

def crystal_id(w,s,b):
    sys.path.insert(0,str(w/'build/engine'))
    import world
    if Path(world.__file__).resolve()!=w.resolve()/'build/engine/world.py':raise ValueError('module')
    geo=world.Geology(s)
    g=geo.at(b.xy)
    rock=b.f_bed-b.f_sed
    _,_,cover=geo.rock(g,rock,b.f_cum)
    _,idx,_,_=g['_sheet']
    edges,scale=geo.strata
    x,y=b.xy.T
    zero=b.f_cum+g['warp']+.70*((y-19200.)*np.cos(geo.strike)-(x-19200.)*np.sin(geo.strike))
    # Check membership using absolute elevations and both bounding surfaces.
    assert np.all((idx==-1)==cover)
    k=~cover
    assert np.all((rock[k]>zero[k]+edges[idx[k]])&(rock[k]<=zero[k]+edges[idx[k]+1]))
    return idx

def run(w,s,out):
    identify(w)
    stage=w/'primary'/str(s)/'stage6.npz'
    flow=w/'supply'/f'{s}-new.npz'
    a=load(flow,keys=['Q','input_sha256'])
    sha=digest(stage)
    assert str(a.input_sha256)==sha
    b=load(stage,keys='xy l_rec l_len l_ocean l_mode l_w l_H f_bed f_sed f_cum'.split())
    result=stations(b,a.Q/YEAR,crystal_id(w,s,b))
    meta=read(w/'maps'/str(s)/'map.json')
    assert result['outlet']==meta['outlet'] and sha==meta['id']
    result.update(terrain=sha,flow=digest(flow),observer=digest(Path(__file__)),seed=s)
    write(out,result)
    print(s,result['exclusions'],result['samples'],result['any'],result['adjacent'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
