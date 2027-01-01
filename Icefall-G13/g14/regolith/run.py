"""Reproduce the R1 observational pass, one physical worker at a time."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def private_environment(work):
    tmp = work/'tmp'
    tmp.mkdir(exist_ok=True)
    env = dict(os.environ)
    for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','OMP_NUM_THREADS',
                'OMP_THREAD_LIMIT','NUMEXPR_NUM_THREADS','NUMBA_NUM_THREADS',
                'VECLIB_MAXIMUM_THREADS'):
        env[key] = '1'
    env.update(TMPDIR=str(tmp.resolve()),PYTHONDONTWRITEBYTECODE='1',
        MALLOC_ARENA_MAX='1',MALLOC_MMAP_THRESHOLD_='131072',MALLOC_TRIM_THRESHOLD_='131072',
        NUMBA_CACHE_DIR=str((work/'numba-cache').resolve()),
        MPLCONFIGDIR=str((work/'matplotlib').resolve()))
    env.pop('LANDSO',None)
    return env


def stage(work,*arguments):
    while int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])<1700000:
        time.sleep(30)
    cmd = [sys.executable,'-B',str(HERE/(arguments[0]+'.py')),*map(str,arguments[1:])]
    print(' '.join(cmd),flush=True)
    subprocess.run(cmd,env=private_environment(work),check=True)
    size = sum(file.stat().st_size for file in work.rglob('*') if file.is_file())
    if size>140000000:
        raise ValueError('scratch limit')


def run(release,succession,work):
    if work.exists():
        raise FileExistsError('use a new scratch path')
    for seed in (321492,281115):
        assert (release/str(seed)/'stage6.npz').is_file()
        assert (succession/str(seed)/'cover.npz').is_file()
    work.mkdir(parents=True)
    stage(work,'prepare',work/'build')
    stage(work,'instrument',work)
    stage(work,'test_terminal',work)
    stage(work,'inventory',release,work)
    for seed in (321492,281115):
        args = release,succession,work,seed
        stage(work,'replay',*args,'--transfer')
        stage(work,'replay',*args)
        stage(work,'timeline',work,seed)
        stage(work,'terminal',*args)
        stage(work,'maps',*args)
        stage(work,'terrain',*args)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('release','succession','work'):
        p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))

