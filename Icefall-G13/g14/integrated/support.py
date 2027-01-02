"""Cross-tabulate the unchanged 1 m observations by the native substrate and cover."""
from pathlib import Path
import numpy as np
import argparse,json
from scipy.ndimage import gaussian_filter
from audit import SEEDS,digest,write
from fine_native import sample,fine
from fine import E

def run(w,s,out):
    r=w/'primary'/str(s)/'stage6.npz'
    v=w/'audits'/str(s)/'cover.npz'
    base=json.loads((Path(__file__).parent/'i4'/f'{s}-fine.json').read_text())
    if base['source']!=digest(r):raise ValueError('wrong source')
    with np.load(r) as f,np.load(v) as cover:
        if str(cover['input_sha256'])!=base['source']:raise ValueError('coverage')
        xy,tri,z=f['xy'],f['tri'],f['f_bed']
        fields={'loose':f['f_sed'],'rot':f['f_rot'],'scar':f['f_scar'],'peak':f['f_peakice'],
                'trees':cover['forest'],'grass':cover['grass'],'bare':1.-sum(cover[k] for k in ('grass','shrub','wet','forest')),
                'wet':(f['l_ocean']>0)|(f['l_mode']!=0)}
    summary={}
    for site in fine.rank(r):
        if site['node'] is None:continue
        k=site['n']
        x,y=base['trace'][k]['center']
        terrain,fid=sample(xy,tri,z,x,y,site['N'],site['dx'])
        data=terrain.astype('<f4')
        detail=base['detail'][k]
        if E.fine_metrics(data)['bands']!=detail['bands']:
            raise ArithmeticError('failed re-registration')
        u=data.astype(float)
        res={j:abs(u-gaussian_filter(u,j))[40:-40,40:-40] for j in E.SCALES}
        grade=E.angles(gaussian_filter(u,5),1)[40:-40,40:-40]
        values={name:sample(xy,tri,a.astype(float),x,y,site['N'],site['dx'])[0][40:-40,40:-40]
                for name,a in fields.items()}
        loose=values['loose']
        regimes={'uncovered':loose<.05,'thin':(loose>=.05)&(loose<.5),'mantle':loose>=.5,
                 'canopy':values['trees']>.5,'open':values['trees']<=.5}
        desc={}
        for lo,hi in E.BANDS:
            mask=(grade>=lo)&(grade<hi)
            band=f'{lo}-{hi}'
            ref=detail['bands'][band]
            n=int(mask.sum())
            if n!=ref['n']:raise ArithmeticError('support mismatch')
            if n<500:continue
            stats=dict(n=n,median={j:np.median(val[mask]) for j,val in values.items()},
                mean={j:np.mean(val[mask]) for j,val in values.items()})
            for j in E.SCALES:
                if abs(np.percentile(res[j][mask],75)-ref[f'p75_{j}m'])>1.e-12:
                    raise ArithmeticError('unmatched summary')
            for name,flag in regimes.items():
                active=mask&flag
                row=dict(n=int(active.sum()))
                if row['n']>=500:
                    row.update({f'p75_{j}m':np.percentile(r[active],75) for j,r in res.items()})
                stats[name]=row
            if sum(stats[t]['n'] for t in ['uncovered','thin','mantle'])!=n:
                raise ArithmeticError('incomplete classes')
            desc[band]=stats
        summary[k]=desc
        print(s,k,[(j,v['n'],*[round(v[t]['n']/v['n'],3) for t in ['uncovered','thin','canopy']]) for j,v in desc.items()],flush=True)
    write(out,dict(seed=s,input=base['source'],cover=digest(v),code=digest(Path(__file__)),sites=summary))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
