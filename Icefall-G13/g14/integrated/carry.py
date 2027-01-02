"""Use the remaining, previously sampled weather. Keep original seasons unchanged."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from audit import SEEDS,write,digest
from gauge import check,series,DAY,range_stats
import year

def error(v):
    m=float(np.max(np.abs(v),initial=0.))
    if not np.isfinite(m) or m>2.e-5:raise ArithmeticError(m)
    return m

def residual(w0,w1,arrival,release,evap):
    return error((w1-w0)-arrival+release+evap)

def equal_since(values,first):
    # A first equality followed by divergence does not count.
    where=np.flatnonzero(~np.asarray(values,bool))
    if len(where) and where[-1]==len(values)-1:return None
    return first+(int(where[-1])+1 if len(where) else 0)

def mixed(v):
    return (v==0.).any(axis=0)&(v>0.).any(axis=0)

def hits(q):
    return np.stack([q>0.,q>=.008,q>=.030,q>=.300],axis=-1)

def annual(q,selected):
    flags=np.sum(hits(q),axis=0,dtype=np.int16)
    if len(q)!=365:raise ValueError('partial year')
    return flags[selected]

def summarize(a,wet,dry,obs,outlet,counts):
    s={}
    for k,v,q,n in zip(('full','empty'),(wet,dry),outlet,counts):
        larger=a.area>=10000.
        m=mixed(v)
        s[k]=dict(minimum_m3=v.sum(1).min(),maximum_m3=v.sum(1).max(),
            mixed=m.sum(),ever_empty=(v==0.).any(0).sum(),mixed_hectare=(m&larger).sum(),
            first=int(np.flatnonzero(m)[0]) if m.any() else None,
            end_m3=v[-1].sum(),all_days=(n==365).sum(0),any_day=(n>0).sum(0),
            mouth_m3s=range_stats(np.asarray(q)))
    s['maximum_stock_gap_m3']=abs(wet-dry).sum(1).max()
    s['gauge_count']=int(obs.sum())
    return s

def run(w,s,out):
    a=check(w,s,'season')
    if a.first!=730:raise ValueError('third year required')
    header=a.manifest['start']
    for p in (year.__file__,year.pool.__file__,year.model.__file__,year.implicit.__file__,
              year.weather.__file__,year.implicit.daily.__file__):
        if header['code'][Path(p).name]!=digest(Path(p)):raise ValueError('solver changed')
    m,g,obs,main,outlets=year.inputs(w,s)
    forcing=year.weather.weather(5)
    for k,t in [('forcing',forcing),('obs',obs),('main',main),('outlets',outlets),
                ('sill',g.sill),('cap',g.cap),('members',g.members),('down',g.down)]:
        np.testing.assert_array_equal(getattr(a,k),t)
    if len(forcing)!=1825:raise ValueError('forcing')
    x=year.model.start(m)
    y=year.model.scratch(m)
    net=year.implicit.Network(m)
    b=year.groups(m)
    start=a.path/'day1095.npz'
    with np.load(start) as f:
        if set(f.files)!=set(vars(x))|{'wet','dry'}:raise ValueError('checkpoint fields')
        for k,v in vars(x).items():
            v[:]=f[k]
            np.testing.assert_array_equal(v,f[k])
        wet=f['wet']
        dry=f['dry']
    take=~a.sea&~a.wet&(a.mode!=1)
    j=a.inverse[a.main[-1]]
    largest=int(a.cap.argmax())
    out.mkdir(exist_ok=False,parents=True)
    report=dict(seed=s,terrain=header['input'],network=header['network'],
        source_ledger=a.manifest['ledger'],restart=digest(start),script=digest(Path(__file__)),
        thresholds_Ls=[0,8,30,300],largest_basin=largest,observers={},years={})
    qs=[];vol=[];alt=[];controls=[]
    for ch in series(a):
        qs.append(ch.Q);vol.append(ch.wet_capacity);alt.append(ch.dry_capacity);controls.append(ch.dry)
    vol=np.concatenate(vol)
    alt=np.concatenate(alt)
    np.testing.assert_array_equal(vol[-1],wet)
    np.testing.assert_array_equal(alt[-1],dry)
    fields=[np.concatenate(arr) for arr in (qs,controls)]
    del qs,controls
    counts=[annual(q,take) for q in fields]
    report['years'][3]=summarize(a,vol,alt,take,[q[:,j] for q in fields],counts)
    flags=[counts]
    fluctuating=[[mixed(vol),mixed(alt)]]
    del fields,vol,alt
    dates=[]
    largest_equal=[]
    same=[]
    errors={}
    def update(k,v):
        errors[k]=max(errors.get(k,0.),float(v))
    with (out/'ledger.jsonl').open('x') as log:
        for period in (4,5):
            daily=[]
            counts=[np.zeros_like(t) for t in counts]
            trace=[hashlib.sha256(),hashlib.sha256()]
            mouth=[[],[]]
            change=np.zeros(len(obs),bool)
            changes=np.zeros(4,np.int64)
            gap0=np.sum(wet-dry)
            diff=0.
            for day in range(365*(period-1),365*period):
                old=wet.copy()
                opposite=dry.copy()
                _,ledger,u,v,err,local=year.day(m,g,x,y,net,b,wet,dry,forcing[day],day)
                update('full',residual(old,wet,u.inflow,u.out,u.evap))
                update('empty',residual(opposite,dry,v.inflow,v.out,v.evap))
                update('negative_storage_difference',error(np.minimum(0.,wet-dry)))
                update('negative_flow_difference',error(np.minimum(0.,u.q-v.q)))
                gap=np.sum(wet-dry)
                missing=(u.sea-v.sea)+(u.evap-v.evap).sum()
                diff+=float(missing)
                update('one_day_excess',error(missing+gap-np.sum(old-opposite)))
                update('year_excess',error(gap-gap0+diff))
                row=dict(day=day+1,ledger=ledger,base=err,basin=local,solver=net.stats[-1],
                         sea=[u.sea,v.sea],delta=gap,main=[u.q[main[-1]]/DAY,v.q[main[-1]]/DAY])
                print(json.dumps(row,default=lambda v:v.tolist(),separators=(',',':'),allow_nan=False),
                      file=log,flush=True)
                rates=[]
                for k,arm in enumerate((u,v)):
                    q=arm.q[obs]/DAY
                    if not np.isfinite(q).all() or (q<0.).any():raise ArithmeticError('bad q')
                    trace[k].update(q.astype('<f8').tobytes())
                    rates.append(q)
                    mouth[k].append(q[j])
                    counts[k]+=hits(q[take])
                change |= rates[0]!=rates[1]
                changes+=np.count_nonzero(hits(rates[0][take])!=hits(rates[1][take]),axis=0)
                dates.append(day+1)
                largest_equal.append(wet[largest]==dry[largest] and u.out[largest]==v.out[largest])
                same.append(np.array_equal(u.q,v.q) and np.array_equal(wet,dry) and np.array_equal(u.out,v.out))
                for arr in (wet,dry):
                    if not np.isfinite(arr).all() or (arr<0.).any():raise ArithmeticError('volume')
                daily.append((wet.copy(),dry.copy(),u.inflow,v.inflow,u.out,v.out,u.evap,v.evap))
                if (day+1)%50==0:print(s,day+1,float(gap),flush=True)
            cols={k:np.asarray(values) for k,values in zip(
                 'wet dry arrival alternate release other loss loss_alt'.split(),zip(*daily))}
            year.store(out/f'day{day+1}.npz',**vars(x),wet=wet,dry=dry)
            summary=summarize(a,cols['wet'],cols['dry'],take,mouth,counts)
            summary.update(discharge_sha256=[h.hexdigest() for h in trace],
                 different_sites=change[take].sum(),changed_gauge_days=changes,
                 end_storage_gap_m3=gap,integrated_out_and_evap_gap_m3=diff)
            for k,name in enumerate(('release','other')):
                data=cols[name]
                srow=summary[['full','empty'][k]]
                days=np.flatnonzero(data[:,largest]>0.)
                srow.update(ever_spilled=(data>0.).any(0).sum(),always_spilled=(data>0.).all(0).sum(),
                    largest_spill_days=len(days),largest_first_spill=365*(period-1)+1+int(days[0]) if len(days) else None)
            report['years'][period]=summary
            flags.append(counts)
            fluctuating.append([mixed(cols[name]) for name in ('wet','dry')])
            year.store(out/f'year{period}.npz',**cols,counts=np.stack(counts),main=np.array(mouth))
            print(s,period,summary['end_storage_gap_m3'],summary['changed_gauge_days'],flush=True)
    cross={}
    for k,name in enumerate(('full','empty')):
        cycles=np.asarray(fluctuating)[:,k]
        persistent=np.array(flags)[:,k]==365
        cross[name]=dict(mixed_each_year=cycles.all(0).sum(),ever_mixed=cycles.any(0).sum(),
            always_persistent=persistent.all(0).sum(0),ever_persistent=persistent.any(0).sum(0),
            lost_since_year3=(persistent[0]&~persistent[-1]).sum(0),
            gained_since_year3=(~persistent[0]&persistent[-1]).sum(0))
    if dates!=list(range(1096,1826)):raise ArithmeticError('skipped date')
    report.update(across_three_years=cross,equal_largest_since=equal_since(largest_equal,1096),
        equal_island_since=equal_since(same,1096),errors_m3=errors,ledger=digest(out/'ledger.jsonl'),
        files={p.name:digest(p) for p in sorted(out.glob('*.npz'))})
    write(out/'carry.json',report)
    print(s,cross,report['equal_largest_since'],report['equal_island_since'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('w',type=Path)
    parser.add_argument('s',type=int,choices=SEEDS)
    parser.add_argument('out',type=Path)
    run(**vars(parser.parse_args()))
