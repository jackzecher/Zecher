"""Time-integrated threshold exposure on frozen G13 end-of-stage-one geometry."""
from argparse import ArgumentParser
from hashlib import file_digest
import heapq
import json
from pathlib import Path

import numpy as np

import batch
from forcing import branch,sea,integrate
from early import SEEDS,FABRIC,ROOT,FACTORS,verify_clock,parts,write,check


def barrier(level,rim,p,nb):
    """Smallest bottleneck height from each fixed node to any submerged rim."""
    best=np.full(len(level),np.inf)
    best[rim]=level[rim]
    queue=[(level[i],i) for i in np.flatnonzero(rim)]
    heapq.heapify(queue)
    while queue:
        z,i=heapq.heappop(queue)
        if z>best[i]:
            continue
        for j in nb[p[i]:p[i+1]]:
            alt=max(z,level[j])
            if alt < best[j]:
                best[j]=alt
                heapq.heappush(queue,(alt,j))
    check(np.isfinite(best).all() and np.all(best>=level),'rim reachability')
    return best


def load(seed,g13):
    check(seed in SEEDS,'development archive')
    stage=json.loads((FABRIC/f'G13-{seed}.json').read_bytes())['stages'][0]
    path=g13/str(seed)/'stage1.npz'
    with path.open('rb') as f:
        check(file_digest(f,'sha256').hexdigest()==stage['sha256'],'stage 1 archive')
    with np.load(path,allow_pickle=False) as src:
        check(src['t']==-2700000 and src['step']==332 and src['seed']==seed,'stage date')
        area=src['area']/1e6
        z,ice=src['f_bed'],src['l_H']
        rim=src['rim'].astype(bool)
        threshold=z+np.where(ice>5,ice,0.)/1.12
        check(threshold[rim].max() < -150.,'rim must be eligible at all times')
        connected=barrier(threshold,rim,src['p'],src['nb'])
        ocean=src['l_ocean'].astype(bool)
        check(np.array_equal(connected<sea(-2700000),ocean),'native routing indicators')
        check(len(z)==stage['nodes'] and abs(area.sum()-38.4**2)<1e-8 and
              abs(area[~ocean].sum()-stage['nonmarine_km2'])<1e-7,'area')
    return area,z,connected,~ocean


def data(lib,seed,area,z,gate,nonmarine,method,a,b):
    E=batch.totals(lib,a,b,gate)
    T=b-a
    # Exposure tested at gate. Actual local head, when exposed, uses z.
    Y=E.years
    H=E.head_m_years+(gate-z)*Y
    witnesses=np.linspace(0,len(z)-1,41,dtype=int)
    for i in witnesses:
        ref=integrate(a,b,gate[i])
        check(abs(ref.years-Y[i])<1e-4 and abs(ref.head_m_years-E.head_m_years[i])<1.e-5,
              'batch witnesses')
    groups=(('frame',area),('nonmarine',area*nonmarine))
    for split in (*FACTORS,*(['limit'] if b==-2700000 else [])):
        y,h,miss,false,joined=np.zeros((5,len(z)))
        for u,v in parts(a,b,1 if split=='limit' else split):
            dur=Y if (u,v)==(a,b) else batch.totals(lib,u,v,gate).years
            level=branch(b-1).height(b) if split=='limit' else sea(v)
            sample=gate<level
            y+=sample*(v-u)
            h+=sample*(level-z)*(v-u)
            miss+=(~sample)*dur
            false+=sample*(v-u-dur)
            joined+=dur
        check(np.max(abs(joined-Y))<1e-4 and np.max(abs(y-Y+miss-false))<1e-4,
              'same footprint after splitting')
        for group,w in groups:
            avg=lambda x:float((w@x)/T)
            yield dict(seed=seed,kind=method,subset=group,t0=a,t1=b,split=split,
                       area_km2=float(w.sum()),active_km2=avg(Y),held_km2=avg(y),
                       lost_km2=avg(miss),false_km2=avg(false),
                       head_km2_m=avg(H),sample_km2_m=avg(h),abs_km2_m=avg(abs(h-H)),
                       full_km2=float(w[Y==T].sum()),any_km2=float(w[Y>0].sum()),
                       max_unsplit=float(E.unresolved_years.max()))


def run(out,g13):
    windows=verify_clock()[330:333]
    records=[]
    out.mkdir(exist_ok=True,parents=True)
    with batch.compiled() as lib:
        for seed in SEEDS:
            area,z,connected,nonmarine=load(seed,g13)
            for method,gate in [('local',z),('rim',connected)]:
                for _,a,b in windows:
                    records.extend(data(lib,seed,area,z,gate,nonmarine,method,a,b))
    write(out,'frozen',records)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--g13',type=Path,default=ROOT/'release')
    run(**vars(p.parse_args()))
