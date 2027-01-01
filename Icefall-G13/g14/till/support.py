"""Conservative material transfer conditioned on resolved glacier support.
No extrapolation across cells with zero overlap. Stop on any unsupported source."""
import argparse
import ctypes as ct
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from stage_till import HERE,LAB,ROOT,once

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np


def assemble(text):
    template='extern "C" void project('
    header=text[:text.index(template)]
    base=text[text.index(template):]
    base=once(base,template,'extern "C" int transfer_supported(')
    base=once(base,'int count,int fields,const double**src,double**dst){',
        '''int count,int before,const double*area,const double*next_area,
                 const double*H,const double*surface,const double*carried,
                 double*cover,double*inside,double*audit){''')
    return header+base[:base.index(' for(int i=0;i<count;i++)for(int f=0;')]+'''
 // C_ij is the existing nonnegative P1 overlap between destination i and
 // source j. Weight the two transported constituents by surface area or
 // supporting ice volume respectively. Normalize by source column, so
 // each source's volume is preserved even if exposed area changes.
 vector<double> norm(before,0.),weighted(before,0.);
 for(int i=0;i<count;i++){
   if(H[i]<=5.)continue;
   for(auto &a:rows[i]){
      double w=max(0.,a.second);
      norm[a.first]+=w;
      weighted[a.first]+=w*H[i];
   }
 }
 double lost_s=0.,lost_c=0.,inc=0.;
 for(int j=0;j<before;j++){
   if(norm[j]<=0.)lost_s+=area[j]*surface[j];
   if(weighted[j]<=0.)lost_c+=area[j]*carried[j];
   if(norm[j]>0.&&(surface[j]>0.||carried[j]>0.))inc=max(inc,area[j]/norm[j]);
 }
 audit[0]=lost_s;audit[1]=lost_c;audit[2]=inc;
 if(lost_s>0.||lost_c>0.)return -1;
 for(int i=0;i<count;i++){
   double s=0.,c=0.;
   if(H[i]>5.)for(auto &a:rows[i]){
      int j=a.first;
      double w=max(0.,a.second);
      if(w==0.)continue;
      s+=(w/norm[j])*(area[j]*surface[j]);
      c+=(w*H[i]/weighted[j])*(area[j]*carried[j]);
   }
   cover[i]=s/next_area[i];
   inside[i]=c/next_area[i];
 }
 return 0;
}
'''


def compile_operator(path):
    if path.resolve()!=path.absolute() or path.parent!=LAB:
        raise ValueError('Only a local till build is supported')
    root=path/'engine'
    src=(root/'project.cpp').read_bytes()
    assert src==(ROOT/'engine/project.cpp').read_bytes()
    body=assemble(src.decode())
    with (root/'support.cpp').open('x') as out:
        out.write(body)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-shared','-fPIC',
        'support.cpp','-o','support.so'],cwd=root,check=True)
    print('Built glacier support projection',hashlib.sha256(body.encode()).hexdigest())


def move(lib,src,dest,fields,H,width):
    if src.N!=len(src.area) or dest.N!=len(dest.area):
        raise ValueError('Wrong mesh sizes')
    for m in (src,dest):
        if not (m.xy.shape==(m.N,2) and m.tri.shape[1]==3 and m.tri.dtype==np.int32
            and m.area.shape==(m.N,) and (m.area>0.).all() and m.xy.dtype==np.float64
            and m.area.dtype==np.float64 and np.min(m.tri)>=0 and np.max(m.tri)<m.N
            and m.xy.min()>=0. and m.xy.max()<=width):
            raise ValueError('Bad mesh')
    a,b=fields['onice'],fields['inside']
    if a.shape!=(src.N,) or b.shape!=a.shape or H.shape!=(dest.N,):
        raise ValueError('Bad field sizes')
    for x in (a,b,H):
        if x.dtype!=np.float64 or not np.isfinite(x).all() or x.min()<0.:
            raise ValueError('Bad material or ice')
    s,c=np.empty(dest.N),np.empty(dest.N)
    book=np.zeros(3)
    p=lambda z:np.ascontiguousarray(z).ctypes.data_as(ct.c_void_p)
    n=int(max(30,np.sqrt(src.N)))
    status=lib.transfer_supported(n,ct.c_double(width/n),len(src.tri),p(src.xy),p(src.tri),
        len(dest.tri),p(dest.xy),p(dest.tri),dest.N,src.N,p(src.area),p(dest.area),
        p(H),p(a),p(b),p(s),p(c),p(book))
    if status<0:
        raise ArithmeticError(('no supporting overlap',book.tolist()))
    out=dict(onice=s,inside=c)
    for name,field in out.items():
        before=src.area@fields[name]
        after=dest.area@field
        if (not np.isfinite(field).all() or field.min()<0. or np.any(field[H<=5.])
            or abs(before-after)>max(.001,2.e-10*before)):
            raise ArithmeticError(('invalid supported transfer',name,before,after))
    return out,dict(max_column_rescaling=book[2],inside_excess_m3=dest.area@np.maximum(c-H,0.))


def controls(lib):
    from types import SimpleNamespace as Mesh
    # Two equal triangles. Source 1 only overlaps corners 0 and 2. Corner 3
    # shares an edge with the other triangle but has no area overlap with 1.
    mesh=Mesh(N=4,xy=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]]),
              tri=np.array([[0,1,2],[0,2,3]],dtype=np.int32),
              area=np.array([2.,1.,2.,1.])/6.)
    load=np.array([0.,6.,0.,0.])
    fields=dict(inside=load,onice=load)
    before=load.copy()
    out,stats=move(lib,mesh,mesh,fields,np.array([10.,0.,30.,0.]),1.)
    assert np.max(abs(mesh.area*out['onice']-np.array([.5,0.,.5,0.])))<1.e-12
    assert np.max(abs(mesh.area*out['inside']-np.array([.25,0.,.75,0.])))<1.e-12
    assert np.array_equal(before,load)
    try:
        move(lib,mesh,mesh,fields,np.array([0.,0.,0.,100.]),1.)
    except ArithmeticError as e:
        assert e.args[0][0]=='no supporting overlap'
    else:
        raise AssertionError('Loss of support was not detected')
    return dict(analytical_area=True,analytical_column=True,rejected_dry=True,book=stats)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    args=p.parse_args()
    path=LAB/args.build
    compile_operator(path)
    print(controls(ct.CDLL(str(path/'engine/support.so'))))
