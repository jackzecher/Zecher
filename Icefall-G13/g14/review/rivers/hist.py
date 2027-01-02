"""Grow one island from its first day with one thing changed at a time. Private test build only.  hist.py OUT --work BUILD --seed N [--creep measured] [--points fine|finer] [--stages N]
--creep measured   soil creeps as fast as measured on wet New Zealand slopes (Almond and others 2008), everywhere and at all times; the engine's rate is 3 to 8 times that
--points fine      the same rules on points half as far apart until 200,000 years ago: 60 m instead of 120, then 30 m instead of 60
--lift F           the faults lift the blocks F times as fast
--quiet T          the faults stop T million years ago
--debris published debris flows cut valleys from about a hectare up, E = k S^6 (A/2 ha)^0.15 (McGuire and others 2023, Struble and others 2023), on all points; the engine's own law starts at about 6 hectares
--resume DIR:N     go on from stage N of a run with the same settings that was cut short; the stages after it must come out the same
Nothing is placed, no seed is chosen, and no count of features is looked at while it runs."""
import sys,os,json,time,resource,argparse
from pathlib import Path
a=argparse.ArgumentParser();a.add_argument('out');a.add_argument('--work',required=True);a.add_argument('--seed',type=int,default=281115);a.add_argument('--creep',default='');a.add_argument('--points',default='');a.add_argument('--stages',type=int,default=6);a.add_argument('--par',default='{}');a.add_argument('--wait',default='');a.add_argument('--lift',type=float,default=1.);a.add_argument('--quiet',type=float,default=0.);a.add_argument('--keep',default='3');a.add_argument('--resume',default='');a.add_argument('--debris',default='');o=a.parse_args();assert o.seed in(281115,321492)
G=Path(os.environ['COAST_WORK'])/'gpt/Icefall-G13';sys.path.insert(0,str(G/'g14/integrated'))
import grow,coastal,trial,numpy as np
cls,plan=grow.engine(Path(o.work).resolve());import form,world
try:import river
except ImportError:river=None
coastal.Observer.mobile=True;coastal.Observer.mode='hydraulic';trial.Recorder=coastal.Observer;sys.path.insert(0,str(Path(__file__).resolve().parent));import law7;law7.use(o.work,trial)
if o.creep=='measured':river.soil=lambda M,D,veg:np.ascontiguousarray(.003+.002*veg)
if o.debris=='published':
    def debris(M,k,ua,head,ref,pw):x=np.maximum(ua-M.area,0);old=(ua/ref)**pw*-np.expm1(-(x/head)**2);new=(ua/2e4)**.15*-np.expm1(-(x/1e4)**2);return np.ascontiguousarray(k*new/np.maximum(old,1e-30))
    river.debris=debris
if o.points=='fine':plan=[[(60.,*plan[0][0][1:])],[(60.,*plan[1][0][1:])],[(30.,*plan[2][0][1:])]]+plan[3:]
if o.points=='finer':plan=[[(60.,*plan[0][0][1:])],[(30.,*plan[1][0][1:])],[(30.,*plan[2][0][1:])],[(20.,*plan[3][0][1:])],[(20.,*plan[4][0][1:])],plan[5]]
out=Path(o.out);out.mkdir(parents=True);first=1
if o.resume:
    w,k=o.resume.rsplit(':',1);first=int(k)+1;isl=cls.restart(Path(w),int(k),out);isl.par.update(json.loads(o.par))
else:isl=cls(o.seed,out,json.loads(o.par) or None)
for q in isl.geo.faults[1:]:                       # all but the slow rise of the whole region
    q['u']=q['u']*o.lift
    if o.quiet:q['t1']=min(q['t1'],-o.quiet*1e6)
if o.resume:isl.g=isl.geo.at(isl.mesh.xy)          # the rise of the land again, with the changes above
trial.attach(isl);rep=dict(vars(o),plan=plan,stages=[])
for n in range(first,o.stages+1):
    while o.wait and n==o.stages and os.system(o.wait):time.sleep(10)           # the last stage needs the most memory: a command that fails until there is room
    t=time.process_time();isl.run(plan[n-1]);m=isl.checkpoint(n);m.update(stage=n,cpu_s=time.process_time()-t,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024);(out/f'stage{n}.json').write_text(json.dumps(m,indent=1));rep['stages'].append({k:m[k] for k in('stage','step','time','nodes','pitch','bed_sha256','cpu_s','peak_mib')});(out/'report.json').write_text(json.dumps(rep,indent=1));print('SAVED',n,m['nodes'],m['bed_sha256'][:16],round(m['cpu_s']),'s',round(m['peak_mib']),'MiB',flush=True)
    if str(n) not in o.keep.split(','):                 # the full saved states are large: only those asked for are kept, the others as the arrays the counts need
        z=np.load(out/f'stage{n}.npz');np.savez_compressed(out/f'small{n}.npz',**{k:(z[k].astype('f4') if z[k].dtype==np.float64 and k not in('xy',) else z[k]) for k in('xy','tri','area','f_bed','f_sed','f_cum','f_glac','f_icemax','l_ocean','l_w','l_rec','l_Q','l_mode','l_H','t') if k in z.files});z.close()
        for q in('.npz','-restart.npz','-hist.npz'):(out/f'stage{n}{q}').unlink()
