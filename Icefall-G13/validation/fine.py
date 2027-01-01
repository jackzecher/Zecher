"""Provisional Icefall R2 1 m screen using the archived LINZ B1 numeric comparison.
The 150 m reach proxy and historical random sample are preserved from Gen12.
Selection occurs on the serialized state before extracting any viewer patches.
"""
from pathlib import Path
import sys, argparse, json, hashlib
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from reference.benchmark import evaluate as E
from patch import fetch
OUT=Path(__file__).resolve().parents[1]/'evidence'/'validation'

def rank(path):
    with np.load(path,allow_pickle=False) as d:
        seed=int(d['seed'])
        xy=d['xy'];bed=d['f_bed'];oc=d['l_ocean']==1;area=d['area']
        q=d['l_Q'];rec=d['l_rec'];ln=d['l_len'];mode=d['l_mode']
        # Match viewer/export.py resolve_ponds for R2 ranking only. Raw masks
        # for B1 and physical checks always precede viewer filtering.
        m=mode==2
        if m.any():
            nb=d['nb']; w=d['l_w']
            sr=np.repeat(np.arange(len(q)),np.diff(d['p']))
            k=m[sr]&m[nb]&(np.abs(w[sr]-w[nb])<1e-6)
            _,lab=connected_components(coo_matrix((np.ones(k.sum()),(sr[k],nb[k])),shape=(len(q),)*2),directed=False)
            count=np.bincount(lab[m],minlength=lab.max()+1)
            h=np.zeros(len(count))
            np.maximum.at(h,lab[m],(w-bed)[m])
            mode[m&((count[lab]<5)|(h[lab]<.6))]=0
    land=xy[~oc]
    origin=np.rint(((land.min(0)+land.max(0))/2-12800)/80)*80
    xy=xy-origin
    end=rec.copy()
    dl=ln.copy()*(rec!=np.arange(len(q)))
    for _ in range(8):
        go=dl<150
        dl=np.where(go,dl+ln[end]*(end!=rec[end]),dl)
        end=np.where(go,rec[end],end)
    score=np.where(~oc&(mode==0)&(q>.02*3.156e7),q*(bed-bed[end]),0.)
    ranked=[]
    for k in np.argsort(-score)[:200000]:
        if len(ranked)==3 or score[k]<=0:break
        if (xy[k]>320).all() and (xy[k]<25280).all() and all(np.abs(xy[k]-xy[i]).max()>=600 for i in ranked):
            ranked.append(int(k))
    rng=np.random.default_rng([seed,99])
    eligible=np.flatnonzero((~oc)&(bed>5))
    random=rng.choice(eligible,min(3,len(eligible)),replace=False,p=area[eligible]/area[eligible].sum()).tolist() if eligible.size else []
    sites=[]
    for group,ids in [('rank',ranked),('random',random)]:
        for j in range(3):
            record={'n':group+str(j+1),'seed':str(seed),'dx':1.,'N':600,'node':None}
            if j<len(ids):
                i=ids[j]
                x,y=np.clip(xy[i],320,25280)
                record.update(node=i,x=float(x),y=float(y),original_xy_m=xy[i].tolist(),
                    reach_m=float(dl[i]),q_m3s=float(q[i]/3.156e7),bed_drop_m=float(bed[i]-bed[end[i]]))
            sites.append(record)
    return sites

def measure(sites,patches):
    reference=json.loads((E.ROOT/'linz.json').read_text())['summary']
    details={};result={}
    for group in ('rank','random'):
        rows=[]
        for s in sites:
            if not s['n'].startswith(group):continue
            key=s['n']
            if key not in patches:
                rows.append(None);details[key]=None
                continue
            data=np.asarray(patches[key])
            row=E.fine_metrics(data)
            details[key]=dict(grid_sha256_f32le=hashlib.sha256(data.astype('<f4').tobytes()).hexdigest(),**row)
            rows.append(row)
        out=E.fine_compare(rows,reference)
        result[group]={k:dict(ratio=v['median_ratio'],bands=v['ratios'],matched=v['matched'],
            verdict=v['screen'] if len(rows)==3 and all(rows) else 'UNVERIFIED') for k,v in out['screens'].items()}
    return dict(sites=sites,result=result,detail=details,
        method='R2, provisional. Surface detail from viewer, not direct 1 m formation. All three sites required.',
        historical_replication='UNVERIFIED')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('page',type=Path)
    p.add_argument('state',type=Path,nargs='?')
    p.add_argument('--replay',type=Path,help='Read an existing saved Gen12 LINZ sites JSON')
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--samples',type=Path,help='Optionally retain exported 1 m data for independent visual review')
    args=p.parse_args()
    if args.replay:
        sites=json.loads(args.replay.read_text())['sites']
    else:
        if not args.state:p.error('A formation state or --replay is required')
        sites=rank(args.state)
    stem=str(sites[0]['seed'])
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/f'{stem}-sites.json').write_text(json.dumps(sites,indent=2)+'\n')
    valid=[s for s in sites if s.get('node',-1) is not None]
    patches={s['n']:q for s,q in fetch(args.page,valid)} if valid else {}
    report=measure(sites,patches)
    report['viewer_sha256']=hashlib.sha256(args.page.read_bytes()).hexdigest()
    if args.samples:
        args.samples.mkdir(exist_ok=True,parents=True)
        np.savez_compressed(args.samples/f'{stem}-detail.npz',**patches)
    (args.out/f'{stem}-fine.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(stem,json.dumps(report['result']))
