"""One-sided wet-corner limit and admission onto a ridge above an existing lake."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from extended import Extended
from model import grid,domain,initial,N,EVIDENCE,WORK,HERE,table,emit,read,signature
from measure import audit

EPS=(0.,1.e-3,1.e-6,1.e-9,1.e-12)
HEIGHT=(.01,.1,.5)


def one(app):
    xyz=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,1.]])
    m=domain(xyz,np.array([[0,1,2]]))
    area=m.area[0]
    out=[]
    for h in HEIGHT:
        v=area*h*h*(1.-h/3.)
        p=area*(2.*h**3/3.-h**4/4.)
        small=h*h*(3.-h)/2.
        limit=area*(small/6.+small*small/4.)
        for e in EPS:
            after=small if e else h
            state=initial(m,[after,after,e])
            r=app.run(m,[0.],state)
            b=r.budgets[0]
            volume=r.node[0,:,N.Volume]
            np.testing.assert_allclose(volume,[v/2.,v/2.,area*e/3.],rtol=1.e-14,atol=1.e-23)
            expected=limit+area*(2.*e+e*e+2.*small*e)/12. if e else p
            np.testing.assert_allclose(b['FinalP'],expected,rtol=1.e-14,atol=1.e-23)
            work=volume[2]*(1.+e)
            out.append(dict(h=h,epsilon=e,prior=v,area=b['FinalWet'],final=b['FinalV'],
                            grant=volume[2],head=1.+e,work=work,before=p,potential=b['FinalP'],
                            extra=b['FinalP']-p-work,limit=limit,limit_per_m3=(limit-p)/v,
                            low=after))
    return out


def reservoir(app,floor):
    out=[]
    for n in [1,2,4,8]:
        m=grid(n,n,1.,1.,lambda x,y:x)
        x=m.x[:,0]
        m.bc[(x[m.conn[:,:2]]==1.).all(1)]=3
        for h in (0.,)+HEIGHT:
            start=initial(m,np.maximum(h-x,0.))
            for e in EPS:
                for dt in (.05,.025):
                    for roughness in (0.,.043):
                        row=dict(subdivisions=n,lake=h,epsilon=e,dt=dt,n=roughness)
                        out.append(row)
                        try:
                            r=app.run(m,[dt],start,dt=dt,fraction=8.*dt,n=roughness,
                                      rate=1.,head=1.+e,stop=dt)
                            stats=audit(r,0,floor)
                        except (ArithmeticError,AssertionError) as exc:
                            row.update(status='failed',reason=str(exc))
                            continue
                        b=r.budgets[0]
                        z=r.node[0,x==0.,N.Depth]
                        low=r.node[0,x==0.,N.Volume].sum()
                        row.update(status='integrated',drawdown=h-z.min(),low=h-z.max(),retained=low,
                                   vertex_failed=stats['vertex_failed'],impulse_failed=stats['impulse_failed'],
                                   global_water=stats['global_water'],individual=stats['physical_failed'],
                                   residual=stats['physical_sum'],change=b['FinalP']-b['InitialP'],
                                   nodal=stats['nodal_energy'],crossings=b['Transfers'],
                                   water=b['DualWater'],blocked=b['CrossStep'],
                                   initial=b['InitialV'],final=b['FinalV'],before=b['InitialP'],
                                   kinetic=b['FinalK'],extra=b['EnergyDefect'],work=b['EntryWork'],
                                   supplied=b['Admitted'],wet=b['FinalWet'],prior_wet=b['InitialWet'],
                                   steps=b['Steps'],loss=b['DragLoss'])
    return out


def run(evidence,work):
    app=Extended(work)
    ref=read(evidence/'extended'/'controls.json')
    assert app.build==ref['build']
    tests=one(app)
    result=reservoir(app,ref['floor'])
    table(evidence/'shore-static.csv',tests)
    table(evidence/'shore-gate.csv.gz',result)
    emit(evidence/'shore.json',dict(build=app.build,sources={k:signature(HERE/k)
                                  for k in ['shore.py','SHORE.md']}))
    print(len(result),'dynamic checks',sum(r['status']!='integrated' for r in result),'failures')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    run(opts.evidence,opts.work)
