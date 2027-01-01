"""W3. Follow the chosen outward link across the unchanged TIN."""
from pathlib import Path
import gc,sys,json
import numpy as np
from numba import njit

PITCH=120.
N=320


@njit(cache=True)
def buckets(xy,tri):
    p=np.zeros(N*N+1,np.int32)
    entries=np.empty(0,np.int32)
    cursor=p.copy()
    for stage in range(2):
        for ix in range(len(tri)):
            a,b,c=tri[ix]
            l=max(0,int(min(xy[a,0],xy[b,0],xy[c,0])/PITCH))
            r=min(N-1,int(max(xy[a,0],xy[b,0],xy[c,0])/PITCH))
            t=max(0,int(min(xy[a,1],xy[b,1],xy[c,1])/PITCH))
            v=min(N-1,int(max(xy[a,1],xy[b,1],xy[c,1])/PITCH))
            for i in range(l,r+1):
                for j in range(t,v+1):
                    k=i+N*j
                    if not stage:p[k+1]+=1
                    else:
                        entries[cursor[k]]=ix
                        cursor[k]+=1
        if not stage:
            for i in range(1,len(p)):p[i]+=p[i-1]
            entries=np.empty(p[-1],np.int32)
            cursor=p.copy()
    return p,entries


@njit(cache=True)
def elevation(x,y,xy,tri,z,p,nbr):
    if x<0 or y<0 or x>=PITCH*N or y>=PITCH*N:return np.nan
    k=int(x/PITCH)+N*int(y/PITCH)
    for i in range(p[k],p[k+1]):
        a,b,c=tri[nbr[i]]
        bx,by=xy[b,0]-xy[a,0],xy[b,1]-xy[a,1]
        cx,cy=xy[c,0]-xy[a,0],xy[c,1]-xy[a,1]
        u,v=x-xy[a,0],y-xy[a,1]
        det=bx*cy-cx*by
        if det==0:continue
        B,C=(u*cy-v*cx)/det,(v*bx-u*by)/det
        A=1.-B-C
        if A>=-1.e-9 and B>=-1.e-9 and C>=-1.e-9:
            return A*z[a]+B*z[b]+C*z[c]
    return np.nan


@njit(cache=True)
def traverse(link,xy,tri,z,sea):
    p,nbr=buckets(xy,tri)
    values=np.full((len(link),961),np.nan)
    nd=np.zeros(len(link),np.int32)
    datum=np.full((len(link),2),np.nan)
    for ray in range(len(link)):
        a,b=link[ray]
        if not z[a]>sea>=z[b]:
            nd[ray]=-1
            continue
        t=(z[a]-sea)/(z[a]-z[b])
        w=xy[b]-xy[a]
        origin=xy[a]+t*w
        unit=w/np.sqrt((w*w).sum())
        datum[ray]=origin
        values[ray,0]=0.
        for j in range(1,961):
            x,y=origin+j*2.5*unit
            h=sea-elevation(x,y,xy,tri,z,p,nbr)
            if np.isnan(h):
                nd[ray]=-2
                break
            if h<=0.:
                nd[ray]=-3
                break
            values[ray,j]=h
            if h>=50.:
                nd[ray]=j
                break
        else:nd[ray]=-4
    return nd,datum,values


def links(d):
    z=d['f_bed'];o=d['l_ocean']==1;u=d['f_sed']
    s=float(d['led'][-1,1])
    e=d['expo'].astype(float)
    p,j,L=d['p'],d['nb'],d['L']
    i=np.repeat(np.arange(len(z),dtype=np.int32),np.diff(p))
    take=o[j]&(~o[i])&(z[i]-s>=10.)&(u[i]<.05*(z[i]-s+1.))
    x,y=i[take],j[take]
    intensity=e[y]/L[take]
    best=np.zeros(len(z))
    np.maximum.at(best,x,intensity)
    use=(best[x]>0.)&(best[x]==intensity)
    ix,unique=np.unique(x[use],return_index=True)
    return np.column_stack([ix,y[use][unique]])


def extract(archive,identity,out):
    expected=json.loads((Path(__file__).parent/'evidence'/'fields.json').read_text())
    with np.load(archive) as d:
        link=links(d)
        assert len(link)==expected[identity]['groups']['bare_high']['count']
        sea=float(d['led'][-1,1])
        nd,datum,values=traverse(link,d['xy'],d['tri'],d['f_bed'],sea)
    np.savez(out/f'{identity}.npz',link=link,nd=nd,datum=datum,values=values,sea=sea)
    print(identity,len(link),int((nd>0).sum()),flush=True)


if __name__=='__main__':
    a,b,out=map(Path,sys.argv[1:])
    out.mkdir(exist_ok=True,parents=True)
    for prefix,base in [('G13',a),('F1',b)]:
        for seed in ['281115','321492']:
            extract(base/seed/'stage6.npz',prefix+'-'+seed,out)
            gc.collect()
