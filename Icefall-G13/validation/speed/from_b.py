"""Load the frozen pre-fix revision into an isolated process for solver replay."""
import sys,subprocess,os,importlib.util,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'engine'))
def load_b():
    here=root/'evidence/early/revisionB'
    with tempfile.TemporaryDirectory() as temp:
        lib=Path(temp)/'legacyB.so'
        subprocess.run(['g++','-std=c++17','-O3','-march=native','-ffast-math','-fno-finite-math-only',
            '-fopenmp','-shared','-fPIC','-I'+str(root/'engine'),str(here/'land.cpp'),'-o',str(lib)],check=True)
        token=os.environ.get('LANDSO')
        os.environ['LANDSO']=str(lib)
        module_spec=importlib.util.spec_from_file_location('legacy_B',here/'form.py')
        module=importlib.util.module_from_spec(module_spec)
        try:module_spec.loader.exec_module(module)
        finally:
            if token is None:os.environ.pop('LANDSO')
            else:os.environ['LANDSO']=token
    return module
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Regenerate the legacy B development inputs through stage 2 only.')
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    form=load_b()
    for seed in [281115,321492]:
        dest=args.folder/str(seed)
        dest.mkdir(exist_ok=False,parents=True)
        sim=form.Island(seed,dest)
        sim.run([(120.,-2700000.,25000.,-11000000.)]);sim.save('stage1')
        sim.run([(120.,-1200000.,10000.)]);sim.save('stage2')
        sim.log.close()
