"""Analytical geometry, pressure, front, source and discharge controls."""
from pathlib import Path
import argparse
import resource
import numpy as np
from model import Model,N,T,E,G,REAL,HERE,EVIDENCE,emit,table,domain,grid,initial,signature
from measure import combined


def reference(z,h,area):
    a,b,c=sorted(z)
    if h<=a:
        return 0.,0.
    if h>=c:
        return area,area*(h-(a+b+c)/3.)
    if h<=b:
        w=area*(h-a)**2/((b-a)*(c-a))
        return w,w*(h-a)/3.
    dry=area*(c-h)**2/((c-a)*(c-b))
    return area-dry,area*(h-(a+b+c)/3.)+dry*(c-h)/3.


def triangles(app):
    rng=np.random.default_rng(281115)
    result=[]
    for i in range(200):
        xyz=np.array([[0.,0.,0.],[1.6,.2,0.],[.5,2.1,0.]])
        xyz[:,2]=rng.uniform(-2.,2.,3)
        if i%5==0:
            xyz[0,2]=xyz[2,2]
        head=rng.uniform(-2.,2.)
        m=domain(xyz,np.array([[0,1,2]]))
        h=np.maximum(head-xyz[:,2],0.)
        r=app.run(m,[0.,.1],initial(m,h))
        a,v=reference(xyz[:,2],head,m.area[0])
        row=dict(id=i,head=head,wet=a,volume=v,wet_error=r.tri[0,0,T.AreaWet]-a,
                 volume_error=r.tri[0,0,T.Stored]-v,depth_error=abs(r.node[1,:,N.Depth]-h).max(),
                 speed=r.budgets[1]['PeakSpeed'])
        for j,x in enumerate(xyz[:,2]):
            row['z'+str(j)]=x
        result.append(row)
    return result


def lake(m,H):
    return initial(m,np.maximum(H-m.x[:,2],0.))


def still(app):
    records=[]
    for tag in ('dry','uniform','shore','irregular','ridge','wall','drowned','spill','release'):
        if tag=='shore':
            m=domain(np.array([[0.,0.,0.],[2.,0.,1.],[2.,2.,1.],[0.,2.,0.]]),
                     np.array([[0,1,2],[0,2,3]]))
            water=lake(m,.4)
        elif tag=='irregular':
            m=grid(12,10,8.,7.,lambda x,y:.16*x+.22*np.cos(y),True)
            water=lake(m,.74)
        elif tag=='ridge':
            m=grid(12,8,12.,8.,lambda x,y:np.maximum(0.,1.8-.6*abs(x-6.)))
            water=lake(m,np.where(m.x[:,0]<6.,.43,.87))
        else:
            m=grid(12,8,12.,8.)
            x=m.x[:,0]
            water=initial(m,0. if tag=='dry' else .5)
            if tag in ('wall','drowned','spill'):
                wall=((x[m.conn[:,0]]<6.)!=(x[m.conn[:,1]]<6.))
                m.sill[wall]=.5
                left,right={'wall':(.4,0.),'drowned':(.7,.7),'spill':(.6,0.)}[tag]
                water=initial(m,np.where(x<6.,left,right))
            elif tag=='release':
                water=initial(m,np.where((x>3.)&(x<8.),.9,.11))
        row=dict(key=tag,rest=int(tag not in ('spill','release')))
        try:
            r=app.run(m,[.05,.5,2.],water)
            stats=combined(r)
            z=r.node[-1,:,N.Depth]
            stats.update(change=abs(z-water[:,0]).max(),status='integrated')
            row.update(stats)
        except (ArithmeticError,AssertionError) as problem:
            row.update(status='failed',reason=str(problem))
        records.append(row)
    return records


def rotate(app):
    m=grid(11,8,8.,5.,lambda x,y:.3*np.sin(.5*x)+.05*y,True)
    water=initial(m,np.where(m.x[:,0]<4.,.7,.1))
    base=app.run(m,[.5],water)
    out=[]
    for case in ('angle','reverse'):
        theta=.73 if case=='angle' else 0.
        rot=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
        xyz=m.x.copy()
        xyz[:,:2]=xyz[:,:2]@rot.T
        perm=np.arange(len(xyz))
        t=m.t.copy()
        if case=='reverse':
            perm=perm[::-1]
            t=perm[t[::-1]]
        q=domain(xyz[perm],t)
        r=app.run(q,[.5],water[perm])
        delta=base.node[0,:,N.Depth]-r.node[0,perm,N.Depth]
        d=base.node[0,:,N.Ux:N.Uy+1]@rot.T-r.node[0,perm,N.Ux:N.Uy+1]
        lookup={tuple(sorted(ab)):k for k,ab in enumerate(m.conn[:,:2])}
        ids=[lookup[tuple(sorted(perm[ab]))] for ab in q.conn[:,:2]]
        sign=np.where(m.conn[ids,0]==perm[q.conn[:,0]],1.,-1.)
        area=base.edge[0,ids,E.Section]-r.edge[0,:,E.Section]
        flux=base.edge[0,ids,E.FluxNow]*sign-r.edge[0,:,E.FluxNow]
        out.append(dict(key=case,depth=abs(delta).max(),velocity=abs(d).max(),
                        section=abs(area).max(),flux=abs(flux).max()))
    return out


def gates(app,floor):
    m=grid(6,2,12.,4.,lambda x,y:.45+.075*y-.05*x)
    ends=m.x[m.conn[:,:2],0]
    m.bc[(ends==0.).all(1)]=3
    m.bc[(ends==12.).all(1)]=1
    rows=[]
    for tag,rate,head in [('free',50.,1.1),('limited',.15,1.1),('blocked',.15,.45),
                          ('partial',50.,.62)]:
        for dt in (.05,.025):
            row=dict(key=tag,dt=dt,rate=rate,head=head)
            x=max(0.,head-.45)
            y=max(0.,head-.75)
            maximum=np.sqrt(8.*G/27.)*.4/.075*(x**2.5-y**2.5)
            row['capacity']=maximum
            try:
                r=app.run(m,[dt,1.,6.,12.],rate=rate,head=head,stop=6.,dt=dt,fraction=8.*dt)
                row.update(combined(r,floor))
                row.update(status='integrated',first=r.budgets[0]['Admitted']/dt,
                           early=r.budgets[1]['Exported'],left=r.budgets[2]['FinalV'])
            except (ArithmeticError,AssertionError) as problem:
                row.update(status='failed',reason=str(problem))
            rows.append(row)
    return rows


def dam(app,floor):
    rows=[]
    for dx in (.5,.25,.125,.0625):
        m=grid(round(20./dx),round(4./dx),20.,4.)
        x=m.x[:,0]-10.
        init=initial(m,np.where(x<0.,1.,np.where(x==0.,.5,0.)))
        c=np.sqrt(G)
        v=x/.6
        h=np.where(v<=-c,1.,np.where(v<2.*c,(2.*c-v)**2/(9.*G),0.))
        u=np.where((v>-c)&(v<2.*c),2.*(c+v)/3.,0.)
        w=m.surface/m.surface.sum()
        for dt in (.05,.025):
            row=dict(dx=dx,dt=dt,triangles=len(m.t))
            try:
                r=app.run(m,[.6],init,dt=dt,fraction=8.*dt,n=0.)
                a=r.node[0]
                q=a[:,N.Depth]*a[:,N.Ux]
                depth=w@abs(a[:,N.Depth]-h)
                flux=w@abs(q-u*h)/c
                row.update(combined(r,floor))
                row.update(status='integrated',depth=depth,flux=flux,score=depth+flux,
                           cross=w@(a[:,N.Depth]*abs(a[:,N.Uy]))/c,
                           front=x[a[:,N.Depth]>1.e-3].max(),analytic=2.*c*.6)
            except (ArithmeticError,AssertionError) as problem:
                row.update(status='failed',reason=str(problem))
            rows.append(row)
            print('dam',dx,dt,row['status'],row.get('score',row.get('reason')),flush=True)
    return rows


def sheet(app,floor):
    rows=[]
    for dx in (4.,2.,1.,.5,.25,.125):
        for perturbed in (False,True):
            m=grid(round(32./dx),round(8./dx),32.,8.,lambda x,y:-.1*x,perturbed)
            ids=(m.x[:,0]>=8.)&(m.x[:,0]<=24.)&(m.x[:,1]>0.)&(m.x[:,1]<8.)
            w=m.surface[ids]/m.surface[ids].sum()
            for h in (.01,.05,.25):
                speed=h**(2./3.)*np.sqrt(.1)/.043
                start=initial(m,h,speed)
                for ratio in (.001,.0001,.00001):
                    dt=dx*ratio
                    for n in (.043,0.):
                        target=0. if n else G*.1
                        row=dict(dx=dx,perturbed=int(perturbed),depth=h,ratio=ratio,dt=dt,n=n,
                                 speed=speed,target=target)
                        try:
                            r=app.run(m,[dt],start,dt=dt,n=n)
                            a=r.node[0,ids]
                            u=(a[:,N.Ux]-speed)/dt
                            v=a[:,N.Uy]/dt
                            dh=(a[:,N.Depth]-h)/dt
                            b=r.budgets[0]
                            row.update(status='integrated',steps=b['Steps'],wet=b['InitialWet']/m.area.sum(),
                                       axial=w@abs(u-target)/(.1*G),signed=w@(u-target)/(.1*G),
                                       transverse=w@abs(v)/(.1*G),abs_dh=w@abs(dh),
                                       mass=b['MassError'],momentum=b['MomentumError'],
                                       defect=b['EnergyDefect'],primal=b['PrimalMismatch'])
                        except (ArithmeticError,AssertionError) as problem:
                            row.update(status='failed',reason=str(problem))
                        rows.append(row)
            print('sheet',dx,perturbed,flush=True)
    return rows


def run(evidence):
    app=Model()
    report=dict(build=app.build,sources={n:signature(HERE/n) for n in
                ('PLAN.md','CONTROL.md','controls.py','measure.py','model.py')})
    controls=still(app)
    table(evidence/'closed.csv',controls)
    print([(r['key'],r['status'],r.get('reason','')) for r in controls],flush=True)
    complete=[r for r in controls if r['status']=='integrated']
    steady=[r for r in complete if r['rest']]
    floor={}
    for k in ('vertex','impulse','physical','physical_impulse'):
        subset=steady if k.startswith('physical') else complete
        floor[k]=max(r[k+'_max'] for r in subset)
    report.update(floor=floor,rotations=rotate(app))
    flat=grid(8,4,8.,4.)
    r=app.run(flat,[.01],initial(flat,.25,1.),n=0.)
    inner=(flat.x[:,0]>0)&(flat.x[:,0]<8)&(flat.x[:,1]>0)&(flat.x[:,1]<4)
    report['translation']=abs(r.node[0,inner,:3]-np.array([.25,1.,0.])).max()
    emit(evidence/'controls.json',report)
    table(evidence/'triangles.csv',triangles(app))
    for name,f in [('gate',gates),('dam',dam),('sheet',sheet)]:
        table(evidence/(name+'.csv.gz'),f(app,floor))
        print(name,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    run(p.parse_args().evidence)
