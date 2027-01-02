"""Compare the same flow profile against independent quadrature and scalar roots."""
from pathlib import Path
import ctypes as ct,argparse
import numpy as np
from sheetbuild import ptr,identify
from test_sheets import column,curves
from audit import digest,write
from work_probe import read

class TestOperator:
    def __init__(self,so):self.so=so
    def sheet_fluvial(self,*args):
        n=args[0]
        buf=[np.empty(n,dtype=t) for t in ('f8','f8','f8','i4')]
        buf.extend([np.empty(256,dtype=t) for t in ('i4','u8')])
        return self.so.sheet_fluvial(*args,256,-1,*map(ptr,buf[:-1]),buf[-1].ctypes.data_as(ct.c_void_p))

def controls(w,build,dest):
    identify(w)
    stamp=read(build/'probe.json')
    assert stamp['binary']==digest(build/'probe.so')
    lib=ct.CDLL(str((build/'probe.so').resolve()))
    old=ct.CDLL(str(w.resolve()/'c7/column0.so'))
    test=curves(lib)
    rows=column(TestOperator(lib),old)
    write(dest,dict(build=stamp,curves=test,flow=rows))
    print(test,rows['water_off']['exact_no_cut'],rows['water_off']['exact_no_export'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('w','build','dest'):p.add_argument(name,type=Path)
    controls(**vars(p.parse_args()))
