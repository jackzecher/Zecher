"""E2 measurements only. No generation. The output folder must be new."""
from argparse import ArgumentParser
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from early import HERE,ROOT


def run(out,g13,support):
    out=out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    env=os.environ.copy()
    for k in ('OPENBLAS','OMP','MKL','BLIS','NUMBA','NUMEXPR'):
        env[k+'_NUM_THREADS']='1'
    env.pop('PYTHONPATH',None)
    g13,support=g13.resolve(),support.resolve()
    with tempfile.TemporaryDirectory(dir=out) as temp:
        env['TMPDIR']=temp
        def call(*args):
            print(*args,flush=True)
            subprocess.run([sys.executable,'-B',*args],check=True,env=env,cwd=HERE)
        call('-m','unittest','discover','-p','test_*.py')
        call('early.py',out)
        for script in ('late.py','connection.py','interpolation.py'):
            call(script,out,'--g13',g13,'--support',support)
        call('frozen.py',out,'--g13',g13)
        call('audit.py',out)
        call('charts.py',out)
        call('switch.py',out,'--g13',g13)
    for p in sorted(out.iterdir()):
        print(p.name,'byte-identical' if p.read_bytes()==(HERE/'evidence'/p.name).read_bytes() else
              'differs from recorded bytes',flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--g13',type=Path,default=ROOT/'release')
    p.add_argument('--support',type=Path,default=ROOT/'runs/g14-fabric')
    run(**vars(p.parse_args()))
