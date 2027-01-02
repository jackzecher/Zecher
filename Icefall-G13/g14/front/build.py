"""Generate the moving-shore library from the immutable shared-edge reference."""
from pathlib import Path
import ctypes as ct
import hashlib
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'join'
ROOT=HERE.parents[1]
WORK=ROOT/'runs/g14-front'
OUT=HERE/'evidence'
sys.path.insert(1,str(BASE))
import model
import extended
from extended import fresh
from model import B,E,N,T,G,REAL,emit,read,rows,table,signature,grid,domain,initial
import energy

for name in ('ReachI','ReachJ'):
    if name not in E.names:
        setattr(E,name,E.size)
        E.names.append(name)
        E.size+=1

ENTRY='''auto& b=node[r?e.i:e.j];
            const R s=E-a.pos.z;
            const R depth=max(2.L*s/3.L,a.h);
            const R speed_in=std::sqrt(2.L*g*(s-depth));
            e.wave[r]=speed_in+2.L*std::sqrt(g*depth);
            e.aperture[r]=(b.pos.z>E)?s/(b.pos.z-a.pos.z):1.L;
            a.add(q,e.n*(-e.extra[r]));'''


def changed(name):
    if name=='wet.hpp':
        text=(HERE/'plane.hpp').read_text()
        text+=(HERE/'support.hpp').read_text().replace('#include "plane.hpp"','')
        return text
    text=extended.code(name)
    if name=='state.hpp':
        text=fresh(text,'MaxFlux,CountFace','MaxFlux,ReachI,ReachJ,CountFace')
        text=fresh(text,'struct Node {','struct Node {\n    bool born=false;R speed=0.;')
        text=fresh(text,'struct Edge {','''struct Edge {
    R f[2]{},upper[2]{},wave[2]{},aperture[2]{};
    bool hydro[2]{},trim[2]{};''')
        text=fresh(text,'gate,partial,active;','gate,partial,active,bank;')
    if name=='flux.hpp':
        text=fresh(text,'a.add(q,e.n*(-e.extra[r]));',ENTRY)
        text=fresh(text,'if(l.h==0.L&&r.h==0.L)return;',
                'if(!meets(e)||(l.h>0.L&&r.h>0.L&&e.f[0]+e.f[1]<=1.L))return;')
        text=fresh(text,'if(!a.h||!b.h)length*=a.h?fraction(a,b):b.h?fraction(b,a):0.L;','')
        text=fresh(text,'R q=.5L*length*c.h*v;','R q=.5L*length*e.f[r]*c.h*v;')
        text=fresh(text,'if((a.h||b.h)&&e.dual.sq()>0.L){',
                   'if(meets(e)&&(!a.h||!b.h||e.f[0]+e.f[1]>1.L)&&e.dual.sq()>0.L){')
        text=fresh(text,'if(!x.length){book[ClosedBefore]++;',
                   'if(!meets(e)||!x.length){book[ClosedBefore]++;')
    if name=='step.cpp':
        text=fresh(text,'bool both=l.h>0.L&&r.h>0.L;',
                   'bool both=l.h>0.L&&r.h>0.L&&e.f[0]+e.f[1]>1.L;')
        text=fresh(text,'x[FinalReach]=R(a.length>0.L);',
                   'x[FinalReach]=R(a.length>0.L);x[ReachI]=e.f[0];x[ReachJ]=e.f[1];')
        text=fresh(text,'namespace join {','namespace join {\n'+energy.inc)
        text=fresh(text,'d.storage(true);','d.storage(true);\n        Observer inspector(d);')
        text=fresh(text,'d.trace(dt);',
                   'if(records)inspector.start(d,dt,input);\n                d.trace(dt);\n                advance(d,dt);')
        tail='d.time=dt>=R(remain)?limit:d.time+dt;'
        text=fresh(text,tail,tail+'\n                if(records)inspector.finish(d,obs,dt,defect,final.wet);')
    return text


class Front(model.Model):
    def __init__(self,work=WORK,single=False):
        folder=work/('single' if single else 'solver')
        folder.mkdir(parents=True,exist_ok=True)
        for k in model.FILES:
            data=changed(k)
            if single and k=='step.cpp':
                mark='d.time=dt>=R(remain)?limit:d.time+dt;'
                data=fresh(data,mark,mark+'\n                break;')
            (folder/k).write_text(data)
        try:
            model.HERE=folder
            super().__init__(work)
        finally:
            model.HERE=BASE
        self.lib.geometry.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p]
        self.lib.observe.argtypes=[ct.c_void_p,ct.c_void_p]
        self.single=single
        self.clock=[]

    def geometry(self,points):
        data=np.ascontiguousarray(points,'f8')
        if data.shape!=(len(data),12):
            raise ValueError('geometric control layout')
        output=np.zeros((len(points),5),REAL)
        if self.lib.geometry(len(data),data.ctypes.data,output.ctypes.data):
            raise ArithmeticError(self.lib.reason())
        return output

    def run(self,*args,**kwargs):
        trial=super().run(*args,**kwargs)
        if self.single:
            assert len(trial.book)==1 and trial.book[0,B.Steps]==1
            self.clock.append(trial.book[0,B.Smallest])
        return trial


if __name__=='__main__':
    app=Front()
    print(app.build)
    m=grid(4,3,4.,3.,lambda x,y:.2*x+.1*y)
    r=app.run(m,[0.,.2],initial(m,np.maximum(.35-m.x[:,2],0.)))
    print('stationary',abs(r.node[1,:,N.Depth]-r.node[0,:,N.Depth]).max())
