"""Small wrapper for the fixed-bed vertex and triangle accounts."""
from pathlib import Path
from types import SimpleNamespace as NS
import ctypes as ct
import csv
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import numpy as np


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'runs/g14-join'
EVIDENCE=HERE/'evidence'
OTHER=HERE.parent/'transport'
INPUT=ROOT/'runs/g14-transport'
G=9.80665
REAL=np.longdouble
FILES=('state.hpp','wet.hpp','flux.hpp','step.cpp')


def signature(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fields(name):
    raw=(HERE/'state.hpp').read_text()
    m=re.search(r'enum '+name+r' \{([^{}]+)\}',raw)
    keys=[v.strip() for v in m.group(1).split(',')]
    if keys[-1]!='Count'+name:
        raise ArithmeticError('solver layout')
    return NS(names=keys[:-1],size=len(keys)-1,**{k:j for j,k in enumerate(keys[:-1])})


B,N,T,E=[fields(k) for k in ('Summary','Vertex','Element','Face')]


def native(x):
    if isinstance(x,dict):
        return {k:native(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):
        return [native(y) for y in x]
    if isinstance(x,np.ndarray):
        return native(x.tolist())
    if isinstance(x,np.floating):
        return float(x)
    if isinstance(x,np.integer):
        return int(x)
    if isinstance(x,np.bool_):
        return bool(x)
    return x


def emit(file,x):
    file.write_text(json.dumps(native(x),indent=1,allow_nan=False)+'\n')


def read(file):
    return json.loads(file.read_text())


def table(file,data):
    columns=list(dict.fromkeys(k for v in data for k in v))
    b=io.StringIO()
    w=csv.DictWriter(b,columns,lineterminator='\n')
    w.writeheader()
    for row in data:
        w.writerow(native(row))
    raw=b.getvalue().encode()
    if file.suffix=='.gz':
        raw=gzip.compress(raw,mtime=0,compresslevel=9)
    if len(raw)>=149000 and EVIDENCE in file.parents:
        raise ArithmeticError('separate public table '+file.name)
    file.write_bytes(raw)


def rows(file):
    with (gzip.open if file.suffix=='.gz' else open)(file,'rt') as stream:
        return list(csv.DictReader(stream))


def edges(tri):
    # Orient each edge in the sense of its first incident triangle.
    index={}
    for k,row in enumerate(tri):
        for i,j in zip(row,np.roll(row,-1)):
            a,b=sorted((i,j))
            if (a,b) in index:
                edge=index[a,b]
                if edge[0]!=j or edge[1]!=i or edge[3]!=-1:
                    raise ArithmeticError('nonmanifold edge')
                edge[3]=k
            else:
                index[a,b]=[i,j,k,-1]
    return np.asarray(list(index.values()),'i4')


def domain(x,t,conn=None,bc=None):
    x=np.ascontiguousarray(x[:,:3],dtype='f8')
    t=np.ascontiguousarray(t,dtype='i4')
    if conn is None:
        conn=edges(t)
    boundary=conn[:,3]<0
    if bc is None:
        bc=2*boundary.astype('i4')
    faces=np.ascontiguousarray(np.c_[conn,bc],dtype='i4')
    v=x[t,:2]
    a=v[:,1]-v[:,0]
    b=v[:,2]-v[:,0]
    area=.5*(a[:,0]*b[:,1]-a[:,1]*b[:,0])
    if min(area)<=0. or x.shape!=(len(x),3) or t.shape!=(len(t),3):
        raise ValueError('invalid mesh')
    surface=np.bincount(t.ravel(),np.repeat(area/3.,3))
    delta=x[conn[:,1],:2]-x[conn[:,0],:2]
    length=np.linalg.norm(delta,axis=1)
    normal=np.c_[delta[:,1],-delta[:,0]]/length[:,None]
    return NS(x=x,t=t,faces=faces,normal=normal,length=length,conn=faces[:,:4],bc=faces[:,4],
              boundary=boundary,area=area,surface=surface,sill=np.full(len(faces),-np.inf))


def grid(nx,ny,width,breadth,z=lambda x,y:0.*x,perturbed=False):
    x,y=np.meshgrid(np.linspace(0.,width,nx+1),np.linspace(0.,breadth,ny+1))
    if perturbed:
        rng=np.random.default_rng(594006)
        x[1:-1,1:-1]+=rng.uniform(-.18,.18,(ny-1,nx-1))*width/nx
        y[1:-1,1:-1]+=rng.uniform(-.18,.18,(ny-1,nx-1))*breadth/ny
    x=x.ravel()
    y=y.ravel()
    xyz=np.c_[x,y,np.broadcast_to(z(x,y),x.shape)]
    a=np.arange(len(x)).reshape(ny+1,nx+1)[:-1,:-1].ravel()
    faces=np.stack((np.c_[a,a+1,a+nx+2],np.c_[a,a+nx+2,a+nx+1]),axis=1)
    return domain(xyz,faces.reshape(-1,3))


def initial(m,h=0.,u=0.,v=0.):
    return np.ascontiguousarray(np.stack(np.broadcast_arrays(h,u,v,np.zeros(len(m.x)))[:3],1),dtype='f8')


class Model:
    def __init__(self,work=WORK):
        if np.finfo(REAL).nmant<63 or np.dtype(REAL).itemsize!=ct.sizeof(ct.c_longdouble):
            raise ValueError('extended precision ledger')
        self.sources={k:signature(HERE/k) for k in FILES}
        self.build=hashlib.sha256(''.join(self.sources.values()).encode()).hexdigest()
        work.mkdir(parents=True,exist_ok=True)
        file=work/('join-'+self.build[:18]+'.so')
        if not file.is_file():
            temporary=file.with_suffix('.'+str(os.getpid())+'.tmp')
            subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-fno-fast-math',
                            '-ffp-contract=off','-shared','-fPIC','-o',temporary,HERE/'step.cpp'],
                           env=dict(os.environ,TMPDIR=str(work.resolve())),check=True)
            temporary.replace(file)
        self.lib=ct.CDLL(str(file.resolve()))
        self.lib.reason.restype=ct.c_char_p
        self.lib.run.argtypes=[ct.c_int]*3+[ct.c_void_p]*6+[ct.c_int]+[ct.c_void_p]*5

    def run(self,m,times,water=None,dt=.05,fraction=.4,n=.043,rate=0.,head=0.,stop=120.,limit=100000):
        times=np.ascontiguousarray(times,'f8')
        if water is None:
            water=initial(m)
        water=np.ascontiguousarray(water,dtype='f8')
        cfg=np.asarray([dt,fraction,n,rate,head,stop,limit],dtype='f8')
        if water.shape!=(len(m.x),3) or not np.isfinite(water).all() or not np.isfinite(cfg).all():
            raise ValueError('state layout')
        if m.faces.shape!=(len(m.sill),5) or m.sill.dtype!='f8':
            raise ValueError('edge layout')
        if times.ndim!=1 or min(times)<0. or max(np.diff(times),default=0.)<0.:
            raise ValueError('observation times')
        count=len(times)
        result=[np.zeros((count,B.size),REAL)]
        for size,keys in [(len(m.x),N),(len(m.t),T),(len(m.faces),E)]:
            result.append(np.zeros((count,size,keys.size),REAL))
        def ptr(x):
            if not x.flags.c_contiguous:
                raise ValueError('noncontiguous buffer')
            return x.ctypes.data
        if self.lib.run(len(m.x),len(m.t),len(m.faces),ptr(m.x),ptr(m.t),ptr(m.faces),
                        ptr(m.sill),ptr(water),ptr(cfg),count,ptr(times),*map(ptr,result)):
            raise ArithmeticError(self.lib.reason().decode())
        for q in result:
            if not np.isfinite(q).all():
                raise ArithmeticError('nonfinite record')
        book,node,tri,edge=result
        return NS(times=times,book=book,node=node,tri=tri,edge=edge,
                  budgets=[dict(zip(B.names,a,strict=True)) for a in book])
