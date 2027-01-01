"""Build a separate solver from the exact G14 F1 source, without modifying it."""
from pathlib import Path
import hashlib,os,subprocess,sys

def build(root,out):
    out.mkdir(exist_ok=True,parents=True)
    folder=(root/'engine').resolve()
    stage=(folder/'land.cpp').read_bytes()
    assert hashlib.sha256(stage).hexdigest()[:16]=='fe3c7882b44604bb'
    source=stage.decode()
    i=source.index('  int pass,chg=0;',source.index('X int fluvial13('))
    j=source.index('  Spillage event(',i)
    source=source[:i]+Path(__file__).with_suffix('.hpp').read_text()+source[j:]
    old='D dh=h1[i]-bed[i];'
    assert source.count(old)==1
    src=out/'active.cpp'
    src.write_text(source.replace(old,'D dh=-h1[i];'))
    for name,flags,limit in [('active0',['-march=native'],128),('active1',['-march=x86-64','-ffp-contract=off'],128),
                            ('abort',['-march=x86-64','-ffp-contract=off'],1)]:
        subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-fno-math-errno','-O3','-fPIC','-shared','-fopenmp',
                        *flags,'-DC9_LIMIT='+str(limit),'-I',folder,src,'-o',out/(name+'.so')],check=True)

if __name__=='__main__':build(*map(Path,sys.argv[1:]))

