"""Build a separate single-material probe retaining the I5 affine elimination."""
import argparse,subprocess
from pathlib import Path
from audit import digest,write
from work_probe import read
from sheetbuild import change,identify

def prepare(w,source,dest):
    identify(w)
    stamp=read(source/'probe.json')
    if digest(source/'probe.cpp')!=stamp['source']:raise ValueError('probe')
    raw=(w/'c7/modified.cpp').read_text()
    body=(source/'probe.cpp').read_text()
    origin='      D pre=rock[i]?sed[i]*(1.-Kr[i]/Ks[i]):0.; D K=rock[i]?Kr[i]:Ks[i];'
    assert raw.count(origin)==1
    a=body.index('      D K=rock[i]?Kr[i]:Ks[i];')
    b=body.index('      lastK[i]=K;',a)
    body=body[:a]+origin+'\n      used[i]=rock[i]?-1:-2;\n'+body[b:]
    body=change(body,'  Stack stack{count,base,factor,rotten};',
                      '  for(I i=0;i<N;i++)if(first[i]!=-1)return -20;\n  Stack stack{count,base,factor,rotten};')
    # In column0 GCC fuses the rock offset into the subtraction from h0.
    # Keeping the product for inspection prevents that contraction. Request
    # precisely the original operation here, with no numerical tolerance.
    body=change(body,'D rh=(h0-pre)*iK+',
              'D hbase=rock[i]?std::fma(-sed[i],1.-Kr[i]/Ks[i],h0):h0; D rh=hbase*iK+')
    dest.mkdir(exist_ok=False,parents=True)
    target=dest/'probe.cpp'
    with target.open('x') as f:f.write(body)
    so=dest/'probe.so'
    subprocess.run(['g++',*read(w/'sheets.json')['compiler'],'-I',w/'c7','-I',w/'build/engine',
                    target,'-o',so],check=True)
    write(dest/'probe.json',dict(stamp,original=digest(w/'c7/modified.cpp'),
          source=digest(target),binary=digest(so),transform=digest(Path(__file__))))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ['w','source','dest']:p.add_argument(key,type=Path)
    prepare(**vars(p.parse_args()))
