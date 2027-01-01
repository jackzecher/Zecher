"""Compute simultaneous temporal reachability. Temporary compiled library only."""
from contextlib import contextmanager
import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile
import numpy as np

HERE=Path(__file__).resolve().parent
I,P=C.c_int,C.c_void_p


@contextmanager
def compiled(work=None):
    with tempfile.TemporaryDirectory(dir=work) as temp:
        output = Path(temp).resolve()/'gate.so'
        subprocess.run(['g++','-O3','-fPIC','-shared','-std=c++17',str(HERE/'gate.cpp'),
                        '-o',str(output)],check=True,env=dict(os.environ,TMPDIR=temp))
        lib=C.CDLL(str(output))
        lib.connect_time.argtypes=[I,I,I,P,P,P,P,P,P,I,P,P]
        lib.connect_time.restype=C.c_longlong
        yield lib


def solve(lib,x,y,diagonal=True,sources=None,at=()):
    x,y = (np.ascontiguousarray(q,dtype='f8') for q in (x,y))
    if x.ndim!=2 or x.shape!=y.shape or not 0<x.size<=10000000:
        raise ValueError('expected equal nonempty two-dimensional inputs')
    if sources is None:
        sources=np.ones_like(x,dtype='u1')
        sources[1:-1,1:-1]=0
    sources=np.ascontiguousarray(sources,dtype='u1')
    at=np.ascontiguousarray(at,dtype='f8')
    if sources.shape!=x.shape or at.ndim!=1 or not np.all((at>0)&(at<1)):
        raise ValueError('source shape or check time')
    duration,moment=np.empty_like(x),np.empty_like(x)
    intervals=np.empty_like(x,dtype='i4')
    observed=np.empty((len(at),*x.shape),dtype='u1')
    def p(a):
        return a.ctypes.data_as(P)
    count=lib.connect_time(*x.shape,int(diagonal),p(sources),p(x),p(y),p(duration),
                           p(moment),p(intervals),len(at),p(at),p(observed))
    if count<0:
        raise ArithmeticError(f'gate error {count}')
    return duration,moment,intervals,observed,count
