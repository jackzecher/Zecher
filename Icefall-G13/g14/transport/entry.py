"""Bound the possible point of admission accounting for all earlier excavation."""
from pathlib import Path
import argparse
import numpy as np
from model import C,F
from field import inputs
from report import records,table
from patches import DEFAULT,HERE,mesh


def bounds(case,m,f):
    edges=np.flatnonzero(m.bc==3)
    cells=m.conn[edges,0]
    xy=m.x[m.conn[edges,2:],:2]-m.lead[0]
    near=(np.linalg.norm(xy,axis=2)<1.e-9).any(1)
    if near.sum()!=2:
        raise ValueError('not two aperture legs at the source')
    nominal=m.x[m.conn[edges,2:],2]
    gross=np.zeros(len(m.t))
    summary=[]
    low=[]
    high=[]
    detected=[]
    mass=[]
    known=[]
    for j,obs in enumerate(case['observations']):
        if obs['at']>120.:
            break
        col=f[f'column_{j}']
        face=f[f'face_{j}'][edges]
        gross+=col[:,C.SandOut:C.GranuleOut+1].sum(1)
        lowering=3.*gross[cells]/m.area[cells]
        level=obs['hydraulics']['EntryPeak']
        q=face[:,F.ReturnV]
        if not q.sum():
            continue
        possible=level-case['axis_elevation']+lowering[near].max()
        summary.append(possible)
        for k in np.flatnonzero(q>0.):
            heights=nominal[k]-lowering[k]
            h=level-heights
            if h.max()<=0.:
                raise ArithmeticError('observed inlet cannot be reached under upper bound')
            L=0. if h[0]>=0. else h[0]/(h[0]-h[1])
            R=1. if h[1]>=0. else h[0]/(h[0]-h[1])
            u=xy[k,0]
            d=xy[k,1]-u
            t=min(R,max(L,-u@d/(d@d)))
            mean=face[k,F.SrcY]/q[k]
            if mean<L-1.e-10 or mean>R+1.e-10:
                raise ArithmeticError('first moment outside admissible entry')
            mass.append(q[k])
            low.append(np.linalg.norm(u+t*d))
            high.append(max(np.linalg.norm(u+L*d),np.linalg.norm(u+R*d)))
            detected.append(np.linalg.norm(u+mean*d))
            known.append(np.linalg.norm(u+mean*d)*q[k])
    mass=np.array(mass)
    total=mass.sum()
    observed=case['observations'][-1]['total_in']
    np.testing.assert_allclose(total,observed,atol=1.e-15,rtol=1.e-12)
    result=dict(key=case['key'],inlet=case['aperture'],requested=case['funded'],
                admitted=total,remainder=case['observations'][-1]['withheld'],
                wetted_head_bound=max(summary) if summary else None)
    if not total:
        return result
    weighted=np.array(detected)@mass
    np.testing.assert_allclose(sum(known),weighted,rtol=1.e-13,atol=1.e-15)
    lower=weighted/total
    upper=np.array(high)@mass/total
    point=np.linalg.norm(case['observations'][-1]['spatial']['entry_xy'])
    if lower+1.e-9<point or upper+1.e-9<lower or lower+1.e-9<min(low):
        raise ArithmeticError('impossible position bounds')
    result.update(minimum=min(low),mean_min=lower,mean_max=upper,net_shift=point)
    for radius in (1,5,10,20):
        result[f'beyond_{radius}']=mass[np.array(low)>radius].sum()/total
    return result


def report(work,evidence):
    data=inputs(work)
    rows=[]
    for case in records(work):
        if case['day'] is None or case['status']!='integrated':
            continue
        item=data[case['seed'],case['label'],case['radius']]
        m=mesh(work,case['seed'],item,case['division'],feed=True)
        with np.load(work/(case['key']+'.npz')) as f:
            rows.append(bounds(case,m,f))
    table(evidence/'entry.csv',rows,False)
    print(len(rows),'daily runs,',
          sum(r.get('minimum',0.)>0. for r in rows),'positive minimum displacement')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    a=p.parse_args()
    report(a.work,a.evidence)
