"""Evaluate cover jumps and revisit I1 area draws in physical coordinates."""
import argparse,sys,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from audit import HOME,SEEDS,digest,write
sys.path.insert(0,str(HOME/'g14/succession'))
import pattern

def compare(work,seed):
    s=str(seed)
    base=work/'audits'/s
    raw=work/'primary'/s/'stage6.npz'
    cover=base/'cover.npz'
    identity=digest(raw)
    with np.load(raw) as x,np.load(cover) as y:
        if identity!=str(y['input_sha256']):raise ValueError('wrong cover')
        soil=(x['l_mode']==0)&(x['l_ocean']==0)
        xy,b,surface,bare,p,nb=x['xy'],x['f_sed'],x['f_bed'],y['bare'].astype(float),x['p'],x['nb']
        obs=pattern.observe(xy,p,nb,surface,b,soil,bare)
    tree=cKDTree(xy)
    sites=json.loads((Path(__file__).parent/'i1'/f'{s}-sites.json').read_text())
    region=[]
    for site in sites['area']+sites['stratified']:
        q=np.array([site['x_m'],site['y_m']])
        off,i=tree.query(q)
        assert off<60
        ids=np.array(tree.query_ball_point(q,300.))
        use=soil[ids]
        v=ids[use]
        entry=dict(xy=q,node=i,offset_m=off,terrestrial_count=len(v),label=site['label'])
        if len(v):
            u=np.repeat(v,p[v+1]-p[v])
            j=np.concatenate([nb[p[k]:p[k+1]] for k in v])
            mask=(u<j)&np.isin(j,v)
            u,j=u[mask],j[mask]
            entry.update(pairs=len(j),bare_jumps=int((abs(bare[u]-bare[j])>=.5).sum()),
                 stock_jumps=int(((np.minimum(b[u],b[j])<=.03)&(np.maximum(b[u],b[j])>=.15)).sum()),
                 height_range_m=float(np.ptp(surface[v])),bare=float(bare[v].mean()))
        region.append(entry)
    return dict(seed=seed,input_sha256=identity,cover_sha256=digest(cover),
                pattern_sha256=digest(Path(pattern.__file__)),bands=obs,sites=region)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('work',type=Path)
    args.add_argument('seed',type=int,choices=SEEDS)
    args.add_argument('out',type=Path)
    a=args.parse_args()
    pattern.test()
    d=compare(a.work,a.seed)
    write(a.out,d)
    print(a.seed,d['bands']['hills']['v1_singletons'],d['sites'][0])
