"""Run the last 22,000 years from one shared starting state, with points m times closer together inside one square. Private test build only."""
import sys,os,json,time,resource,inspect,argparse,ctypes as ct
from pathlib import Path
a=argparse.ArgumentParser();a.add_argument('out');a.add_argument('--work',required=True);a.add_argument('--start',required=True);a.add_argument('--m',type=int,default=0);a.add_argument('--box',type=float,nargs=4)
a.add_argument('--draw',type=int,default=0);a.add_argument('--dt',type=float,default=1.);a.add_argument('--until',type=float,default=0.);a.add_argument('--check');a.add_argument('--boxes');a.add_argument('--after',type=int,default=5);a.add_argument('--who',type=int,default=0);a.add_argument('--more',default='');a.add_argument('--river',default='');a.add_argument('--shore',default='');a.add_argument('--naive',type=int,default=0);a.add_argument('--steps',type=int,default=0);a.add_argument('--settle',type=int,default=0);a.add_argument('--open',type=float,default=0.);a.add_argument('--still',type=int,default=0);a.add_argument('--rockdraw',type=int,default=0);a.add_argument('--rock',default='');a.add_argument('--dump',type=float,default=None);a.add_argument('--fast',type=int,default=0);o=a.parse_args()
G=Path(os.environ['COAST_WORK'])/'gpt/Icefall-G13';sys.path.insert(0,str(Path(os.environ['COAST_WORK'])/'code'));sys.path.insert(0,str(G/'g14/integrated'));sys.path.insert(0,str(Path(__file__).resolve().parent))
import grow,coastal,trial
import numpy as np
cls,plan=grow.engine(Path(o.work).resolve());import form,world
coastal.Observer.mobile=True;coastal.Observer.mode='hydraulic';trial.Recorder=coastal.Observer
if o.open:          # sediment that waves or a stream bring to ground above the tide goes on to the nearest open water within this many metres, instead of staying on one point
    import openwater;trial.Recorder=openwater.carried(coastal,trial,o.open,o.still)
import law7;LAW=law7.use(o.work,trial,bool(o.river))
out=Path(o.out);out.mkdir(parents=True,exist_ok=False)
class Clock:
    """Processor and wall time by part, each second counted once even when one part calls another."""
    def __init__(s):s.t={};s.stack=[];s.last=(time.process_time(),time.perf_counter())
    def tick(s):
        now=(time.process_time(),time.perf_counter())
        if s.stack:
            r=s.t.setdefault(s.stack[-1],[0.,0.,0]);r[0]+=now[0]-s.last[0];r[1]+=now[1]-s.last[1]
        s.last=now
    def wrap(s,name,f):
        def g(*x,**k):
            s.tick();s.stack.append(name);s.t.setdefault(name,[0.,0.,0])[2]+=1
            try:return f(*x,**k)
            finally:s.tick();s.stack.pop()
        return g
C=Clock()
class Lib:
    def __init__(s,l):s.__dict__['l']=l
    def __getattr__(s,k):g=C.wrap('c:'+k,getattr(s.l,k));s.__dict__[k]=g;return g
if o.river:import river;river.setup(LAW)
t0=time.perf_counter();isl=cls.restart(Path(o.start),o.after,out);say0=time.perf_counter()-t0          # --after 4 starts 60,000 years ago, --after 3 starts 200,000 years ago, both with 20 m points everywhere else
if o.settle:          # the engine settles loose slopes and beach sand every second step when steps are 250 years or shorter; this does it in every step
    src=inspect.getsource(form);w='both=dt>250 or s.step%2==1; dts=dt if dt>250 else 2*dt';assert src.count(w)==1
    import textwrap;adv=textwrap.dedent(inspect.getsource(form.Island.advance)) if hasattr(form,'Island') else None;assert adv and adv.count(w)==1;exec(compile(adv.replace(w,'both=True; dts=dt'),form.__file__,'exec'),form.__dict__);form.Island.advance=form.__dict__.pop('advance')
if o.draw:isl.seed=isl.seed+1000003*o.draw          # other random events and another scatter of points; the rock and its history stay the same
SQ=json.load(open(o.boxes)) if o.boxes else []          # several squares of finer points in one run
if o.m:form.FINE=dict(m=o.m,box=SQ if SQ else o.box,draw=o.draw)
if o.river:          # river rules for finer points, see river.py
    river.OPT=o.river
if o.rock:
    import finerock;finerock.install(isl,o.rock,o.rockdraw)
if o.dump is not None:          # keep the inputs of the two slowest steps once, at the first step past this time, for trying faster solvers on them later. Nothing in the run changes.
    def save(name,args,kinds):
        f=out/f'{name}.npz'
        if isl.t<o.dump or f.exists():return
        N=args[0];E=None;q={}
        for i,(x,k) in enumerate(zip(args,kinds)):
            if k=='x':continue
            if k in 'nd':q[f'a{i}']=x.value if hasattr(x,'value') else x;continue
            if k=='p':y=np.array((ct.c_int32*(N+1)).from_address(x.value));E=int(y[-1]);q[f'a{i}']=y;continue
            n,c={'e':(E,ct.c_int32),'E':(E,ct.c_double),'N':(N,ct.c_double),'b':(N,ct.c_uint8),'i':(N,ct.c_int32)}[k];q[f'a{i}']=np.array((c*n).from_address(x.value))
        M=isl.mesh;np.savez(f,t=isl.t,xy=M.xy,m=M.m,own=M.sq.own if getattr(M,'sq',None) is not None else np.zeros(0),**q)
    sp,cr=form.lib.spread_pc,form.lib.creep_mix
    class Tap:
        def __init__(s,l):s.__dict__['l']=l
        def __getattr__(s,k):return getattr(s.l,k)
        def spread_pc(s,*x):save('spread',x,'npeEENNNdnNNdx');return sp(*x)
        def creep_mix(s,*x):save('creep',x,'npeEENbNNddnniNN');return cr(*x)
    form.lib=Tap(form.lib)
if o.fast:          # the same two steps done the faster way, on this many threads
    own=Path(o.work)/'fast.so';quick=ct.CDLL(str(own if own.exists() else Path(os.environ['COAST_WORK'])/'fast/fast2.so'));passes=[]
    if o.river:river.quick=quick
    class Quick:
        def __init__(s,l):s.__dict__['l']=l
        def __getattr__(s,k):return getattr(s.l,k)
        def spread_pc(s,*x):r=quick.spread_m2(*x,2,1,ct.c_double(1.2));passes.append(r);return r
        def creep_mix(s,*x):return quick.creep_mix_now(*x,o.fast)
    form.lib=Quick(form.lib)
if o.shore:          # how waves cut finer points, see shoreopen.py
    sys.path.insert(0,str(Path(os.environ['COAST_WORK'])/'shore'));import shoreopen;shoreopen.install(isl,o.shore)
if o.who:            # which process changes the ground, and which one wears down the steep steps of streams. Reads only.
    MOVES=('fluvial13','lateral','lateral_mix','chutes','slips','slips_mix','dump','creep','creep_mix','slides','repose','coast13','mouths13','spread_pc','widen','retreat','chutes_more','clear_beds')
    who=dict(all={},lips={},track=[],pond=[]);lips=dict(k=None,i=None)
    class Who:
        def __init__(s,l):s.__dict__['l']=l
        def __getattr__(s,name):
            f=getattr(s.l,name)
            if name not in MOVES:return f
            def g(*x):
                k=lips['k']
                if k is None:return f(*x)
                b=isl.f['bed'];a=b[k];r=f(*x);dz=b[k]-a;e=who['all'].setdefault(name,np.zeros(len(k)));e+=dz
                if name=='fluvial13':            # still water apart from running water, and how much of the river stands in ponds
                    N=len(b);md=np.array((ct.c_uint8*N).from_address(x[6].value))[k];q0=np.array((ct.c_double*N).from_address(x[8].value))[k]/3.156e7;a_=isl.mesh.area[k]
                    for nm,m in(('ponds',md==2),('running',md==0)):e=who['all'].setdefault(nm,np.zeros(len(k)));e+=dz*m
                    who['pond'].append([isl.t,float(a_[md==2].sum()/a_.sum()),float((md==2)[q0>=.1].mean()) if (q0>=.1).any() else 0.,float((dz*a_)[md==2].sum()),float((dz*a_)[md==0].sum())])
                i=lips['i']
                for c in range(3):
                    j=i[c]
                    if len(j):e=who['lips'].setdefault(name,np.zeros(3));e[c]+=dz[j].sum()
                return r
            s.__dict__[name]=g;return g
    form.lib=Who(form.lib)
form.lib=Lib(form.lib)
import conservative
conservative.transfer=C.wrap('p:transfer',conservative.transfer);form.Mesh.__init__=C.wrap('p:mesh',form.Mesh.__init__)
for n in('shoreface','pond_head','hop','lower'):setattr(form,n,C.wrap('p:'+n,getattr(form,n)))
form.Mesh.grid=C.wrap('p:grid',form.Mesh.grid);form.Mesh.node=C.wrap('p:node',form.Mesh.node)
isl.geo.rock=C.wrap('p:rock',isl.geo.rock);isl.geo.rate=C.wrap('p:uplift',isl.geo.rate);isl.cl.rain=C.wrap('p:rain',isl.cl.rain);isl.ice=C.wrap('p:ice',isl.ice);isl.budget=C.wrap('p:budget',isl.budget)
if o.m>1:   # finer points need more passes before loose river sand comes to rest; the limit is raised, the rule is not
    src=inspect.getsource(coastal.relax);assert src.count('range(1,201)')==1;ns=coastal.__dict__;exec(src.replace('range(1,201)','range(1,20001)'),ns)
trial.attach(isl);isl.advance=C.wrap('p:advance',isl.advance)
if o.naive:form.Mesh.sq=property(lambda s:None,lambda s,x:None)
TRIM=ct.CDLL(None).malloc_trim if sys.platform=='linux' else lambda n:None
shots={};WHEN=[-130e3,-95e3,-60e3,-52.5e3,-45e3,-37.5e3,-30e3,-22e3,-16e3,-12e3,-10e3,-9e3,-8e3,-7e3,-6e3,-5e3,-4e3,-3e3,-2e3,-1e3,0.];real=isl.advance;n_=[0];hist=[]
def keep():
    M=isl.mesh;b=o.box;k=np.flatnonzero((M.xy[:,0]>b[0]-60)&(M.xy[:,0]<b[2]+60)&(M.xy[:,1]>b[1]-60)&(M.xy[:,1]<b[3]+60));return k
def advance(dt):
    if o.box and not shots and isl.pitch==20:shots[isl.t]=[isl.f[x][keep()].astype('f4') for x in('bed','sed')]
    if o.who and o.box and getattr(isl,'last',None) is not None and len(isl.last['rec'])==isl.mesh.N and isl.pitch==20:
        L=isl.last;k=keep();b=isl.f['bed'];S_=(b[k]-b[L['rec'][k]])/np.maximum(L['len'][k],1e-9);q_=L['Q'][k]/3.156e7;ok=(L['mode'][k]==0)&(L['ocean'][k]==0)&(S_>=1)
        lips['k']=k;lips['i']=[np.flatnonzero(ok&(q_>=lo)&(q_<hi)) for lo,hi in((.01,.1),(.1,1.),(1.,1e9))];who['track'].append([isl.t]+[[len(j),float((b[k[j]]-b[L['rec'][k[j]]]).sum())] for j in lips['i']])
    w=time.perf_counter();c=time.process_time();r=real(dt);n_[0]+=1
    TRIM(0)                                            # hands unused memory back to the system after every step; no number changes
    hist.append([isl.t,time.process_time()-c,time.perf_counter()-w,getattr(isl,'subf',1),isl.diffusion[-1][-1]]+[float(x) for x in r[:20]])
    if o.box and any(abs(isl.t-x)<1 for x in WHEN):shots[isl.t]=[isl.f[x][keep()].astype('f4') for x in('bed','sed')]
    if o.steps and n_[0]>=o.steps:raise StopIteration
    return r
isl.advance=advance
P=[(p,min(t,o.until) if t>o.until else t,dt*o.dt) for p,t,dt in [(20.,t,dt) for k in range(o.after,5) for p,t,dt in plan[k]]+list(plan[5])]
w0=time.perf_counter();c0=time.process_time()
try:isl.run(P)
except StopIteration:pass
wall,cpu=time.perf_counter()-w0,time.process_time()-c0
M=isl.mesh;rep=dict(fast=o.fast,m=o.m,box=SQ or o.box,draw=o.draw,dt=o.dt,naive=o.naive,rock=o.rock,rockdraw=o.rockdraw,nodes=M.N,inside=int((M.m>1).sum()) if getattr(M,'m',None) is not None else 0,steps=n_[0],t=isl.t,cpu_s=cpu,wall_s=wall,load_s=say0,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,parts={k:dict(cpu=x[0],wall=x[1],calls=x[2]) for k,x in sorted(C.t.items(),key=lambda q:-q[1][0])},history=hist,remesh_dv=isl.remesh_dv)
if o.check:
    meta=isl.checkpoint(6);want=json.loads((Path(o.check)/'stage6.json').read_text());rep['match']={k:meta['files'][k]==x for k,x in want['files'].items()};print('identical to the standard run:',rep['match'],flush=True)
else:isl.hydro()
if o.who and o.box:
    np.savez_compressed(out/'who.npz',xy=isl.mesh.xy[lips['k']].astype('f4'),**{n:x.astype('f4') for n,x in who['all'].items()});(out/'who.json').write_text(json.dumps(dict(lips={n:x.tolist() for n,x in who['lips'].items()},track=who['track'],pond=who['pond'],all={n:[float(x.mean()),float(np.abs(x).mean())] for n,x in who['all'].items()}),indent=1))
# the stone size the engine gives each stream: it follows the mean steepness of the ground upstream
L=isl.last;M=isl.mesh;_r=L['rec'];_s=np.maximum((np.maximum(isl.f['bed'],L['w'])-np.maximum(isl.f['bed'][_r],L['w'][_r]))/np.maximum(L['len'],1e-9),0.);_a=M.area*(L['ocean']==0);_g=_a*np.minimum(_s,1.5);_u=M.area.copy()
for _i in L['ord'][::-1]:
    _j=_r[_i]
    if _j!=_i:_g[_j]+=_g[_i];_u[_j]+=_u[_i]
stone=np.exp(np.interp(_g/np.maximum(_u,1e-9),[.38,.83,.95],[np.log(.03),np.log(.3),np.log(.5)])).astype('f4')
BOX=o.box
for place,o.box in [('%02d'%i,b) for i,b in enumerate(SQ)] if SQ else [('',o.box)]+[(p,json.load(open(Path(os.environ['COAST_WORK'])/'riv/valleys.json'))[p]['drawn']['box']) for p in o.more.split(',') if p] if o.box else []:
    L=isl.last;k=keep();new=np.full(M.N,-1);new[k]=np.arange(len(k));T=M.tri[(new[M.tri]>=0).all(1)]
    K,coh,cov=isl.geo.rock(isl.g,isl.f['bed']-isl.f['sed'],isl.f['cum'])
    np.savez(out/f'square{place}.npz',xy=M.xy[k],tri=new[T].astype('i4'),area=M.area[k],m=M.m[k] if getattr(M,'m',None) is not None else np.ones(len(k),'i4'),box=np.array(o.box),K=K[k].astype('f4'),expo=isl.expo[k].astype('f4'),rain=isl.rainN[k].astype('f4'),stone=stone[k],
        **{'f_'+x:isl.f[x][k] for x in isl.f},ocean=L['ocean'][k],w=L['w'][k],Q=L['Q'][k],mode=L['mode'][k],rec=np.where(new[L['rec'][k]]>=0,new[L['rec'][k]],-1),len=L['len'][k],times=np.array(sorted(shots)),**({} if place else {f'h{i}_{n}':shots[t][j] for i,t in enumerate(sorted(shots)) for j,n in enumerate(('bed','sed'))}))
o.box=BOX
if o.river:rep['river']=o.river;rep['river_notes']=river.note
if o.shore:rep['shore']=o.shore;rep['shore_notes']=shoreopen.note
(out/'report.json').write_text(json.dumps(rep,indent=1)+'\n')
print('DONE m',o.m,'nodes',M.N,'steps',n_[0],'cpu %.0f wall %.0f s peak %.0f MiB'%(cpu,wall,rep['peak_mib']),flush=True)
for k,x in list(rep['parts'].items())[:16]:print('  %-16s %7.1f s  %5.1f%%  %d'%(k,x['cpu'],100*x['cpu']/cpu,x['calls']),flush=True)
