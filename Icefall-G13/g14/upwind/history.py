"""Run F1 with C2 replacing only the spreading operator. Stage 1, one process per draw."""
import argparse, ctypes as ct, json, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'portability'))
from shore_probe import setup,sha


def run(build,reference,work,linear,draw,seed,footprint,division,steps):
    tic=time.perf_counter()
    np,form,folder=setup(build,reference,draw)
    from finite import solve
    from krylov import GMRES
    gm=GMRES(linear)
    work.mkdir(exist_ok=False,parents=True)
    island=form.Island(seed,work,log=False)
    island.pitch=120.
    island.start(120.,-1.1e7)
    report=json.loads((folder/'audit.json').read_text())
    initial=sha(island.f['bed'].tobytes())
    if seed==281115:
        assert report['epochs']['0']['bed']==initial
        for k,h in report['mesh'].items():
            assert sha(vars(island.mesh)[k].tobytes())==h
    assert division in (1,2,4,8)
    assert 1<=steps<=332*division
    latest=[]
    def spread(n,p,j,L,w,A,m,h,dt,limit,z,s,relax,metrics):
        def view(ptr,size,typ=ct.c_double):
            return np.ctypeslib.as_array(ct.cast(ptr,ct.POINTER(typ)),shape=(size,))
        rows=view(p,n+1,ct.c_int)
        nn=int(rows[-1])
        c=dict(p=rows,nb=view(j,nn,ct.c_int),L=view(L,nn),fw=view(w,nn),area=view(A,n),
               mob=view(m,n),pot=view(h,n),bed=view(z,n),sed=view(s,n))
        gm.iterations.clear()
        bed,sed,info=solve(c,dt=dt.value,footprint=footprint,linear=gm)
        c['bed'][:]=bed
        c['sed'][:]=sed
        its=sum(gm.iterations)
        info.update(iterations=its)
        latest.append(info)
        # form only consumes the convergence fields. Do not assert an
        # old direction tie count, an old cap count or an initial residual.
        view(metrics,8)[:]=[info['active'],2*info['edges'],-1,info['residual_m'],1.e-8,-1,-1,its]
        return its
    if footprint!='control':form.lib.spread_pc=spread
    header=dict(draw=draw,binary=report['binary'],footprint=footprint,seed=seed,steps=steps,division=division,initial=initial)
    (work/'setup.json').write_text(json.dumps(header)+'\n')
    samples=np.arange(0,steps+1,division)
    bed0=island.f['bed'].copy()
    archive=np.lib.format.open_memmap(work/'bed.npy',mode='w+',dtype='f8',shape=(len(samples),len(bed0)))
    archive[0]=bed0
    with open(work/'records.jsonl','x') as f:
        for i in range(1,steps+1):
            latest.clear()
            try:
                island.advance(25000./division)
            except Exception as error:
                (work/'failure.json').write_text(json.dumps(dict(step=i,error=repr(error)))+'\n')
                raise
            bed=island.f['bed']
            if i%division==0:archive[i//division]=bed
            if footprint=='control' and seed==281115 and division==1 and str(i) in report['epochs']:
                assert report['epochs'][str(i)]['bed']==sha(bed.tobytes())
            land=island.last['ocean']==0
            r=dict(step=i,wall=time.perf_counter()-tic,bed=sha(bed.tobytes()),solves=latest,
                   land=float(island.mesh.area[land].sum()/1e6),max=float(bed.max()),
                   ledger=np.asarray(island.led[-1]).tolist())
            print(json.dumps(r,allow_nan=False),file=f,flush=True)
            if i in (1,9,50,73,74) or i%20==0 or i==steps:
                print(i,r['bed'],round(r['land'],3),round(r['wall'],1),flush=True)
    archive.flush()


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for k in ['build','reference','work','linear']:a.add_argument(k,type=Path)
    for k,v in dict(draw=0,seed=281115,steps=332,division=1).items():a.add_argument('--'+k,type=int,default=v)
    a.add_argument('--footprint',choices=('control','original','full'),default='original')
    run(**vars(a.parse_args()))
