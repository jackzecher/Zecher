"""Inject diagnostic counters into copies of the original two local operators."""
from pathlib import Path
import argparse
import os
import subprocess


def once(s, anchor, text):
    assert s.count(anchor)==1, anchor
    return s.replace(anchor, text)


def observe(src):
    head = src[:src.index('#include "watershed.hpp"')]
    c = src[src.index('X void creep('):src.index('// ---- loose material')]
    c = once(c,'D*bed,D*sed){','D*bed,D*sed,D*initial,D*lim,D*sent,D*got,D*want){')
    c = once(c,'  for(int t=0;t<sub;t++){',
                '  for(I i=0;i<N;i++)initial[i]=sed[i];\n  for(int t=0;t<sub;t++){')
    c = once(c,'D s=0; for(I k=p[i]', '''D s=0;
        D have_i=.5*sed[i]*A[i];
        want[i]+=outf[i]; sent[i]+=min(outf[i],have_i);
        if(outf[i]>have_i)lim[i]+=1.;
        for(I k=p[i]''')
    c = once(c,'s+=(d==i)?-f:f;', 'if(d!=i)got[i]+=f; s+=(d==i)?-f:f;')
    r = src[src.index('X D repose('):src.index('// ---- finite-slope')]
    r = once(r,'const D*root){','''const D*root,const D*fw,D*sent,D*got,
        D*exhausted,D*mult,D*count,D*narrow,D*limit,D*sweep_m3){''')
    r = once(r, 'bed[i]-=v;', '''{
        int choices=0;
        for(I k=p[i];k<p[i+1];k++){
            I j=nb[k]; D excess=(bed[i]-bed[j])-t*L[k];
            if(excess>.02+.002*L[k]+(bed[i]<sea-150?.5+.01*L[k]:0.))choices++;
            if(j==b && fw[k]/L[k]<=.0200000001)narrow[i]+=v*A[i];
        }
        if(v==sed[i])exhausted[i]+=1.;
        if(choices>1)mult[i]+=1.;
        count[i]+=1.; sent[i]+=v*A[i]; got[b]+=v*A[i];
        limit[i]=max(limit[i],worst*bl*A[b]/(A[i]+A[b]));
        sweep_m3[s]+=v*A[i];
      } bed[i]-=v;''')
    return head+c+r


def prepare(work):
    folder = work/'build'
    src = folder/'engine/land.cpp'
    dest = folder/'observer.cpp'
    dest.write_text(observe(src.read_text()))
    compiler = os.environ.get('CXX','g++')
    subprocess.run([compiler,'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC',str(dest),'-o',str(dest.with_suffix('.so'))],
                   check=True)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    prepare(**vars(p.parse_args()))

