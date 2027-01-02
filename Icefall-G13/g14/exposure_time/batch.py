"""Single-worker array implementation of the scalar G13 exposure operator."""
from contextlib import contextmanager
import ctypes as C
import os
from pathlib import Path
import subprocess
import tempfile
from typing import NamedTuple

import numpy as np

from forcing import pieces,sea,validate

P,D = C.c_void_p,C.c_double


class Result(NamedTuple):
    years: np.ndarray
    head_m_years: np.ndarray
    unresolved_years: np.ndarray
    unresolved_m_years: np.ndarray


@contextmanager
def compiled(work=None):
    with tempfile.TemporaryDirectory(dir=work) as temp:
        libpath = Path(temp).resolve()/'window.so'
        src = Path(__file__).resolve().with_suffix('.cpp')
        subprocess.run(['g++','-shared','-fPIC','-std=c++17','-O3',str(src),'-o',str(libpath)],
                       check=True,env=dict(os.environ,TMPDIR=temp))
        lib = C.CDLL(str(libpath))
        lib.batch_piece.argtypes = [C.c_int,D,D,D,D,P,P,P,P,D]
        lib.batch_piece.restype = C.c_int
        yield lib


def totals(lib,t0,t1,z0,z1=None,*,tol=1e-5):
    """Duration, integral and unresolved totals on arrays of endpoint bed levels."""
    validate(t0,t1)
    if z1 is None:
        z1=z0
    z0,z1=np.broadcast_arrays(np.asarray(z0,dtype='f8'),np.asarray(z1,dtype='f8'))
    if (z0.size>100000000 or not np.isfinite(z0).all() or not np.isfinite(z1).all()
            or not np.isfinite(tol) or tol<1e-8):
        raise ValueError('invalid elevations, size or time tolerance')
    def bed(t):
        z=z0 if t==t0 else z1 if t==t1 else z0+(z1-z0)*((t-t0)/(t1-t0))
        return np.ascontiguousarray(z)
    def ptr(x):
        return x.ctypes.data_as(P)
    out=np.zeros((4,*z0.shape))
    x=bed(t0)
    for a,b,p in pieces(t0,t1):
        waves=p.waves or ((0.,0.),(0.,0.))
        params=np.asarray([p.base,p.rate,p.origin,p.cusp,*waves[0],*waves[1]],dtype='f8')
        f=sea if p.linear else p.height
        y=bed(b)
        code=lib.batch_piece(x.size,a,b,f(a),f(b),ptr(params),ptr(x),ptr(y),ptr(out),tol)
        if code:
            raise ArithmeticError(f'batch integration error {code}')
        x=y
    if not np.isfinite(out).all():
        raise ArithmeticError('nonfinite result')
    return Result(*out)
