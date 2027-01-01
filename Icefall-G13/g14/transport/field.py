"""Run the registered patch matrix. Preserve ledgers, wet states and observations."""
from pathlib import Path
import argparse
import json
import time
import resource
import numpy as np
from controls import emit
from model import (Model,BUILD,S,C,F,REAL,audit,division,layout,residuals,DEFAULT,HERE,digest)
from patches import VALLEY,mesh,SEEDS,SELECTED,DAYS
from inlet import polygon
from pulses import distance

WIDTHS=(5.,10.,20.)
TARGETS=(.01,.10,.50)


def inputs(work):
    data={}
    for seed in SEEDS:
        info=json.loads((work/f'{seed}-inputs.json').read_text())
        if info['protocol']!=digest(HERE/'PLAN.md') or info['command']!=digest(HERE/'patches.py'):
            raise ValueError('input protocol')
        events=json.loads((VALLEY/'evidence'/f'{seed}-inlet.json').read_text())
        if events['network']!=info['network']:
            raise ValueError('reference inlet')
        for item in info['cases']:
            label=item['label']
            if item['radius']==60:
                item['pool']=next((r for r in events['records'] if
                                   'release' in r and r['label']==label),None)
            data[seed,label,item['radius']]=item
    return data


def designs(data):
    choices=[]
    def add(seed,label,scenario,d,dt,variant,radius=60,day=None,eta=.01):
        key=f'{seed}-{label}-{scenario}-d{d}-{int(round(1000.*dt))}-{variant}'
        choices.append(dict(key=key,seed=seed,label=label,radius=radius,scenario=scenario,
                            day=day,division=d,dt=dt,variant=variant,efficiency=eta))
    labels=list(dict.fromkeys(k[1] for k in data))
    for day in DAYS:
        for label in labels:
            for seed in SEEDS:
                add(seed,label,'day'+str(day),2,.05,'primary',day=day)
    for d in [1,2,4,8]:
        for dt in [.05,.025]:
            for variant,eta in [('mobile',.01),('fixed',0.)]:
                for label in labels:
                    for seed in SEEDS:
                        pool=data[seed,label,60]['pool']
                        if not pool:
                            continue
                        lo=pool['division']
                        hi=max(4,2*lo,8 if pool['within_archive'] else 0)
                        if lo<=d<=hi:
                            add(seed,label,'pool',d,dt,variant,eta=eta)
    for tag,d,dt,radius,eta in [
        ('native',1,.05,60,.01),('refined',4,.05,60,.01),
        ('clock',2,.025,60,.01),('reverse',2,.05,60,.01),
        ('fixed',2,.05,60,0.),('quarter',2,.05,60,.0025),
        ('fourfold',2,.05,60,.04),('outer',2,.05,120,.01),
        ('permeable',2,.05,60,.01)]:
        for label in SELECTED:
            for seed in SEEDS:
                add(seed,label,'day268',d,dt,tag,radius,268,eta)
    keys={r['key'] for r in choices}
    if len(keys)!=len(choices) or len(choices)!=148:
        raise ValueError('incomplete matrix')
    return choices


def initial(model,work,m,item,r):
    pool=item['pool']
    coarse=mesh(work,r['seed'],item,pool['division'])
    H=m.x[m.center,2]+pool['depth']
    mask=np.repeat((coarse.t==m.center).any(1),(r['division']//pool['division'])**2)
    state=model.at_rest(m,H,mask)
    parts=np.array([polygon(t,H) for t in m.x[m.t[mask],:3]])
    np.testing.assert_allclose(state[mask,0],parts[:,0],rtol=1.e-10,atol=1.e-12)
    water=state[:,0].sum()
    expected=np.r_[pool['volume'],pool['pool_potential'],
                   pool['volume']*np.asarray(pool['horizontal_shift'])]
    actual=np.r_[water,water*H-parts[:,2].sum(),parts[:,3:5].sum(0)]
    np.testing.assert_allclose(actual,expected,atol=2.e-10,rtol=1.e-11)
    return state,dict(initial_H=H,initial_error=actual-expected,initial_water=water,
                      initial_potential=actual[1],initial_area=parts[:,1].sum(),
                      source_division=pool['division'],archive_head=pool['within_archive'])


def centers(m):
    points=m.x[m.t,:2]
    return points.mean(1)


def lateral(m,start,state,flux,route):
    """Three diagnostic supports. Each internal movement is counted once per crossing."""
    row,to=m.conn.T[:2]
    loc=centers(m)
    dist=distance(loc,route)
    out=[]
    for width in WIDTHS:
        near=dist<=width
        outside=~near
        a=near[row]&outside[to]&(to>=0)
        b=outside[row]&near[to]&(to>=0)
        across=flux[a,:3].sum(0)+flux[b,3:6].sum(0)
        back=flux[b,:3].sum(0)+flux[a,3:6].sum(0)
        boundary=m.boundary&outside[row]
        arrival=flux[boundary,3:6].sum(0)
        leaving=flux[boundary,:3].sum(0)
        change=(state[outside]-start[outside]).sum(0)
        ground=change[S.B0:].reshape(2,3).sum(1)
        delta=change[:3]+np.r_[0.,ground]
        error=across-back+arrival-leaving-delta
        scale=np.maximum.reduce([across+arrival,back+leaving,abs(delta)])
        out.append(dict(width=width,across=across,back=back,arrival=arrival,
                        leave=leaving,change=change[:3],ground=ground,error=error,scale=scale))
    return out


def spatial(m,r,start,run,flux):
    loc=centers(m)
    pool=r['day'] is None
    route=m.old if pool else np.vstack([m.lead,m.old])
    widths=m.bank if pool else np.r_[m.lead_width,m.bank]
    exterior=m.x[m.conn[m.boundary,2:],:2]
    f=flux[m.boundary]
    q=f[:,F.SendV]
    origin=np.zeros(2) if pool else m.lead[0]
    ingress=np.einsum('ij,ijk->k',f[:,F.SrcX:F.SrcY+1],exterior-origin)
    win=f[:,F.ReturnV].sum()
    wout=q.sum()
    observed=dict(reach=route.shape[0]-1,
                  margins=f[m.margin_mask,:3].sum(0),same_aperture=f[m.aperture_mask,:3].sum(0),
                  opening_time=f[:,F.Opening].sum(),reversal=f[:,F.ReversedV].sum(),
                  entry_xy=ingress/win if win else None,
                  lateral=lateral(m,start,run.state,flux,route))
    if wout:
        valid=q>0.
        moment=np.einsum('ij,ijk->ik',f[:,F.OutX:F.OutY+1],exterior)
        mean=moment[valid]/q[valid,None]
        observed['exit_xy']=moment.sum(0)/wout
        for name,point in [('edge',m.old[-1] if m.old_ok else None),
                           ('planes',m.ray[-1] if m.ray_ok else None)]:
            if point is None:
                continue
            lower=np.linalg.norm(mean-point,axis=1)
            upper=np.linalg.norm(exterior[valid]-point,axis=2).max(1)
            if (lower>upper+1.e-7).any():
                raise ArithmeticError('exterior moment')
            observed[name]=np.r_[lower@q[valid],upper@q[valid]]/wout
    if pool or len(m.lead_width):
        def beyond(pts,radius,stock):
            dist=distance(pts,route)
            return [stock[dist-radius>max(widths)].sum(0),stock[dist+radius>min(widths)].sum(0)]
        radius=np.linalg.norm(m.x[m.t,:2]-loc[:,None,:],axis=2).max(1)
        mid=exterior.mean(1)
        half=np.linalg.norm(exterior[:,1]-exterior[:,0],axis=1)/2.
        observed.update(width_range=[min(widths),max(widths)],
                        exit_beyond=beyond(mid,half,f[:,:3]),
                        stored_beyond=beyond(loc,radius,run.state[:,:3]))
    return observed


def morphology(model,m,run):
    # Integrate signed elevation changes on their actual positive and
    # negative subareas. An average per triangle hides opposing subareas.
    cover=run.state[:,S.B0:].reshape(-1,2,3).sum(1)
    change=np.asarray(3.*cover/m.area[:,None],float)
    x=np.c_[m.area,change,np.zeros(len(change))]
    cut=model.geometry(x)
    x[:,1:4]*=-1.
    fill=model.geometry(x)
    net=cover.sum()
    err=fill[:,0].sum()-cut[:,0].sum()-net
    np.testing.assert_allclose(err,0.,atol=1.e-11,rtol=0.)
    # Compute the low point of the higher of the two linear edge profiles.
    k=m.faces[m.faces[:,1]>=0]
    i,j,_,u,v,y,z=k.T
    ground=m.x[m.t,2]+change
    a,b=ground[i,u],ground[i,v]
    c,d=ground[j,y],ground[j,z]
    limit=np.minimum(np.maximum(a,c),np.maximum(b,d))
    crossing=(a-c)*(b-d)<0.
    ratio=(a[crossing]-c[crossing])/(a[crossing]-c[crossing]-b[crossing]+d[crossing])
    limit[crossing]=np.minimum(limit[crossing],a[crossing]+ratio*(b[crossing]-a[crossing]))
    step=np.maximum(abs(a-c),abs(b-d))
    H=run.col[:,C.Height]
    gap=abs(np.maximum(0.,H[i]-limit)-np.maximum(0.,H[j]-limit))
    old=m.x[m.t,3]
    return dict(incision=cut[:,0].sum(),aggradation=fill[:,0].sum(),net=net,
                cut_area=cut[:,1].sum(),fill_area=fill[:,1].sum(),cut_depth=-change.min(),
                fill_depth=change.max(),centimetre_area=(model.geometry(np.c_[m.area,change,
                    np.full(len(change),-.01)])[:,1].sum()+model.geometry(np.c_[m.area,-change,
                    np.full(len(change),-.01)])[:,1].sum()),min_cover=(old+change).min(),
                step=step.max(),gap=gap.max(),over_5cm=(gap>.05).sum(),signed_error=err)


def observe(model,m,r,start,run,flux,series,at,prior,floor):
    a=audit(m,run,np.array(floor['cell_error']),np.array(floor['patch_error']))
    b=run.book
    a['hydraulic_failed']=int(abs(a['hydraulic_error'])>
                              .001*a['energy_scale']+floor['hydraulic_error'])
    a['material_failed']=int(abs(a['material_error'])>
                            .001*a['energy_scale']+floor['material_error'])
    values=spatial(m,r,start,run,flux)
    morph=morphology(model,m,run)
    total=series.sum(0)
    time=np.arange(1,len(series)+1)*r['dt']
    arrived=series[:,0].cumsum()
    def first(amount):
        rows=np.flatnonzero(arrived>=amount) if amount>0. else np.flatnonzero(arrived>0.)
        return time[rows[0]] if rows.size else None
    a['lateral_failed']=np.zeros(3,int)
    for z in values['lateral']:
        a['lateral_failed']+=(abs(z['error'])>.001*z['scale']+
                              np.array(floor['patch_error'])[[0,5,6]])
    return dict(at=at,from_s=prior,hydraulics=b,check=a,morphology=morph,spatial=values,
                total_out=total[:3],total_in=total[3],withheld=run.carry,
                first=first(0.),passage=[first(r['funded']*x) for x in TARGETS],
                mean_departure=time@series[:,0]/total[0] if total[0] else None,
                mean_arrival=time@series[:,3]/total[3] if total[3] else None,
                peak_exit=series[:,0].max()/r['dt'],wet_area=run.col[:,C.WetArea].sum(),
                max_speed=run.col[:,C.Speed].max(),max_depth=run.col[:,C.Depth].max())


def integrate(model,work,item,spec,floor):
    pool=spec['day'] is None
    m=layout(mesh(work,spec['seed'],item,spec['division'],feed=not pool))
    r=dict(spec,mesh=item['mesh'],build=BUILD,archive_solid=item['stock'],
           area=m.area.sum(),triangles=len(m.t),aperture=item['inlet'].get('upstream'))
    if pool:
        start,meta=initial(model,work,m,item,r)
        r.update(meta)
        rate=cap=0.
        r['funded']=item['pool']['volume']
    else:
        start=np.zeros((len(m.t),S.size),REAL)
        inlet=item['inlet']
        rate=inlet['daily_q'][DAYS.index(r['day'])]
        cap=inlet['head_ceiling']-m.origin[2]
        r.update(rate=rate,cap=cap,axis_elevation=inlet['axis_elevation']-m.origin[2],
                 funded=120.*rate,axis_xy=inlet['axis_xy'])
    dt=r['dt']
    times=(1.,10.,30.,120.,360. if pool else 180.)
    observations=[]
    dump=dict(initial=start)
    carry=0.
    state=start
    previous=0.
    backwards=r['variant']=='reverse'
    running=None
    daily=[]
    for ix,end in enumerate(times):
        run=model.interval(m,state,end-previous,dt,efficiency=r['efficiency'],
                           cap=cap,supply=rate if previous<120. else 0.,
                           carry=carry,reverse=backwards,permeable=r['variant']=='permeable')
        if running is None:
            running=run.edge.copy()
        else:
            running+=run.edge
        daily.append(run.timeline)
        obs=observe(model,m,r,start,run,running,np.vstack(daily),end,previous,floor)
        observations.append(obs)
        cv=residuals(m,run)
        for name,arr in [('state',run.state),('column',run.col),('face',run.edge),
                         ('cell_error',cv.cells),('cell_scale',cv.scale)]:
            dump[f'{name}_{ix}']=arr
        previous=end
        state,backwards,carry=run.state,run.reversed,run.carry
    dump['series']=np.vstack(daily)
    target=work/(spec['key']+'.npz')
    # All audits above precede conversion to compact snapshots.
    np.savez_compressed(target,**{k:np.asarray(v,dtype='f8') for k,v in dump.items()})
    r.update(observations=observations,snapshots=digest(target))
    return r


def signature(work):
    paths=[HERE/name for name in ('PLAN.md','CLOCK.md','controls.py','patches.py','model.py','field.py')]
    paths.extend(work/f'{seed}-inputs.json' for seed in SEEDS)
    paths.extend(VALLEY/'evidence'/f'{seed}-inlet.json' for seed in SEEDS)
    paths.append(work/'controls.json')
    return {p.name:digest(p) for p in paths}


def main(work,resume=False):
    start=time.perf_counter()
    controls=json.loads((work/'controls.json').read_text())
    if (controls['build']!=BUILD or controls['driver']!=digest(HERE/'model.py') or
        controls['controller']!=digest(HERE/'controls.py') or BUILD not in (HERE/'CLOCK.md').read_text()):
        raise ValueError('unverified implementation')
    model=Model(work)
    data=inputs(work)
    matrix=designs(data)
    identity=signature(work)
    design=work/'matrix.json'
    if design.exists():
        prior=json.loads(design.read_text())
        if not resume or prior['sources']!=identity or prior['cases']!=matrix:
            raise ValueError('existing or different field matrix')
    emit(design,dict(sources=identity,build=BUILD,cases=matrix))
    complete=[]
    budget=0.
    for spec in matrix:
        key=spec['key']
        output=work/(key+'.json')
        item=data[spec['seed'],spec['label'],spec['radius']]
        before=time.perf_counter()
        usage=sum(p.stat().st_size for p in work.iterdir() if p.is_file())
        if usage>420_000_000 or budget>9600.:
            complete.append(dict(key=key,status='resource limit'))
            continue
        if output.is_file():
            result=json.loads(output.read_text())
            if result.get('snapshots') and result['snapshots']!=digest(work/(key+'.npz')):
                raise ArithmeticError('snapshot changed')
        else:
            if spec['day'] is not None and not item['registered']:
                result=dict(spec,status=item['inlet']['reason'])
            else:
                try:
                    result=integrate(model,work,item,spec,controls['floor'])
                    result['status']='integrated'
                except (ArithmeticError,ValueError,AssertionError) as error:
                    result=dict(spec,status='failed',reason=str(error))
                    print(key,'failed',repr(error),flush=True)
            emit(output,result)
        budget+=time.perf_counter()-before
        complete.append(dict(key=key,status=result['status'],report=digest(output),
                             snapshots=result.get('snapshots')))
        emit(work/'progress.json',dict(matrix=digest(design),cases=complete))
        print(len(complete),key,result['status'],'seconds',round(time.perf_counter()-before,2),
              'elapsed',round(time.perf_counter()-start,2),'KB',usage//1000,'KiB',
              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    emit(work/'manifest.json',dict(matrix=digest(design),cases=complete))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=DEFAULT)
    parser.add_argument('--resume',action='store_true')
    opts=parser.parse_args()
    main(opts.work,opts.resume)
