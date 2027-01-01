"""Run the original G13 tests in an isolated build.

The legacy suite hardcodes /tmp/fx and /tmp/rep as log paths. Redirect only
those paths to this build. No test inputs, assertions or tolerances are edited.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

CASES=("test_budget.py","test_shore13.py","test_habitat.py","test_morphometry.py","tests.py")
LEGACY="""
from pathlib import Path
import runpy, form
load=form.Island.load
def local_load(cls, path, out, *args, **kwargs):
    if str(out) in ("/tmp/fx","/tmp/rep"):
        out=Path.cwd().parent/"runs"/Path(out).name
    return load(path,out,*args,**kwargs)
form.Island.load=classmethod(local_load)
runpy.run_path("tests.py",run_name="__main__")
"""

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("build",type=Path)
    a=p.parse_args()
    if a.build.resolve()==Path(__file__).resolve().parents[2]:
        p.error("select an isolated build")
    env=os.environ.copy()
    env.pop("LANDSO",None)
    env.pop("PYTHONOPTIMIZE",None)
    for key in ("NUMEXPR_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
                "OMP_NUM_THREADS","OMP_THREAD_LIMIT","NUMBA_NUM_THREADS"):
        env[key]="1"
    failures=[]
    for case in CASES:
        cmd=[sys.executable,"-B"]+(["-c",LEGACY] if case=="tests.py" else [case])
        print("Running",case,flush=True)
        out=subprocess.run(cmd,cwd=a.build/"engine",env=env)
        if out.returncode:
            failures.append((case,out.returncode))
    if failures:
        sys.exit(str(failures))
