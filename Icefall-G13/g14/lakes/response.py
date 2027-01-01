"""S4 evaluation for the unchanged year-3 forcing at every S3 basin."""
import sys,csv,gzip,json
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from inflow import model
from outlet import balance,section,coefficient,DAY

WATCH={281115:[93173],321492:[193556,594006]}
BASE=Path(__file__).resolve().parent/'evidence'


def controls(path,a,rows):
    with np.load(path) as f:
        xy,t,z,ice,r,w=f['xy'],f['tri'],f['f_bed'],f['l_H'],f['l_rec'],f['l_w']
        z=z+np.where(ice>5,ice,0.)
    data=defaultdict(list)
    is_control=np.zeros(len(xy),bool)
    is_control[a.spill]=True
    for face in t[is_control[t].any(axis=1)]:
        for i in face:
            if is_control[i]:data[i].append(face)
    result=[]
    for i,b in enumerate(a.spill):
        rec=int(r[b])
        h=float(rows[i]['level_m'])
        left=right=rise=0.
        shape=section(xy,z,data[b],b,rec)
        if shape is not None:left,right,rise=map(float,shape)
        reason=[]
        if np.count_nonzero(a.spill==b)>1:reason.append('shared')
        if int(rows[i]['sill_vertices'])!=1:reason.append('other_sills')
        if abs(h-z[b])>1.e-8:reason.append('step')
        if shape is None:reason.append('no_section')
        if w[rec]>=h:reason.append('tail')
        if ice[b]>5:reason.append('ice')
        result.append(dict(id=int(a.ids[i]),saddle=int(b),receiver=rec,level=h,
            step=float(z[b]-h),tail_clearance=h-float(w[rec]),left=left,right=right,
            rise=rise,coef=coefficient(left,right) if shape is not None else -1.,
            excluded='/'.join(reason)))
    return result


def score(q,ref):
    assert q.shape==ref.shape
    x=abs(q-ref)
    out=dict(n=q.size,abs_m3=float(x.sum()),rel=float(x.sum()/ref.sum()) if ref.sum() else None,
             max_m3_s=float(x.max()/DAY) if x.size else None)
    flips=np.zeros_like(q,dtype=bool)
    for cut in [8,30]:
        yes=q>=cut*.001*DAY
        old=ref>=cut*.001*DAY
        flips|=yes!=old
        out[str(cut)]=dict(new=int((yes&~old).sum()),lost=int((~yes&old).sum()),
                           before=int(old.sum()),after=int(yes.sum()))
    out['changed']=int(flips.sum())
    return out


def audit(a,flux,stock,vap,sea):
    ledger=a.led.copy()
    ledger[:,15]=np.diff(stock.sum(axis=1))
    ledger[:,16]=vap.sum(axis=1)
    ledger[:,17]=sea
    bad=np.max(np.abs([model.verify(row) for row in ledger]),axis=0)
    net=a.local.copy()-flux-vap-np.diff(stock,axis=0)
    for i,j in enumerate(a.down):
        if j>=0:net[:,j]+=flux[:,i]
    assert np.max(abs(net))<2.e-5
    assert np.all(stock>=0) and np.all(flux>=0) and np.all(vap>=0)
    return dict(checks=bad.tolist(),node_error=float(abs(net).max()))


def trial(a,s3,geom,mode,steps,free):
    area,cap,pet=a.old_area.copy(),a.old_cap.copy(),a.old_pet.copy()
    k,p=1.6*a.old_width,np.full(len(area),1.5)
    rated=np.array([not g['excluded'] for g in geom])
    rise=np.array([g['rise'] for g in geom])
    active=a.old_area>0.
    if mode!='groups':
        # Retain S1 evaporation weighting in the represented-only arm.
        area[active]=s3['sill_area'][active]
        cap[active]=s3['sill_m3'][active]
    if mode=='section':
        pet=a.pet
        area,cap=s3['sill_area'],s3['sill_m3']
        k=np.array([g['coef'] if not g['excluded'] else -1. for g in geom])
        p[:]=2.5
    q,store,e,h=balance(a.order,a.down,a.local,a.weight,pet,cap,area,k,p,steps,free)
    sea=a.direct+q[:,a.down<0].sum(axis=1)
    record=audit(a,q,store,e,sea)
    keep=slice(30,None)
    reset=cap-a.initial
    record.update(reset_m3=float(reset.sum()),reset_abs=float(abs(reset).sum()),
                  max_reset_m3=float(abs(reset).max()),max_reset_id=int(a.ids[abs(reset).argmax()]),
                  evaporation_m3=float(e[keep].sum()),
                  storage_change_m3=float(store[-1].sum()-store[30].sum()),
                  gauges=score(q[keep],a.outflow[keep]),sea=score(sea[keep],a.led[keep,17]),
                  sea_total_m3=float(sea[keep].sum()))
    # Identify histories compromised by unresolved control, extrapolated head or
    # downstream stage. Keep flags on following days because stock carries over.
    bad=np.broadcast_to(~rated,h.shape).copy()
    high=h>rise
    tail=np.zeros_like(bad)
    for i,j in enumerate(a.down):
        if j>=0:
            # Cautious screen using coincident maximum heads.
            tail[:,i]=s3['level_m'][j]+h[:,j]>=s3['level_m'][i]
    unknown=bad|high|tail
    for i in a.order:
        unknown[:,i]=np.logical_or.accumulate(unknown[:,i])
        j=a.down[i]
        if j>=0:unknown[:,j]|=unknown[:,i]
    if mode=='section':
        supported=~unknown[keep]
        record.update(above_bank_days=int((high[keep]&rated).sum()),
                      tail_days=int((tail[keep]&rated).sum()),supported=score(q[keep][supported],
                      a.outflow[keep][supported]))
    return record,q,store,h,unknown


def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def run(release,root,work,seed):
    work.mkdir(exist_ok=True,parents=True)
    source=root/f'{seed}-inflow.npz'
    info=json.loads(source.with_suffix('.json').read_bytes())
    a=SimpleNamespace(**dict(np.load(source)))
    raw=release/str(seed)/'stage6.npz'
    assert info['sha']==model.sha(raw)
    with gzip.open(BASE/f'G13-{seed}.csv.gz','rt') as f:
        rows=list(csv.DictReader(f))
    fields={k:np.array([float(v[k]) for v in rows]) for k in
            ['id','level_m','legacy_m3','legacy_area','sill_m3','sill_area']}
    np.testing.assert_array_equal(a.ids,fields['id'])
    np.testing.assert_allclose(a.old_cap,fields['legacy_m3'])
    np.testing.assert_allclose(a.old_area,fields['legacy_area'])
    for row,down in zip(rows,a.down):
        assert row['next_id']==('sea' if down<0 else str(a.ids[down]))
    geom=controls(raw,a,rows)
    write(work/f'{seed}-controls.csv',geom)
    result=dict(inflow=info,rated=sum(not g['excluded'] for g in geom),
                before_sea=float(a.led[30:,17].sum()),before_evap=float(a.led[30:,16].sum()),
                before_change=float(a.led[30:,15].sum()),cases={})
    targets=[]
    control={}
    for mode,free in [('groups',True),('storage',True),('section',True),('section',False)]:
        for n in [1,4]:
            key=mode+('' if free else '_retain')+'_'+str(n)
            d,q,stock,h,unknown=trial(a,fields,geom,mode,n,free)
            result['cases'][key]=d
            if mode=='groups':control[n]=q
            if mode=='storage':d['against_groups']=score(q[30:],control[n][30:])
            if n==1:q1=q
            else:d['steps']=score(q[30:],q1[30:])
            for i in np.where(np.isin(a.ids,WATCH[seed]))[0]:
                for day in [54,268]:
                    targets.append(dict(seed=seed,basin=a.ids[i],sill=a.spill[i],day=day,mode=key,
                                        before=a.outflow[day,i]/DAY,after=q[day,i]/DAY,
                                        initial_day=stock[day,i],end_day=stock[day+1,i],peak_head=h[day,i],
                                        support='legacy law' if mode!='section' else
                                            'unknown' if unknown[day,i] else 'within screen'))
            for j,rec in enumerate(geom):
                rec[key+'_abs_m3']=float(abs(q[30:,j]-a.outflow[30:,j]).sum())
    write(work/f'{seed}-gauges.csv',targets)
    with (work/f'{seed}-errors.csv.gz').open('wb') as dest:
        body=[','.join(map(str,r.values())) for r in geom]
        dest.write(gzip.compress((','.join(geom[0])+'\n'+'\n'.join(body)+'\n').encode(),mtime=0))
    (work/f'{seed}-response.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    for s in (281115,321492):
        run(*map(Path,sys.argv[1:]),s)
        print('wrote',s,flush=True)
