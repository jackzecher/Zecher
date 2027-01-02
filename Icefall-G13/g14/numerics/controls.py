"""Run exactly the archived G13 controls in an isolated directory."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

from build import LAB,ROOT


if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python -B g14/numerics/controls.py <release>')
    source=Path(sys.argv[1]).resolve(strict=True)
    for seed in [321492,281115]:
        if not (source/str(seed)/'stage5.npz').is_file():
            raise FileNotFoundError(source/str(seed)/'stage5.npz')
    dst=LAB/'control'
    dst.mkdir(exist_ok=True,parents=True)
    link=dst/'release'
    if not link.exists():
        link.symlink_to(source,target_is_directory=True)
    if not link.is_symlink() or link.resolve()!=source:
        raise FileExistsError(f'Existing control link does not refer to {source}')
    for name in ('engine','validation/avalanche'):
        shutil.copytree(ROOT/name,dst/name,dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('*.so','*.pyc','__pycache__'))
    for name in ('setup.py','validation/recurrence.py'):
        shutil.copyfile(ROOT/name,dst/name)
    env=os.environ.copy()
    for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        env[k]='1'
    env.pop('ICE_RECURRENCE_ENGINE',None)
    env.pop('LANDSO',None)
    for task in [['setup.py'],['validation/recurrence.py','321492','281115'],
                 ['validation/avalanche/trial.py','321492','281115']]:
        subprocess.run([sys.executable,'-B',*task],cwd=dst,env=env,check=True)
