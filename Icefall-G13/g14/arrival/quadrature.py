"""Break the underlying triangles at all support boundaries and peak rays."""
from moments import (BASIS,D,ZERO,ONE,HALF,dot,lerp,fixed,layers,line,primitives,
                     sides,fan,tangent,depth,orient)


def lattice(n):
    """n equal segments per side, both triangle orientations."""
    def p(i,j):
        return D(n-i-j)/n,D(i)/n,D(j)/n
    for i in range(n):
        for j in range(n-i):
            x,y=p(i+1,j),p(i,j+1)
            yield p(i,j),x,y
            if i+j<n-1:
                yield x,p(i+1,j+1),y


def split(p,n):
    a=p[-1]
    x=dot(a,n)
    yes=[]
    no=[]
    for b in p:
        y=dot(b,n)
        if x<0<y or y<0<x:
            w=lerp(a,b,x/(x-y))
            yes.append(w)
            no.append(w)
        if y>=0:
            yes.append(b)
        if y<=0:
            no.append(b)
        a,x=b,y
    if len(yes)>=3:
        yield yes
    if len(no)>=3:
        yield no


def breaks(s,mode):
    seen=set()
    for item in layers(s,mode):
        p=fixed(item.peak)
        for a,b in sides(item.boundary):
            a,b=fixed(a),fixed(b)
            for v,w in ((a,b),(a,p)):
                n=line(v,w)
                if min(n)<0<max(n) and n not in seen and tuple(-t for t in n) not in seen:
                    yield n
                    seen.add(n)


def partition(tri,lines):
    regions=[tri]
    for n in lines:
        next_level=[]
        for poly in regions:
            signs=[dot(n,x) for x in poly]
            if min(signs)<0<max(signs):
                next_level.extend(split(poly,n))
            else:
                next_level.append(poly)
        regions=next_level
    return regions


def active_planes(poly,fields):
    """Use interior points to avoid ambiguous envelopes on shared sides."""
    unit=tuple(sum(coords)/len(poly) for coords in zip(*poly))
    height=[ZERO]*3
    change=[ZERO]*3
    for group in fields:
        coeff,grad=min(group,key=lambda p:dot(unit,p[0]))
        if dot(unit,coeff)>0:
            for i in range(3):
                height[i]+=coeff[i]
                change[i]+=grad[i]
    return height,change


def quadrature(s,mode,n=1):
    """Quadratic midpoint rule. Shape derivatives use physical Eulerian positions."""
    sections=list(breaks(s,mode))
    raw=primitives(s,mode)
    fields=[[(fixed(y),tuple(tangent(z) for z in y)) for y in g] for g in raw]
    water=pressure=dv=dp=wet=total=ZERO
    smallest=ZERO
    count=0
    for cell in lattice(n):
        for region in partition(cell,sections):
            height,change=active_planes(region,fields)
            for area,a,b,c in fan(region):
                count+=1
                total+=area
                if not any(height):
                    continue
                wet+=area
                for p,q in ((a,b),(a,c),(b,c)):
                    m=lerp(p,q,HALF)
                    h=dot(height,m)
                    dh=dot(change,m)
                    z=dot(s.z,m)
                    smallest=min(smallest,h)
                    water+=area*h/3
                    pressure+=area*h*(z+HALF*h)/3
                    dv+=area*dh/3
                    dp+=area*dh*(z+h)/3
    return dict(volume=s.area*water,potential=s.area*pressure,
                gradient_volume=s.area*dv,gradient_potential=s.area*dp,
                area=s.area*wet,partition_error=s.area*(total-ONE),
                min_depth=smallest,pieces=count)


def sampled(s,mode,n):
    """Ordinary piecewise-linear interpolation at uniformly refined vertices."""
    fields=primitives(s,mode)
    water=mechanical=ZERO
    for cell in lattice(n):
        area=orient(*cell)*s.area
        h=[depth(p,fields) for p in cell]
        z=[dot(s.z,p) for p in cell]
        water+=area*sum(h)/3
        mechanical+=area*(sum(z)*sum(h)+dot(h,z)+HALF*(sum(h)**2+dot(h,h)))/12
    return dict(sampled=water,sampled_potential=mechanical)
