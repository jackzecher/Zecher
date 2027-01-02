"""Manufacture prescribed cuts on tributary trees, then recover them from the opening bed."""
from pathlib import Path
import argparse,ctypes as ct
import numpy as np
from audit import digest,write
from work_probe import read
from test_pivot import TestOperator
from test_sheets import integral
from sheetbuild import invoke,identify

D=ct.c_double

def problem(n,index):
    # Node zero is the only ocean vertex. 1 has a direct sea exit.
    rng=np.random.default_rng([7120,n,index])
    order=np.arange(n+1,dtype='i4')
    rec=order//2
    v=lambda x:np.full(n+1,x,dtype='f8')
    ocean=np.zeros(n+1,'u1');ocean[0]=1
    length=rng.uniform(40.,80.,n+1)
    area=rng.uniform(2.,10.,n+1)
    discharge=rng.uniform(.5,4.,n+1)
    source=rng.uniform(.1,.5,n+1);source[0]=0
    ks=rng.uniform(.8,2.2,n+1);kr=rng.uniform(.05,.5,n+1)
    sediment=rng.uniform(.2,2.,n+1)
    phase=rng.uniform(110.,180.,n+1)
    base=rng.uniform(.6,1.2,n+1)
    fraction=rng.uniform(0.,.65,n+1)
    edges=np.arange(0.,202.,2.)
    contrast=np.exp(rng.uniform(-1.5,1.5,len(edges)-1))
    top=(np.searchsorted(edges,phase)-1).astype('i4')
    dt=4.
    cut=rng.uniform(.05,13.,n+1);cut[0]=0
    if index%3==0:cut[1::3]=.5*sediment[1::3]
    if index%3==1:cut[1::4]=sediment[1::4]+phase[1::4]-edges[top[1::4]]+.001
    if index%3==2:cut[1::4]=sediment[1::4]+phase[1::4]-edges[top[1::4]]-.001
    if n>1 and index%2:cut[1]=-.002
    # Sum prescribed sediment and water independently of the model.
    flux=source+area*cut/dt
    for i in range(n,0,-1):
        assert flux[i]>0
        flux[rec[i]]+=flux[i]
        discharge[rec[i]]+=discharge[i]
    # Independent interval intersections, with updated supply at the join.
    closing=v(0.)
    for i in range(1,n+1):
        demand=min(cut[i],sediment[i])/ks[i]
        demand+=integral(phase[i],max(0.,cut[i]-sediment[i]),edges,contrast,kr[i],base[i],fraction[i],.9)
        q=discharge[i]
        p=q**.5*(-np.expm1(-q/2.))/length[i]
        delta=(demand/dt+flux[i]/(5.*q))/p
        assert delta>0
        # Ensure an uphill opening profile even when a recipient
        # incises much deeper than the head of a tributary.
        required=1.+max(0.,cut[rec[i]]-cut[i])
        if delta<required:
            length[i]*=required/delta
            delta=required
        closing[i]=closing[rec[i]]+delta
    opening=closing+cut
    assert (opening[1:]>opening[rec[1:]]).all()
    args=[n+1,rec,length,order,area,ocean,ocean*0,v(0.),discharge,kr,ks,D(5.),v(2.),
          D(.5),D(dt),v(0.),source,D(1200.),opening,sediment.copy(),v(0.),np.zeros(8),
          None,None,None,v(0.),v(0.),v(0.),v(0.),np.zeros(6)]
    profile=(phase,top,base,v(-5.),fraction,edges,contrast,.9)
    truth=(closing,np.maximum(0.,sediment-cut),flux[0]*dt)
    return args,profile,truth

def solve(op,n,index):
    args,profile,(surface,loose,export)=problem(n,index)
    x=[a.ctypes.data_as(ct.c_void_p) if isinstance(a,np.ndarray) else a for a in args]
    code,w=invoke(op.sheet_fluvial,x,*profile)
    bed,stock,sent,book=args[18:22]
    err=np.max(np.abs(surface-bed));store=np.max(np.abs(stock-loose))
    mismatch=abs(book[0]+book[1]-book[2])
    return dict(nodes=n,index=index,passes=code+1,work_m=w['peak_defect_m'],bed_m=err,
                stock_m=store,export_m3=abs(export-sent.sum()),closure_m3=mismatch,
                clipped_m3=book[4],crossed=w['max_transitions'],passed=bool(
                err<=1.e-8 and store<=1.e-8 and abs(export-sent.sum())<=1.e-7 and mismatch<=1.e-7
                and not book[4] and not book[5] and w['peak_defect_m']<=1.e-8))

def run(w,b,out):
    identify(w)
    stamp=read(b/'probe.json')
    assert stamp['binary']==digest(b/'probe.so')
    old=ct.CDLL(str((w/'c7/sheets.so').resolve()))
    new=TestOperator(ct.CDLL(str((b/'probe.so').resolve())))
    data={}
    for label,op in [('I6',old),('candidate',new)]:
        tests=[]
        for n in (1,7,31,127):
            for i in range(24):
                try:row=solve(op,n,i)
                except ValueError as exc:row=dict(nodes=n,index=i,passed=False,error=str(exc))
                tests.append(row)
        valid=[x for x in tests if 'error' not in x]
        data[label]=dict(tested=len(tests),passed=sum(x['passed'] for x in tests),
            failures=[x for x in tests if not x['passed']],
            maxima={key:max((x[key] for x in valid),default=None) for key in
                ('passes','work_m','bed_m','stock_m','export_m3','closure_m3','clipped_m3','crossed')})
        print(label,len(tests),data[label]['passed'],data[label]['maxima'])
    write(out,dict(code=digest(Path(__file__)),build=stamp,tests=data))
    if data['candidate']['failures']:raise AssertionError('tributaries')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('w','b','out'):p.add_argument(k,type=Path)
    run(**vars(p.parse_args()))
