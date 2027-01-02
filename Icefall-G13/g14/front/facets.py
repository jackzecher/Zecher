"""A polygon subdivision independent of the kernel's pairwise cross moments."""
from argparse import ArgumentParser
from pathlib import Path
from math import fsum
import numpy as np
from build import Front,HERE,WORK,OUT,signature,emit,table

BASIS=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
ZERO=(0.,0.,0.)


def lerp(a,b,t):
    return tuple((1.-t)*x+t*y for x,y in zip(a,b))


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def orient(a,b,c):
    return (b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1])


def split(poly,values):
    """Split a convex polygon with an affine function positive to the left."""
    p=poly[-1]
    u=dot(p,values)
    inside=[]
    outside=[]
    for q in poly:
        v=dot(q,values)
        if (u<0.<v) or (v<0.<u):
            x=lerp(p,q,u/(u-v))
            inside.append(x)
            outside.append(x)
        if v>=0.:
            inside.append(q)
        if v<=0.:
            outside.append(q)
        p=q
        u=v
    return inside,outside


def roof(polygon,apex,high):
    """Each component is the positive part of a minimum of affine functions."""
    terms=[]
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        norm=orient(a,b,apex)
        if norm>0.:
            terms.append(tuple(high*orient(a,b,v)/norm for v in BASIS))
    return terms


def components(h,f):
    for i in range(3):
        j=(i+1)%3
        k=(i+2)%3
        if h[i]>0.:
            yield [tuple(h[i] if n==i else h[i]*(1.-1./f[i,n]) for n in range(3))]
        overlap=f[i,j]+f[j,i]-1.
        u=f[i,k]
        v=f[j,k]
        if overlap<=0. or u*v==1. or u+v==0.:
            continue
        a,b,c=BASIS[i],BASIS[j],BASIS[k]
        poly=[a,b,lerp(b,c,v),lerp(a,c,u)]
        # Intersection of both diagonals, independently of the C++ formula.
        s=orient(poly[1],poly[3],a)
        t=orient(poly[1],poly[3],poly[2])
        p=lerp(a,poly[2],s/(s-t))
        height=.5*overlap*(h[i]*p[i]+h[j]*p[j])
        if 0. in (u,v) or 1. in (u,v):
            p=tuple(fsum(t)/4. for t in zip(*poly))
        if u==1. or v==1.:
            # The polygon boundary has an extra collinear point. Keep the
            # same four-point apex above, but represent each plane once.
            poly=[a,b,c]
        if height>0.:
            yield roof(poly,p,height)


def subdivision(h,f):
    pieces=[(BASIS,ZERO)]
    for terms in components(h,f):
        added=[]
        for poly,level in pieces:
            for term in terms:
                poly,external=split(poly,term)
                if len(external)>=3:
                    added.append((external,level))
                if len(poly)<3:
                    break
            if len(poly)<3:
                continue
            for term in terms:
                active=poly
                for other in terms:
                    if other is not term:
                        active,_=split(active,tuple(x-y for x,y in zip(other,term)))
                        if len(active)<3:
                            break
                if len(active)>=3:
                    added.append((active,tuple(a+b for a,b in zip(level,term))))
        pieces=added
    return pieces


def integral(pieces,z):
    covered=water=work=total=0.
    for poly,h in pieces:
        for j in range(1,len(poly)-1):
            a,b,c=poly[0],poly[j],poly[j+1]
            area=orient(a,b,c)
            total+=area
            if h!=ZERO:
                covered+=area
                for x,y in ((a,b),(a,c),(b,c)):
                    m=lerp(x,y,.5)
                    depth=dot(h,m)
                    water+=area*depth/3.
                    work+=area*depth*(dot(z,m)+.5*depth)/3.
    return np.array([covered,work,water,total])


def reach(leg):
    f=np.zeros((3,3))
    for i in range(3):
        f[i,(i+1)%3],f[i,(i+2)%3]=leg[2*i:2*i+2]
    return f


def tests(trial):
    rng=np.random.default_rng(193556)
    records=[]
    for i in range(300):
        h=rng.uniform(.01,2.,3)
        z=rng.uniform(-2.,2.,3)
        fractions=rng.uniform(.05,.95,6)
        if i%3==1:
            fractions[rng.random(6)>.4]=1.
        if i%3==2:
            fractions[::2]=1.
        if i%4==0:
            h[2]=0.
            fractions[4:]=0.
        if i%12==0:
            h[1]=0.
            fractions[2:4]=0.
        records.append(np.r_[h,z,fractions])
    y=trial.geometry(records)
    output=[]
    for i,(raw,t) in enumerate(zip(records,y)):
        h,z=raw[:3],raw[3:6]
        f=reach(raw[6:])
        regions=subdivision(h,f)
        measure=integral(regions,z)
        delta=measure-np.array([t[0],t[1],sum(t[2:]),1.])
        output.append(dict(id=i,pieces=len(regions),active=sum(h>0.),covered=t[0],work=t[1],
                           water=sum(t[2:]),min_corner=min(t[2:]),area_error=delta[0],
                           potential_error=delta[1],storage_error=delta[2],partition_error=delta[3]))
    return output


def run(evidence,work):
    trial=Front(work)
    d=tests(trial)
    table(evidence/'pieces.csv.gz',d)
    errors={k:max(abs(t[k]) for t in d) for k in d[0] if k.endswith('error')}
    emit(evidence/'geometric.json',dict(build=trial.build,sources={'facets.py':signature(HERE/'facets.py')},
                                         tests=len(d),maxima=errors))
    print('Independent affine partitions',len(d),errors)
    if max(errors.values())>1.e-10 or min(t['min_corner'] for t in d)<0.:
        raise ArithmeticError('geometric validation failed')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    p.add_argument('--work',type=Path,default=WORK)
    cfg=p.parse_args()
    run(cfg.evidence,cfg.work)
