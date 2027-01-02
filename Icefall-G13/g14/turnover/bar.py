"""Build T6 in a fresh directory and expose the coast_bar ABI."""
from pathlib import Path
import os,sys,subprocess,ctypes as ct,hashlib
import numpy as np
from trace import BUILD

PREFIX = """#include <vector>
#include <queue>
#include <cmath>
#include <cstdint>
#include <algorithm>
using std::vector; using std::max; using std::min;
typedef double D; typedef int I;
#define X extern "C"
#include "shore.hpp"
#include "bar.hpp"
"""


def build(dest):
    eng = (BUILD/'engine').resolve()
    here = Path(__file__).resolve().parent
    sha = hashlib.sha256((eng/'shore.hpp').read_bytes()).hexdigest()
    if sha!='1192c8f50ae1b73948001b152ea9fc1a1b02b9c175f00fc7dc4ae2d801c3a0fc':
        raise ValueError('unexpected shoreline source')
    dest.mkdir(exist_ok=False,parents=True)
    source = dest/'bar.cpp'
    source.write_text(PREFIX)
    flags = ['-std=c++17','-O3','-fno-math-errno','-fopenmp','-shared','-fPIC']
    for draw,opt in enumerate([['-march=native'],['-march=x86-64','-ffp-contract=off']]):
        subprocess.run([os.environ.get('CXX','g++'),*flags,*opt,'-I',eng,'-I',here,
                        source,'-o',dest/f'bar{draw}.so'],check=True)


def kernel(lib,name):
    f = getattr(ct.CDLL(str(Path(lib).resolve())),name)
    f.restype = ct.c_double
    f.argtypes = [ct.c_int]+[ct.c_void_p]*7+[ct.c_double]*2+[ct.c_void_p]*5
    if name=='coast_bar':
        f.argtypes = f.argtypes+[ct.c_double,ct.c_void_p]
    return f


class Attack:
    def __init__(self,lib,band):
        if not np.isfinite(band) or band<0.:
            raise ValueError('swash band')
        self.call = kernel(lib,'coast_bar')
        self.band = band
        self.rows = []

    def __call__(self,*args):
        diag = np.zeros(10)
        volume = self.call(*args,self.band,diag.ctypes.data_as(ct.c_void_p))
        assert diag[2]+1.e-6>=diag[5]>=0.
        if self.band>0.:
            assert diag[3]+diag[4]==diag[0]
        self.rows.append(diag)
        return volume


if __name__=='__main__':
    build(Path(sys.argv[1]))
