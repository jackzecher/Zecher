"""Local work-based layer selection on the two development histories.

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
    body=change(body,'ten ordinary full updates','ten local work updates')
    body=change(body,'        I target=first[i];',r'''
        if(pivot){
          // Hold the receiver and affine incoming supply fixed for
          // this prediction. The next sweep recomputes BOTH from scratch.
          if(!std::isfinite(cut))return -16;
          I j=layer[i],top=first[i];
          D raw=cut-sed[i];
          if(!rock[i] && raw<=0.)continue;
          if(rock[i] && raw>=0. && (j<0 ||
              (raw<=height[i]-base[j] && (j==top||raw>height[i]-base[j+1]))))continue;
          const D slope=dt*P[i]+(A[i]-dt*b[i])/(Kt*q[i]);
          const D rhs=(cut-lastPre[i])/lastK[i]+slope*cut;
          if(!std::isfinite(rhs)||!std::isfinite(slope)||slope<0.)return -18;
          D value=sed[i]*(1./Ks[i]+slope);
          bool hard=rhs>value;
          I target=top;
          if(hard && top>=0){
            D roof=height[i];
            for(;target>=0;--target){
              D k=stack.local(top,target,Kr[i],material[i],fraction[i]);
              if(!(k>0.))return -19;
              value+=(roof-base[target])*(1./k+slope);
              if(rhs<=value)break;
              roof=base[target];
            }
            if(target<0)return -11;
          }
          if(hard!=bool(rock[i]) || (hard && target!=j)){
            if(hard&&rock[i]&&target!=j)report[0]++;
            layer[i]=target;rock[i]=hard;++chg;
          }else{
            // Fall back to an adjacent change on a floating-point tie.
            if(!rock[i]){layer[i]=top;rock[i]=1;}
            else if(j==top && raw<0.)rock[i]=0;
            else if(j<top && raw<=height[i]-base[j+1])++layer[i];
            else if(j>0)--layer[i];
            else return -20;
            ++chg;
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
    stamp=dict(prior,source=digest(src),binary=digest(so),local_law=digest(Path(__file__)),
               pivot_source=prior['source'],pivot_binary=prior['binary'])
    write(out/'probe.json',stamp)
    print(stamp)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('w','out'):p.add_argument(key,type=Path)
    prepare(**vars(p.parse_args()))
