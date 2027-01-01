"""A known current with constant depth and Manning-balanced gravity on a plane."""
from pathlib import Path
import argparse
import time
import numpy as np
import model
from model import G,REAL,S,C,Model,audit
from patches import DEFAULT,HERE
from controls import grid,load
from condition import variant
from report import read,table
from paths import moments,graph,distances

GRADE=.1
ROUGHNESS=.043
DEPTHS=(.01,.05,.25)
SCALES=(4.,2.,1.,.5,.25,.125)
RATIOS=(.001,.0001,.00001)


def app_for(work):
    code=work/'g14/transport'
    sources,build=variant(False)
    if any((code/key).read_bytes()!=value for key,value in sources.items()):
        raise ValueError('conditioned implementation missing')
    old=(model.HERE,model.BUILD)
    try:
        model.HERE,model.BUILD=code,build
        return Model(work)
    finally:
        model.HERE,model.BUILD=old


def terrain(dx,perturbed):
    m=grid(int(32/dx),int(8/dx),width=32.,breadth=8.,irregular=perturbed,
           height=lambda x,y:GRADE*(16.-x))
    ext=m.x[m.conn[:,2:],0].mean(1)
    # Keep the physical walls closed. Label the ends only on the graph.
    m.ends=np.where(ext== -16.,3,np.where(ext==16.,1,0))
    m.interior=abs(m.x[m.t,0].mean(1))<8.
    return m


def footprint(app,m,dx,h,perturbed):
    from types import SimpleNamespace as NS
    speed=h**(2./3.)*np.sqrt(GRADE)/ROUGHNESS
    state=np.zeros((len(m.t),S.size),REAL)
    state[:,S.V]=m.area.astype(REAL)*h
    load(state,(speed,0.))
    run=app.interval(m,state,0.,.05,efficiency=0.)
    area=m.area.astype(REAL)
    z=m.x[m.t,2].astype(REAL)
    depth=run.col[:,C.Depth]
    level=z.min(1)+depth
    w,v,j=moments(np.sort(z,axis=1),area,level)
    np.testing.assert_allclose(v,state[:,S.V],rtol=1.e-11,atol=1.e-15)
    np.testing.assert_allclose(w,run.col[:,C.WetArea],rtol=1.e-11,atol=1.e-15)
    i,k,target=graph(m,z)
    passable=depth.repeat(3)>target-z.min(1).repeat(3)
    route=distances(NS(bc=m.ends),i,k,np.where(passable,0.,np.inf))
    path=np.isfinite(route[m.ends==1]).any()
    wet=w.sum()/area.sum()
    uniform=area*h*(z.mean(1)+h/2.)
    after=level*v-j
    drop=(uniform-after).sum()/state[:,S.V].sum()
    pressure=h*h*area.sum()*.5/j.sum()
    if not perturbed:
        if path!=(GRADE*dx<3.*h) or (abs(wet-1.)<1.e-12)!=(GRADE*dx<=1.5*h):
            raise ValueError('different analytic threshold')
    if drop< -1.e-12 or pressure>1.+1.e-12:
        raise ValueError('incorrect compensation')
    return state,dict(dx=dx,depth=h,speed=speed,slope=GRADE,perturbed=int(perturbed),
                      triangles=len(m.t),wet=wet,path=int(path),drop=drop,pressure_ratio=pressure)


def current(app,m,state,geometry,dt,resistance,control):
    h=geometry['depth']
    dx=geometry['dx']
    speed=geometry['speed']
    run=app.interval(m,state,dt,dt,rough=resistance,efficiency=0.)
    target=G*GRADE if resistance==0. else 0.
    inside=m.interior
    mass=state[inside,S.V].sum()
    dy=(run.state[inside]-state[inside])/dt
    flow=dy[:,S.V]
    force=dy[:,S.Mx]-state[inside,S.V]*target
    lateral=dy[:,S.My]
    scale=mass*G*GRADE
    audit_info=audit(m,run,np.array(control['cell_error']),np.array(control['patch_error']))
    flags=sum(audit_info['patch_failed'])+sum(audit_info['cells_failed'])
    flags+=abs(audit_info['hydraulic_error'])>.001*audit_info['energy_scale']+control['hydraulic_error']
    if (audit_info['input']+audit_info['output']).any() or run.state[:,S.B0:].any():
        raise ValueError('held bed or closed boundary changed')
    return dict(roughness=resistance,dt=dt,acceleration=dy[:,S.Mx].sum()/mass,
                target=target,relative_error=force.sum()/scale,
                axial_absolute=abs(force).sum()/scale,cross_absolute=abs(lateral).sum()/scale,
                redistribution=abs(flow).sum()*dx/(speed*mass),net_water=flow.sum()*dx/(speed*mass),
                cell_count=inside.sum(),unresolved=run.book['Unresolved'],
                retries=run.book['BlockRetry'],block=run.book['BlockFaces'],
                individual=run.book['Exchanges'],water=audit_info['patch_error'][0],
                kinetic=audit_info['hydraulic_error'],flags=flags)


def run(work,evidence):
    start=time.perf_counter()
    app=app_for(work)
    control=read(work.parent/'controls.json')['floor']
    rows=[]
    for dx in SCALES:
        for perturbed in (False,True):
            m=terrain(dx,perturbed)
            for h in DEPTHS:
                try:
                    state,geometry=footprint(app,m,dx,h,perturbed)
                except (ValueError,AssertionError,ArithmeticError) as exc:
                    rows.append(dict(dx=dx,depth=h,perturbed=int(perturbed),status=str(exc)))
                    continue
                for ratio in RATIOS:
                    dt=ratio*dx
                    for n in (ROUGHNESS,0.):
                        record=dict(**geometry,ratio=ratio)
                        try:
                            measures=current(app,m,state,geometry,dt,n,control)
                            record.update(measures,status='integrated')
                        except (ArithmeticError,ValueError,AssertionError) as exc:
                            record.update(dt=dt,roughness=n,status=str(exc))
                        rows.append(record)
        print('spacing',dx,len(rows),'runs,',round(time.perf_counter()-start,2),'s',flush=True)
    table(evidence/'sheet.csv.gz',rows,False)
    print('incomplete',sum(r['status']!='integrated' for r in rows),
          'flags',sum(r.get('flags',0) for r in rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'conditioned')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    args=p.parse_args()
    run(args.work,args.evidence)
