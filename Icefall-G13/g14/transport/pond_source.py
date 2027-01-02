"""Check timing, native spreading volume and alternative water paths at S1 outlets."""
from pathlib import Path
import argparse
import heapq
import resource
import numpy as np
from model import REAL
from patches import HERE,ROOT,digest
from report import read,table
from controls import emit
from paths import moments


def classify(data):
    z=data['l_w']
    bed=data['f_bed']
    rec=data['l_rec']
    mode=data['l_mode']
    order=data['l_ord']
    sea=data['l_ocean'].astype(bool)
    roots=np.full(len(z),-1,'i4')
    for i in order[mode[order]==2]:
        k=rec[i]
        roots[i]=roots[k] if roots[k]>=0 and abs(z[i]-z[k])<1.e-6 else i
    return roots,bed,(~sea)&(mode==0)&(z==bed),sea


def bypass(members,skip,land,sea,bed,p,nb,limit):
    # Minimize the maximum encountered elevation. Outgoing links from
    # marine vertices need not be traversed. Priority ties use vertex id.
    cost=np.full(len(bed),np.inf)
    parent=np.full(len(bed),-1,'i4')
    queue=[]
    for i in members:
        cost[i]=bed[i]
        heapq.heappush(queue,(float(bed[i]),int(i)))
    while queue:
        h,i=heapq.heappop(queue)
        if h>cost[i]:
            continue
        if sea[i]:
            path=[]
            while i>=0:
                path.append(i)
                i=int(parent[i])
            path=path[::-1]
            if max(bed[path])!=h or path[0] not in members or skip in path:
                raise ArithmeticError('invalid bypass')
            for a,b in zip(path,path[1:]):
                if b not in nb[p[a]:p[a+1]]:
                    raise ArithmeticError('missing native edge')
            return path
        for j in nb[p[i]:p[i+1]]:
            if j==skip or not (land[j] or sea[j]):
                continue
            step=max(h,bed[j])
            if step<=limit and step<cost[j]:
                cost[j]=step
                parent[j]=i
                heapq.heappush(queue,(float(step),int(j)))
    return []


def input_check(raw,q0,q):
    area,bottom,b=raw['surface'],raw['bottom_volume'],raw['dual']
    def range_q(r):
        e=.5*float(np.spacing(np.float32(r)))
        return max(0.,r-e),r+e
    def volume(r):
        return bottom+area*(r/(1.6*b))**(2./3.)
    now=range_q(q)
    old=range_q(q0)
    prev_low=volume(old[0]) if q0>0. else 0.
    prev_high=volume(old[1])
    lo=volume(now[0])-prev_high+86400.*now[0]
    hi=volume(now[1])-prev_low+86400.*now[1]
    return dict(previous=q0,previous_low=prev_low,previous_high=prev_high,
                net_input_low=lo,net_input_high=hi,reserve_high=120.*now[1])


def ring(seed,raw,members,land,bed,xy,tri,detail):
    mask=np.zeros(len(land),bool)
    mask[members]=True
    at=np.flatnonzero(mask[tri].any(1))
    eligible=land|mask
    eligible[raw['vertex']]=False
    chosen=at[eligible[tri[at]].all(1)]
    cells=tri[chosen]
    points=xy[cells]
    a=points[:,1]-points[:,0]
    b=points[:,2]-points[:,0]
    area=.5*abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])
    z=np.sort(bed[cells],axis=1)
    for ix,row,pts,levels,ar in zip(chosen,cells,points,bed[cells],area):
        v=dict(seed=seed,upstream=raw['upstream'],triangle=ix,area=ar)
        for k,(id_,point,level) in enumerate(zip(row,pts,levels)):
            for name,value in [('vertex',id_),('member',int(mask[id_])),('x',point[0]),
                               ('y',point[1]),('z',level)]:
                v[name+str(k)]=value
        detail.append(v)
    return z.astype(REAL),area.astype(REAL)


def observe(seed,data,gauges,rates,sources,tables):
    roots,bed,land,sea=classify(data)
    p,nb,xy,tri=data['p'],data['nb'],data['xy'],data['tri']
    area=data['area']
    for i,raw in sources.items():
        j,=np.flatnonzero(gauges==i)
        nodes=np.flatnonzero(roots==i)
        A=raw['surface']
        bottom=raw['bottom_volume']
        z=raw['sill']
        b=raw['dual']
        if len(nodes)!=raw['members'] or A!=sum_area(area[nodes]):
            raise ValueError('unmatched area')
        np.testing.assert_allclose(((z-bed[nodes])*area[nodes]).sum(),bottom,rtol=1.e-7)
        # All gauges have a single receiving vertex in the source archive.
        k=raw['vertex']
        neighbors=[(a,c) for a in nodes for c in nb[p[a]:p[a+1]]
                   if c!=k and (land[c] or sea[c])]
        for a,c in neighbors:
            tables['links'].append(dict(seed=seed,upstream=i,member=a,vertex=c,
                                elevation=bed[c],origin=bed[a],marine=int(sea[c])))
        def height(q):
            return (q/(1.6*b))**(2./3.)
        limit=max(z+height(q)+120.*q/A for q in raw['daily_q'])
        path=bypass(nodes,k,land,sea,bed,p,nb,limit)
        dist=0.
        for n,ix in enumerate(path):
            if n:
                dist+=np.linalg.norm(xy[ix]-xy[path[n-1]])
            tables['routes'].append(dict(seed=seed,upstream=i,step=n,vertex=ix,x=xy[ix,0],y=xy[ix,1],
                                 bed=bed[ix],distance=dist,marine=int(sea[ix])))
        threshold=max(bed[path]) if path else None
        profile,faces=ring(seed,raw,nodes,land,bed,xy,tri,tables['triangles'])
        for day,q in zip((54,268),raw['daily_q']):
            if q!=rates[day,j]:
                raise ValueError('different weather field')
            v=dict(seed=seed,upstream=i,day=day,q=q,members=len(nodes),area=A,bottom=bottom,
                   sill=z,receiver=k,limit=limit,alternatives=len(neighbors),faces=len(faces),
                   route_sill=threshold,route_length=dist if path else None,edges=len(path)-1 if path else None)
            v.update(input_check(raw,float(rates[day-1,j]),q))
            for tag,h in [('initial',0.),('end',height(q)),('grant',height(q)+120.*q/A)]:
                stage=z+h
                wet,water,_=moments(profile,faces,stage)
                active=[c for a,c in neighbors if max(bed[a],bed[c])<stage]
                values=dict(level=stage,stock=bottom+A*h,volume=water.sum(),wet=wet.sum(),
                            links=len(active),vertices=len(set(active)),bypass=int(bool(path) and threshold<stage))
                v.update({tag+'_'+name:x for name,x in values.items()})
            tables['source'].append(v)


def sum_area(values):
    return float(np.sum(values))


def run(states,daily,evidence):
    windows=read(evidence/'pond.json')['windows']
    tables={k:[] for k in ('links','triangles','routes','source')}
    for seed in (281115,321492):
        file=states/str(seed)/'stage6.npz'
        source=read(evidence/f'{seed}-inputs.json')
        root=daily/str(seed)
        if digest(file)!=source['archive'] or any(digest(root/k)!=source['daily'][k]
                                                 for k in ('sites.npz','q-2.npy')):
            raise ValueError('input mismatch')
        with np.load(root/'sites.npz') as f:
            gauges=f['ids']
        rates=np.load(root/'q-2.npy',mmap_mode='r')
        source={w['upstream']:w['raw'] for w in windows if w['seed']==seed}
        with np.load(file) as data:
            observe(seed,data,gauges,rates,source,tables)
        print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    files={}
    for key,v in tables.items():
        path=evidence/('pond-'+key+('.csv' if key=='source' else '.csv.gz'))
        table(path,v,False)
        files[path.name]=digest(path)
    emit(evidence/'pond-source.json',dict(files=files,protocol=digest(HERE/'POND_SOURCE.md'),
                                          source=digest(HERE/'pond_source.py')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('--daily',type=Path,default=ROOT/'runs/g14-seasons/primary')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    arg=p.parse_args()
    run(arg.states,arg.daily,arg.evidence)
