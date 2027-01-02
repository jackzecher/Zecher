"""A zero-duration transfer with explicit supporting area, ice and rock volumes."""
import argparse
import ctypes as ct
import json
import os
import resource
import subprocess
import sys
from types import SimpleNamespace
from stage_till import HERE,LAB

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'

os.environ.pop('LANDSO',None)
import numpy as np
from scipy.ndimage import maximum_filter,zoom
from scipy.sparse import csr_matrix

NAMES=('coverage','mobile','thin','onice','inside')


def resolve(a):
    """No clipped stocks or receiver below the supporting-column threshold."""
    if a.shape[0]!=len(NAMES) or not np.isfinite(a).all() or a.min()<0.:
        raise ArithmeticError('Invalid contents')
    f,H,_,s,c=a
    if np.any(f>1.+1.e-10) or np.any(H<5.*f-1.e-11) or np.any((f==0.)&((s+c+H)>0.)):
        raise ArithmeticError('Unresolved support, volume or overcoverage')


def old_grid(src,H,surface,carried,width):
    """Map material to the ice grid using the source's bilinear sample weights."""
    n=len(H)
    if H.shape!=(n,n) or n<2:
        raise ValueError('Expected a square glacier grid')
    dx=width/n
    result=np.zeros((len(NAMES),n,n))
    result[0]=H>5.
    result[1]=H*result[0]
    result[2]=H-result[1]
    x,y=np.clip(src.xy/dx-.5,0.,n-1.).T
    i=np.minimum(n-2,x.astype(int))
    j=np.minimum(n-2,y.astype(int))
    u,v=x-i,y-j
    index=np.array([j*n+i,j*n+i+1,(j+1)*n+i,(j+1)*n+i+1])
    base=np.array([(1.-u)*(1.-v),u*(1.-v),(1.-u)*v,u*v])
    for k,stock in enumerate([surface,carried]):
        volume=src.area*stock
        weight=base*result[k].ravel()[index]
        norm=weight.sum(axis=0)
        if np.any((norm==0.)&(volume>0.)):
            raise ArithmeticError('Dry input source without supported ice cells')
        portion=np.divide(volume,norm,out=np.zeros_like(volume),where=norm>0.)
        scatter=np.bincount(index.ravel(),weights=(weight*portion).ravel(),minlength=n*n)
        result[3+k]=scatter.reshape((n,n))/(dx*dx)
        if abs(scatter.sum()-volume.sum())>1.e-8+1.e-10*volume.sum():
            raise ArithmeticError('Inconsistent projected load')
    resolve(result)
    return result


def raster_to_raster(fields,m):
    """Area average from n×n to m×m with exact interval lengths in common units."""
    n=fields.shape[-1]
    i,j=np.indices((m,n))
    overlap=np.maximum(0,np.minimum((i+1)*n,(j+1)*m)-np.maximum(i*n,j*m))
    assert (overlap.sum(axis=1)==n).all() and (overlap.sum(axis=0)==m).all()
    W=csr_matrix(overlap/n)
    out=np.stack([(W@(W@a).T).T for a in fields])
    resolve(out)
    return out


def scatter(lib,fields,dest,width):
    fields=np.ascontiguousarray(fields,dtype=np.float64)
    m=fields.shape[-1]
    n=dest.N
    assert fields.shape==(len(NAMES),m,m) and width>0.
    xy=np.ascontiguousarray(dest.xy,dtype=np.float64)
    tri=np.ascontiguousarray(dest.tri,dtype=np.int32)
    area=np.ascontiguousarray(dest.area,dtype=np.float64)
    assert xy.shape==(n,2) and tri.ndim==2 and tri.shape[1]==3 and area.shape==(n,)
    out=np.empty((len(NAMES),n))
    stats=np.zeros(2)
    ptr=lambda x:x.ctypes.data_as(ct.c_void_p)
    result=lib.cell_to_vertex(m,ct.c_double(width/m),len(NAMES),ptr(fields),n,
                       len(tri),ptr(xy),ptr(tri),ptr(area),ptr(out),ptr(stats))
    if result or stats.max()>1.e-10:
        raise ArithmeticError(('cell closure',result,stats.tolist()))
    resolve(out)
    return out,dict(max_raster_error=stats[0],max_dual_error=stats[1])


def controls(lib):
    # Exact weak integral of NE quadrant on a square triangulated SW to NE.
    dst=SimpleNamespace(N=4,xy=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]]),
            tri=np.array([[0,1,2],[0,2,3]],dtype=np.int32),area=np.array([2.,1.,2.,1.])/6.)
    fields=np.zeros((5,2,2))
    fields[:,1,1]=[1.,12.,0.,4.,.5]
    projected,audit=scatter(lib,fields,dst,1.)
    expected=np.outer([1.,12.,0.,4.,.5],[1./6.,1./12.,2./3.,1./12.])*.25
    assert abs(projected*dst.area-expected).max()<1.e-14
    assert np.allclose(projected[1]/projected[0],12.,rtol=0.,atol=1.e-13)
    assert np.any((projected[1]<=5.)&(projected[4]>0.))
    back=raster_to_raster(fields,3)
    assert np.allclose(back[0],[[0.,0.,0.],[0.,.25,.5],[0.,.5,1.]],atol=1.e-14,rtol=0.)
    for size in (3,7,5,2,31):
        back=raster_to_raster(back,size)
        assert abs(back.mean(axis=(1,2))-fields.mean(axis=(1,2))).max()<1.e-14
    dry=np.zeros((2,2))
    try:
        old_grid(dst,dry,np.ones(4),np.zeros(4),1.)
    except ArithmeticError as e:
        assert 'Dry input' in str(e)
    else:
        raise AssertionError('Dry rockfall should not be placed on ice')
    return dict(quarter_cell=True,partial_support=True,roundtrip_mass=True,rejected_dry=True,book=audit)


def trial(path):
    with np.load(path) as data:
        src=form.Mesh.__new__(form.Mesh)
        src.xy,src.tri,src.area=data['xy'],data['tri'],data['area']
        src.N,src.maps=len(src.area),{}
        seed,bed,H=int(data['seed']),data['bed'],data['H']
        assert H.shape==(240,240) and float(data['pitch'])==120.
        s,c=data['onice'],data['inside']
    dst=form.Mesh(60.,maximum_filter(src.grid(160,bed),5)>-90.,seed)
    n=320
    W=form.W
    a=old_grid(src,H,s,c,W)
    b=raster_to_raster(a,n)
    d,receipt=scatter(lib,b,dst,W)
    z=zoom(H,n/len(H),order=1)
    sampled=dst.node(z)
    assert z.shape==(n,n)
    receipt.update(seed=seed,source=path.name,source_nodes=src.N,target_nodes=dst.N,
        glacier_m3=float(H.mean()*W**2),bilinear_change_m3=float((z.mean()-H.mean())*W**2),
        ice_excess_m3=float(dst.area@np.maximum(0.,d[4]-d[1])),
        coverage_change_km2=float(dst.area@abs(d[0]-(sampled>5.).astype(float))/1.e6),
        partial_km2=float(dst.area[(d[0]>1.e-10)&(d[0]<1.-1.e-10)].sum()/1.e6),
        peak_weight_ratio=np.divide(d[3],.34*d[1],out=np.zeros(dst.N),where=d[1]>0.).max(),
        fields={})
    for k,name in enumerate(NAMES):
        src_sum=float(a[k].mean()*W**2)
        raster_sum=float(b[k].mean()*W**2)
        dest_sum=float(dst.area@d[k])
        assert max(abs(dest_sum-src_sum),abs(raster_sum-src_sum))<=1.e-8+1.e-10*src_sum
        record=receipt['fields'][name]=dict(initial=src_sum,grid=raster_sum,destination=dest_sum,
            residual=dest_sum-src_sum)
        if k>=3:
            initial=[s,c][k-3]
            record.update(initial_native_m3=float(src.area@initial),
                unsupported_m3=float(dst.area[d[0]==0.]@d[k,d[0]==0.]),
                counterfactual_point_m3=float(dst.area[sampled<=5.]@d[k,sampled<=5.]),
                counterfactual_mean_m3=float(dst.area[d[1]<=5.]@d[k,d[1]<=5.]),
                peak_occupied_m=np.divide(d[k],d[0],out=np.zeros(dst.N),where=d[0]>0.).max())
            if src_sum>0.:
                old=((src.area*initial)@src.xy)/src_sum
                new=((dst.area*d[k])@dst.xy)/dest_sum
                record.update(centroid_shift_m=float(np.linalg.norm(new-old)))
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    parser.add_argument('--controls',action='store_true')
    parser.add_argument('--seeds',nargs='+',type=int,default=[321492,281115])
    parser.add_argument('--stage',type=int,choices=[1,2],default=1)
    parser.add_argument('--years',type=float,default=500.)
    args=parser.parse_args()
    assert args.build.replace('-','').isalnum()
    path=LAB/args.build
    eng=path/'engine'
    assert path.resolve()==path.absolute() and eng.is_dir()
    libpath=eng/'overlap.so'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-fPIC','-shared',
        str(HERE/'overlap.cpp'),'-o',str(libpath)],check=True)
    lib=ct.CDLL(str(libpath))
    report=dict(controls=controls(lib),cases=[])
    print(report['controls'])
    if not args.controls:
        sys.path.insert(0,str(eng))
        import form
        for seed in args.seeds:
            row=trial(path/f'interface-{seed}-{args.stage}-{args.years:g}.npz')
            print(seed,row['fields']['onice'],flush=True)
            report['cases'].append(row)
        report['max_rss_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
        (path/f'subgrid-{args.stage}-{args.years:g}.json').write_text(json.dumps(report,
            indent=1,allow_nan=False)+'\n')
