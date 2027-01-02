"""Run each G14 unittest folder in isolation so identically named modules cannot shadow one another."""
import argparse,ast,json,os,re,subprocess,sys,time
from pathlib import Path

BASE=Path(__file__).resolve().parent


def units(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node,ast.ImportFrom) and node.module=='unittest':return True
        if isinstance(node,ast.Import) and any(n.name=='unittest' for n in node.names):return True
    return False


def main(destination,groups=None):
    destination.mkdir(parents=True,exist_ok=True)
    included=[];other=[]
    for path in sorted(BASE.rglob('test*.py')):
        if any(p in ('review','__pycache__') for p in path.relative_to(BASE).parts):continue
        (included if units(path) else other).append(path.relative_to(BASE))
    summary=dict(python=sys.version.split()[0],files=list(map(str,included)),separate=list(map(str,other)),suites=[])
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',NUMBA_NUM_THREADS='1')
    env.setdefault('LANDSO',str(BASE.parent/'runs/g14-fabric/build/engine/land.so'))
    for directory in sorted({str(p.parent) for p in included}):
        if groups and directory not in groups:continue
        args=[sys.executable,'-B','-m','unittest','discover','-v','-s','g14/'+directory]
        if directory=='regolith':
            # test_terminal loads the C observer and the instrumented engine
            # in its standalone entry point, before invoking unittest.
            assert [f.name for f in included if str(f.parent)==directory]==['test_terminal.py']
            args=[sys.executable,'-B','g14/regolith/test_terminal.py',env.get('G14_REGOLITH','runs/g14-regolith'),'-v']
        start=time.perf_counter()
        proc=subprocess.run(args,env=env,cwd=BASE.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        text=proc.stdout.decode(errors='replace')
        (destination/(directory.replace('/','-')+'.log')).write_text(text)
        total=re.findall(r'^Ran (\d+) tests? in',text,re.M)
        exceptions=re.findall(r'^.*? \.\.\. (?:skipped|unexpected success|expected failure|ERROR|FAIL).*$',text,re.M)
        n=int(total[-1]) if total else 0
        passed=bool(n and proc.returncode==0 and not exceptions and re.search(r'^OK$',text,re.M))
        summary['suites'].append(dict(directory=directory,count=n,code=proc.returncode,clean=passed,
                                      exceptions=exceptions,seconds=round(time.perf_counter()-start,3)))
        (destination/'summary.json').write_text(json.dumps(summary,indent=1)+'\n')
        print(directory,n,passed,flush=True)
    return bool(summary['suites']) and all(r['clean'] for r in summary['suites'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('groups',nargs='*')
    a=p.parse_args()
    sys.exit(0 if main(a.out,a.groups) else 1)
