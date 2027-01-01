"""Audit compact snapshots using independent signed quadrature and supply history."""
from pathlib import Path
import argparse
import numpy as np
from model import C,S,F,G,RHO,REAL
from patches import DEFAULT,HERE,mesh
from field import inputs
from report import read,records,table


def clipped(area,depth):
    # Integrate the whole affine field and subtract a dry corner when
    # two corners are wet. This form differs from the solver's cubic.
    p=np.sort(depth,axis=1)
    low,mid,high=p.T
    out=np.zeros((len(p),3),REAL)
    wet=high>0.
    one=wet&(mid<=0.)
    some=mid>0.
    two=some&(low<0.)
    def fraction(a,b,c):
        return a*a/((a-b)*(a-c))
    h=high[one]
    w=area[one]*fraction(h,low[one],mid[one])
    out[one]=np.c_[w,w*h/3.,w*h*h/12.]
    t=p[some].sum(1)
    out[some]=area[some,None]*np.c_[np.ones_like(t),t/3.,
                                     (t*t+(p[some]**2).sum(1))/24.]
    q=low[two]
    dry=area[two]*fraction(q,mid[two],high[two])
    out[two]-=np.c_[dry,dry*q/3.,dry*q*q/12.]
    return out


def checks(m,case,f,control):
    out=dict(key=case['key'],triangles=len(m.t),intervals=len(case['observations']))
    seq=f['series'].astype(REAL)
    spent=seq[:,3].cumsum()
    expected=np.minimum(np.arange(1,len(seq)+1)*REAL(case['dt']),120.)*case.get('rate',0.)
    out['overspend']=max(0.,(spent-expected).max())
    out['after_supply']=seq[int(round(120./case['dt'])):,3].sum()
    out['negative_transfer']=int((seq<0.).sum())
    if out['overspend']>1.e-11*case['funded'] or out['after_supply'] or out['negative_transfer']:
        raise ArithmeticError('external forcing overrun')
    area=m.area.astype(REAL)
    old=m.x[m.t,2].astype(REAL)
    initial=m.x[m.t,3].astype(REAL)
    maxima=np.zeros(9,REAL)
    strict_h=0
    strict_s=0
    negative=0
    minimum=np.inf
    max_remainder=0.
    for j,o in enumerate(case['observations']):
        s=f[f'state_{j}'].astype(REAL)
        c=f[f'column_{j}'].astype(REAL)
        d=s[:,S.B0:].reshape(-1,2,3)
        minimum=min(minimum,(d+initial[:,None,:]*area[:,None,None]/6.).min())
        dz=d.sum(1)*3./area[:,None]
        z=old+dz
        # Use only the stored depth above the local minimum. Reconstruct
        # elevations from the archived volume increments independently.
        H=z.min(1)+c[:,C.Depth]
        w,v,J=clipped(area,H[:,None]-z).T
        mass=s[:,S.V]+RHO*s[:,1:3].sum(1)
        ke=np.zeros_like(mass)
        np.divide((s[:,S.Mx:S.My+1]**2).sum(1),2.*G*mass,out=ke,where=mass>0.)
        pw=H*v-J
        ps=np.zeros_like(mass)
        np.divide(pw*RHO*s[:,1:3].sum(1),v,out=ps,where=v>0.)
        # Exact degree-two quadrature at the three triangle edge midpoints.
        mid=.5*(old+np.roll(old,1,axis=1))
        diff=.5*(dz+np.roll(dz,1,axis=1))
        pb=RHO*area*(diff*(mid+.5*diff)).mean(1)
        err=np.c_[w-c[:,C.WetArea],v-s[:,S.V],H-c[:,C.Height],ke-c[:,C.Kinetic],
                  pw-c[:,C.WaterP],ps-c[:,C.LoadP],pb-c[:,C.BedP],
                  f[f'cell_error_{j}'][:,0],f[f'cell_error_{j}'][:,1]]
        maxima=np.maximum(maxima,abs(err).max(0))
        # Compare against actual energy changes as a stricter turnover
        # measure. The original floor checks remain in the interval data.
        b=o['hydraulics']
        a=o['check']
        hscale=max(abs(b['InitialW']-b['FinalW'])+abs(b['InitialK']-b['FinalK']),
                   abs(b['ArriveWork']),abs(b['LeaveWork']),abs(a['losses']),abs(b['ChangeW']))
        sscale=max(abs(b['InitialS']-b['FinalS'])+abs(b['InitialB']-b['FinalB']),
                   abs(b['LeaveLoad']),abs(b['MoveS'])+abs(b['InletS'])+
                   abs(b['ChangeB'])+abs(b['ChangeS']))
        strict_h+=abs(a['hydraulic_error'])>.001*hscale+control['hydraulic_error']
        strict_s+=abs(a['material_error'])>.001*sscale+control['material_error']
        negative+=a['balance']<0.
        volume_remainder=s[:,S.V].sum()+o['total_out'][0]-o['total_in']-case.get('initial_water',0.)
        max_remainder=max(max_remainder,abs(volume_remainder))
    labels=('wet_area','water','head','kinetic','water_potential','load_potential',
            'bed_potential','cell_water','cell_sand')
    out.update(dict(zip(labels,maxima)))
    out.update(least_stock=minimum,throughput_h=strict_h,throughput_s=strict_s,
               energy_increases=negative,stored_water_remainder=max_remainder)
    return out


def verify(work,evidence):
    source=inputs(work)
    data=records(work)
    rows=[]
    for case in data:
        if case['status']!='integrated':
            continue
        item=source[case['seed'],case['label'],case['radius']]
        m=mesh(work,case['seed'],item,case['division'],case['day'] is not None)
        with np.load(work/(case['key']+'.npz'),allow_pickle=False) as f:
            rows.append(checks(m,case,f,read(work/'controls.json')['floor']))
    table(evidence/'verification.csv',rows,False)
    print(len(rows),'trajectories checked')
    for key in rows[0]:
        if key!='key':
            print(key,min(r[key] for r in rows),max(r[key] for r in rows))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    parser.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=parser.parse_args()
    verify(args.work,args.evidence)
