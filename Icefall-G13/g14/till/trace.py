"""Read-only instrumentation of archived stock and finite-travel single advances."""
import argparse
import ctypes as ct
import gc
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from functools import lru_cache
from stage_till import ROOT,LAB,HERE,once

if not __debug__:
    raise RuntimeError('Checks require asserts')
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
os.environ.pop('LANDSO',None)
import numpy as np
import provenance


EVENT=('event','toe','receiver','fall_m3','inbound_m3','source_mean_m','source_high_m',
       'source_low_m','from_under_ice_m3','previous_fall_m3','bed_m','H_m','A_m2',
       'toe_bed_m','toe_ice_m','max_source_cut_m','source_nodes','receiver_final_m')
TRANSPORT=('initial_m3','source_m3','arrive_m3','send_m3','internal_m3','surface_m3',
           'exposed_m3','calved_m3','H_m','base_m')
GRAVITY=('initial_m3','arrive_m3','send_m3','terminal_m3','H_m','base_m')


def compile_trace(eng):
    # Instrument copies of the identical C++ kernels. A state hash mismatch
    # invalidates all conclusions about the corresponding uninstrumented run.
    base=(ROOT/'engine/land.cpp').read_text()
    slides=base[:base.index('#include "watershed.hpp"')]+base[base.index('X int slides('):base.index('// ---- marine:')]
    slides=once(slides,'X int slides(','''// Keep derivative arithmetic separate from the native reduction.
__attribute__((noinline)) static void record_cut(D d,D area,D height,D ice,
    D&pt,D&mx,D&mn,D&under,D&deepest,I&cnt){
    pt+=d*area*(height-.5*d);mx=max(mx,height);mn=min(mn,height-d);
    under+=ice>5.?d*area:0.;deepest=max(deepest,d);cnt++;
}
X int trace_slides(''')
    slides=once(slides,'D cnear,D hdeep){','''D cnear,D hdeep,D*trace,I cap,D*selected,D*frozen){
  I used=0;''')
    # Preserve the largest by pre-cut volume at an ice-covered toe.
    # If no such event exists, save the largest dry-toe event as a control.
    slides=once(slides,'if(V<=0)continue;', '''if(V<=0)continue;
    if((ice[i]>5.&&selected[1]<=5.)||((ice[i]>5.)==(selected[1]>5.)&&V>selected[2])){
       D info[]={D(i),ice[i],V,D(ev+1),be,phi,sc,fnear,cnear,hdeep,fx,fy,rhog,
           Sdep,trec,Aref,rnd(i),dt,sea};
       std::copy(info,info+19,selected);
       std::copy(bed,bed+N,frozen);
       std::copy(sed,sed+N,frozen+N);
       std::copy(onice,onice+N,frozen+2*N);
       std::copy(tph,tph+N,frozen+3*N);
       std::copy(coh,coh+N,frozen+4*N);
       std::fill(frozen+5*N,frozen+6*N,0.);
       for(I j:body)if(j!=i)frozen[5*N+j]=std::max(0.,e[j]-ztry[j]);
    }''')
    slides=once(slides,'D Vs=0;','''D Vs=0,pt=0,mx=-1e30,mn=1e30,under=0,deepest=0;I cnt=0;''')
    slides=once(slides,'Vs+=d*A[j];','''Vs+=d*A[j];
      record_cut(d,A[j],bed[j],ice[j],pt,mx,mn,under,deepest,cnt);''')
    slides=once(slides,'if(ice[c]>5){onice[c]+=f;continue;}', '''if(ice[c]>5){
      if(used>=cap)return -1;
      D line[]={D(ev),D(i),D(c),Vs,f,pt/Vs,mx,mn,under,onice[c],bed[c],ice[c],
                A[c],bed[i],ice[i],deepest,D(cnt),bed[c]+ice[c]+(onice[c]+f)/A[c]};
      std::copy(line,line+18,trace+18*used++);
      onice[c]+=f;continue;}''')
    slides=once(slides,'return ev;','return used;')
    transit=(eng/'boxes.cpp').read_text()
    transit=once(transit,'int ice_transport(','int trace_transport(')
    transit=once(transit,'double*book){','double*book,double*trace){')
    transit=once(transit,'D supplied=initial[i]+arrived[i];','''D supplied=initial[i]+arrived[i];
        D line[]={initial[i]-source[i]*A[i],source[i]*A[i],arrived[i],departed[i],
            carried[i]*A[i],surface[i]*A[i],landed[i]*A[i],calved[i]*A[i],active[i]?H[i]:0.,bed[i]};
        std::copy(line,line+10,trace+10*i);''')
    gravity=(eng/'equilibrate.cpp').read_text()
    gravity=once(gravity,'int equilibrate(','int trace_gravity(')
    gravity=once(gravity,'double*book){','double*book,double*trace){')
    gravity=once(gravity,'double error=abs(supplied-used),','''double line[]={initial[i]*area[i],in[i],out[i],stock[i]*area[i],H[i],bed[i]};
    std::copy(line,line+6,trace+6*i);
    double error=abs(supplied-used),''')
    transit,gravity=provenance.label_code(transit,gravity)
    text='\n'.join([slides,transit,gravity])
    cpp=eng/'trace-basal.cpp'
    if cpp.exists():
        assert cpp.read_text()==text
    else:
        cpp.write_text(text)
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-march=native','-fno-math-errno',
                    '-fopenmp','-shared','-fPIC','trace-basal.cpp','-o','trace-basal.so'],cwd=eng,check=True)
    return hashlib.sha256(text.encode()).hexdigest()


def pointer(a):
    return a.ctypes.data_as(ct.c_void_p)


class Record:
    def __init__(self,engine,trace):
        self.engine=engine
        self.trace=trace
        self.ledger=[]
        self.events=[]
        self.post=[]

    def repose(self,*args):
        # Track the late mineral-bed adjustment separately from relaxation
        # of the ice-covered layer. Hold the actual H and cargo fixed.
        def copy(k):
            return np.ctypeslib.as_array(ct.cast(args[k],ct.POINTER(ct.c_double)),
                                        shape=(int(args[0]),)).copy()
        bed=copy(9)
        sed=copy(10)
        result=self.engine.repose(*args)
        self.post.append((bed,copy(9),sed,copy(10)))
        return result

    def __getattr__(self,key):
        return getattr(self.engine,key)

    def slides(self,*args):
        cap=65536
        data=np.empty((cap,len(EVENT)))
        inputs=list(args)
        original={}
        shadow={}
        for k in (17,19,20,21,22,23):
            original[k]=np.ctypeslib.as_array(ct.cast(args[k],ct.POINTER(ct.c_double)),
                                      shape=(8 if k==23 else int(args[0]),))
            shadow[k]=original[k].copy()
            inputs[k]=pointer(shadow[k])
        self.pre_cover=self.model.f['onice'].copy()
        self.pre_inside=self.model.f.get('inside',np.zeros(int(args[0]))).copy()
        self.selected=np.zeros(19)
        self.frozen=np.zeros((6,int(args[0])))
        count=self.trace.trace_slides(*inputs,pointer(data),cap,pointer(self.selected),pointer(self.frozen))
        actual=self.engine.slides(*args)
        differences={k:(int((original[k]!=shadow[k]).sum()),float(abs(original[k]-shadow[k]).max()))
                     for k in original if not np.array_equal(original[k],shadow[k])}
        if differences:
            raise AssertionError(('shadow differs',differences))
        self.shadow_fields=len(original)
        if not 0<=count<=cap:
            raise RuntimeError('Too many ice contacts to record')
        assert len(self.events)==0
        self.events=[dict(zip(EVENT,map(float,row))) for row in data[:count]]
        self.ledger.append(('slides',None,None))
        return actual

    def ice_transport(self,*args):
        return self._entry('transport',TRANSPORT,self.trace.trace_transport,args)

    def equilibrate(self,*args):
        return self._entry('gravity',GRAVITY,self.trace.trace_gravity,args)

    def _entry(self,kind,names,solver,args):
        data=np.empty((args[0],len(names)))
        status=solver(*args,pointer(data),self.tags.start())
        if status<0:
            raise RuntimeError((kind,status))
        self.tags.stop(kind,data)
        nodes=np.flatnonzero(np.any(data[:,:-2]!=0.,axis=1))
        self.ledger.append((kind,nodes,data[nodes].copy()))
        return status

    def node(self,index):
        rows=[]
        for t,(kind,nodes,data) in enumerate(self.ledger):
            if kind=='slides':
                events=[e for e in self.events if e['receiver']==index]
                rows.append(dict(step=t,kind=kind,contacts=events,delivered_m3=sum(
                      r['inbound_m3'] for r in events)))
                continue
            where=np.searchsorted(nodes,index)
            if where==len(nodes) or nodes[where]!=index:
                continue
            row=dict(zip(TRANSPORT if kind=='transport' else GRAVITY,map(float,data[where])))
            supply=row['initial_m3']+row.get('source_m3',0.)+row['arrive_m3']
            used=row['send_m3']+sum(row.get(k,0.) for k in ('terminal_m3','internal_m3',
                                               'surface_m3','exposed_m3','calved_m3'))
            assert abs(used-supply)<=1.e-8+1.e-10*max(used,supply)
            rows.append(dict(step=t,kind=kind,residual_m3=used-supply,**row))
        return rows


def context(index,model,record):
    i=int(index)
    M,f=model.mesh,model.f
    A=M.area
    H=model.last['H']
    debris=f['onice']
    inside=f.get('inside',np.zeros(M.N))
    z=f['bed']+H+debris
    neighbours=M.nb[M.p[i]:M.p[i+1]]
    slopes=(z[i]-z[neighbours])/M.L[M.p[i]:M.p[i+1]]
    flags=[]
    for j in neighbours:
        flags.append(dict(node=int(j),bed_m=f['bed'][j],H_m=H[j],debris_m=debris[j],top_m=z[j]))
    entries=record.node(i)
    late=[]
    for a,b,c,d in record.post:
        before=a+H+debris
        after=b+H+debris
        drop=(before[i]-before[neighbours])/M.L[M.p[i]:M.p[i+1]]
        end=(after[i]-after[neighbours])/M.L[M.p[i]:M.p[i+1]]
        late.append(dict(before_bed_m=a[i],after_bed_m=b[i],before_sed_m=c[i],after_sed_m=d[i],
              slope_before=float(drop.max()),slope_after=float(end.max()),
              post_repose_change_m=f['bed'][i]-b[i]))
    return dict(node=i,x=M.xy[i,0],y=M.xy[i,1],A_m2=A[i],h_m=H[i],bed_m=f['bed'][i],
        surface_m=debris[i],surface_m3=debris[i]*A[i],nominal_ratio=debris[i]/(.34*H[i]) if H[i]>0 else None,
        inside_m=inside[i],top_m=z[i],steepest_drop=float(slopes.max()),late=late,neighbours=flags,ledger=entries)


def run(stage,seed,variant,checkpoints,source):
    import replay
    module=plain if variant=='stock' else form
    raw=json.loads((stage/f'{seed}-5-500-{variant}-f50-d1-native-primary.json').read_text())
    assert raw['archive_unchanged'] and raw['levels'][0]['calls']==1
    active=checkpoints/str(seed)/'stage5.npz'
    assert R.hashfile(active)==raw['source_sha256']
    proxy=Record(module.lib,ct.CDLL(str(stage/'engine'/'trace-basal.so')))
    module.lib=proxy
    try:
        with tempfile.TemporaryDirectory(dir=stage) as tmp:
            I=module.Island.load(active,Path(tmp))
            I.par=dict(I.par,**raw['config'])
            initial=I.f['onice'].copy()
            proxy.model=I
            if variant!='stock':
                proxy.tags=provenance.Tags(initial,I.mesh.area)
            I.advance(500.)
            I.hydro()
            checksum=replay.checksum(R.signature(I))
            expected=raw['levels'][0]['final_sha256']
            if checksum!=expected:
                raise AssertionError(('instrumentation changed state',checksum,expected))
            I.log.close()
            M,f=I.mesh,I.f
            A=M.area
            H=I.last['H']
            primary=int(np.argmax(f['onice']))
            stress=int(np.argmax(np.divide(f['onice'],.34*H,out=np.zeros(M.N),where=H>5.)))
            report=dict(seed=seed,variant=variant,trace_cpp=source,original_sha256=raw['source_sha256'],
                state_sha256=checksum,matched=True,slide_count=raw['levels'][0]['steps'][0]['new_slides'],
                contact_count=len(proxy.events),events=proxy.events,shadow_equal=proxy.shadow_fields,
                initial_surface_m3=initial@M.area,impact_m3=sum(r['inbound_m3'] for r in proxy.events),
                final_surface_m3=float(f['onice']@M.area),highest=primary,worst_load=stress,selected=[])
            if variant=='stock':
                assert abs(report['impact_m3']-report['final_surface_m3'])<=1.e-8+1.e-10*report['impact_m3']
            else:
                logged=I._cargo['rockfall_received_m3']
                assert abs(report['impact_m3']-logged)<=1.e-8+1.e-10*abs(logged)
            # Full bed, cut, stress geometry and local strength at the instant
            # just before failure. Never infer a source from its final deposit.
            if proxy.selected[2]>0.:
                labels=('toe','toe_H_m','volume_m3','event','be','phi','sc','fnear','cnear',
                        'hdeep','fx','fy','rhog','Sdep','trec','Aref','random','dt','sea')
                event=dict(zip(labels,map(float,proxy.selected)))
                volume=proxy.frozen[5]@M.area
                assert abs(event['volume_m3']-volume)<1.e-8+1.e-10*volume
                event.update(cut_nodes=int(np.count_nonzero(proxy.frozen[5])),
                             under_ice_m3=float((proxy.frozen[5]*(H>5.))@M.area))
                wet=[e for e in proxy.events if e['toe']==e['receiver'] and e['H_m']>5.]
                if wet:
                    assert max(wet,key=lambda e:e['fall_m3'])['event']==event['event']
                report['frozen']=event
                np.savez(stage/f'wedge-{seed}-{variant}.npz',
                    cover=proxy.pre_cover,embedded=proxy.pre_inside,
                    before=proxy.frozen[0],sediment=proxy.frozen[1],previous=proxy.frozen[2],
                    tanphi=proxy.frozen[3],cohesion=proxy.frozen[4],cut=proxy.frozen[5])
            report['late']=[]
            for before,after,sed0,sed1 in proxy.post:
                dy=after-before
                pressure=.34*H+f['onice']+f.get('inside',0.)
                report['late'].append(dict(moved_under_ice_m3=float(A@(np.abs(dy)*(H>5.))/2.),
                    changed_covered_km2=float(A[(dy!=0)&(f['onice']>0.)].sum()*1.e-6),
                    supported_gain_m4=float(A@(pressure*np.maximum(dy,0.))),
                    supported_loss_m4=float(A@(pressure*np.maximum(-dy,0.))),
                    rock_delta_m4=float(A@(.5*dy*(before+after))),
                    post_repose_max_m=float(abs(f['bed']-after).max())))
            cold=world.cold(I.t)
            # Short closed-domain retreat probe. Freeze end-state climate,
            # use existing local clean-ice ablation, omit accumulation.
            dT=-I.par['dT']*cold**.8+(2.5 if I.t<-2.7e6 else 0.)
            p=M.node(I.R)*(1.-.2*cold)
            ablation=np.maximum(0.,-world.massbalance(p,f['bed']+H,dT))
            np.savez(stage/f'ledger-{seed}-{variant}.npz',
                xy=M.xy,area=M.area,p=M.p,nb=M.nb,length=M.L,fw=M.fw,
                bed=f['bed'],sed=f['sed'],onice=f['onice'],inside=f.get('inside',np.zeros(M.N)),
                H=H,ablation=ablation,marine=I.last['ocean'],Gd=I.par['Gd'],Gs=I.par['Gs'])
            for i in sorted({primary,stress,raw['focus']}):
                row=context(i,I,proxy)
                row.update(initial_surface_m=float(initial[i]))
                report['selected'].append(row)
            if variant!='stock':
                report['origin']=proxy.tags.report([x['node'] for x in report['selected']],f['onice'])
            report['max_rss_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.
            print(seed,variant,'matched',checksum,primary,stress,report['impact_m3'],
                  report['final_surface_m3'],report['max_rss_MiB'],flush=True)
            (stage/f'ledger-{seed}-{variant}.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    finally:
        module.lib=proxy.engine
    assert R.hashfile(active)==raw['source_sha256']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    parser.add_argument('release',type=Path)
    parser.add_argument('--seed',type=int,default=321492)
    parser.add_argument('--variants',nargs='+',choices=['stock','moving'],default=['stock','moving'])
    args=parser.parse_args()
    assert args.build.replace('-','').isalnum()
    stage=LAB/args.build
    eng=stage/'engine'
    assert eng.resolve()==eng.absolute() and eng.is_dir()
    source=compile_trace(eng)
    os.environ['ICE_RECURRENCE_ENGINE']=str(eng)
    sys.path.insert(0,str(ROOT/'validation'))
    import recurrence as R
    import form,plain,world
    assert R.ENGINE==eng and R.form==form
    world.Geology=lru_cache(maxsize=1)(world.Geology)
    for variant in args.variants:
        run(stage,args.seed,variant,args.release,source)
        gc.collect()
