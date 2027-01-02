"""Small array interface to the fixed-footprint quadrature and old-to-new projection."""
import ctypes as ct
from dataclasses import dataclass
from pathlib import Path
import subprocess
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WIDTH=38400.
I,D,V=ct.c_int,ct.c_double,ct.c_void_p


def check(ok,why):
    if not ok:
        raise ValueError(why)


def build(folder):
    folder=folder.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    lib=folder/'shelf.so'
    check(not lib.exists(),'use a new build directory')
    files=[HERE/'tins.cpp']
    subprocess.run(['g++','-std=c++17','-fPIC','-shared','-O3',*files,'-o',lib],check=True,
                   cwd=folder)
    return lib


def functions(path):
    lib=ct.CDLL(str(path.resolve()))
    lib.integrate.argtypes=[I,D,I,V,V,I,V,V]
    lib.locate.argtypes=[D,I,V,V,I,V,I,V,V,V]
    lib.strips.argtypes=[D,I,V,V,I,V,V,I,I,I,V,V]
    lib.defect.argtypes=[V,V,I,V,V]
    lib.defect.restype=None
    return lib


def ptr(vals):
    return (V*len(vals))(*(a.ctypes.data for a in vals))


@dataclass
class Mesh:
    xy:np.ndarray
    tri:np.ndarray
    area:np.ndarray
    width:float=WIDTH

    def __post_init__(self):
        self.n=len(self.xy)
        check(self.xy.shape==(self.n,2) and self.xy.dtype==np.float64 and
              self.xy.flags.c_contiguous and np.isfinite(self.xy).all() and
              self.xy.min()>=0 and self.xy.max()<=self.width,'vertices')
        check(self.tri.ndim==2 and self.tri.shape[1]==3 and self.tri.dtype==np.int32 and
              self.tri.flags.c_contiguous and self.tri.min()>=0 and self.tri.max()<self.n,'triangles')
        self.validate([self.area])
        check(self.area.min()>0 and abs(self.area.sum()-self.width**2)<1e-9*self.width**2,'area')

    def validate(self,vals):
        for v in vals:
            check(v.shape==(self.n,) and v.dtype==np.float64 and v.flags.c_contiguous
                  and np.isfinite(v).all(),'field shape or type')

    def integrate(self,lib,fields,n=640):
        src=list(fields.values())
        self.validate(src)
        pitch=self.width/n
        out=np.zeros((len(src)+1,n,n))
        code=lib.integrate(n,pitch,len(self.tri),self.xy.ctypes.data,self.tri.ctypes.data,
                           len(src),ptr(src),out.ctypes.data)
        check(code==0,'clipping error')
        area_err=float(np.max(abs(out[0]/pitch**2-1.)))
        check(area_err<1e-8,'cell area mismatch')
        signals={}
        integral_err={}
        for i,(name,v) in enumerate(fields.items(),1):
            err=abs(float(out[i].sum()-v@self.area))
            rel=err/max(1.,float(abs(v)@self.area))
            check(rel<1e-9,f'volume mismatch {name}')
            integral_err[name]=rel
            signals[name]=out[i]
            out[i]/=pitch**2
        return signals,dict(area_error=area_err,integral_error=integral_err)

    def locate(self,lib,pts,fields,tolerance=None):
        self.validate(fields.values())
        check(pts.ndim==2 and pts.shape[1]==2 and pts.dtype==np.float64 and
              pts.flags.c_contiguous and np.isfinite(pts).all(),'point shape')
        values={name:np.empty(len(pts)) for name in fields}
        hits=lib.locate(self.width,len(self.tri),self.xy.ctypes.data,self.tri.ctypes.data,
                        len(pts),pts.ctypes.data,len(fields),ptr(list(fields.values())),
                        ptr(list(values.values())), None)
        check(hits==len(pts),f'unlocated points {hits}/{len(pts)}')
        if tolerance is not None:
            err=np.zeros(len(fields))
            hits=lib.locate(self.width,len(self.tri),self.xy.ctypes.data,self.tri.ctypes.data,
                            len(pts),pts.ctypes.data,len(fields),ptr(list(fields.values())),
                            ptr(list(values.values())),err.ctypes.data)
            check(hits==len(pts),'missing tolerance points')
            tolerance.update(zip(fields,err.tolist(),strict=True))
        return values


def transfer(lib,old,new,data,stocks=('sed','overbank'),tolerance=None):
    """Match conservative.transfer at archive vertices, independently locating old triangles."""
    check(old.width==new.width,'domain mismatch')
    columns=('bed',*stocks)
    old.validate(data.values())
    out=old.locate(lib,new.xy,{k:v for k,v in data.items() if k not in stocks},tolerance)
    dest={k:np.zeros(new.n) for k in columns}
    total=lib.strips(old.width,old.n,old.xy.ctypes.data,old.tri.ctypes.data,len(old.tri),
                     new.xy.ctypes.data,new.tri.ctypes.data,len(new.tri),new.n,len(columns),
                     ptr([data[k] for k in columns]),ptr(list(dest.values())))
    check(total==len(new.tri),'strip count')
    correction=dest['bed']
    lib.defect(new.xy.ctypes.data,new.tri.ctypes.data,len(new.tri),
               out['bed'].ctypes.data,correction.ctypes.data)
    out['bed']+=correction/new.area
    for k in stocks:
        out[k]=dest[k]/new.area
        check(out[k].min()>=0.,'negative mapped stock')
    new.validate(out.values())
    errors={}
    for k in columns:
        diff=float(new.area@out[k]-old.area@data[k])
        check(abs(diff)<max(.001,2e-10*float(old.area@abs(data[k]))),'transfer residual')
        errors[k]=diff
    return out,errors
