"""Independent face-resolved audit of transfers, collected before selecting any cut."""
from pathlib import Path
import argparse
import csv
import ctypes as ct
import gzip
import shutil
import time
import numpy as np
import model
from model import F,REAL,layout
from patches import DEFAULT,HERE,mesh,digest
from controls import emit
from condition import variant,sha,FILES
from field import integrate
from report import read,table
from pond_geometry import files


FIELDS=('count water sand granules pair block inlet exit advective jump defect before after '
        'both dry_count dry_water dry_sand dry_granules dry_pair dry_block dry_inlet dry_advective '
        'dry_jump high potential distance').split()


def instrument():
    code,original=variant(False)
    if original not in (HERE/'CONDITION.md').read_text():
        raise ValueError('unexpected kernel')
    def attach(name,tag,fragment,before=False):
        data=code[name].decode()
        if data.count(tag)!=1:
            raise ValueError('callback placement '+tag)
        out=(fragment+'\n'+tag) if before else tag+'\n'+fragment
        code[name]=data.replace(tag,out).encode()
    attach('exchange.hpp','struct Trial {',(HERE/'pond_events.inc').read_text(),True)
    attach('solver.cpp','double t=(tick+1)*p.dt;','            tape.tick(edges,tick);')
    attach('exchange.hpp','const int offset=reverse?ReturnV:SendV;',
           '    Real q_sand=x*d[Sand],q_granules=x*d[Granule];')
    attach('exchange.hpp','d.refresh(book);a.refresh(book);','''
    if(tape.out&&q>0.){
        double mean=.5*(t.ud+t.ur);
        tape.watch(0,log,reverse,q,q_sand,q_granules,
                   dt*mean*(mean>0.?t.d.A:t.a.A),.5*dt*c*(t.d.A-t.a.A),
                   L.A>0.&&R.A>0.,crest.at(d.level).A>0.&&crest.at(a.level).A>0.,
                   &a,reverse?face.a:face.c,reverse?face.b:face.d,face.L);
    }''')
    attach('exchange.hpp','Real old=d.pw,m=d.m,load=d.ps,depart=x*(d[Sand]+d[Granule]);',
           '    tape.watch(3,log,false,q,x*d[Sand],x*d[Granule]);')
    attach('block.hpp','double q=dt*((u>0.?A.A:B.A)*u+.5*f.c*(A.A-B.A));',
           '                tape.expression(f.k,dt,u,f.c,A.A,B.A);')
    attach('block.hpp','''            book.peak(MaxLocalRatio,app[i].out/app[i].water);
        }''','''
        if(tape.out)for(auto& f:links){
            auto& e=faces[f.k];
            auto& d=app[f.q>0.?e.i:e.j];
            auto& a=cells[f.q>0.?e.j:e.i];
            Real q=abs(f.q);
            bool after=f.crest.at(cells[e.i].level).A>0.&&f.crest.at(cells[e.j].level).A>0.;
            tape.watch(1,edges+f.k*nLedger,f.q<0.,q,q*d.fraction[0],q*d.fraction[1],
                       0.,0.,true,after,&a,f.q>0.?e.c:e.a,f.q>0.?e.d:e.b,e.L);
        }''')
    attach('supply.hpp','        r.refresh(book);','''
        for(auto& row:gates)if(row.f.q){
            auto& e=row.face;
            tape.watch(2,row.log,true,v*row.f.q/q,0.,0.,0.,0.,false,false,&r,e.a,e.b,e.L);
        }''')
    return code,sha(''.join(sha(code[k]) for k in FILES).encode())


class Recorder(model.Model):
    def __init__(self,work):
        folder=work/'code'
        folder.mkdir(parents=True,exist_ok=True)
        code,self.signature=instrument()
        for name,data in code.items():
            (folder/name).write_bytes(data)
        previous=model.HERE,model.BUILD
        try:
            model.HERE,model.BUILD=folder,self.signature
            super().__init__(work)
        finally:
            model.HERE,model.BUILD=previous
        self.lib.tape_start.argtypes=[ct.c_int,ct.c_int,ct.c_int,ct.c_void_p]
        self.history=[]
        self.receipt=[]
        self.by_face=[]

    def interval(self,m,init,duration,dt,**kwargs):
        if kwargs['supply']==0.:
            return super().interval(m,init,duration,dt,**kwargs)
        n=int(duration)
        stride=round(1./dt)
        if n!=duration or abs(stride*dt-1.)>1.e-14:
            raise ValueError('clock mismatch')
        size=len(FIELDS)
        observed=np.zeros((n,len(m.faces),2,size))
        self.call('tape_start',size,len(m.faces),stride,observed.ctypes.data)
        try:
            run=super().interval(m,init,duration,dt,**kwargs)
        finally:
            self.call('tape_start',size,0,0,None)
        # Every face and direction, regardless of cut membership.
        np.testing.assert_allclose(observed[:,:,:,1:4].sum(0).reshape(-1,6),run.edge[:,:6],
                                   rtol=1.e-11,atol=1.e-16)
        if not np.isfinite(observed).all():
            raise ArithmeticError('nonfinite observer')
        interior=m.bc==0
        self.receipt.append((observed[:,interior,:,15].sum(),observed[:,~interior,:,15].sum()))
        # The original orientation and both endpoints of each face are preserved.
        ids=np.asarray([int(e['edge']) for e in self.cut])
        backward=np.asarray([m.faces[k,0]!=int(e['tail']) for k,e in zip(ids,self.cut)])
        event=observed[:,ids].copy()
        event[:,backward]=event[:,backward,::-1,:]
        self.history.extend(event.sum(1,dtype=REAL))
        self.by_face.append(event.sum(0,dtype=REAL))
        return run


def pack(values,labels):
    return dict(labels,**{prefix+k:v[j] for prefix,v in zip(('','back_'),values,strict=True)
                          for j,k in enumerate(FIELDS)})


def compare(app,current,evidence,monitor,ledgers,trace):
    key=current['key']
    times=[]
    face=[]
    intervals=[]
    with gzip.open(evidence/trace['table'],'rt') as f:
        check=list(csv.DictReader(f))
    if len(app.history)!=120 or len(ledgers)!=4:
        raise ValueError('duration')
    for q,ref in zip(app.history,check,strict=True):
        second=int(ref['second'])
        actual=q[0,1]-q[1,1]
        np.testing.assert_allclose(actual,float(ref['fixed_net']),rtol=1.e-10,atol=1.e-11)
        times.append(pack(q,dict(key=key,second=second)))
    for (direct,outer),r in zip(app.receipt,ledgers,strict=True):
        np.testing.assert_allclose([direct,outer],[float(r['pair_water'])+float(r['block_water']),
                                   float(r['source_water'])],rtol=1.e-11,atol=1.e-15)
    for t,end in enumerate((1,10,30,120)):
        block=app.by_face[t]
        intervals.append(pack(block.sum(0),dict(key=key,end=end)))
        if end==120:
            for select,q in zip(app.cut,block,strict=True):
                k=int(select['edge'])
                witness=monitor[key,k]
                for j,col in enumerate(('water','sand','granules'),1):
                    np.testing.assert_allclose(q[:,j],[float(witness[col+'_forward']),
                                               float(witness[col+'_back'])],rtol=1.e-11,atol=1.e-15)
                face.append(pack(q,dict(key=key,edge=k)))
    return times,intervals,face


def index(path):
    with gzip.open(path,'rt') as f:
        return list(csv.DictReader(f))


def run(work,evidence):
    data,cases=files(work,evidence)
    base=work.parent/'pond-events'
    sources=read(evidence/'pond-trace.json')['cases']
    start=time.perf_counter()
    app=Recorder(base)
    floor=read(work.parent/'conditioned/controls.json')['floor']
    witnesses={(r['key'],int(r['edge'])):r for r in index(evidence/'pond-witness.csv.gz')}
    observed=index(evidence/'pond-balances.csv.gz')
    boundaries=index(evidence/'pond-cuts.csv.gz')
    budget=time.perf_counter()-start
    status=[]
    info=dict(signature=app.signature,sources={k:digest(HERE/k) for k in
              ('POND_EVENTS.md','pond_events.py','pond_events.inc','pond_geometry.py',
               'field.py','model.py')},cases=status)
    emit(evidence/'pond-events.json',info)
    totals=[]
    faces=[]
    for j,(case,source) in enumerate(zip(cases,sources,strict=True),1):
        key=case['key']
        current=dict(key=key,original=case['snapshots'])
        if budget>=420.:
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
            ledgers=[r for r in observed if r['key']==key and float(r['end'])<=120.]
            app.cut=[r for r in boundaries if r['key']==key and r['wet']==r['remote']=='1']
            app.history=[]
            app.receipt=[]
            app.by_face=[]
            try:
                start=time.perf_counter()
                run=integrate(app,base,item,spec,floor)
                budget+=time.perf_counter()-start
                current['replay']=run['snapshots']
                if current['replay']!=current['original']:
                    raise ArithmeticError('different compact archive')
                (base/(key+'.npz')).unlink()
                times,intervals,detail=compare(app,current,evidence,witnesses,ledgers,source)
                current['table']=f'pond-events-{j:02}.csv.gz'
                table(evidence/current['table'],times,False)
                totals.extend(intervals)
                faces.extend(detail)
                current.update(status='integrated',sha256=digest(evidence/current['table']))
            except (ValueError,ArithmeticError,AssertionError) as exc:
                current.update(status='failed',reason=str(exc))
        status.append(current)
        emit(evidence/'pond-events.json',info)
        print(key,current['status'],round(budget,2),current.get('reason',''),flush=True)
    table(evidence/'pond-event-faces.csv.gz',faces,False)
    table(evidence/'pond-event-intervals.csv.gz',totals,False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT/'pond')
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    arg=p.parse_args()
    run(arg.work,arg.evidence)
