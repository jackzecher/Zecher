"""Passive source tracking on the actual coarse and fine G13 marine fluxes.

The original binary runs separately, writes the authoritative state and cannot
read the labels. A second, instrumented copy uses the same initial conditions.
Temporary C++ source is built against an explicitly identified reference.
"""
from pathlib import Path
import ctypes as ct
import hashlib, os, subprocess
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/'engine'
REF='1192c8f50ae1b73948001b152ea9fc1a1b02b9c175f00fc7dc4ae2d801c3a0fc'
def instrument():
    source=(ENGINE/'shore.hpp').read_bytes()
    if hashlib.sha256(source).hexdigest()!=REF:
        raise ValueError('re-audit observer against new shore solver')
    text=source.decode()
    body=text[text.index('X void mouths13('):text.index('// Time-of-arrival')]
    def replace(original,new):
        nonlocal body
        if body.count(original)!=1:
            raise ValueError(original)
        body=body.replace(original,new)
    replace('X void mouths13(', 'X void trace14(')
    replace('D*sed,D*book) {','''D*sed,D*book,const D*in,D*out) {
    // out fields per node are tagged settled coarse/fine, tagged exported
    // coarse/fine, tagged isolated total and total isolated (both origins).
    std::fill(out,out+6*N,0.);
    vector<D> ts(N),tf(N);
    auto deposit = [&](I i,D x,D y,bool stuck) {
        out[6*i]+=x; out[6*i+1]+=y;
        if(stuck)out[6*i+4]+=x+y;
    };''')
    replace('bed[i]+=V/A[i]; sed[i]+=V/A[i];','''bed[i]+=V/A[i]; sed[i]+=V/A[i];
            deposit(i,in[i]*coarse,in[i]*(1.-coarse),true);out[6*i+5]+=V;''')
    replace('r.mud=V-r.sand;','''r.mud=V-r.sand;
        ts[i]=in[i]*coarse;tf[i]=in[i]-ts[i];''')
    replace('book[6]+=r.mud; continue;', '''book[6]+=r.mud;
            out[6*i+2]+=ts[i];out[6*i+3]+=tf[i];continue;''')
    replace('D thickness=(sc+sf)/A[i];','''D thickness=(sc+sf)/A[i];
        D x=r.sand>0.?ts[i]*(sc/r.sand):0.;
        D y=r.mud>0.?tf[i]*(sf/r.mud):0.;
        deposit(i,x,y,false);ts[i]-=x;tf[i]-=y;''')
    replace('bed[i]+=hold/A[i];','''deposit(i,ts[i],tf[i],true);out[6*i+5]+=hold;
            bed[i]+=hold/A[i];''')
    replace('s.mud+=f*r.mud;', '''s.mud+=f*r.mud;
            ts[j]+=f*ts[i];tf[j]+=f*tf[i];''')
    return '#include "land.cpp"\n'+body

def build(tmp):
    src=tmp/'tracer.cpp'
    lib=tmp/'tracer.so'
    src.write_text(instrument())
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC','-I',str(ENGINE),str(src),'-o',str(lib)],check=True)
    l=ct.CDLL(str(lib))
    l.trace14.restype=None
    l.mouths13.restype=None
    l.coast13.restype=ct.c_double
    return l

def v(a):
    if not a.flags.c_contiguous:
        raise ValueError('expected contiguous buffer')
    return a.ctypes.data_as(ct.c_void_p)

def array(pointer,n,kind=ct.c_double):
    return np.ctypeslib.as_array(ct.cast(pointer,ct.POINTER(kind)),shape=(n,))

def measure(lib, args, tagged):
    """Run the shadow tracer. Never give the observer writable terrain arrays."""
    n=args[0]
    if len(args)!=19 or tagged.shape!=(n,) or tagged.dtype!=np.float64:
        raise ValueError('invalid marine interface')
    tag=np.ascontiguousarray(tagged)
    total=array(args[13],n)
    if not np.isfinite(tag).all() or np.any(tag<0) or np.any(tag>total):
        raise ValueError('tagged volume must lie inside source')
    coarse=float(args[14].value)
    if not 0<=coarse<=1:
        raise ValueError('invalid source split')
    bed,sed=[array(p,n).copy() for p in args[16:18]]
    book=np.zeros(8)
    out=np.zeros((n,6))
    lib.trace14(*args[:16],v(bed),v(sed),v(book),v(tag),v(out))
    if not np.isfinite(out).all() or np.min(out)<-1e-9:
        raise ArithmeticError('invalid label mass')
    sums=out.sum(axis=0)
    residuals=[]
    for k,share in enumerate([coarse,1.-coarse]):
        for V,S,E in [(tag.sum(),sums[k],sums[k+2]),
                      ((total-tag).sum(),book[1+k]-sums[k],book[5+k]-sums[k+2])]:
            error=V*share-S-E
            tol=max(1.e-7,V*share*1.e-10)
            if not np.isfinite(error) or abs(error)>tol or min(S,E)<-tol:
                raise ArithmeticError(('source class budget',k,V*share,S,E,error,tol))
            residuals.append(float(error))
    return bed,sed,book,out,residuals
