"""Run python setup.py with a local C++17 compiler and OpenMP. No path rewriting."""
from pathlib import Path
import os,subprocess,tempfile
H=Path(__file__).resolve().parent;src=H/'engine'
for d in ('out','evidence','runs'): (H/d).mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=src) as td:
 for file,extra in [('land',['-march=native','-fno-math-errno','-fopenmp']),('project',[])]:
    lib=file+'.so'
    cmd=[os.getenv('CXX','g++'),'-std=c++17','-O3',*extra,'-shared','-fPIC',file+'.cpp','-o',str(Path(td)/lib)]
    print(' '.join(cmd))
    subprocess.run(cmd,cwd=src,check=True)
 for file in Path(td).glob('*.so'):os.replace(file,src/file.name)
