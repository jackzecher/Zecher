"""Prepare a fresh I6 engine from the exact I5 recipes, then drive it once."""
from pathlib import Path
import argparse,ctypes as ct,json,subprocess,shutil,sys
import numpy as np
import contact,trial,coastal,grow
from audit import SEEDS,write,digest

HERE=Path(__file__).resolve().parent

def change(body,old,new):
    if body.count(old)!=1:raise ValueError('unexpected anchor '+old[:40])
    return body.replace(old,new)

def rebuild(src):
    # Use a separate symbol. Do not change the older callers or ABI.
    body=src.split('// G12 test ABI.')[0]
    body=change(body,'X int fluvial13(I N,','#include "sheetwork.hpp"\nX int sheet_fluvial(I N,')
    body=change(body,'D*freq,D*floodlog){','''D*freq,D*floodlog,
     const D*height,const I*first,const D*material,const D*cover,const D*fraction,
     I count,const D*base,const D*factor,D rotten,D*report){
  Stack stack{count,base,factor,rotten};
  vector<I> layer(first,first+N),used(first,first+N);
  vector<D> lastK(N),lastPre(N);
  std::fill(report,report+12,0.);
  for(I i=0;i<N;i++)if(first[i]>=0){
    I j=first[i];
    if(j>=count||height[i]<=base[j]||height[i]>base[j+1]||material[i]<=0.)return -10;
  }''')
    body=change(body,'D pre=rock[i]?sed[i]*(1.-Kr[i]/Ks[i]):0.; D K=rock[i]?Kr[i]:Ks[i];',
    '''D K=rock[i]?Kr[i]:Ks[i];
      I from=first[i],to=layer[i];
      used[i]=rock[i]?to:-2;
      if(rock[i] && from>=0 && to<from)
          K=stack.local(from,to,Kr[i],material[i],fraction[i]);
      D pre=rock[i]?sed[i]*(1.-K/Ks[i]):0.;
      if(rock[i] && from>=0 && to<from)
          pre+=stack.intercept(from,to,height[i],Kr[i],material[i],fraction[i]);
      lastK[i]=K;
      lastPre[i]=pre;''')
    body=change(body,'if(!rock[i]&&cut>sed[i]*(1+1e-12)+1e-12){rock[i]=1;chg++;}',
    '''I target=first[i];
        if(target>=0 && cut>sed[i]){
            target=stack.position(target,height[i],cut-sed[i]);
            if(target<0)return -11;
        }
        if(!rock[i]&&cut>sed[i]*(1+1e-12)+1e-12){rock[i]=1;layer[i]=target;chg++;}
        else if(rock[i]&&cut>=sed[i]&&target!=layer[i]){layer[i]=target;chg++;report[0]++;}''')
    # Validate every actual cut against the integrated work law. The
    # inherited affine solver can use a wrong material even without chg.
    body=change(body,'if(dh<0){D t=min(sed[i],-dh);sed[i]-=t;} else sed[i]+=dh;',
    '''if(mode[i]==0 && dh<0.){
        D cut=-dh,loose=min(sed[i],cut),hard=cut-loose;
        D cost=loose/Ks[i];
        I from=first[i],to=from;
        if(hard>0.){
            report[1]++;
            report[2]+=hard*A[i];
            if(from>=0){
                to=stack.position(from,height[i],hard);
                if(to<0)return -12;
                cost+=stack.cost(from,to,height[i],hard,Kr[i],material[i],fraction[i]);
                if(to!=from){
                    report[3]++;
                    report[4]+=hard*A[i];
                    report[5]+=(hard-(height[i]-base[from]))*A[i];
                    report[6]=max(report[6],D(from-to));
                }
            }else{
                cost+=hard/Kr[i];
                if(hard>cover[i])report[7]+=(hard-cover[i])*A[i];
            }
        }
        D delta=std::abs((cut-lastPre[i])-cost*lastK[i]);
        report[8]=max(report[8],delta);
        if(delta>1.e-8)report[9]++;
        if(hard>0. && used[i]!=to)report[10]++;
        report[11]+=delta*A[i];
    }
    if(dh<0){D t=min(sed[i],-dh);sed[i]-=t;} else sed[i]+=dh;''')
    return body

def prepare(root,out):
    contact.prepare(root,out)
    info=contact.identify(out)
    engine=out/'build/engine'
    target=engine/'world.py'
    old=digest(target)
    if old!=digest(root/'head/build/engine/world.py'):raise ValueError('original')
    shutil.copyfile(HERE/'sheetrock.py',engine/'sheetrock.py')
    body=change(target.read_text(),'class Geology:', 'import sheetrock\nclass Geology:')
    body=change(body,'s.mass/=s.mass.mean()','''s.mass/=s.mass.mean()
        s.broad=np.exp(sum(.32*q for q in lay[:-1]))
        s.broad/=s.broad.mean()''')
    body=change(body,'    def rate(s,g,t0,t1):','''        sheetrock.sample(s,g,z,c)
    def rate(s,g,t0,t1):''')
    target.write_text(body)
    # Avoid modifying the original C7 library used by baseline controls.
    work=out/'c7'
    src=work/'modified.cpp'
    new=work/'sheets.cpp'
    with new.open('x') as f:f.write(rebuild(src.read_text()))
    shutil.copyfile(HERE/'sheetwork.hpp',work/'sheetwork.hpp')
    flags=['-O3','-std=c++17','-fno-math-errno','-fopenmp','-shared','-fPIC','-march=native']
    subprocess.run(['g++',*flags,'-I',engine,new,'-o',work/'sheets.so'],check=True)
    receipt=dict(label='I6',previous=info,initial_material=old,compiler=flags,
        code={k:digest(HERE/k) for k in ['sheetrock.py','sheetwork.hpp','sheetbuild.py','contact.py','grow.py']},
        files={str(p.relative_to(out)):digest(p) for p in [target,engine/'sheetrock.py',src,new,
                     work/'sheetwork.hpp',work/'sheets.so',out/'contact.json']})
    write(out/'sheets.json',receipt)
    print(receipt,flush=True)

def identify(w):
    receipt=json.loads((w/'sheets.json').read_text())
    if receipt['previous']!=contact.identify(w):raise ValueError('wrong base')
    for base,name in [(HERE,'code'),(w,'files')]:
        for k,v in receipt[name].items():
            if digest(base/k)!=v:raise ValueError('changed '+k)
    return receipt

LABELS=('reassigned','rock_vertices','rock_m3','across','across_m3','past_first_m3','max_transitions',
        'unresolved_basal_m3','peak_defect_m','defects_over_1e8th_m','different_segment','absolute_defect_m3')

def ptr(a):
    if not a.flags.c_contiguous or a.dtype not in (np.float64,np.int32):raise TypeError(a.dtype)
    return a.ctypes.data_as(ct.c_void_p)

def invoke(fn,args,a,idx,bg,dist,fraction,edges,factors,limit):
    n=args[0]
    if (any(v.shape!=(n,) for v in (a,idx,bg,dist,fraction)) or idx.dtype!=np.int32 or
        len(edges)!=len(factors)+1 or len(args)!=30):raise ValueError('input dimensions')
    diagnostics=np.zeros(len(LABELS))
    status=fn(*args,ptr(a),ptr(idx),ptr(bg),ptr(dist),ptr(fraction),len(factors),
              ptr(edges),ptr(factors),ct.c_double(limit),ptr(diagnostics))
    if status<0 or not np.isfinite(diagnostics).all():raise ValueError(('column',status))
    return status,dict(zip(LABELS,diagnostics.tolist()))

class Bedrock(coastal.Observer):
    mode='hydraulic'
    mobile=True
    so=None
    def fluvial13(self,*args):
        m=self.model
        phase,ids,material,distance=m.g['_sheet']
        fraction=1.-np.exp(-m.f['rot']/4.)
        val,record=invoke(self.so.sheet_fluvial,args,phase,ids,material,distance,fraction,
                           *m.geo.strata,m.par['Krot'])
        self.row['sheets']=record
        return val

def run(w,s):
    if s not in SEEDS:raise ValueError('development')
    identify(w)
    Bedrock.so=ct.CDLL(str(w.resolve()/'c7/sheets.so'))
    trial.Recorder=Bedrock
    grow.grow(w,s,'primary',model='I6',observer=trial.attach)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='action',required=True)
    c=sub.add_parser('prepare')
    c.add_argument('root',type=Path)
    c.add_argument('out',type=Path)
    c=sub.add_parser('run')
    c.add_argument('w',type=Path)
    c.add_argument('s',type=int,choices=SEEDS)
    a=vars(p.parse_args())
    {'prepare':prepare,'run':run}[a.pop('action')](**a)
