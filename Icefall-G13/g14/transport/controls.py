"""Manufactured geometry, flow, transport and clock tests before field deployment."""
from types import SimpleNamespace as NS
from pathlib import Path
import argparse
import json
import resource
import time
import numpy as np
from model import (Model,BUILD,SOURCES,S,C,F,B,G,REAL,RHO,layout,audit,residuals,division,
                   DEFAULT,HERE,connections,digest)


def native(obj):
    if isinstance(obj,np.ndarray):
        return native(obj.tolist())
    if isinstance(obj,np.floating):
        return float(obj)
    if isinstance(obj,np.generic):
        return obj.item()
    if isinstance(obj,(tuple,list)):
        return [native(x) for x in obj]
    if isinstance(obj,dict):
        return {str(k):native(v) for k,v in obj.items()}
    return obj


def emit(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(native(obj),allow_nan=False,indent=1)+'\n')
    temp.replace(path)


def grid(nx,ny,width=20.,breadth=2.,irregular=False,periodic=False,solid=1.,
         angle=0.,left=2,right=2,height=None):
    xx,yy=np.meshgrid(np.linspace(-.5,.5,nx+1)*width,np.linspace(-.5,.5,ny+1)*breadth)
    xy=np.c_[xx.ravel(),yy.ravel()]
    if irregular:
        inside=(abs(xy[:,0])<.5*width)&(abs(xy[:,1])<.5*breadth)
        xy[inside]+=np.random.default_rng(1028).uniform(-.22,.22,(inside.sum(),2))*[width/nx,breadth/ny]
    z=np.zeros(len(xy)) if height is None else height(*xy.T)
    u=np.arange(len(xy)).reshape(xx.shape)[:-1,:-1].ravel()
    v,w,j=u+1,u+1+nx,u+2+nx
    t=np.stack([u,v,j,u,j,w],1).reshape(-1,3).astype('i4')
    conn=connections(t)
    mid=xy[conn[:,2:]].mean(1)
    bc=np.where(conn[:,1]<0,2,0).astype('i4')
    lo=mid[:,0]==-.5*width
    hi=mid[:,0]==.5*width
    if periodic:
        other=conn[:,2:].copy()
        a,b=[np.flatnonzero(mask)[mid[mask,1].argsort()] for mask in (lo,hi)]
        conn[a,1]=conn[b,0]
        other[a]=conn[b,3:1:-1]
        bc[a]=0
        conn,other,bc=conn[~hi],other[~hi],bc[~hi]
    else:
        bc[lo]=left;bc[hi]=right
        other=conn[:,2:].copy()
    rot=np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
    x=np.c_[xy@rot,z,np.broadcast_to(solid,z.shape)]
    return layout(NS(x=x,t=t,conn=conn,bc=bc,periodic=other,xy=xy,rot=rot))


def load(init,velocity=(0.,0.),concentration=(0.,0.)):
    init[:,S.Sand:S.Granule+1]=init[:,S.V,None]*concentration
    mass=init[:,S.V]+RHO*(init[:,S.Sand]+init[:,S.Granule])
    init[:,S.Mx:S.My+1]=mass[:,None]*velocity
    return init


def test_wave(model,nx=20,dt=.02,elapsed=1.,right=0.,periodic=False,angle=0.,reverse=False):
    m=grid(nx,max(1,nx//10),periodic=periodic,angle=angle)
    x=m.xy[m.t,0].mean(1)
    init=model.at_rest(m,np.where(x<0.,1.,right))
    load(init,np.array([.7,0.])@m.rot if periodic else [0.,0.])
    out=model.interval(m,init,elapsed,dt,rough=0.,efficiency=0.,reverse=reverse)
    return m,init,out


def reference_column(A,z,H):
    """Clip a reference triangle and integrate affine shapes over its wet part."""
    poly=[]
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=np.eye(3)[[i,j]]
        if z[i]<H:
            poly.append(a)
        if (z[i]<H)!=(z[j]<H):
            poly.append(a+(b-a)*((H-z[i])/(z[j]-z[i])))
    out=np.zeros(7)
    out[3]=max(H,min(z))
    for k in range(2,len(poly)):
        part=np.array([poly[0],poly[k-1],poly[k]])
        w=A*np.linalg.det(part)
        d=H-part@z
        out[0]+=w*d.mean()
        out[1]+=w
        out[2]+=w*(d.sum()**2+d@d)/24.
        out[4:]+=w*part.mean(0)
    if out[1]>0:
        out[4:]/=out[1]
    return out


QUAD=np.polynomial.legendre.leggauss(96)


def reference_face(a,b,c,d,length,E,L):
    corners=[0.,1.]
    for z,w in [(a,b),(c,d)]:
        for target in [E,L,3.*L-2.*E]:
            if min(z,w)<target<max(z,w):
                corners.append((target-z)/(w-z))
    if (a-c)*(b-d)<0.:
        corners.append((a-c)/(a-c+d-b))
    out=np.zeros(8)
    corners=sorted(corners)
    for start,end in zip(corners,corners[1:]):
        # Square the ordinate at a zero-depth endpoint to integrate e^(3/2).
        t=.5*(1.+QUAD[0])
        if (a+(b-a)*end)>=E>=(a+(b-a)*start):
            x=end-(end-start)*t*t
        else:
            x=start+(end-start)*t*t
        w=QUAD[1]*t*(end-start)*length
        z=a+x*(b-a)
        crest=np.maximum(z,c+x*(d-c))
        depth=np.maximum(E-crest,0.)
        out[:3]+=[w@depth,.5*G*w@(depth**2),w@(depth>0.)]
        for y in (start,end):
            out[3]=max(out[3],E-max(a+y*(b-a),c+y*(d-c)))
        if E>L:
            e=np.maximum(E-z,0.)
            tail=np.maximum(L-z,0.)
            h=np.maximum(tail,2.*e/3.)
            v=np.sqrt(2.*G*(e-h))
            q=h*v
            out[4:]+=[w@q,w@(q*v+.5*G*(h*h-tail*tail)),w@(x*q),w@(e>0.)]
    return out


def geometry_controls(model):
    rng=np.random.default_rng(981)
    z=rng.uniform(-1.,3.,(330,3))
    z[:40,1]=z[:40,0]
    z[:20,2]=z[:20,0]
    h=rng.uniform(-1.2,4.,len(z))
    h[:8]=z[:8,0]
    A=rng.uniform(.1,100.,len(z))
    columns=model.geometry(np.c_[A,z,h])
    independent=np.stack([reference_column(a,p,H) for a,p,H in zip(A,z,h)])
    np.testing.assert_allclose(columns,independent,rtol=1.e-10,atol=2.e-12)
    edges=rng.uniform(-1.,3.,(270,7))
    edges[:60,0]=edges[:60,1]
    edges[60:90,2:4]=edges[60:90,:2]
    edges[:,4]=rng.uniform(.1,20.,len(edges))
    edges[:30,5]=edges[:30,0]+1.
    edges[:30,6]=edges[:30,0]+2./3.
    face=model.geometry(edges,True)
    reference=np.stack([reference_face(*row) for row in edges])
    np.testing.assert_allclose(face[:,:8],reference,rtol=2.e-10,atol=2.e-11)
    available=2.*G*(edges[:,5]-edges[:,6])*face[:,4]**2
    assert (face[:,5]**2<=available+2.e-10).all()
    assert (face[:,6]>=-1.e-13).all() and (face[:,6]<=face[:,4]+1.e-13).all()
    return dict(triangles=len(z),faces=len(face),column_abs=abs(columns-independent).max(0),
                face_abs=abs(face[:,:8]-reference).max(0),impulse_gap=max(face[:,5]**2-available))


def certified(m,run,closed=False):
    """Capture absolute residuals even where relative errors are tiny."""
    check=audit(m,run)
    b=run.book
    if closed and np.any(check['input']+check['output']):
        raise ValueError('external transfer in closed control')
    for key in ('hydraulic_error','material_error'):
        if abs(check[key])>1.e-8*max(1.,check['energy_scale']):
            raise ValueError('failed energy identity')
    if abs(check['supply_error'])>1.e-10*max(1.,b['Issued']):
        raise ValueError('supply mismatch')
    if (b['MinCover']<0. or b['MinSlack']<-1.e-9 or b['MinHydro']<-1.e-9 or
        b['MaxPower']>1.e-9 or b['CeilingDefeat']>1.e-10):
        raise ValueError('failed pressure or work inequality')
    if (run.state[:,:3]<0.).any() or (run.edge[:,:6]<0.).any():
        raise ValueError('negative moving stock')
    return {k:check[k] for k in ('cell_error','patch_error','hydraulic_error',
            'material_error','balance','supply_error')}, {k:b[k] for k in
            ('Exchanges','BlockFaces','BlockRetry','Residual','Unresolved',
             'ResidualDry','Stalled','TinyWater','MaximumC','MaximumSpeed','MinHydro',
             'MinSlack','MaxPower','MinCover','PeakIncrease','ArriveWork','DragWork','LiftCost')
             if b[k]!=0.}


def debris(model):
    rows=[]
    for kind in ('settling','resuspend','limited','bare','constant'):
        m=grid(5,2,periodic=True,solid=1.e-9 if kind=='limited' else 0.)
        C0=[.002,.001]
        start=model.at_rest(m,.3)
        if kind in ('settling','resuspend'):
            load(start,concentration=C0)
            run=model.interval(m,start,3.,.1)
            D=np.array([.0002,.002])
            rg=(RHO-1.)*G
            w=rg*D*D/(18.e-6+np.sqrt(.75*rg*D**3))
            target=start[:,1:3]*np.exp(-3.*w/.3)
            np.testing.assert_allclose(run.state[:,1:3],target,atol=2.e-13)
            z=run.state[:,S.B0:].sum(1)/m.area
            np.testing.assert_allclose(z,(start[:,1:3]-target).sum(1)/m.area,atol=2.e-13)
            if kind=='resuspend':
                loaded=run.state.copy()
                loaded[:,S.Mx]=4.*(loaded[:,S.V]+RHO*loaded[:,1:3].sum(1))
                run=model.interval(m,loaded,.1,.025)
                assert (run.col[:,C.SandOut:C.GranuleOut+1].sum(0)>0.).all()
        elif kind=='constant':
            m=grid(10,2,periodic=True,irregular=True,solid=0.)
            wet=m.xy[m.t,0].mean(1)<0.
            load0=load(model.at_rest(m,np.where(wet,.8,.1)),concentration=C0)
            run=model.interval(m,load0,1.,.01,efficiency=0.,fall=0.)
            np.testing.assert_allclose(run.state[:,1:3],run.state[:,S.V,None]*C0,
                                       atol=1.e-16,rtol=2.e-12)
        else:
            load(start,[6.,0.])
            run=model.interval(m,start,.025,.025,fall=0.)
            if kind=='bare':
                assert not run.state[:,1:3].any()
            else:
                np.testing.assert_allclose(run.state[:,1:3].sum(0),m.area.sum()*5.e-10,
                                           atol=1.e-20,rtol=1.e-10)
        check,counters=certified(m,run,True)
        rows.append(dict(name=kind,check=check,counters=counters,
                         uptake=run.col[:,C.SandOut:C.GranuleOut+1].sum(0),
                         settled=run.col[:,C.SandIn:C.GranuleIn+1].sum(0),
                         suspended=run.state[:,1:3].sum(0)))
    return rows


def balance_controls(model):
    cases=[]
    for scale in [1.,3.]:
        slope=lambda x,y:(.15*x+.65*y+.3*np.cos(.6*x))*scale
        m=grid(8,4,width=20.*scale,breadth=8.*scale,
               irregular=True,solid=2.,height=slope)
        H=scale*.4
        for stepped in [False,True]:
            init=model.at_rest(m,H)
            if stepped:
                z=m.x[m.t,2].copy()
                increase=np.random.default_rng(813).uniform(0.,.2,z.shape)*scale
                init[:,S.B0:S.B2+1]=m.area[:,None]*increase/3.
                init[:,S.V]=model.geometry(np.c_[m.area,z+increase,np.full(len(z),H)])[:,0]
            run=model.interval(m,init,1.,.025)
            error=abs(run.state-init).max(0)
            np.testing.assert_allclose(run.state,init,atol=1.e-9)
            check,counters=certified(m,run,True)
            cases.append(dict(name='stepped' if stepped else 'lake',scale=scale,
                              change=error,check=check,counters=counters))
        init=load(model.at_rest(m,H+2.*scale),[1.,-.2],[.0007,.0001])
        for duration in (1.,9.,20.,90.,240.):
            run=model.interval(m,init,duration,.1)
            check,counters=certified(m,run,True)
            cases.append(dict(name='closed',scale=scale,seconds=duration,
                              store=run.state[:,:3].sum(0),check=check,counters=counters))
            init=run.state
    return cases


def entry_controls(model):
    cases=[]
    m=grid(8,3,left=3,right=2)
    for kind,h,cap in (('blocked',0.,-.1),('backwater',.4,.4),('submerged',.4,.405),
                       ('free',0.,.9)):
        init=model.at_rest(m,h)
        run=model.interval(m,init,.5,.025,supply=1.,cap=cap,rough=0.,efficiency=0.)
        check,counters=certified(m,run)
        delivered=run.book['Admitted']
        if kind in ('blocked','backwater'):
            assert not delivered
        elif kind=='free':
            np.testing.assert_allclose(delivered,.5,atol=1.e-12)
        else:
            assert 0.<delivered<.5
        cases.append(dict(name=kind,check=check,counters=counters,delivered=delivered,
                          remainder=run.carry))
    m=grid(10,3,left=3,right=1,irregular=True,height=lambda x,y:1.-.2*x+.7*y)
    init=model.at_rest(m,-10.)
    for post in (True,False):
        for dt in (.1,.025):
            run=model.interval(m,init,5.,dt,supply=.5,cap=4.,post=post)
            check,counters=certified(m,run)
            cases.append(dict(name='sloping',post=post,dt=dt,check=check,counters=counters,
                              uptake=run.col[:,C.SandOut:C.GranuleOut+1].sum(0),
                              solid=run.state[:,1:3].sum(0),thick=run.book['WaterThick'],
                              volume_time=run.book['VolumeTime']))
            if not post:
                end=model.interval(m,run.state,60.,dt)
                check,counters=certified(m,end)
                cases.append(dict(name='dryout',post=post,dt=dt,check=check,counters=counters,
                                  retained=end.state[:,:3].sum(0)))
    return cases


def exact_release(m,t):
    # Triangle x density on these rectangular splits is linear in x.
    # Integrate the full Ritter water and longitudinal momentum polynomials.
    x=m.xy[m.t,0]
    left=x.min(1);right=x.max(1)
    twice=(x==left[:,None]).sum(1)==2
    c=np.sqrt(G)
    water=np.zeros(len(x));moment=np.zeros(len(x))
    xi,w=np.polynomial.legendre.leggauss(3)
    for low,high in ((-np.inf,-c*t),(-c*t,2.*c*t)):
        a=np.maximum(left,low)
        b=np.maximum(a,np.minimum(right,high))
        dx=(b-a)/(right-left)
        for q,v in zip(xi,w):
            X=.5*(a+b+(b-a)*q)
            h=np.where(X<=-c*t,1.,np.maximum(0.,2.-X/(c*t))**2/9.)
            u=np.where(X<=-c*t,0.,2.*(c+X/t)/3.)
            density=np.where(twice,right-X,X-left)/(right-left)
            water+=m.area*v*dx*density*h
            moment+=m.area*v*dx*density*h*u
    np.testing.assert_allclose(water.sum(),20.,atol=1.e-12)
    np.testing.assert_allclose(moment.sum(),G*t,atol=1.e-12)
    return water,moment


def wave_controls(model):
    rows=[]
    for n in (20,40,80):
        for factor in (1,2,4):
            dt=1./(n*factor)
            m,start,run=test_wave(model,n,dt)
            target_v,target_p=exact_release(m,1.)
            p=run.state[:,S.Mx]
            error=abs(run.state[:,0]-target_v).sum()/target_v.sum()
            p_error=abs(p-target_p).sum()/target_p.sum()
            sideways=abs(run.state[:,S.My]).sum()/target_p.sum()
            check,counters=certified(m,run,True)
            rows.append(dict(name='dry',dx=20./n,dt=dt,depth_error=error,
                        momentum_error=p_error,sideways=sideways,speed=run.book['MaximumSpeed'],
                        numerical_tail=run.state[target_v==0.,0].sum()/20.,
                        check=check,counters=counters))
    m,start,baseline=test_wave(model,20,.0125,right=.25)
    for angle,reverse in [(0.,False),(.513,False),(0.,True)]:
        ma,begin,run=test_wave(model,20,.0125,right=.25,angle=angle,reverse=reverse)
        check,counters=certified(ma,run,True)
        diff=run.state-baseline.state
        diff[:,S.Mx:S.My+1]=run.state[:,S.Mx:S.My+1]@ma.rot.T-baseline.state[:,S.Mx:S.My+1]
        err=abs(diff[:,:5]).sum(0)
        if angle:
            assert max(err)<1.e-9
        rows.append(dict(name='wet',angle=angle,reverse=reverse,
                         difference=err,check=check,counters=counters))
    m=grid(40,4,periodic=True)
    init=load(model.at_rest(m,1.),[.7,0.])
    for simultaneous in (False,True):
        run=model.interval(m,init,1.,.025,rough=0.,efficiency=0.,simultaneous=simultaneous)
        check,counters=certified(m,run,True)
        err=abs(run.state-init).max()
        if simultaneous:
            assert err<2.e-13
        rows.append(dict(name='current',simultaneous=simultaneous,peak_error=err,
                         energy_fraction=run.book['FinalK']/run.book['InitialK'],
                         check=check,counters=counters))
    return rows


def all_controls(work):
    start=time.perf_counter()
    model=Model(work)
    report=dict(build=BUILD,source=SOURCES,controller=digest(Path(__file__)),
                driver=digest(HERE/'model.py'),geometry=geometry_controls(model))
    print('geometry OK',flush=True)
    report['debris']=debris(model)
    print('debris OK',flush=True)
    report['closed']=balance_controls(model)
    print('balance OK',flush=True)
    report['inlet']=entry_controls(model)
    print('entry OK',flush=True)
    report['wave']=wave_controls(model)
    print('wave OK',flush=True)
    closed=report['closed']+report['debris']+report['wave']
    report['floor']={k:np.max(np.abs([r['check'][k] for r in closed]),axis=0)
                     for k in ['cell_error','patch_error','hydraulic_error','material_error']}
    emit(work/'controls.json',report)
    print('floor',native(report['floor']),flush=True)
    print('seconds',time.perf_counter()-start,'KiB',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=DEFAULT)
    all_controls(parser.parse_args().work)
