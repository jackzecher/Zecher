"""Audit embedded rock and carrier continuity on a bit-matched single advance."""
import argparse
import ctypes as ct
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

from stage_till import ROOT, LAB, HERE, once

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ.pop('LANDSO',None)
import numpy as np

METHODS=('native','before','ungated','shared')
FACES=tuple(k+'_'+side for k in METHODS for side in ('in','out'))
MIX=('incoming','outgoing','exposed','calved','stranded','accepted_in','accepted_out')
FRACTIONS=(0.,.001,.01,.10,.22,.30,.50)
THICKNESS=(0.,.05,1.,2.,8.,20.,50.)


def compile_shadow(engine):
    code=(engine/'land.cpp').read_text()
    # No separate import of production definitions or run-path modification.
    part=code[code.index('X int observe_ice('):code.index('#include "equilibrate.cpp"')]
    part=once(part,'X int observe_ice(','X int carrier_ice(')
    part=once(part,'I n_frame,D*frame){','I n_frame,D*frame,D*water){')
    anchor='     left-=dt;nst++;'
    part=once(part,anchor,'''     for(I a=0;a<m;a++){
       I k=cell[a];
       D e=E_[a]<0?0.:px[k]*x[a]-qx[k]*x[E_[a]];
       D w=W_[a]<0?0.:px[k-1]*x[W_[a]]-qx[k-1]*x[a];
       D u=N_[a]<0?0.:py[k]*x[a]-qy[k]*x[N_[a]];
       D l=S_[a]<0?0.:py[k-n]*x[S_[a]]-qy[k-n]*x[a];
       observe_water(k,NN,water,sr[a],sk[a]*x[a],cv_[a]*x[a],e,w,u,l,dt/(dx*dx));
     }
'''+anchor)
    boxes=(engine/'boxes.cpp').read_text()
    boxes=once(boxes,'int ice_transport(','int carrier_transport(')
    boxes=once(boxes,'double*book){','double*book,Solid*mix){')
    boxes=once(boxes,'flux+=q;', '''flux+=q;
            sensor_face(mix,i,j,q,H[i]);''')
    boxes=once(boxes,'book[6]+=landed[i];','''book[6]+=landed[i];
            mix[i].stranded+=(carried[i]+source[i])*A[i];''')
    boxes=once(boxes,'calved[i]+=to_sea;','''calved[i]+=to_sea;
            sensor_out(mix,i,released,r.internal.calve,emerged);''')
    boxes=once(boxes,'arrived[link.node]+=dc+ds;', '''arrived[link.node]+=dc+ds;
                sensor_in(mix,i,link.node,dc,link.receiver<0);''')
    prefix=code[:code.index('#include "watershed.hpp"')]
    prefix+=code[code.index('#ifndef TOL1'):code.index('X int glacier(')]
    src=prefix+(HERE/'carrier.inc').read_text()+'\n'+part+'\n'+boxes
    path=engine/'carrier.cpp'
    path.write_text(src)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC','carrier.cpp','-o','carrier.so'],
                   cwd=engine,check=True)
    return ct.CDLL(str(engine/'carrier.so')),hashlib.sha256(src.encode()).hexdigest()


def v(a):
    assert a.flags.c_contiguous
    return a.ctypes.data_as(ct.c_void_p)


def at(pointer,n,kind=ct.c_double):
    return np.ctypeslib.as_array(ct.cast(pointer,ct.POINTER(kind)),shape=(n,))


def duplicate(args,fields):
    other=list(args)
    src={k:at(args[k],n) for k,n in fields}
    alt={k:x.copy() for k,x in src.items()}
    for k,x in alt.items():
        other[k]=v(x)
    return other,src,alt


def exact(src,alt):
    for k,x in src.items():
        y=alt[k]
        if not np.array_equal(x,y):
            raise AssertionError(('observer mismatch',k,int(np.count_nonzero(x!=y)),abs(x-y).max(),np.flatnonzero(x!=y)[:5],x[x!=y][:5],y[x!=y][:5]))


def check(x,y,what):
    residual=abs(x-y)
    if not np.all(residual<=1.e-8+1.e-10*np.maximum(abs(x),abs(y))):
        raise AssertionError((what,np.max(residual)))
    return float(np.max(residual))


class Monitor:
    def __init__(self,lib,shadow,model):
        self.lib=lib
        self.shadow=shadow
        self.model=model
        self.part=0
        self.max_error=0.
        self.flow_error=0.
        self.frame_checks=[]

    def __getattr__(self,name):
        return getattr(self.lib,name)

    def observe_ice(self,*args):
        assert len(args)==18
        n=args[0]
        cells=n*n
        slots=args[16]
        other,src,alt=duplicate(args,[(12,cells),(13,cells),(14,8),(17,slots*7*cells)])
        prior=src[12].copy().reshape(n,n)
        # Frozen forcing for an off-line raster replay. These arrays stay
        # in the disposable laboratory and never enter a published island.
        self.forcing=dict(zip(('base','M0','dM','cap'),
                           (at(args[k],cells).copy().reshape(n,n) for k in range(2,6))))
        self.forcing.update(dict(zip(('years','step','sea','Gd','Gs','kc'),
                                  (args[k].value for k in range(6,12)))),start=prior,maxit=args[15])
        extra=np.zeros((5,n,n))
        self.initial_bed=self.model.f['bed'].copy()
        self.glacier_years=args[6].value
        self.slots=slots
        self.dx=args[1].value
        self.shadow.carrier_ice(*other,v(extra))
        code=self.lib.observe_ice(*args)
        exact(src,alt)
        # Release both redundant shadow copies before interpolation.
        del other,alt
        delta=src[12].reshape(n,n)-prior
        growth,melt,front,net,gross=extra
        remainder=delta-growth+melt+front+net
        self.raster_account=dict(cells=cells,pitch_m=self.dx,
                         maximum_m=float(abs(remainder).max()),
                         absolute_volume_m3=self.dx**2*abs(remainder).sum(),
                         mass_error_m3=self.dx**2*remainder.sum(),
                         gross_m3=.5*self.dx**2*gross.sum(),
                         net_transport_m3=self.dx**2*net.sum())
        check(np.maximum(net,0.).sum(),np.maximum(-net,0.).sum(),'raster flux')
        M=self.model.mesh
        self.h0=M.node(prior)
        self.h1=M.node(src[12].reshape(n,n))
        self.growth,self.warm,self.front,self.net,self.gross=map(M.node,extra)
        self.permanent=(self.h0>5.)&(self.h1>5.)
        self.balance=np.zeros((M.N,len(FACES)))
        self.embedded=np.zeros((M.N,len(MIX)))
        self.duration=np.zeros(M.N)
        self.source=np.zeros(M.N)
        self.calve=np.zeros(M.N)
        self.melt=np.zeros(M.N)
        self.last_C=np.zeros(M.N)
        self.years=0.
        frames=src[17].reshape(slots,7,n,n)
        for row in frames:
            self.permanent&=M.node(row[6])>=1.-1.e-7
        return code

    def ice_transport(self,*args):
        assert len(args)==24
        n=args[0]
        assert self.part<self.slots
        self.part+=1
        T=args[15].value
        h=at(args[8],n)
        active=at(args[9],n,ct.c_uint8).astype(bool)
        area=at(args[6],n)
        source=at(args[18],n)
        before=at(args[19],n).copy()
        check(before,self.last_C,'inter-frame C')
        matrix=np.zeros((n,len(FACES)))
        flags=self.shadow.graph_flux(*args[:6],*args[7:12],v(self.initial_bed),v(matrix))
        assert flags==0
        receipt=np.zeros((n,len(MIX)))
        other,src,alt=duplicate(args,[(19,n),(20,n),(21,n),(22,n),(23,24)])
        shadow=self.shadow.carrier_transport(*other,v(receipt))
        code=self.lib.ice_transport(*args)
        assert shadow==code==0
        exact(src,alt)
        self.last_C=src[19].copy()
        self.flow_error=max(self.flow_error,check(matrix[:,:2],receipt[:,-2:],'implied flow'))
        incoming,outgoing,emerge,calved,ground=receipt.T[:5]
        holder=area*before+area*source+incoming
        used=area*self.last_C+outgoing+emerge+calved+ground
        self.max_error=max(self.max_error,check(holder,used,'embedded closure'))
        check(incoming.sum(),outgoing.sum(),'embedded cancellation')
        check(incoming.sum(),src[23][2],'G13 received')
        check(matrix[:,::2].sum(axis=0),matrix[:,1::2].sum(axis=0),'graph cancellation')
        assert np.isfinite(matrix).all() and matrix.min()>=0.
        self.frame_checks.append(dict(cells=int(np.count_nonzero(holder)),
            outgoing_m3=outgoing.sum(),incoming_m3=incoming.sum(),source_m3=area@source,
            end_m3=area@self.last_C,initial_m3=area@before,melted_m3=emerge.sum(),
            front_m3=calved.sum(),off_m3=ground.sum(),gross_water_m3=T*matrix[:,0].sum()))
        self.permanent&=active
        self.years+=T
        self.duration+=active*T
        self.source+=source*area
        self.balance+=matrix*T
        self.embedded+=receipt
        self.calve+=at(args[14],n)*T*h*active
        self.melt+=at(args[13],n)*T*h*active
        return code


def dist(A,d,subset):
    vals=abs(d[subset])
    assert vals.size and np.isfinite(vals).all()
    return dict(mean_m=float(np.average(vals,weights=A[subset])),
                p95_m=float(np.percentile(vals,95)),p99_m=float(np.percentile(vals,99)),
                peak_m=float(vals.max()),area_over_ice_m2=None)


def sample(m,sha,stock):
    f=m.model.f
    A=m.model.mesh.area
    H=m.model.last['H']
    C=f['inside']
    check(H,np.where(m.h1>=1.,m.h1,0.),'G13 application of the one-metre end mask')
    check(A@C,stock['internal_m3'],'total C')
    assert stock['initial_internal_m3']==0. and m.part==m.slots
    check(m.source.sum()+stock['emerging_source_m3'],stock['wear_entrained_m3'],'total source')
    outside=C-m.last_C
    check(A@np.maximum(0.,outside),stock['emerging_source_m3'],'new contact')
    check(A@np.maximum(0.,-outside),stock['end_support_loss_m3'],'support lost')
    sel=m.permanent
    assert np.count_nonzero(sel)>0
    scale=m.glacier_years/m.years
    exact=m.h1-m.h0-m.growth
    raster=exact+m.warm+m.front+m.net
    corrected=exact+scale*(m.calve+m.melt)
    divergence={'raster':raster}
    flows=dict(zip(FACES,m.balance.T))
    for k in METHODS:
        out=(flows[k+'_out']-flows[k+'_in'])/A
        divergence[k]=corrected+scale*out
    divergence['landscape']=exact+m.calve+m.melt+(flows['native_out']-flows['native_in'])/A
    # Restrict the direct comparison to cells supported during the whole
    # interval. The transport remains unrestricted in all calculations.
    records={}
    for k,d in divergence.items():
        records[k]=dist(A,d,sel)
        records[k]['area_over_ice_m2']=A[sel&(abs(d)>H)].sum()
        records[k]['retained_over_ice_m3']=A[sel&(abs(d)>H)]@C[sel&(abs(d)>H)]
    concentration=np.divide(C,H+C,out=np.zeros_like(H),where=H+C>0.)
    qsort=[]
    for bounds,metric,name in ((FRACTIONS,concentration,'volume_fraction'),(THICKNESS,C,'thickness_m')):
        for threshold in bounds:
            where=metric>threshold
            qsort.append(dict(name=name,threshold=threshold,n=int(where.sum()),
                       area_m2=A[where].sum(),retained_m3=A[where]@C[where]))
    c=A*C
    indices=sorted({int(np.argmax(c)),int(np.argmax(C)),int(np.argmax(concentration)),
              int(np.argmax(abs(divergence['native'])*sel)),int(np.argmax(f['onice']))})
    nodes=[]
    for i in indices:
        nodes.append(dict(node=i,area_m2=A[i],H0_m=m.h0[i],H_m=H[i],
              surface_m=f['onice'][i],concentration=concentration[i],depth_m=C[i],
              retained_m3=c[i],supported=bool(sel[i]),active_years=m.duration[i],
              supplied_m3=m.source[i],boundary_adjustment_m3=outside[i]*A[i],
              received_m3=m.embedded[i,0],sent_m3=m.embedded[i,1],
              melted_m3=m.embedded[i,2],front_m3=m.embedded[i,3],off_m3=m.embedded[i,4],
              water_in_m=flows['native_in'][i]/A[i],water_out_m=flows['native_out'][i]/A[i],
              heat_m=m.melt[i],front_m=m.calve[i],growth_m=m.growth[i],
              native_net_m=m.net[i],native_heat_m=m.warm[i]+m.front[i],
              discrepancy_m={k:d[i] for k,d in divergence.items()}))
    return dict(state_sha256=sha,writables_equal=4+5*m.part,
            glacier_years=m.glacier_years,years=m.years,frames=m.frame_checks,
            local_error_m3=m.max_error,flow_error_m3yr=m.flow_error,
            peak_fraction=concentration.max(),peak_depth_m=C.max(),peak_volume_m3=c.max(),
            total_m3=c.sum(),discarded_submetre_m3=A@(m.h1-H),coarse_m3=stock['wear_entrained_m3'],
            boundary_m3=stock['emerging_source_m3']-stock['end_support_loss_m3'],
            persistent_n=int(sel.sum()),persistent_area_m2=A[sel].sum(),
            persistent_m3=c[sel].sum(),concentrations=qsort,
            raster=m.raster_account,discrepancies=records,nodes=nodes)


def single(base,seed,clock,release,observer,signature):
    import replay
    replay.args=argparse.Namespace(clock=clock,years=500.)
    model,_=replay.clock(form,'moving')
    raw=json.loads((base/f'{seed}-5-500-moving-f50-d1-{clock}-primary.json').read_text())
    before=release/str(seed)/'stage5.npz'
    assert R.hashfile(before)==raw['source_sha256'] and raw['archive_unchanged']
    out=base/f'carrier-{seed}-{clock}.json'
    if out.exists():
        raise FileExistsError(out)
    original=model.lib
    tic=time.process_time()
    try:
        with tempfile.TemporaryDirectory(dir=base) as t:
            island=model.Island.load(before,Path(t))
            island.par=dict(island.par,**raw['config'])
            m=model.lib=Monitor(original,observer,island)
            island.advance(500.)
            island.hydro()
            endpoint=replay.checksum(R.signature(island))
            assert endpoint==raw['levels'][0]['final_sha256']
            record=sample(m,endpoint,raw['levels'][0]['steps'][0]['tracer'])
            supply=m.source+island.mesh.area*np.maximum(0.,island.f['inside']-m.last_C)
            check(supply.sum(),record['coarse_m3'],'frozen source')
            np.savez(out.with_suffix('.npz'),**m.forcing,dx=m.dx,final=island.H,
                     xy=island.mesh.xy,area=island.mesh.area,source_m3=supply,
                     H=island.last['H'],inside=island.f['inside'],state=endpoint)
            record.update(seed=seed,clock=clock,observer_sha256=signature,
                    source_sha256=raw['source_sha256'],cpu_s=time.process_time()-tic,
                    peak_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.)
            island.log.close()
            print(seed,clock,'verified',endpoint,'C',record['peak_depth_m'],
                  'persistent m3',record['persistent_m3'],'native error m',record['discrepancies']['native'],
                  'cpu',record['cpu_s'],'MiB',record['peak_rss_MiB'],flush=True)
            assert R.hashfile(before)==raw['source_sha256']
            out.write_text(json.dumps(record,allow_nan=False,indent=1)+'\n')
    finally:
        model.lib=original


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('build')
    p.add_argument('release',type=Path)
    p.add_argument('--seed',type=int,required=True)
    p.add_argument('--clock',choices=['native','physical'],default='native')
    args=p.parse_args()
    assert args.build.replace('-','').isalnum()
    stage=LAB/args.build
    eng=stage/'engine'
    assert eng.resolve()==eng.absolute() and eng.is_dir()
    observer,signature=compile_shadow(eng)
    os.environ['ICE_RECURRENCE_ENGINE']=str(eng)
    sys.path.insert(0,str(ROOT/'validation'))
    import recurrence as R
    import form,world
    assert R.ENGINE==eng and R.form==form
    world.Geology=lru_cache(maxsize=1)(world.Geology)
    single(stage,args.seed,args.clock,args.release,observer,signature)

