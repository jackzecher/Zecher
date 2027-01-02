"""Compile the experiment next to, and without altering, the G13 kernel."""
from pathlib import Path
import subprocess,os,argparse
D=Path(__file__).resolve().parent
def build(out):
    out.mkdir(exist_ok=True,parents=True)
    code='''#include "land.cpp"
#include "implicit.hpp"
'''
    subprocess.run([os.environ.get('CXX','g++'),'-O3','-std=c++17','-fPIC','-shared',
        '-ffp-contract=off','-march=x86-64','-fno-math-errno','-fopenmp','-I',str(D.parents[1]/'engine'),
        '-I',str(D),'-x','c++','-','-o',str(out/'trial.so')],input=code,text=True,check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);build(p.parse_args().out)
