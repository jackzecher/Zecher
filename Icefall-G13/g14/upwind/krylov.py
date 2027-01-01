"""Accelerated correction only. No changes to the nonlinear acceptance checks."""
import ctypes as ct
from pathlib import Path
import os, subprocess
import numpy as np


def build(out):
    subprocess.run([os.environ.get('CXX','g++'),'-O3','-std=c++17','-ffp-contract=off',
                    '-shared','-fPIC',str(Path(__file__).with_suffix('.cpp')),'-o',str(out)],check=True)


class GMRES:
    def __init__(self,path):
        self.call=ct.CDLL(str(Path(path).resolve())).correction
        self.iterations=[]
    def __call__(self,i,j,a,b,A,r):
        n,m=len(A),len(i)
        out=np.empty(n)
        args=[np.ascontiguousarray(x,dtype=np.int32 if k<2 else float) for k,x in enumerate([i,j,a,b,A,r,out])]
        assert [len(x) for x in args]==[m,m,m,m,n,n,n] and all(x.ndim==1 for x in args)
        code=self.call(n,m,*(x.ctypes.data_as(ct.c_void_p) for x in args),ct.c_double(1.e-6))
        if code<0:raise ArithmeticError(('GMRES',code))
        self.iterations.append(code)
        return out


if __name__=='__main__':
    import sys
    build(Path(sys.argv[1]))
