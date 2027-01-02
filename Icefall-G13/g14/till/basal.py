"""Frozen-wedge diagnostics. No new hazard draw and no modified engine state."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import time
from stage_till import HERE,LAB

if not __debug__:
    raise RuntimeError('Run with checks enabled')
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np

ENDMEMBERS=('roof','lifting','head')
LOOSE=math.tan(math.radians(24.))


def closure(s,u):
    if not np.all(np.abs(s-u)<=1.e-8+1.e-10*np.maximum(np.abs(s),np.abs(u))):
        raise ArithmeticError(('balance',np.max(np.abs(s-u))))


def stress(d,area,angle,mu,cohesion_head,p,lam):
    """Force balance of the same virtual plane, in rock-unit-weight units."""
    a=math.cos(angle)
    gravity=float(area@d)*math.sin(angle)
    roughness=float((area*mu)@d)*a
    contact=float((area*mu)@p)*a
    cement=float(area@cohesion_head)/a
    supported=roughness+lam*contact+cement
    if not gravity>0:
        raise ArithmeticError('Downslope plane required')
    return dict(gravity_m3=gravity,friction_m3=roughness,
            total_support_m3=contact,cohesion_m3=cement,
            factor=supported/gravity,normal_fraction=lam,
            critical_normal_fraction=(gravity-roughness-cement)/contact if contact else None)


def plane(f,event):
    """Use the whole recorded rupture footprint, oriented downslope to its toe."""
    toe=int(event['toe'])
    i=np.flatnonzero(f['cut']>0.)
    x=f['xy'][i]-f['xy'][toe]
    d=f['cut'][i]
    area=f['area'][i]
    w=d*area
    centre=x.T@w/w.sum()
    if np.linalg.norm(centre)==0.:
        raise ValueError('Wedge has no measurable downslope direction')
    along=centre/np.linalg.norm(centre)
    distance=x@along
    rupture=f['before'][i]-d-f['before'][toe]
    gradient=float((w*distance)@rupture/((w*distance)@distance))
    angle=math.atan(gradient)
    rms=math.sqrt(float(w@(rupture-distance*gradient)**2/w.sum()))
    # Expose the direction modifier on friction. Use both the handbook
    # strength and the shallow-depth estimate, as independent sensitivities.
    a=-along@np.array([event['fx'],event['fy']])
    mu=f['tanphi'][i]*(1.-.20*max(0.,a)+.24*max(0.,-a))
    ch=f['cohesion'][i]/event['rhog']
    rise=-np.expm1(-d/event['hdeep'])
    p=f['pressure'][i]
    checks=[]
    if angle<=0.:
        return dict(status='failure surface does not rise from toe',angle_deg=math.degrees(angle),
                    rms_m=rms,checks=[])
    for material,m,c in (
            ('intact',mu,ch),
            ('shallow',mu*(event['fnear']+(1.-event['fnear'])*rise),
                       ch*(event['cnear']+(1.-event['cnear'])*rise)),
            ('loose',np.full_like(mu,LOOSE),np.zeros_like(ch))):
        for lam in (0.,.5,1.):
            row=stress(d,area,angle,m,c,p,lam)
            row.update(material=material)
            checks.append(row)
    return dict(angle_deg=math.degrees(angle),rms_m=rms,centre_distance_m=float(np.linalg.norm(centre)),
                footprint_m2=float(area.sum()),above_toe_m=float(w@rupture/w.sum()),
                weighted_pressure_head_m=float(w@p/w.sum()),checks=checks)


def transfer(delta,donor,A,B,L,mu,normal):
    """Maximum volume obeying the post-motion Coulomb inequality."""
    excess=delta-L*mu
    normal_head=L*mu*normal
    remainder=donor*excess-normal_head
    if excess<=0. or remainder<=0.:
        return 0.
    inv=1./A+1./B
    b=excess/A+inv*donor
    discr=(excess/A-inv*donor)**2+4.*inv*normal_head/A
    return min(A*donor,2.*remainder/(b+math.sqrt(discr)))


def pose(f,mode='roof',lam=1.,mu=LOOSE,reverse=False,rtol=.001):
    """Settle only the recorded failed mass, entirely by adjacent transfers."""
    if mode not in ENDMEMBERS or not 0.<=lam<=1. or mu<=0.:
        raise ValueError((mode,lam,mu))
    A=f['area']
    h=f['H']
    p=f['pressure']
    old=f['before']
    d=f['cut']
    bed=old-d
    new=d.copy()
    incoming=np.zeros_like(new)
    outgoing=np.zeros_like(new)
    profile=[]
    active=set(map(int,np.flatnonzero(d)))
    total=raised=length=loss=gain=geowork=liftwork=friction=0.
    operations=0
    closure(np.maximum(old-bed,0.)*A,new*A)
    for sweep in range(8192):
        changed=0
        block=sorted(active,key=lambda i:(bed[i]+new[i]+p[i],i),reverse=not reverse)
        for i in block:
            if new[i]<=0.:
                continue
            best=0.
            for k in range(f['p'][i],f['p'][i+1]):
                j=int(f['nb'][k])
                if mode=='roof' and h[j]>0. and new[j]>=d[j]:
                    continue
                dx=f['length'][k]
                down=bed[i]+new[i]-bed[j]-new[j]
                over=down+p[i]-p[j]
                need=mu*dx*(1.+lam*p[i]/new[i])
                if over<=need+rtol or (over-need)/dx<=best:
                    continue
                if mode!='head' and down<=rtol:
                    continue
                q=transfer(over,new[i],A[i],A[j],dx,mu,lam*p[i])
                if mode!='head':
                    q=min(q,down/(1./A[i]+1./A[j]))
                if mode=='roof' and h[j]>0.:
                    q=min(q,(d[j]-new[j])*A[j])
                if q<=0.:
                    continue
                best=(over-need)/dx
                choice=(j,q,dx,down,over,need)
            if best==0.:
                continue
            j,v,dx,down,over,need=choice
            denom=1./A[i]+1./A[j]
            avail=new[i]*A[i]
            new[i]=0. if v>=avail else new[i]-v/A[i]
            if mode=='roof' and h[j]>0. and v>=(d[j]-new[j])*A[j]:
                new[j]=d[j]
            else:
                new[j]+=v/A[j]
            if mode=='roof' and h[j]>0. and new[j]>d[j]:
                # Saturation at the exact old interface, allowing roundoff only.
                assert new[j]-d[j]<=1.e-12
                new[j]=d[j]
            assert new[i]>=0. and v<=avail
            if not (over-v*denom+1.e-9>=need):
                raise ArithmeticError(('friction',over,v,denom,need))
            if lam*p[i]>0.:
                assert new[i]>0.
                assert (over-v*denom+1.e-9)*new[i]>=mu*dx*(new[i]+lam*p[i])-1.e-10
            drop=v*(down-.5*denom*v)
            lift=v*(p[i]-p[j])
            remaining=drop+lift
            if remaining<=0.:
                raise ArithmeticError(('unfunded work',remaining))
            if drop<0.:
                assert mode=='head'
                raised+=v
                gain-=drop
            friction+=v*need
            geowork+=drop
            liftwork+=lift
            loss+=remaining
            length+=v*dx
            outgoing[i]+=v
            incoming[j]+=v
            total+=v
            operations+=1
            changed+=1
            active.add(j)
        if not changed:
            break
    else:
        raise ArithmeticError('Unresolved wedge')
    source=d*A+incoming
    used=new*A+outgoing
    closure(source,used)
    closure(A@new,A@d)
    delta=new-d
    initial=float((A*d)@(bed+.5*d+p))
    final=float((A*new)@(bed+.5*new+p))
    err=initial-final-loss
    if abs(err)>1.e-5+1.e-10*(abs(initial)+abs(final)+loss):
        raise ArithmeticError(('energy',err,loss))
    assert mode!='roof' or not np.any((delta>0.)&(h>0.))
    assert gain==0. or mode=='head'
    assert loss>=friction-1.e-8
    assert abs(loss-geowork-liftwork)<1.e-5+1.e-10*loss
    i=np.asarray(sorted(active),dtype=int)
    rise=delta[i]*(h[i]>0.)
    end=float(A@d)
    for k in sorted(set(map(int,(delta.argmax(),delta.argmin(),d.argmax(),new.argmax())))):
        profile.append(dict(node=k,area_m2=A[k],H_m=h[k],before_m=d[k],
              inbound_m3=incoming[k],outbound_m3=outgoing[k],after_m=new[k]))
    return new,dict(mode=mode,normal_fraction=lam,mu=mu,reverse=reverse,
        input_m3=end,terminal_m3=float(A@new),terminal_under_ice_m3=float(A[h>0.]@new[h>0.]),
        failed_sites=int(np.count_nonzero(d)),involved=len(i),operations=operations,sweeps=sweep,
        traffic_m3=total,mean_path_m=length/end,new_footprint_m3=float(A[d==0.]@new[d==0.]),
        net_moved_m3=float(A@np.maximum(delta,0.)),
        cover_raised_m3=float(A[i]@np.maximum(rise,0.)),peak_lift_m=float(max(0.,rise.max())),
        peak_retreat_m=float(max(0.,-rise.min())),peak_material_m=float(new.max()),
        geometric_uphill_traffic_m3=raised,geometric_uphill_gain_m4=gain,
        rock_loss_m4=geowork,cover_loss_m4=liftwork,total_loss_m4=loss,
        min_friction_cost_m4=friction,energy_error_m4=err,
        max_node_error_m3=float(abs(source-used).max()),nodes=profile)


def compare(f,a,b):
    return dict(absolute_m3=float(f['area']@abs(a-b)),peak_m=float(abs(a-b).max()))


def analyse(base,seed,variant,label):
    history=json.loads((base/f'ledger-{seed}-{variant}.json').read_text())
    assert history['matched'] and history['shadow_equal']==6
    target=base/f'basal-{seed}-{variant}-{label}.json'
    if target.exists():
        raise FileExistsError(target)
    f={}
    with np.load(base/f'ledger-{seed}-{variant}.npz') as g:
        for k in ('area','H','p','nb','length','xy'):
            f[k]=g[k]
    if not history.get('frozen'):
        target.write_text(json.dumps(dict(seed=seed,variant=variant,
                    status='no cut wedge observed'))+'\n')
        return
    with np.load(base/f'wedge-{seed}-{variant}.npz') as g:
        for k in g.files:
            f[k]=g[k]
    a=f['area']
    f['pressure']=.34*f['H']+f['embedded']+f['cover']+f['previous']/a
    rows=[]
    event=history['frozen']
    d=f['cut']
    source=np.flatnonzero(d>0.)
    closure(a@d,event['volume_m3'])
    centres=f['before'][source]-.5*d[source]
    local_area=a[source]
    centre=float((local_area*d[source])@centres/(a@d))
    max_alt=float(f['before'][source].max())
    toe=int(event['toe'])
    at_toe=dict(node=toe,source_centre_m=centre,source_high_m=max_alt,area_m2=a[toe],
                bed_m=f['before'][toe],ice_m=f['H'][toe])
    if event['toe_H_m']>5.:
        actual=next(v for v in history['events'] if v['event']==event['event'])
        closure(actual['fall_m3'],actual['inbound_m3'])
        closure(actual['fall_m3'],event['volume_m3'])
        assert abs(actual['source_mean_m']-centre)<1.e-8
        depth=(a@d)/a[toe]
        place=f['before'][toe]+f['H'][toe]+f['cover'][toe]+f['embedded'][toe]+f['previous'][toe]/a[toe]
        at_toe.update(implied_height_m=depth,implied_centre_m=place+.5*depth,
                     implied_work_deficit_m4=float((place+.5*depth-centre)*(a@d)),
                     direct_to_toe=True)
    same=hashlib.sha256()
    for x in [source,d[source],f['before'][source],f['H'][source],local_area]:
        same.update(x.tobytes())
    out=dict(seed=seed,variant=variant,source_sha256=history['state_sha256'],
            event=event,at_toe=at_toe,cut_sha256=same.hexdigest(),plane=plane(f,event),rows=rows)
    print('Plane',seed,variant,event['event'],at_toe,flush=True)
    for mat,mu in [('loose',LOOSE),('scree',.68)]:
        for mode in ENDMEMBERS:
            for lam in (0.,.5,1.):
                first=None
                for reverse in (False,True):
                    start=time.process_time()
                    x,r=pose(f,mode=mode,lam=lam,mu=mu,reverse=reverse)
                    r['material']=mat
                    r['cpu_s']=time.process_time()-start
                    if first is not None:
                        r['order_delta']=compare(f,first,x)
                    else:
                        first=x
                    print(mat,mode,lam,reverse,round(r['net_moved_m3']),round(r['peak_lift_m'],2),
                          round(r['geometric_uphill_traffic_m3']),round(r['cpu_s'],2),flush=True)
                    rows.append(r)
                    target.write_text(json.dumps(out,allow_nan=False)+'\n')
    out['complete']=True
    target.write_text(json.dumps(out,allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('--seed',type=int,default=321492)
    p.add_argument('--variants',choices=['stock','moving'],nargs='+',default=['stock','moving'])
    p.add_argument('--label',default='primary')
    opt=p.parse_args()
    assert opt.build.replace('-','').isalnum() and opt.label.isalnum()
    for variant in opt.variants:
        analyse(LAB/opt.build,opt.seed,variant,opt.label)
