"""T12 compile and call the immediate-retention end members."""
from pathlib import Path
import ctypes as ct
import sys
import numpy as np
import bar

EXTRA = ('failures','collapsed_m3','placed_m3','new_bars','cleared_m3',
         'partial_bars','area_time_m2yr','broken_m3')


def build(dest):
    original = bar.PREFIX
    try:
        bar.PREFIX = original+'#include "debris.hpp"\n'
        bar.build(dest)
    finally:
        bar.PREFIX = original


class Attack:
    def __init__(self,lib,fraction=1.,band=1.1):
        if not (0<=fraction<=1 and 0<band<np.inf):
            raise ValueError('retained fraction or band')
        self.call = bar.kernel(lib,'coast_debris')
        self.call.argtypes = self.call.argtypes+[ct.c_double,ct.c_double,ct.c_void_p]
        self.f = fraction
        self.h = band
        self.rows = []

    def __call__(self,*args):
        d = np.zeros(18)
        v = self.call(*args,self.h,self.f,d.ctypes.data_as(ct.c_void_p))
        assert d[0]==d[3]+d[4] and d[15]<=d[13]<=d[10]
        tol = max(1.e-6,1.e-10*d[11])
        assert abs(d[12]-self.f*d[11])<tol and 0<=d[14]<=d[12]+tol
        assert d[17]<=d[11]+tol
        self.rows.append(d)
        return v


if __name__=='__main__':
    build(Path(sys.argv[1]))
