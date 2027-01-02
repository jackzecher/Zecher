"""Paired transport, convergence and sensitivity checks on the complete patch panel."""
from pathlib import Path
import hashlib,argparse,json,csv
import numpy as np
from energy import alternative
SEEDS=('281115','321492')
BEDS=('ref','curve')
OBS=['downstream_fraction','along_fraction','lateral_fraction','upstream_fraction','storage_change']

def load(path):
    return json.loads(path.read_text())

def one(root,group,seed,k,dx,test):
    name=f'{k:02d}-{dx}'
    folder=root/test/group/seed/str(dx)
    meta=load(folder/'configuration.json')
    r=load(folder/(name+'.json'))
    if meta['seed']!=int(seed) or meta['dx_cm']!=dx or meta['seconds']!=24 or len(meta['sites'])!=12:
        raise ValueError('unmatched experiment '+str(folder))
    p=(root/'wide' if test=='broad' else root)/group/seed/(name+'.npz')
    if hashlib.sha256(p.read_bytes()).hexdigest()!=r['source_sha256']:
        raise ValueError('different observation')
    with np.load(p) as f:
        a={n:f[n] for n in f.files}
    if (int(a['i']),float(a['t']))!=tuple(meta['sites'][k]):raise ValueError('site')
    _,bound=alternative(a)
    attr=dict(seed=seed,group=group,k=k,stratum='fail' if k<3 else 'random',dx_cm=dx,
              test=test,n=meta['rough'],i=int(a['i']),t=float(a['t']),Q=float(a['q']),
              slope=float(a['slope']),width=float(a['half_width'])*2,source=r['source_sha256'],
              status=r.get('inlet',r.get('error')))
    if 'windows' not in r:return attr
    a0=r['windows'][0]
    last=r['windows'][-1]
    rates=np.array([[w[k] for k in OBS] for w in r['windows']])
    if not np.allclose(rates[:,[0,2,3,4]].sum(axis=1),1.,rtol=1.e-9,atol=1.e-11):
        raise ValueError('accounting failure')
    fields={k:last[k] for k in OBS}
    fields.update(inlet_mps=r['entry_v_mps'],Fr=r['entry_Fr'],diff_critical_m=bound['head_delta_m'],
        velocity_head_m=r['entry_velocity_head_m'],crosses=int(r['inlet_crosses_knot'] or r['outlet_crosses_knot']),
        at_6s=a0['downstream_fraction'],at_12s=rates[1,0],at_18s=rates[2,0],
        abs_delta_last=abs(rates[3,0]-rates[2,0]),turnover=last['depth_change_m3']/last['inflow'],
        integrated_downstream=r['total_downstream_fraction'],retained_m3=r['volume'],
        stop_faces=r['stop_face_share'],peak_depth=r['peak_depth_m'],
        altered_mass_m3=sum(w['correction'] for w in r['windows']),
        max_relative_error=max(abs(w['residual'])/w['inflow'] for w in r['windows']))
    return dict(**attr,**fields)

def summary(rows):
    def dist(raw):
        n=np.asarray(raw)
        if not len(n):return None
        return [float(x) for x in np.percentile(n,[0,25,50,75,100])]
    measured=[a for a in rows if a['status']=='measured']
    def n(key,t):return int(sum(a[key]>t for a in measured))
    stats={k:dist([x[k] for x in measured]) for k in OBS+['turnover','Fr','abs_delta_last','inlet_mps']}
    return dict(observed=len(rows),missing=sum(a['status']=='absent' for a in rows),runs=len(measured),
                numerical_failures=[a for a in rows if a['status'] not in ('absent','measured')],
                above_half_lateral=n('lateral_fraction',.5),over_tenth_lateral=n('lateral_fraction',.1),
                above_tenth_back=n('upstream_fraction',.1),above_tenth_storage=n('storage_change',.1),
                above_tenth_rate_change=n('abs_delta_last',.1),above_one_Fr=n('Fr',1.),
                crosses=n('crosses',0),above_nine_tenths_east=n('downstream_fraction',.9),
                max_relative_error=max([x['max_relative_error'] for x in measured],default=None),
                correction_m3=sum(x['altered_mass_m3'] for x in measured),distributions=stats)

def delta(a,b):
    key=lambda x:(x['seed'],x['k'],x['i'],x['t'])
    x,y=({key(v):v for v in arr} for arr in (a,b))
    if not (len(a)==len(b)==len(x)==len(y)) or x.keys()!=y.keys():raise ValueError('different panels')
    changed=[list(k) for k in x if x[k]['status']!=y[k]['status']]
    paired=[k for k in x if x[k]['status']==y[k]['status']=='measured']
    ans={'pairs':len(paired),'different_inlets_or_failed':changed}
    for name in ['downstream_fraction','lateral_fraction','upstream_fraction','storage_change','inlet_mps']:
        diff=sorted([[y[k][name]-x[k][name],*k[:2]] for k in paired],key=lambda r:-abs(r[0]))
        if not diff:continue
        vec=np.array([t[0] for t in diff])
        ans[name]=dict(largest=diff[:3],mean=float(vec.mean()),median_absolute=float(np.median(abs(vec))),
                       over_tenth=int((abs(vec)>.1).sum()))
    return ans

def report(root,out,steps,tests):
    out.mkdir(exist_ok=True,parents=True)
    data={};stats={};sens={};rows=[]
    for test in tests:
        for dx in steps:
            for bed in BEDS:
                group=[one(root,bed,s,k,dx,test) for s in SEEDS for k in range(12)]
                rows.extend(group)
                data[test,bed,dx]=group
                name=f'{test}-{bed}-{dx}'
                stats[name]={s:summary([x for x in group if s in ('all',x['stratum'])]) for s in ('all','random','fail')}
                if bed=='curve':
                    sens['bed-'+name]=delta(data[test,'ref',dx],group)
                if dx==5 and 10 in steps:
                    sens['spacing-'+name]=delta(data[test,bed,10],group)
                if test!='trials':
                    sens['friction-'+name]=delta(data['trials',bed,dx],group)
    with (out/'measurements.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
        w.writeheader()
        for r in rows:w.writerow({k:format(float(v),'.10g') if isinstance(v,float) else v for k,v in r.items()})
    result=dict(percentiles=[0,25,50,75,100],cases=stats,changes=sens)
    (out/'counts.json').write_text(json.dumps(result,allow_nan=False,indent=1)+'\n')
    for name,s in stats.items():
        a=s['all']
        print(name,a['runs'],a['missing'],a['above_nine_tenths_east'],a['over_tenth_lateral'],
              a['above_tenth_back'],a['above_tenth_storage'],a['above_tenth_rate_change'],a['max_relative_error'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--coarse',action='store_true')
    p.add_argument('--sensitivity',action='store_true')
    o=p.parse_args()
    report(o.root,o.dest,[10] if o.coarse else [10,5],['trials','rough-030','rough-020'] if o.sensitivity else ['trials'])
