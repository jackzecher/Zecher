"""Score the actual piecewise planar development bed on the original 1 m support."""
import sys,argparse,json
from pathlib import Path
import numpy as np
from numba import njit
from audit import HOME,SEEDS,digest,write
sys.path.insert(0,str(HOME/'validation'))
import fine, measure

@njit(cache=True)
def sample(xy,tri,field,x,y,n,dx):
    # Same pixel centers as the original GL patch. Keep the full native
    # triangle indices so the source of any sample can be checked.
    x-=.5*(n-1)*dx
    y-=.5*(n-1)*dx
    target=np.full((n,n),np.nan)
    ids=np.full((n,n),-1,np.int32)
    for k in range(len(tri)):
        i,j,l=tri[k]
        ax,ay=xy[i]
        bx,by=xy[j]
        cx,cy=xy[l]
        if min(ax,bx,cx)>x+(n-1)*dx or max(ax,bx,cx)<x:continue
        if min(ay,by,cy)>y+(n-1)*dx or max(ay,by,cy)<y:continue
        b0=max(0,int(np.ceil((min(ay,by,cy)-y)/dx-1.e-9)))
        b1=min(n-1,int(np.floor((max(ay,by,cy)-y)/dx+1.e-9)))
        a0=max(0,int(np.ceil((min(ax,bx,cx)-x)/dx-1.e-9)))
        a1=min(n-1,int(np.floor((max(ax,bx,cx)-x)/dx+1.e-9)))
        ux=bx-ax;uy=by-ay
        vx=cx-ax;vy=cy-ay
        det=ux*vy-uy*vx
        if det==0:raise ArithmeticError('collapsed triangle')
        for b in range(b0,b1+1):
            dy=y+b*dx-ay
            for a in range(a0,a1+1):
                px=x+a*dx-ax
                B=(px*vy-dy*vx)/det
                C=(ux*dy-uy*px)/det
                A=1.-B-C
                if min(A,B,C)<-1.e-10:continue
                z=A*field[i]+B*field[j]+C*field[l]
                if ids[b,a]>=0 and abs(target[b,a]-z)>1.e-6:
                    raise ArithmeticError('inconsistent shared edge')
                target[b,a]=z
                ids[b,a]=k
    if np.any(ids<0) or not np.isfinite(target).all():raise ArithmeticError('uncovered sample')
    return target,ids

def plane_test():
    xy=np.array([[-5.,-5.],[5.,-5.],[5.,5.],[-5.,5.]])
    tri=np.array([[0,1,2],[0,2,3]],'i4')
    z=3.+2.*xy[:,0]-5.*xy[:,1]
    for cells,dx in ((9,1.),(20,.5),(5,.01)):
        x=(np.arange(cells)-(cells-1)*.5)*dx
        expected=3.+2.*x[None,:]-5.*x[:,None]
        normal,ids=sample(xy,tri,z,0.,0.,cells,dx)
        rev,_=sample(xy,tri[::-1,::-1].copy(),z,0.,0.,cells,dx)
        np.testing.assert_allclose(normal,expected,atol=1.e-13,rtol=0.)
        np.testing.assert_allclose(normal,rev,atol=1.e-13,rtol=0.)
    try:sample(xy,tri[:1],z,0.,0.,9,1.)
    except ArithmeticError:return
    raise ArithmeticError('accepted a missing triangle')

def run(folder,out):
    if int(folder.name) not in SEEDS:raise ValueError('development seeds')
    plane_test()
    ref=measure.check_reference()
    path=folder/'stage6.npz'
    sites=fine.rank(path)
    with np.load(path) as x:
        xy=x['xy']; tri=x['tri']; bed=x['f_bed']
        land=xy[x['l_ocean']==0]
    offset=80.*np.rint(((land.min(0)+land.max(0))*.5-12800.)/80.)
    patches={}
    trace={}
    for s in sites:
        if s['node'] is None:continue
        node=s['node']
        np.testing.assert_allclose(np.array(s['original_xy_m'])+offset,xy[node],atol=1.e-9,rtol=0)
        ctr=np.array([s['x'],s['y']])+offset
        z,ids=sample(xy,tri,bed,ctr[0],ctr[1],s['N'],s['dx'])
        # Independent solve of one hundred uniformly spaced coordinate constraints.
        n=s['N']
        pairs=np.arange(0,n,60)
        worst=0.
        for a in pairs:
            for b in pairs:
                face=tri[ids[b,a]]
                pos=ctr+(np.array([a,b])-(n-1)*.5)*s['dx']
                weights=np.linalg.solve(np.vstack(((xy[face]-pos).T,np.ones(3))),[0.,0.,1.])
                worst=max(worst,abs(float(weights@bed[face])-z[b,a]))
                if weights.min()<-1.e-8:raise ArithmeticError('point outside face')
        if worst>1.e-7:raise ArithmeticError('barycentric mismatch')
        trace[s['n']]=dict(center=ctr,faces=len(np.unique(ids)),worst_m=worst)
        patches[s['n']]=z.astype('<f4')
    report=fine.measure(sites,patches)
    report['method']='R2 ranking and reference score unchanged. Native bed at 1 m pixel centers from piecewise linear interpolation. No fine process or viewer effect.'
    report.update(reference=ref,source=digest(path),offset_m=offset,trace=trace)
    write(out,report)
    print(folder.name,{k:{u:(r['verdict'],r['ratio']) for u,r in a.items()}
                       for k,a in report['result'].items()},flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
