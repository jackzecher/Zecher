"""Independent check of valley sections by clipping lines in barycentric coordinates."""
from pathlib import Path
import argparse,hashlib,tempfile
import numpy as np
from audit import digest,write,YEAR,SEEDS
from gauge import read,load

def terrain(w,s,expected):
    src=w/'primary'/str(s)/'stage6.npz'
    keys='xy tri f_bed l_ocean l_rec l_len l_w l_H l_mode'.split()
    if src.exists():
        assert digest(src)==expected
        return load(src,keys=keys)
    import zstandard
    with src.with_suffix('.npz.zst').open('rb') as a,tempfile.TemporaryFile() as b:
        zstandard.ZstdDecompressor().copy_stream(a,b)
        b.seek(0)
        assert hashlib.file_digest(b,'sha256').hexdigest()==expected
        b.seek(0)
        return load(b,keys=keys)

class Lines:
    def __init__(self,b):
        self.b=b
        faces=b.xy[b.tri]
        self.lo=faces.min(axis=1)
        self.hi=faces.max(axis=1)
    def ray(self,node,v):
        b=self.b
        origin=b.xy[node]
        stop=origin+720.*v
        low=np.minimum(origin,stop)-1.e-7
        high=np.maximum(origin,stop)+1.e-7
        use=(self.lo[:,0]<=high[0])&(self.hi[:,0]>=low[0])&(self.lo[:,1]<=high[1])&(self.hi[:,1]>=low[1])
        tri=b.tri[use]
        f=b.xy[tri]
        # Barycentric weights on x(t) = origin + t v.
        inv=np.linalg.inv(np.transpose(f[:,1:,:]-f[:,:1,:],(0,2,1)))
        a=(inv@(origin-f[:,0])[:,:,None])[:,:,0]
        c=inv@v
        a=np.c_[1.-a.sum(axis=1),a]
        c=np.c_[-c.sum(axis=1),c]
        crossing=np.divide(-a,c,where=abs(c)>1.e-14,out=np.zeros_like(c))
        t0=np.where(c>1.e-14,crossing,0.).max(axis=1)
        t1=np.where(c< -1.e-14,crossing,720.).min(axis=1)
        keep=(t1>t0+1.e-9)&(~np.any((np.abs(c)<=1.e-14)&(a< -1.e-9),axis=1))
        t0=t0[keep];t1=t1[keep];u=tri[keep]
        assert abs(t0.min())<1.e-6 and abs(t1.max()-720.)<1.e-6
        order=np.argsort(t0)
        assert (np.maximum.accumulate(t1[order])[:-1]+1.e-6>=t0[order][1:]).all()
        def first(field,h):
            opening=(field[u]*a[keep]).sum(axis=1)
            slope=(field[u]*c[keep]).sum(axis=1)
            met=opening+slope*t0>=h-1.e-9
            rising=(slope>0.)&(opening+slope*t1>=h-1.e-9)
            cut=np.divide(h-opening,slope,where=rising,out=np.full_like(slope,np.inf))
            return float(np.where(met,t0,cut).min())
        coast=first(b.l_ocean,.5)
        hits=[first(b.f_bed,b.f_bed[node]+z) for z in (20,40,80)]
        return [x if np.isfinite(x) and x<=coast+1.e-8 else None for x in hits]+[coast if np.isfinite(coast) else None]

def route(b,q):
    land=b.l_ocean==0
    potential=np.flatnonzero(land&~land[b.l_rec])
    station=potential[np.argmax(q[potential])]
    all_ids=np.flatnonzero(land)
    maximum=np.full(len(q),-np.inf)
    np.maximum.at(maximum,b.l_rec[land],q[land])
    valid=all_ids[q[land]==maximum[b.l_rec[land]]]
    first=np.full(len(q),len(q))
    np.minimum.at(first,b.l_rec[valid],valid)
    line=[]
    while station<len(q):
        line.append(station)
        assert len(line)<=len(q)
        station=first[station]
    dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(b.xy[line],axis=0),axis=1))]
    return np.array(line),dist

def check(w,s,src,dest):
    r=read(src)
    assert r['model'] in ('I5','I7') and r['seed']==s and r['observer']==digest(Path(__file__).with_name('course.py'))
    b=terrain(w,s,r['terrain'])
    wet=w/'supply'/f'{s}-new.npz'
    assert digest(wet)==r['mobile']
    q=load(wet,keys=['Q']).Q/YEAR
    nodes,length=route(b,q)
    assert r['outlet']==nodes[0] and r['head']==nodes[-1] and len(nodes)==r['n']
    assert abs(length[-1]-r['length_m'])<1.e-5
    tests=Lines(b);matched=missing=0
    worst=0.;ice=water=stations=0
    for target,item in zip(np.arange(250.,length[-1]-100.+1.e-9,250.),r['stations'],strict=True):
        k=np.argmin(abs(length-target))
        i=nodes[k]
        assert item['node']==i and item['target_m']==target
        assert abs(item['q_ls']-q[i]*1000)<1.e-7
        stations+=1
        if b.l_mode[i]==1:ice+=1
        elif b.l_w[i]-b.f_bed[i]-b.l_H[i]>=.05:water+=1
        u=nodes[np.argmin(abs(length-length[k]+100.))]
        v=nodes[np.argmin(abs(length-length[k]-100.))]
        chord=b.xy[u]-b.xy[v]
        if u==v:
            assert 'skip' in item
            continue
        normal=np.array([-chord[1],chord[0]])/np.linalg.norm(chord)
        for name,direction in [('left',normal),('right',-normal)]:
            side=item[name]
            recorded=side['intercepts_m']+[side['coast_m']]
            values=tests.ray(i,direction)
            for old,new in zip(recorded,values,strict=True):
                if old is None or new is None:
                    assert old==new,(i,name,recorded,values)
                    missing+=1
                else:
                    worst=max(worst,abs(old-new));matched+=1
    assert worst<=1.e-5 and water==r['summary']['water']
    out=dict(terrain=r['terrain'],survey=digest(src),verification=digest(Path(__file__)),seed=s,
             stations=stations,hits=matched,no_crossing=missing,worst_distance_m=worst,water=water,icy=ice)
    write(dest,out)
    print(s,stations,matched,missing,worst,water,ice)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('src',type=Path)
    p.add_argument('dest',type=Path)
    check(**vars(p.parse_args()))
