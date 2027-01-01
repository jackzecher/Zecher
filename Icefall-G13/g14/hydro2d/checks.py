"""Compare erosion-free delivery under alternative inlet conditions, widths and shutoff."""
from pathlib import Path
import hashlib,argparse,json,csv
import numpy as np
from analyse import SEEDS,BEDS,one,summary,delta,load,OBS
HERE=Path(__file__).resolve().parent

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def cut(root,s,k,dx,bed,kind):
    item=f'{k:02d}-{dx}'
    path=root/'inlet'/bed/s/str(dx)/(item+'-'+kind+'.json')
    src=root/bed/s/(item+'.npz')
    r=load(path)
    if any(digest(HERE/p)!=h for p,h in r['code'].items()):raise ValueError('changed engine')
    if r['source_sha256']!=digest(src) or r['dx']!=dx*.01:raise ValueError('source')
    with np.load(src) as z:
        if r['i']!=z['i'] or r['q']!=z['q']:raise ValueError('gauge')
        t=float(z['t'])
    row=dict(seed=s,group=bed,k=k,stratum='fail' if k<3 else 'random',dx_cm=dx,
              test=kind,i=int(r['i']),t=t,Q=r['q'],width=r['width'],source=r['source_sha256'],
              status='measured' if 'windows' in r else 'absent',observed_inlet=r['status'],
              critical_head=r['critical_head'],measured_head=r.get('observed_head'),
              critical_bands=r['critical_bands'],velocity_critical=r['critical_u'])
    if kind=='observed' and row['status']!=r['status']:raise ValueError('inlet')
    if 'windows' not in r:return row
    expected=['measured-cut','critical-cut'][kind=='critical']
    if r['mode']!=expected or r['n']!=.043:raise ValueError('setup')
    windows=r['windows']
    if len(windows)!=8:raise ValueError('time')
    prev=0.;err=0.;through=0.;correct=0.
    for i,v in enumerate(windows):
        np.testing.assert_allclose(v['inflow'],6.*r['q']*(i<4),rtol=1.e-9,atol=1.e-12)
        if min(v['east'],v['west'],v['north'],v['south'],v['after'])<0:raise ValueError('negative')
        np.testing.assert_allclose(prev,v['before'],rtol=1.e-10,atol=1.e-13)
        out=sum(v[p] for p in ['east','west','north','south'])
        through+=v['inflow']
        error=abs(prev+v['inflow']-out-v['after'])
        err=max(err,error/max(v['before'],out,v['inflow'],1.e-14))
        correct+=abs(v['correction'])
        prev=v['after']
    w=windows[3]
    row.update(downstream_fraction=w['east']/w['inflow'],lateral_fraction=(w['north']+w['south'])/w['inflow'],
        upstream_fraction=w['west']/w['inflow'],storage_change=(w['after']-w['before'])/w['inflow'],
        inlet_mps=r['critical_u'] if kind=='critical' else r['observed_u'],
        fraction_remaining=prev/w['after'] if w['after'] else None,residual_volume_m3=prev,
        inflow_m3=through,end_storage_m3=w['after'],max_relative_error=err,correction_m3=correct,
        released_downstream=sum(z['east'] for z in windows[4:])/w['after'] if w['after'] else None)
    return row

def alternative_summary(table):
    valid=[a for a in table if a['status']=='measured']
    stored=[a['fraction_remaining'] for a in valid if a['fraction_remaining'] is not None]
    return dict(n=len(table),measured=len(valid),over_90=sum(a['downstream_fraction']>.9 for a in valid),
        over_10_lateral=sum(a['lateral_fraction']>.1 for a in valid),
        over_10_remaining=sum(x>.1 for x in stored),
        above_half_remaining=sum(x>.5 for x in stored),
        median_remaining=float(np.median(stored)) if stored else None,
        highest_relative_error=max(a['max_relative_error'] for a in valid),
        corrected_m3=sum(a['correction_m3'] for a in valid))

def expanded(root,s,k,dx,bed):
    a=one(root,bed,s,k,dx,'trials')
    b=one(root,bed,s,k,dx,'broad')
    if (a['Q'],a['i'],a['t'],a['n'])!=(b['Q'],b['i'],b['t'],b['n']):raise ValueError('unpaired')
    b['test']='double'
    if a['status']==b['status']=='measured':
        p=f'{k:02d}-{dx}.npz'
        with np.load(root/'trials'/bed/s/str(dx)/p) as c,np.load(root/'broad'/bed/s/str(dx)/p) as r:
            y=r['inlet'];x=c['inlet']
            if len(y)!=len(x)*2:raise ValueError('size')
            same=np.array_equal(y,np.pad(x,[(len(x)//2,)*2,(0,0)]))
            b['inlet_identical']=bool(same)
    return a,b

def report(root,out,mode,steps):
    rows=[];stats={}
    out.mkdir(exist_ok=True,parents=True)
    for bed in BEDS:
        for dx in steps:
            if mode=='width':
                a,b=map(list,zip(*(expanded(root,s,k,dx,bed) for s in SEEDS for k in range(12))))
                stats[bed+str(dx)]=dict(narrow=summary(a),wide=summary(b),
                       change=delta(a,b),different_paired_inlets=sum(r.get('inlet_identical') is False for r in b))
                rows.extend(b)
            else:
                a,b=([cut(root,s,k,dx,bed,test) for s in SEEDS for k in range(12)] for test in ['observed','critical'])
                for v in a:
                    x=one(root,bed,v['seed'],v['k'],dx,'trials')
                    if v['status']!=x['status']:raise ValueError('new inlet')
                    if 'downstream_fraction' in v:
                        for key in ('downstream_fraction','lateral_fraction','upstream_fraction'):
                            if abs(x[key]-v[key])>1.e-10:raise ValueError('initial pulse mismatch')
                stats[bed+str(dx)]=dict(observed=alternative_summary(a),critical=alternative_summary(b),
                       change=delta(a,b))
                rows.extend(a+b)
    with (out/(mode+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        w.writeheader()
        for r in rows:w.writerow({k:format(float(v),'.10g') if isinstance(v,float) else v for k,v in r.items()})
    (out/(mode+'.json')).write_text(json.dumps(stats,indent=1,allow_nan=False)+'\n')
    print(mode,steps,len(rows),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    p.add_argument('mode',choices=['width','inlet'])
    p.add_argument('--coarse',action='store_true')
    a=p.parse_args();report(a.root,a.out,a.mode,[10] if a.coarse else [10,5])
