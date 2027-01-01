"""Observe actual transfers and hydrostatic cuts each second on identical replays."""
from pathlib import Path
import argparse
import csv
import ctypes as ct
import shutil
import time
import numpy as np
import model
from model import C,S,F,REAL,layout
from patches import DEFAULT,HERE,mesh,digest
from controls import emit
from condition import variant,sha,FILES
from connectivity import near_edges
from field import integrate
from report import read,table
from pond_geometry import files
from pond_capacity import profile,network


SAMPLE="""
static thread_local int every=0;
static thread_local double *columns1=nullptr,*crossing1=nullptr;
extern "C" void sample(int stride,double* data,double* face){
    every=stride;columns1=data;crossing1=face;
}
"""
TICK="""
            if(every&&(tick+1)%every==0){
                int offset=(tick+1)/every-1;
                for(int i=0;i<nt;i++){
                    double* dst=columns1+(offset*nt+i)*8;
                    dst[0]=double(cells[i].p[V]);
                    dst[1]=cells[i].level.h;
                    for(int j=0;j<6;j++)dst[j+2]=double(cells[i].p[B0+j]);
                }
                for(int j=0;j<ne;j++){
                    Real* v=edges+j*nLedger;
                    crossing1[offset*ne+j]=double(v[SendV]-v[ReturnV]);
                }
            }
"""


def instrument():
    code,original=variant(False)
    if original not in (HERE/'CONDITION.md').read_text():
        raise ValueError('unexpected kernel')
    data=code['solver.cpp'].decode()
    for tag,addition in [('using namespace mobile;',SAMPLE),('book[Steps]++;',TICK)]:
        if data.count(tag)!=1:
            raise ValueError('callback placement')
        data=data.replace(tag,tag+'\n'+addition)
    code['solver.cpp']=data.encode()
    return code,sha(''.join(sha(code[k]) for k in FILES).encode())


class Clock(model.Model):
    def __init__(self,work):
        folder=work/'code'
        folder.mkdir(parents=True,exist_ok=True)
        code,self.signature=instrument()
        for name,b in code.items():
            (folder/name).write_bytes(b)
        previous=model.HERE,model.BUILD
        try:
            model.HERE,model.BUILD=folder,self.signature
            super().__init__(work)
        finally:
            model.HERE,model.BUILD=previous
        self.lib.sample.argtypes=[ct.c_int,ct.c_void_p,ct.c_void_p]
        self.lib.sample.restype=None
        self.series=[]

    def interval(self,m,init,duration,dt,**kwargs):
        if kwargs['supply']==0.:
            return super().interval(m,init,duration,dt,**kwargs)
        n=int(duration)
        stride=round(1./dt)
        if n!=duration or abs(stride*dt-1.)>1.e-14:
            raise ValueError('clock mismatch')
        s=np.full((n,len(m.t),8),np.nan)
        f=np.full((n,len(m.faces)),np.nan)
        self.lib.sample(stride,s.ctypes.data,f.ctypes.data)
        try:
            run=super().interval(m,init,duration,dt,**kwargs)
        finally:
            self.lib.sample(0,None,None)
        if not np.isfinite(s).all() or not np.isfinite(f).all():
            raise ArithmeticError('missing trace')
        np.testing.assert_array_equal(s[-1],np.c_[run.state[:,S.V],run.col[:,C.Depth],
                                                run.state[:,S.B0:]].astype(float))
        np.testing.assert_array_equal(f[-1],(run.edge[:,F.SendV]-run.edge[:,F.ReturnV]).astype(float))
        f[1:]=np.diff(f,axis=0)
        self.series.extend(zip(s,f))
        return run


def support(m,s):
    b=s[:,2:].astype(REAL).reshape(-1,2,3).sum(1)
    z=m.x[m.t,2].astype(REAL)+3.*b/m.area[:,None]
    return z,s[:,1].astype(REAL)


def partition(m,near,head,z,depth):
    inside=set()
    stats,edges=network(m,z,depth,head,True,True,near,inside)
    use=np.asarray([j in inside for j in range(len(m.t))],bool)
    l,r,bc=m.faces[:,:3].T
    # An internal edge leaves U with positive sign when its left cell
    # belongs to U. Supply legs and nonadjacent exits carry the same ledger.
    sign=use[l].astype('i4')
    sign[r>=0]-=use[r[r>=0]]
    sign[bc==3]-=1
    sign[(bc==1)&near]=0
    ids=np.flatnonzero(sign)
    np.testing.assert_array_equal(ids,sorted(e[0] for e in edges))
    return use,sign,ids,stats


def cross(m,near,net,change,part):
    use,sign,ids,stats=part
    actual=sign@net
    admitted=-net[m.bc==3].sum()
    close=net[near&(m.bc==1)&use[m.conn[:,0]]].sum()
    diff=change[use].sum()
    residual=admitted-close-diff-actual
    np.testing.assert_allclose(residual,0.,atol=2.e-11+1.e-10*abs(admitted))
    return actual,residual,close,diff


def diagnostic(case,m,near,history,expected):
    if len(history)!=120:
        raise ArithmeticError('missing sample')
    head=case['cap']
    fixed=partition(m,near,head,*support(m,history[-1][0]))
    np.testing.assert_allclose(fixed[3]['bound'],expected,rtol=1.e-11,atol=1.e-15)
    result=[]
    old=np.zeros(len(m.t))
    for t,(s,net) in enumerate(history,1):
        z,depth=support(m,s)
        delta=s[:,0]-old
        old=s[:,0]
        part=partition(m,near,head,z,depth)
        actual,error,_,_=cross(m,near,net,delta,part)
        fixed_net,fixed_error,local,change=cross(m,near,net,delta,fixed)
        low=z.min(1)
        bound=width=0.
        for ix in fixed[2]:
            i,j,bc,a,b,c,d=m.faces[ix]
            first=(z[i,a],z[i,b],low[i],depth[i])
            second=(z[j,c],z[j,d],low[j],depth[j]) if j>=0 else None
            w,q=profile(m.length[ix],head,first,second,True)
            bound+=q
            width+=w
        stats=part[-1]
        if stats['bound']>bound+1.e-10:
            raise ArithmeticError('fixed partition undercuts optimum')
        admitted=-net[m.bc==3].sum()
        exported=net[m.bc==1].sum()
        residual=admitted-exported-delta.sum()
        np.testing.assert_allclose(residual,0.,atol=2.e-11+1.e-10*abs(admitted))
        result.append(dict(key=case['key'],second=t,admitted=admitted,exported=exported,
                    remote=net[(m.bc==1)&~near].sum(),stored=old.sum(),error=residual,
                    connected=int(stats['bound']>0.),bound=stats['bound'],length=stats['cut_length'],
                    net=actual,residual=error,fixed_net=fixed_net,fixed_residual=fixed_error,
                    fixed_change=change,fixed_store=old[fixed[0]].sum(),fixed_close=local,
                    fixed_length=width,fixed_bound=bound))
    total=case['observations'][3]
    for name,value in [('admitted',total['total_in']),('exported',total['total_out'][0])]:
        np.testing.assert_allclose(sum(r[name] for r in result),value,atol=1.e-11,rtol=1.e-12)
    return result


def run(work,evidence):
    base=work.parent/'pond-trace'
    data,cases=files(work,evidence)
    start=time.perf_counter()
    app=Clock(base)
    floor=read(work.parent/'conditioned/controls.json')['floor']
    with (evidence/'pond-capacity.csv').open() as f:
        checks={r['key']:float(r['bound']) for r in csv.DictReader(f)
                if r['wet']=='1' and r['remote']=='1'}
    budget=time.perf_counter()-start
    status=[]
    info=dict(signature=app.signature,sources={k:digest(HERE/k) for k in
              ('POND_TRACE.md','pond_trace.py','pond_capacity.py','pond_geometry.py',
               'field.py','model.py')},cases=status)
    emit(evidence/'pond-trace.json',info)
    for j,case in enumerate(cases,1):
        key=case['key']
        current=dict(key=key,original=case['snapshots'])
        if budget>=650.:
            current.update(status='resource limit')
        else:
            seed,label,r=case['seed'],case['label'],case['radius']
            item=data[seed,label,r].copy()
            name=f'{seed}-{label}-{r}.npz'
            shutil.copyfile(work/name,base/name)
            raw=item['inlet']
            item['inlet']=dict(raw,head_ceiling=case['cap']+raw['origin_z'])
            spec={k:case[k] for k in ('key','seed','label','radius','scenario','variant',
                                       'efficiency','division','day','dt')}
            app.series=[]
            try:
                start=time.perf_counter()
                run=integrate(app,base,item,spec,floor)
                budget+=time.perf_counter()-start
                current['replay']=run['snapshots']
                if current['replay']!=current['original']:
                    raise ArithmeticError('different compact archive')
                (base/(key+'.npz')).unlink()
                m=layout(mesh(work,seed,item,2,True))
                original=mesh(work,seed,item,1,True)
                near=np.zeros(len(m.bc),bool)
                near[m.boundary]=near_edges(original,m)
                record=diagnostic(case,m,near,app.series,checks[key])
                current['table']=f'pond-trace-{j:02}.csv.gz'
                table(evidence/current['table'],record,False)
                current.update(status='integrated',sha256=digest(evidence/current['table']))
            except (ValueError,ArithmeticError,AssertionError) as exc:
                current.update(status='failed',reason=str(exc))
        status.append(current)
        emit(evidence/'pond-trace.json',info)
        print(key,current['status'],round(budget,2),current.get('reason',''),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'pond')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    arg=p.parse_args()
    run(arg.work,arg.evidence)
