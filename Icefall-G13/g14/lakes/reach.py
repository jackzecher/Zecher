"""S6. Propagate changed releases only on ordinary reaches between reservoirs."""
from types import SimpleNamespace
import csv,gzip,json,sys
from pathlib import Path
import numpy as np
from numba import njit
from response import BASE,WATCH,controls,trial,audit,score,write,model
from outlet import DAY
from capacity import boundary,compact_csv
from fence import integrate


def paths(a,g):
    """Represent the map from grouped releases to downstream station volumes.

    An upstream change stops at entry into any other below-sill component.
    Its effect farther downstream already enters via that component's rating.
    """
    index=np.full(len(g.rec),-1,dtype=np.int32)
    index[g.gauges]=np.arange(len(g.gauges))
    jlist=[];u=[]
    for i,x in enumerate(a.spill):
        for _ in range(len(index)):
            if g.sea[x] or g.members[x]>=0:break
            if index[x]!=-1:
                jlist.append(index[x]);u.append(i)
            x=g.rec[x]
        else:raise ArithmeticError('unclosed path')
        if g.members[x]!=a.down[i]:raise ArithmeticError('bad termination')
    return np.array(jlist,dtype=int),np.array(u,dtype=int)


@njit(cache=True)
def spread(sample,rec,order,members,marine,spill):
    # Independent native graph check, uses no station-to-basin paths.
    data=np.zeros(len(rec))
    for j in range(len(spill)):data[spill[j]]+=sample[j]
    ocean=0.
    for v in order:
        if marine[v]:ocean+=data[v]
        elif members[v]<0:data[rec[v]]+=data[v]
        else:data[v]=0.
    return data,ocean


def change(a,g,links,values):
    j,u=links
    mask=(g.members[g.gauges]<0)&(~g.sea[g.gauges])
    shares=np.zeros((values.shape[0],len(g.gauges)))
    for slot,member in zip(j,u):shares[:,slot]+=values[:,member]
    for day in (0,30,54,268,364):
        by,sea=spread(values[day],g.rec,g.order,g.members,g.sea,a.spill)
        np.testing.assert_allclose(by[g.gauges[mask]],shares[day,mask],rtol=1.e-12,atol=1.e-7)
        np.testing.assert_allclose(sea,values[day,a.down<0].sum(),rtol=1.e-12,atol=1.e-7)
    return shares


def stats(v,err):
    # A positive residue close to roundoff on subtracting two large flows
    # is ambiguous. Never silently promote it to confirmed dry or wet.
    lo=np.maximum(v-err,0.)
    hi=v+err
    result=dict(n=int(v.size),sites=int(v.shape[1]),zero_observed=int((v==0).sum()),
                possible_zero=int((lo==0).sum()),certain_zero=int((hi==0).sum()),
                p_m3_s=np.quantile(v,[0,.5,.9,.99,1.]).tolist())
    for cut in (.008,.030):
        ok=v>=cut
        duration=ok.sum(axis=0)
        result[str(cut)]=dict(days=int(ok.sum()),always=int(ok.all(0).sum()),
                               sometimes=int((ok.any(0)&~ok.all(0)).sum()),
                               never=int((~ok.any(0)).sum()),median_days=float(np.median(duration)),
                               uncertain=int(((lo<cut)&(hi>=cut)).sum()))
    return result


def report(release,source,reference,s6,dest,seed):
    dest.mkdir(exist_ok=True,parents=True)
    raw=release/str(seed)/'stage6.npz'
    details=json.loads((s6/f'{seed}-inflow.json').read_bytes())
    check=json.loads((reference/f'{seed}-annual.json').read_bytes())
    assert model.sha(raw)==details['sha']==check['source']
    assert check['days']==365 and details['solver']==check['solver']
    a=SimpleNamespace(**dict(np.load(s6/f'{seed}-inflow.npz')))
    g=SimpleNamespace(**dict(np.load(s6/f'{seed}-graph.npz')))
    before=np.load(source/str(seed)/'q-2.npy',mmap_mode='r')
    gauge=np.load(s6/f'{seed}-stations.npy',mmap_mode='r')
    np.testing.assert_array_equal(gauge.astype('f4'),np.load(reference/f'{seed}-annual.npy',mmap_mode='r'))
    np.testing.assert_array_equal(a.led,np.load(reference/f'{seed}-budgets.npz')['s2'])
    np.testing.assert_array_equal(g.gauges,np.load(source/str(seed)/'sites.npz')['ids'])
    with gzip.open(BASE/f'G13-{seed}.csv.gz','rt') as f:
        rows=list(csv.DictReader(f))
    fields={k:np.array([float(v[k]) for v in rows]) for k in ['sill_area','sill_m3','level_m']}
    edges,ptr=boundary(raw,a)
    geom=controls(raw,a,rows)
    arms={}
    for mode in ('groups','storage'):
        ref,q,stock,h,unknown=trial(a,fields,geom,mode,1,True)
        arms[mode]=(q,{k:ref[k] for k in ['checks','node_error','max_reset_m3','reset_m3']})
    for local in (False,True):
        q,hist,e,h,res=integrate(a.order,a.down,a.local,a.weight,a.pet,fields['sill_m3'],
                                  fields['sill_area'],1,edges,ptr,local)
        sea=a.direct+q[:,a.down<0].sum(1)
        test=audit(a,q,hist,e,sea)
        test.update(max_rating_error_m3=res,reset_m3=float((hist[0]-a.initial).sum()))
        arms['saddle' if local else 'whole']=(q,test)
    links=paths(a,g)
    mask=(g.members[g.gauges]<0)&(g.mode==0)&~g.sea[g.gauges]
    j=np.where(mask)[0]
    area=np.unique(links[0])
    info=dict(check=details,observed=int(len(mask)),ordinary=int(mask.sum()),
              affected=int(mask[area].sum()),assignments=len(links[0]),
              inside=int((g.members[g.gauges]>=0).sum()),results={})
    first=before[30:,mask].astype(float)
    baseline=gauge[30:,mask]
    info['S1']=stats(first,0.)
    info['S2']=stats(baseline,0.)
    info['S2_minus_S1']=score(baseline*DAY,first*DAY)
    upstream=change(a,g,links,a.outflow)
    local=gauge*DAY-upstream
    # Only permit roundoff. This bound is a numerical flag, not a physical cutoff.
    eps=np.where(upstream>0,1.e-7+1.e-12*upstream,0.)
    if (local[:,mask]<-eps[:,mask]).any():raise ArithmeticError('negative local supply')
    info['min_residual_m3']=float(local[:,mask].min())
    info['negative_roundoff_count']=int((local[:,mask]<0).sum())
    local=np.maximum(local,0.)
    del upstream
    rows=[]
    observed=np.where(np.isin(a.ids,WATCH[seed]))[0]
    spots=np.flatnonzero(mask)
    table={int(g.gauges[i]):dict(vertex=int(g.gauges[i]),m=float(g.length[i])) for i in spots}
    def durations(rates,label):
        for cut in (.008,.030):
            d=(rates>=cut).sum(0)
            for i,n in zip(spots,d):table[int(g.gauges[i])][label+str(int(cut*1000))]=int(n)
    durations(first,'s1_');durations(baseline,'s2_')
    for mode,(q,details) in arms.items():
        comp=change(a,g,links,q)
        data=(local[30:,mask]+comp[30:,mask])/DAY
        del comp
        err=eps[30:,mask]/DAY
        stats0=stats(data,err)
        sea=a.direct+q[:,a.down<0].sum(1)
        details.update(surface=stats0,vs_S1=score(DAY*data,DAY*first),
                       vs_S2=score(DAY*data,DAY*baseline),sea=score(sea[30:],a.led[30:,17]),
                       sea_vol_m3=float(sea[30:].sum()))
        info['results'][mode]=details
        durations(data,mode+'_')
        for idx in observed:
            for d in (54,268):
                rows.append(dict(seed=seed,id=int(a.ids[idx]),outlet=int(a.spill[idx]),day=d,
                                variant=mode,s2=a.outflow[d,idx]/DAY,variant_m3_s=q[d,idx]/DAY))
    write(dest/f'{seed}-receivers.csv',rows)
    compact_csv(dest/f'{seed}-duration.csv.gz',list(table.values()))
    (dest/f'{seed}-coupled.json').write_text(json.dumps(info,indent=1,allow_nan=False)+'\n')
    print(seed,info['ordinary'],info['affected'],flush=True)


if __name__=='__main__':report(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
