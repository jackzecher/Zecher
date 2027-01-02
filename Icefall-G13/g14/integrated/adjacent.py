"""Progressive active-layer selection on the two development histories.

Build a separate instrumented copy for regression against the saved pivot.
The original mandatory controls and history files remain unchanged.
"""
from pathlib import Path
import argparse,subprocess,tempfile
import work_probe
from sheetbuild import change,identify
from audit import digest,write

HERE=Path(__file__).resolve().parent

def patch(body):
    body=change(body,'ten ordinary full updates','ten adjacent updates')
    body=change(body,'        I target=first[i];',r'''
        if(pivot){
          // The affine extension can cross several layers even when
          // the root lies at the first contact. Take one interface only.
          if(!std::isfinite(cut))return -16;
          I j=layer[i];
          if(!rock[i]){
            if(cut>sed[i]){
              layer[i]=first[i];rock[i]=1;++chg;
            }
          }else if(j==first[i] && cut<sed[i]){
            rock[i]=0;++chg;
          }else if(j>=0){
            D depth=cut-sed[i];
            if(j<first[i] && depth<=height[i]-base[j+1]){
              ++layer[i];++chg;report[0]++;
            }else if(depth>height[i]-base[j]){
              if(j==0)return -11;
              --layer[i];++chg;report[0]++;
            }
          }
          continue;
        }
        I target=first[i];''')
    # Fail before solid updates if the new loop runs out of passes.
    return change(body,'  Spillage event(N,p,nb,L,A,fast,q,ocean,mode,bed,sed,hist,age,freq,floodlog,dt);',r'''
  if(pivot && chg)return -17;
  Spillage event(N,p,nb,L,A,fast,q,ocean,mode,bed,sed,hist,age,freq,floodlog,dt);''')

def prepare(w,out):
    before=identify(w)
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as name:
        original=Path(name)/'control'
        work_probe.prepare(w,original)
        prior=work_probe.read(original/'probe.json')
        body=patch((original/'probe.cpp').read_text())
    src=out/'probe.cpp'
    with src.open('x') as f:f.write(body)
    so=out/'probe.so'
    subprocess.run(['g++',*before['compiler'],'-I',w/'c7','-I',w/'build/engine',src,'-o',so],check=True)
    stamp=dict(prior,source=digest(src),binary=digest(so),adjacent=digest(Path(__file__)),
               pivot_source=prior['source'],pivot_binary=prior['binary'])
    write(out/'probe.json',stamp)
    print(stamp)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('w','out'):p.add_argument(key,type=Path)
    prepare(**vars(p.parse_args()))
