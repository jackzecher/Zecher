"""Exact horizontal plan areas under the viewer's two distinct sea conventions."""
import argparse
from pathlib import Path
import numpy as np
from sight import payload, TEMP, LAND, SEEDS, MESHES, table

TRI = ((0.,0.), (1.,0.), (0.,1.))


def trim(poly, values):
    """Intersect a convex polygon in B,C coordinates with an affine half plane >= 0."""
    if not len(poly):
        return []
    a,b,c = values
    b,c = b-a,c-a
    out = []
    u,v = poly[-1]
    prev = a + u*b + v*c
    for x,y in poly:
        cur = a + x*b + y*c
        if (cur < 0) != (prev < 0):
            t = prev / (prev-cur)
            out.append((u+(x-u)*t, v+(y-v)*t))
        if cur >= 0:
            out.append((x,y))
        u,v,prev = x,y,cur
    return out


def fraction(poly):
    """Area relative to the parent triangle in B,C coordinates."""
    if len(poly)<3:
        return 0.
    x,y = poly[-1]
    area = 0.
    for u,v in poly:
        area += x*v-y*u
        x,y = u,v
    return abs(area)


def areas(points, wet):
    xy = points[:,:2]
    u,v = xy[1]-xy[0],xy[2]-xy[0]
    area = .5*abs(u[0]*v[1]-u[1]*v[0])
    submerged = trim(TRI, -points[:,2]) if points[:,2].min()<0 else []
    sea = trim(submerged, wet.astype(float)-.001)
    w = fraction(sea)
    mask, common = 0.,0.
    distances = np.sum((xy[:,None]-xy[None,:])**2,axis=2)
    for i in np.flatnonzero(wet):
        a,b = TRI,sea
        for j in range(3):
            if i!=j:
                nearer = distances[j]-distances[i]
                a,b = trim(a,nearer),trim(b,nearer)
        mask += fraction(a)
        common += fraction(b)
    fracs = np.array([fraction(submerged),w,mask-common,w-common])
    if fracs.min() < -1.e-8 or fracs.max()>1+1.e-8:
        raise ArithmeticError(fracs)
    return area * np.maximum(fracs,0.)


def groups(surface):
    """Collect every mixed triangle and incidences of strictly negative nonmarine nodes."""
    xyz,faces,wet = surface.xyz,surface.faces,surface.wet
    negative = xyz[:,2]<0.
    inland = (~wet) & negative
    coasts,below = [],[]
    for k in range(0,len(faces),65536):
        f = faces[k:k+65536]
        nwet = wet[f].sum(axis=1)
        coasts.append(k+np.flatnonzero((nwet>0)&(nwet<3)))
        below.append(k+np.flatnonzero(inland[f].any(axis=1)))
    coastal = np.concatenate(coasts)
    inner = np.concatenate(below)
    under = faces[inner]
    linked = wet & negative
    while True:
        old = linked.sum()
        linked[under[linked[under].any(axis=1)]] = True
        linked &= negative
        if old==linked.sum():
            break
    return coastal,inner,inland,linked


def measure(name,surface):
    xyz,faces,wet = surface.xyz,surface.faces,surface.wet
    if np.any(xyz[wet,2]>0.):
        raise ValueError('positive marine vertex')
    coast,inner,inland,linked = groups(surface)
    a = np.asarray([areas(xyz[t],wet[t]) for t in faces[coast]])
    wet_only = float((a[:,0]-a[:,1]).sum())
    gap,bowl = 0.,0.
    for t in faces[inner]:
        if wet[t].any():
            continue
        neg = areas(xyz[t],wet[t])[0]
        if linked[t].any():
            gap += neg
        else:
            bowl += neg
    return dict(name=name,mixed_triangles=len(coast),dry_negative=int(inland.sum()),
                linked_to_marine=int((inland&linked).sum()),
                marine_at_zero=int((wet & (xyz[:,2]==0)).sum()),
                negative_dry_face_linked_m2=round(gap,4),
                negative_dry_face_other_m2=round(bowl,4),
                cutoff_loss_m2=round(wet_only,4),
                max_cutoff_loss_m2=round((a[:,0]-a[:,1]).max(),4),
                vertex_sea_display_bed_m2=round(a[:,2].sum(),2),
                vertex_inland_display_sea_m2=round(a[:,3].sum(),2),
                mixed_display_sea_m2=round(a[:,1].sum(),2))


def run(land,out):
    out.mkdir(exist_ok=True,parents=True)
    stats = []
    for seed in SEEDS:
        for key in MESHES:
            name = f'{key}-{seed}'
            _,surface = payload(land,name)
            stats.append(measure(name,surface))
            del surface
            print(stats[-1], flush=True)
    table(out/'shore.csv',stats)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--land',type=Path,default=LAND)
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    config = cli.parse_args()
    run(config.land,config.out)
