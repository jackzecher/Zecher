"""Read-only paired measurement of standard full histories. No row matches across changed meshes."""
import sys,json,argparse,gc
from pathlib import Path
import numpy as np
HOME=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(HOME/'validation'),str(HOME/'g14/relief')]
import measure,valleys

STEPS=(332,482,682,762,813,865)
DATES=(-2700000,-1200000,-200000,-60000,-22000,0)
PITCH=(120,120,60,30,30,20)
def quantile(z,area):
    if len(z)==0 or np.any(area<=0) or not np.isfinite(z+area).all():
        raise ValueError('invalid land or area')
    i=np.argsort(z)
    p=area[i].cumsum()
    return z[i[np.searchsorted(p,p[-1]*np.array([.05,.5,.95,.99]))]].tolist()

def read(path,i,seed):
    with np.load(path,allow_pickle=False) as a:
        if tuple(float(a[k]) for k in ('seed','t','step','pitch','level')) != (seed,DATES[i],STEPS[i],PITCH[i],1):
            raise ValueError(f'wrong clock or experiment {path}')
        z=a['f_bed'];sed=a['f_sed'];sea=a['l_ocean'].astype(bool)
        area=a['area'];H=a['l_H'];mode=a['l_mode']
        led=a['led']
        if len(led)!=STEPS[i] or led[-1,0]!=DATES[i] or not np.isfinite(led).all():
            raise ValueError('ledger')
        level=led[-1,1]
        above=(z>level)&~sea
        dry=above&(mode==0)
        if np.any(sed<0) or np.any(H<0):raise ValueError('negative inventory')
        stat=dict(step=STEPS[i],time_yr=DATES[i],pitch_m=PITCH[i],
           nodes=len(z),sha256=measure.digest(path),sea_m=float(level),
           nonmarine_km2=float(area[~sea].sum()/1e6),
           exposed_km2=float(area[above].sum()/1e6),
           ordinary_land_km2=float(area[dry].sum()/1e6),
           ordinary_bare_zero_sed_km2=float(area[dry&(sed==0)].sum()/1e6),
           ordinary_sub_cm_sed_km2=float(area[dry&(sed<.01)].sum()/1e6),
           pond_km2=float(area[(mode==2)&~sea].sum()/1e6),
           ice_over_5m_km2=float(area[(H>5)&~sea].sum()/1e6),
           mean_land_z_m=float(np.average(z[above],weights=area[above])),
           land_z_p05_50_95_99_m=quantile(z[above],area[above]),crest_m=float(z[above].max()),
           nonmarine_sed_m3=float((area*sed)[~sea].sum()),all_sed_m3=float(area@sed),
           nonmarine_ice_m3=float((area*H)[~sea].sum()),
           stored_debris_m3=float(area@a['f_onice']),max_abs_rock_residual_ratio=float(abs(led[:,6]).max()))
        if i==5:
            r=a['l_rec']; q=a['l_Q']/31560000.
            ordinary=dry&dry[r]&(q>=.03)
            drop=z-z[r];dist=np.linalg.norm(a['xy']-a['xy'][r],axis=1)
            if np.any(dist[ordinary]<=0):raise ValueError('length')
            def group(t):
                mask=ordinary & (drop>=t)
                if not mask.any():return dict(n=0,length_m=0.)
                j=np.flatnonzero(mask)
                top=j[np.argmax(drop[j]/dist[j])]
                return dict(n=len(j),length_m=float(dist[j].sum()),max_drop_m=float(drop[j].max()),
                     q_m3s_p10_50_90=np.percentile(q[j],[10,50,90]).tolist(),
                     max_grade=float(drop[top]/dist[top]),steepest_node=int(top),
                     steepest_q_m3s=float(q[top]),steepest_drop_m=float(drop[top]),
                     steepest_span_m=float(dist[top]))
            stat['supplied_links_by_drop_m']={str(t):group(t) for t in (-np.inf,10,30)}
            stat['supplied_links_by_drop_m']['all']=stat['supplied_links_by_drop_m'].pop('-inf')
        return stat

def describe(z,sec):
    if not len(sec):return []
    rc,_,_,metrics,pair,err=valleys.profiles(z,sec)
    table=[]
    for h in (60,400):
        valid=sec[:,2]>h
        ids=np.flatnonzero(valid&pair)
        for name,subset in [('all',np.flatnonzero(valid)),('both',ids),('thinned',valleys.separated(rc,ids))]:
            row=dict(group=name,elevation_above_m=h,n=len(subset),profile_error_m=err)
            for k,x in metrics.items():
                if k.startswith('relative_') and name=='all':continue
                row[k]=float(np.median(x[subset])) if len(subset)>=10 else None
            table.append(row)
    return table

def assess(run,seed,out,build):
    sys.path.insert(0,str(build/'engine'))
    import world,form,kinds,inventory,habitat,maturity
    for x in (world,form,kinds,inventory,habitat):
        if Path(x.__file__).resolve().parent!=(build/'engine').resolve():raise ValueError('wrong observer engine')
    out.mkdir(exist_ok=True,parents=True)
    work=run/str(seed)
    stamp=json.loads((work/'timing.json').read_text())
    if stamp['profile']!='standard' or stamp['seed']!=seed or len(stamp['stages'])!=6:
        raise ValueError('incomplete or other profile')
    stages=[read(work/f'stage{i+1}.npz',i,seed) for i in range(6)]
    print(seed,'ledgers verified',flush=True)
    path=work/'stage6.npz'
    measure.check_reference()
    ref,_=measure.B.load_reference()
    rep,grids,sec,jun=measure.native(path,seed,ref)
    keep='table60 grid20 screens mixed stricter_mask macro_passes native_bench_proxy_km2 elevation_sha256'.split()
    native={k:rep[k] for k in keep}
    native['flow']={k:v for k,v in rep['flow'].items() if k!='outlets'}
    native['valleys']=describe(grids['z'],sec)
    np.savez_compressed(out/'support.npz',**grids,sections=sec,junctions=jun)
    print(seed,'original screens complete',flush=True)
    del rep,grids
    gc.collect()
    maturity.function_copy(maturity.run,ROOT=out)(path)
    bio=json.loads((out/f'evidence/maturity/{seed}-stage6/maturity.json').read_text())
    stats=dict(seed=seed,engine_world_sha256=measure.digest(Path(world.__file__)),
              clock=stamp['physical_plan'],stages=stages,final=native,
              maturity={k:bio[k] for k in 'gentle_60 grass_60 grass_20 qualifying_outlets flood_network shoreline_history'.split()})
    if measure.digest(build/'engine/world.py')==measure.digest(HOME/'engine/world.py'):
        expected=json.loads((HOME/f'evidence/validation/{seed}-audit.json').read_text())
        for k in keep:
            if expected[k]!=native[k]:raise ValueError('reference mismatch '+k)
        expected=json.loads((HOME/f'evidence/maturity/{seed}-stage6/maturity.json').read_text())
        for k in stats['maturity']:
            if expected[k]!=bio[k]:raise ValueError('maturity mismatch '+k)
        stats['matched_archived_screens']=True
    measure.save(out/'score.json',stats)
    print(seed,'complete')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--build',type=Path,default=HOME)
    args=p.parse_args()
    assess(args.run,args.seed,args.out,args.build)
