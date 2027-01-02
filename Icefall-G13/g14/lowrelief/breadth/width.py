"""L1e. Matched disk coverage on the existing 60 m grids. No simulation calls."""
from argparse import ArgumentParser
from collections import defaultdict, deque
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import compare as c
import limits
import observe
import records
import survey as s

RADII=(2,4,6)
STEP=60
OPPOSITE=2*STEP
MAX_RISE=OPPOSITE*np.tan(np.deg2rad(8.))
STAT=('intact','out_of_band','grade_break','mean_coverage',
      'min2','max2','chain2','min4','max4','chain4')


def disk(r):
    y,x=np.mgrid[-r:r+1,-r:r+1]
    return y*y+x*x<=r*r


@lru_cache(maxsize=None)
def routes(r):
    """Edges are differences across a disk centre. Their endpoints can be outside the disk."""
    edges=defaultdict(set)
    for i,j in np.argwhere(disk(r))-r:
        for di,dj in ((1,0),(0,1)):
            a,b=(i-di,j-dj),(i+di,j+dj)
            edges[a].add(b)
            edges[b].add(a)
    points=sorted(edges)
    ids={pt:n for n,pt in enumerate(points)}
    pairs=[]
    for k,start in enumerate(points):
        steps={start:0}
        todo=deque([start])
        while todo:
            v=todo.popleft()
            for p in edges[v]:
                if p not in steps:
                    todo.append(p)
                    steps[p]=steps[v]+1
                    # Single edges have already been checked by the local gradient bound.
                    if k<ids[p] and steps[p]>1:
                        pairs.append((k,ids[p],steps[p]))
    return points,pairs


def required(z,r,check):
    """Largest endpoint excess over all connected paths, only where it can change a bound."""
    result=np.full(z.shape,-np.inf)
    y,x=np.nonzero(check)
    if not len(x):
        return result
    points,pairs=routes(r)
    for a in range(0,len(x),8192):
        xx,yy=x[a:a+8192],y[a:a+8192]
        data=np.array([z[yy+i,xx+j] for i,j in points])
        need=np.full(len(xx),-np.inf)
        for i,j,length in pairs:
            np.maximum(need,np.abs(data[i]-data[j])-length*MAX_RISE,out=need)
        result[yy,xx]=need
    return result


def measures(z,r,reference):
    in_band=(2<=z)&(z<=200)
    grade=s.angles(z,STEP)
    good=in_band&(grade<8.)
    chosen=good&s.inset(z.shape,1440//STEP)
    disk_mask=disk(r)
    covered=ndi.minimum_filter(in_band,footprint=disk_mask)
    core=ndi.minimum_filter(good,footprint=disk_mask)
    count=ndi.correlate(good.astype(np.int16),disk_mask.astype(np.int16))
    values=[core,~covered,covered&~core,count]
    if reference:
        others=disk_mask.copy()
        others[r,r]=False
        intervals=[]
        for b in (0,2,4):
            lo,hi=limits.envelope(z,STEP,b)
            sure=covered&ndi.minimum_filter(hi<8.,footprint=others)
            maybe=covered&ndi.minimum_filter(lo<8.,footprint=others)
            intervals.append((b,sure,maybe))
        # Outside this set even the widest envelope is decisive.
        _,sure,maybe=intervals[-1]
        need=required(z,r,chosen&maybe&~sure)
        for b,sure,maybe in intervals:
            chain=maybe&(need<b)
            s.verify(np.all((~sure|core)[chosen]) and np.all((~core|chain)[chosen]),'invalid envelope')
            if b:
                values.extend((sure,maybe,chain))
            else:
                s.verify(np.all((sure==chain)[chosen]),'zero range changed disk')
    return chosen,grade,values


def summarize(z,r,reference):
    z=np.maximum(z.astype(float),0.)
    chosen,grade,values=measures(z,r,reference)
    key=10*s.parent(z,60)[2]+np.searchsorted(s.BREAKS,grade,side='right')
    q=key[chosen]
    counts=np.bincount(q)
    totals=[np.bincount(q,weights=v[chosen]) for v in values]
    out={}
    for k in np.flatnonzero(counts):
        out[f'{int(k):04}']=dict(n=int(counts[k]),blocks=s.block_hex(chosen&(key==k)),
                                  counts=[int(t[k]) for t in totals])
    return out


def grid(raw,folder,name,refdata):
    role,_,seed=name.partition('-')
    data=c.read(raw/(name+'.json'),role,int(seed) if seed else None)
    if role in c.REFS:
        z=refdata[name]
    else:
        with np.load(folder/name/'support.npz',allow_pickle=False) as f:
            z=f['z']
    s.verify(sha256(z.astype('<f8').tobytes()).hexdigest()==data['surface_sha256'],name)
    return z,data


def profile(raw,folder):
    data={}
    with np.load(observe.CONTROLS,allow_pickle=False) as f:
        for label in observe.names():
            z,record=grid(raw,folder,label,f)
            results={str(r):summarize(z,r,label in c.REFS) for r in RADII}
            data[label]=dict(sha256=record['surface_sha256'],stats=results)
    return data


def convert(stats,r,lower,ref):
    output={}
    size=int(disk(r).sum())
    for key,row in stats.items():
        if int(key[-1])<lower:
            continue
        n=row['n']
        v=np.array(row['counts'],float)
        s.verify(len(v)==(10 if ref else 4),'missing column')
        v[3]/=size
        s.verify(0<n==sum(v[:3]) and np.all((v>=0)&(v<=n)) and
                 v[0]<=v[3]<=n-(n-v[0])/size+1e-9,'invalid counts')
        if ref:
            s.verify(v[7]<=v[4]<=v[0]<=v[6]<=v[5]<=v[8] and v[6]<=v[9]<=v[8],
                     'non-nested envelope')
        output[key]=c.Sector(n,v,int(row['blocks'],16))
    return output


def matched(d,raw,seed,ref,r,lower,minimum):
    ids={ref:ref,**{k:f'{k}-{seed}' for k in observe.LAB}}
    inputs={}
    for name,role in ids.items():
        s.verify(d[role]['sha256']==raw[role],'wrong input')
        inputs[name]=convert(d[role]['stats'][str(r)],r,lower,name==ref)
    totals,keys,w=c.overlap(inputs,minimum)
    common=dict(seed=seed,reference=ref,radius_m=STEP*r,lower_deg=lower*2,
                minimum=minimum,strata=len(keys),overlap=w.sum())
    if len(keys):
        w/=w.sum()
    for name,v in inputs.items():
        counts=sum(v[k].n for k in keys)
        bits=0
        for k in keys:
            bits|=v[k].bits
        row=dict(**common,field=name,pool=totals[name],cells=counts,blocks=bits.bit_count())
        if keys:
            rate=w@np.array([v[k].total/v[k].n for k in keys])
            row.update(zip(STAT,rate))
        yield row


def verify_profile(label,v,record):
    centres={key+str(k):row['n'][k] for key,row in record['native'].items()
             for k in range(4) if row['n'][k]}
    s.verify(v['sha256']==record['surface_sha256'],'surface identity')
    s.verify(set(v['stats'])==set(map(str,RADII)),'disk list')
    earlier={}
    for r in RADII:
        samples=v['stats'][str(r)]
        s.verify({k:item['n'] for k,item in samples.items()}==centres,
                 f'centre mismatch {label}/{r}')
        for k,item in samples.items():
            s.verify(0<int(item['blocks'],16)<2**256,'block coverage')
            intact,off=item['counts'][:2]
            if k in earlier:
                old_intact,old_off=earlier[k]
                s.verify(intact<=old_intact and off>=old_off,'disk nesting')
            earlier[k]=(intact,off)
    if label not in c.REFS:
        # On the four models the entire centre set is already inside the 1,440 m inset.
        count=sum(x['counts'][0] for x in v['stats']['4'].values())
        s.verify(sum(centres.values())==sum(record['context']['counts'][:4]) and
                 count==record['context']['wide'],'raw breadth disagrees')


def table(d,raw,out):
    shas={}
    for name in observe.names():
        k,_,suffix=name.partition('-')
        record=c.read(raw/(name+'.json'),k,int(suffix) if suffix else None)
        verify_profile(name,d[name],record)
        shas[name]=record['surface_sha256']
    rows=[]
    for seed in s.SEEDS:
        for ref in c.REFS:
            for r in RADII:
                for lower in (0,2):
                    for minimum in (1,50):
                        rows.extend(matched(d,shas,seed,ref,r,lower,minimum))
    c.write(out/'breadth.csv',rows)


def main(out,fabric):
    import gzip,json
    out.mkdir(parents=True,exist_ok=True)
    raw=out/'inputs'
    sources=records.sources()
    records.unpack(records.LAB,raw,sources,'records.csv')
    name='disks.json.gz'
    if fabric:
        compact=profile(raw,fabric)
        with (out/name).open('xb') as f:
            with gzip.GzipFile(fileobj=f,mode='wb',filename='',mtime=0) as gz:
                gz.write(json.dumps(compact,separators=(',',':')).encode())
    else:
        with gzip.open(HERE/name) as f:
            compact=json.load(f)
    table(compact,raw,out)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('--fabric',type=Path,help='optional original support.npz root to rebuild disk sums')
    args=cli.parse_args()
    main(args.out,args.fabric)
