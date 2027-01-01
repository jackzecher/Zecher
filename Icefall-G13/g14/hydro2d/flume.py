"""SI units. Axes are y, x. Last state index is depth, x flux, y flux."""
import subprocess, ctypes as C
import os,hashlib
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'runs/g14-hydro'
G=9.80665
NAMES=('time','steps','west','east','south','north','inflow','correction','peak_mps',
       'lowest_h','middle','last_quarter','imported_head_volume','peak_change','inner_exit')

def library():
    src=HERE/'swe.cpp'
    OUT.mkdir(exist_ok=True,parents=True)
    binary=OUT/('swe-'+hashlib.sha256(src.read_bytes()).hexdigest()[:14]+'.so')
    if not binary.is_file():
        tmp=binary.with_suffix('.'+str(os.getpid())+'.so')
        subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-fPIC','-shared','-Werror','-Wall','-Wextra',str(src),'-o',str(tmp)],check=True)
        tmp.replace(binary)
    d=C.c_double;i=C.c_int
    arr=np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')
    fn=C.CDLL(str(binary)).advance
    fn.argtypes=[i,i,d,d,d,d,arr,arr,np.ctypeslib.ndpointer(np.int32,ndim=1,flags='C_CONTIGUOUS'),arr,arr,arr,i,d,d]
    fn.restype=i
    return fn

def evolve(bed,state,dx,duration,bc=(0,0,0,0),inlet=None,rough=0.,cfl=.38,limit=500000,band=0):
    z=np.ascontiguousarray(bed,dtype=float)
    a=np.array(state,dtype=float,order='C',copy=True)
    ny,nx=z.shape
    if min(nx,ny)<2 or nx*ny>=2**31 or a.shape!=(ny,nx,3):raise ValueError('geometry')
    if not np.isfinite([dx,duration,rough,cfl,band]).all() or not (dx>0 and duration>0 and rough>=0 and 0<cfl<=.45 and band>=0):raise ValueError('range')
    if not np.isfinite(z).all() or not np.isfinite(a).all() or np.any(a[:,:,0]<0):raise ValueError('state')
    if np.any(a[a[:,:,0]==0,1:]!=0):raise ValueError('dry flux')
    if len(bc)!=4 or bc[0] not in (0,1,2,3) or any(x not in (0,1,2) for x in bc[1:]):raise ValueError('boundary')
    if (bc[0]==2)!=(bc[1]==2) or (bc[2]==2)!=(bc[3]==2):raise ValueError('periodic pair')
    if (inlet is None)!=(bc[0]!=3):raise ValueError('inlet missing or inactive')
    source=np.zeros((ny,3)) if inlet is None else np.ascontiguousarray(inlet,dtype=float)
    if source.shape!=(ny,3) or not np.isfinite(source).all() or (source[:,:2]<0).any() or (source[:,2]!=0).any():raise ValueError('west flux')
    if (source[source[:,0]==0,1]!=0).any():raise ValueError('dry source')
    stats=np.zeros(len(NAMES));out=np.zeros(ny)
    v0=a[:,:,0].sum()*dx**2
    if not hasattr(evolve,'kernel'):evolve.kernel=library()
    err=evolve.kernel(nx,ny,dx,duration,cfl,rough,z,a,np.asarray(bc,dtype=np.int32),source,stats,out,limit,z.min(),band)
    if err:raise ArithmeticError(('ok','step cap','state','timestep','positivity','overflow')[err])
    if not np.isfinite(stats).all() or not np.isfinite(out).all():raise ArithmeticError('invalid statistics')
    r=dict(zip(NAMES,stats.tolist(),strict=True))
    v1=a[:,:,0].sum()*dx**2
    residual=v1-v0+sum(stats[2:6])-r['inflow']-r['correction']
    r.update(before=float(v0),after=float(v1),residual=float(residual))
    if abs(residual)>2.e-10*max(v0,v1,r['inflow'],1.e-6):raise ArithmeticError(('budget',residual))
    return a,r,out
