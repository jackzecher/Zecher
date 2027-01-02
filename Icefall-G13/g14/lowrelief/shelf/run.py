"""Replay on checksum-identical development archives in a fresh directory."""
from argparse import ArgumentParser
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from verify import SEEDS, ARMS, HERE


def run(g13, f1, support, out, tests_only):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy()
    for prefix in ('OPENBLAS','OMP','MKL','BLIS','NUMBA'):
        env[prefix+'_NUM_THREADS'] = '1'
    env.pop('PYTHONPATH',None)
    roots = dict(G13=g13.resolve(), F1=f1.resolve())

    def child(*args):
        subprocess.run([sys.executable, '-B', *args], cwd=HERE, env=env, check=True)

    with tempfile.TemporaryDirectory(dir=out) as work:
        env['TMPDIR'] = work
        temp = Path(work)
        child('-c','import tins,sys; tins.build(tins.Path(sys.argv[1]))', work)
        lib = temp/'shelf.so'
        child('test_tins.py',lib)
        child('test_maps.py')
        if tests_only:
            return
        raw = temp/'scores'
        for seed in SEEDS:
            for arm in ARMS:
                with tempfile.TemporaryDirectory(dir=temp) as scratch:
                    child('extract.py',lib,roots[arm],str(seed),arm,scratch)
                    cmd=[scratch,roots[arm],support.resolve(),str(seed),arm,raw]
                    child('reduce.py',*cmd)
                    child('residuals.py',lib,*cmd)
                    child('exposure.py',scratch,support.resolve(),str(seed),arm,raw)
        child('assemble.py',raw,out/'evidence')
        child('check_exposure.py',out/'evidence','--raw',raw)
        child('peaks.py',out/'evidence','--g13',roots['G13'],'--f1',roots['F1'])
        child('check_peaks.py',out/'evidence')
        child('test_packet.py',out/'evidence')
        child('plate.py',out/'evidence')
        child('pond_plate.py',out/'evidence')
        child('peak_plate.py',out/'evidence')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('--g13',type=Path,default=Path('release'))
    cli.add_argument('--f1',type=Path,default=Path('runs/g14-fabric/output'))
    cli.add_argument('--support',type=Path,default=Path('runs/g14-fabric'))
    cli.add_argument('--tests-only',action='store_true')
    run(**vars(cli.parse_args()))
