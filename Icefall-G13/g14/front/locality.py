"""End stores, face supply and the changing division of each vertex's volume."""
import numpy as np
from build import N,T,E,REAL
from contact import reaches


def shares(m,r,j):
    """Recover geometric volumes from reach, depth and plan area only."""
    if j<0:
        return np.zeros((len(m.t),3),REAL),np.zeros(len(m.x),REAL)
    legs=reaches(m,r,j)
    f=np.zeros((3,3,len(m.t)),REAL)
    for i,a in enumerate(m.t.T):
        for k,b in enumerate(m.t.T):
            if i!=k:
                f[i,k]=[legs[p,q] for p,q in zip(a,b)]
    total=np.zeros(len(m.x),REAL)
    assigned=np.zeros((len(m.t),3),REAL)
    for i,a in enumerate(m.t.T):
        t=(i+1)%3
        k=(i+2)%3
        u=f[i,t]
        v=f[i,k]
        overlap=np.maximum(0.,u+f[t,i]-1.)
        other=np.maximum(0.,v+f[k,i]-1.)
        weight=(u*v+.5*(overlap*f[t,k]*(1.-v)+other*f[k,t]*(1.-u)))*m.area/3.
        assigned[:,i]=r.node[j,a,N.Depth]*weight
        np.add.at(total,a,assigned[:,i])
    np.testing.assert_allclose(assigned.sum(1),r.tri[j,:,T.Stored],atol=2.e-13,rtol=2.e-13)
    np.testing.assert_allclose(total,r.node[j,:,N.Volume],atol=1.e-13,rtol=2.e-12)
    denom=total[m.t]
    p=np.divide(assigned,denom,out=np.zeros_like(assigned),where=denom>0.)
    return p,total


def shift(m,r,j,previous,current):
    a,v=previous
    b,w=current
    src=v[m.t]
    dst=w[m.t]
    p=np.where(src>0.,a,b)
    q=np.where(dst>0.,b,a)
    motion=(.5*(src+dst)*(q-p)).sum(1)
    content=(.5*(p+q)*(dst-src)).sum(1)
    old=r.tri[j-1,:,T.Stored] if j else 0.
    np.testing.assert_allclose(content+motion,r.tri[j,:,T.Stored]-old,atol=1.e-12,rtol=2.e-12)
    np.testing.assert_allclose(motion.sum(),0.,atol=1.e-11)
    return motion


def inspect(m,r,j,book,floor,motion):
    a=r.tri[j]
    e=r.edge[j]
    old=r.tri[j-1] if j else np.zeros_like(a)
    left,right=m.conn[:,2:].T
    receive=np.zeros(len(m.t),REAL)
    send=np.zeros(len(m.t),REAL)
    forward=e[:,E.LeftToRight]
    reverse=e[:,E.RightToLeft]
    np.add.at(receive,left,reverse)
    np.add.at(send,left,forward)
    inner=right>=0
    np.add.at(receive,right[inner],forward[inner])
    np.add.at(send,right[inner],reverse[inner])
    funded=receive+old[:,T.Stored]
    residual=a[:,T.VolumeResidual]
    np.testing.assert_allclose(funded-send-a[:,T.Stored],residual,atol=1.e-12,rtol=2.e-12)
    tol=floor['physical']+.001*a[:,T.VolumeScale]
    book.update(absolute_motion=abs(motion).sum(),static_residual=abs(residual+motion).sum(),
                interior_gross=(forward[inner]+reverse[inner]).sum())
    for name,water in [('out',send),('store',a[:,T.Stored])]:
        deficit=water-funded
        index=int(deficit.argmax())
        book[name+'_excess']=np.maximum(deficit,0.).sum()
        book[name+'_short']=(deficit>tol).sum()
        book[name+'_deficit']=max(0.,deficit[index])
        book[name+'_index']=index
    details=[]
    for case in ('physical','physical_impulse','out','store'):
        k=book[case+('_id' if case.startswith('physical') else '_index')]
        sides=np.flatnonzero((left==k)|(right==k))
        assert len(sides)==3
        x,y,z=m.x[m.t[k]].mean(0)
        line=dict(key=book['key'],at=book['at'],test=case,triangle=k,x=x,y=y,z=z,area=m.area[k],
                  wet=a[k,T.AreaWet],prior=old[k,T.Stored],now=a[k,T.Stored],
                  got=receive[k],sent=send[k],motion=motion[k],residual=residual[k],scale=a[k,T.VolumeScale],
                  px=a[k,T.MomentumResidualX],py=a[k,T.MomentumResidualY],impulse_scale=a[k,T.MomentumScale],
                  slope_x=a[k,T.SlopeX],slope_y=a[k,T.SlopeY],drag_x=a[k,T.FrictionX],drag_y=a[k,T.FrictionY],
                  delta_x=a[k,T.MomX]-old[k,T.MomX],delta_y=a[k,T.MomY]-old[k,T.MomY])
        for s,i in enumerate(sides):
            side=1 if left[i]==k else -1
            term=dict(edge=i,perimeter=m.bc[i],admit=reverse[i] if side==1 else forward[i],
                      leave=forward[i] if side==1 else reverse[i],mx=-side*e[i,E.NormalX],
                      my=-side*e[i,E.NormalY],width=e[i,E.WetLength],section=e[i,E.Section])
            line.update({name+str(s):v for name,v in term.items()})
        details.append(line)
    return details
