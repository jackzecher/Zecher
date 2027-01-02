"""Experimental daily routing and head storage under the E1 moving hydraulic surface."""
from inflow import *
from surface import FACTORS
from numba import njit
from daily import spill
import csv
SECOND=86400.
@njit(cache=True)
def step(order,rec,old,water,capacity,width,foot,pet,src,terminal):
    q=src.copy(); evap=0.
    for i in order:
        j=rec[i]
        if i==j:continue
        if old[i] or capacity[i]>0.:
            total=water[i]+q[i]
            # Newly opened cavities have no additional atmospheric losses.
            e=min(total,pet[i]*foot[i]) if old[i] else 0.
            evap+=e
            q[i]=spill(total-e-capacity[i],foot[i],width[i],SECOND)
            water[i]=total-e-q[i]
        elif water[i]>0.:
            q[i]+=water[i]
            water[i]=0.
        q[j]+=q[i]
    for i in order[::-1]:
        if rec[i]==i:terminal[i]=i
        else:terminal[i]=terminal[rec[i]]
    return q,evap

@njit(cache=True)
def emergence(rec,q,hidden,sea,external,edge):
    donor=np.zeros(len(q),'i4')
    for i in range(len(edge)):
        if edge[i]>=.008*SECOND:donor[external[i]]+=1
    for i in range(len(rec)):
        if q[i]>=.008*SECOND and not hidden[i] and not sea[i]:donor[rec[i]]+=1
    head=np.full(len(q),False)
    for i in range(len(rec)):
        head[i]=not hidden[i] and not sea[i] and q[i]>=.008*SECOND and not donor[i]
    return head

def unpack(path):
    with np.load(path,allow_pickle=False) as z:return dict(z)
def matrix(g,a):
    idx=a['idx'];inc=a['inc']
    sea=g.l_ocean[idx].astype(bool)
    if np.any(g.l_mode[inc]==1):raise ArithmeticError('hidden ice outside')
    ice=np.searchsorted(idx,g.ix);entry=np.searchsorted(idx,g.l_rec[inc])
    np.testing.assert_array_equal(idx[entry],g.l_rec[inc])
    rec=np.searchsorted(idx,g.l_rec[idx]).astype('i4')
    np.testing.assert_array_equal(idx[rec],g.l_rec[idx])
    old=a['old_pool']==idx
    v=np.zeros(g.n,bool);v[idx]=True
    order=np.searchsorted(idx,g.l_ord[v[g.l_ord]][::-1]).astype('i4')
    # Width of the shared dual face. All changed receivers must be neighbors.
    spans={}
    for i,u in enumerate(idx):
        for e in range(g.p[u],g.p[u+1]):
            j=g.nb[e]
            if v[j]:spans[(i,np.searchsorted(idx,j))]=g.fw[e]
    return NS(idx=idx,rec=rec,order=order,sea=sea,ice=ice,entry=entry,bed=g.f_bed[idx],
           height=g.initial[idx],area=g.area[idx],old=old,spans=spans,
           old_mode=g.l_mode[idx],origin=np.isin(idx,a['active']))
def distribution(v):
    return [float(x) for x in np.percentile(v,[0,5,50,95,100])]
def days(q):
    return dict(zero=int((q==0.).sum()),below8=int((q<.008).sum()),below30=int((q<.030).sum()),
           min7=float(np.min(np.convolve(q,np.ones(7)/7.,'valid'))),mean=float(np.mean(q)),
           quantiles=distribution(q))
def report(rows,src,ref,ocean):
    res={}
    for key,sl in [('complete',slice(None)),('observed',slice(730,None)),('first_year',slice(0,365))]:
        r=rows[sl];qs=src[sl];base=ref[sl]
        if len(qs)==0:continue
        z={k:np.array([v[k] for v in r]) for k in r[0]}
        res[key]=dict(days=len(qs),start=days(qs),prior=days(base),
            maximum_start_error_m3s=float(abs(qs-base).max()),
            absolute_start_change_m3=float(abs(qs-base).sum()*SECOND),
            visible_start_days=int(z['origin_start'].sum()),days_from_hidden_donor=int((z['hidden']>0).sum()),
            hidden_share=float(z['hidden'].sum()/max(1.e-20,qs.sum())),
            visible_donor_days=int(z['abovedonor'].sum()),largest_domain_start_m3s=distribution(z['largest']),
            sum_input_m3=float(z['supply'].sum()),gross_displaced_supply_m3=float(z['other_terminal'].sum()),
            ocean_gross_abs_difference_m3=float(z['sea_l1'].sum()),ocean_net_difference_m3=float(z['sea_net'].sum()),
            qualifying_mouth_max_abs_difference_m3s=float(z['qualifying_max'].max()),peak_inventory_m3=float(z['inventory'].max()),
            closing_inventory_m3=float(z['inventory'][-1]),max_ponds=int(z['prisms'].max()),max_routes_changed=int(z['edges'].max()),
            max_ledger_m3=float(z['closure'].max()),days_adjusted=int((z['edges']>0).sum()),
            paired_days_without_hidden_ice=int((z['remaining']==0).sum()),
            legacy_start_days_postmelt=int(z['prior_start'][z['remaining']==0].sum()),
            moving_start_days_postmelt=int(z['origin_start'][z['remaining']==0].sum()),
            moved_at_8_station_days=int(z['cross8'].sum()),
            moved_at_30_station_days=int(z['cross30'].sum()),
            postmelt_max_change_m3s=float(z['delta'][z['remaining']==0].max(initial=0.)),
            peak_station_change_m3s=float(z['delta'].max()),
            terminal_count=len(ocean))
    return res

def run_case(d,m,a,plan,name,opening,delay,ny):
    idx=m.idx;target=int(np.searchsorted(idx,plan['first']))
    assert idx[target]==plan['first']
    ocean=np.flatnonzero(m.sea);wc=a['old_store'].copy();wc0=wc.copy()
    if not 0<=target<len(idx):raise ValueError("no source")
    pr=m.old_mode==1
    bio=np.isin(idx,a['mouths'])
    if np.any(bio&~m.sea[m.rec]):raise ValueError('mouth')
    terminal=np.zeros(len(idx),'i4');prior=terminal.copy()
    out=[];src=[];ref=[]
    full=0.;destination=set();possible=set()
    for yr in range(ny):
        supply=unpack(d/f'inputs-{yr}.npz')
        old=np.vstack([a['initial'] if not yr else last,supply['wet']])
        last=supply['wet'][-1]
        if name!='frozen':
            geometry=unpack(d/f'geo-{name}-{yr}.npz')
            np.testing.assert_array_equal(geometry['idx'],idx)
            np.testing.assert_array_equal(geometry['stock'],supply['wet'])
        for day in range(365):
            t=yr*365+day;ix=day if opening else day+1
            flux=supply['local'][day].copy()
            ext=supply['edges'][day]
            np.add.at(flux,m.entry,ext)
            pet=a['pet']*model.WEIGHT[day]
            original=supply['ref'][day]
            # Repeat the graph cut with its original full pools, daily input
            # and archive. Only reassociation of sums should be visible.
            q0,e0=step(m.order,m.rec,m.old,wc0,a['old_store'],a['old_width'],a['old_area'],pet,flux,prior)
            err=abs(q0-original).max()
            if err>2.e-7:raise ArithmeticError(('unequal control',t,err))
            full=max(full,float(err))
            cap=a['old_store'].copy();foot=a['old_area'].copy();width=a['old_width'].copy()
            if name=='frozen':
                rec=m.rec;order=m.order
                hidden=pr
                new=np.zeros(len(foot),bool)
            else:
                rec=geometry['rec'][ix];order=geometry['order'][ix]
                head=np.zeros(len(foot));head[m.ice]=old[ix]*FACTORS[name]
                hidden=np.zeros(len(foot),bool);hidden[m.ice]=old[ix]>0.
                new=(geometry['mode'][ix]==2)&(a['old_pool']<0)
                if delay:
                    cap[new]=(geometry['stage'][ix,new]-m.bed[new]-head[new])*m.area[new]
                    foot[new]=m.area[new]
                    for k in np.flatnonzero(new):
                        width[k]=m.spans[k,rec[k]]
                        if width[k]<=0. or cap[k]<=0.:raise ArithmeticError('prism')
            before=wc.sum()
            q,ev=step(order,rec,m.old,wc,cap,width,foot,pet,flux,terminal)
            balance=before+flux.sum()-ev-q[ocean].sum()-wc.sum()
            if abs(balance)>1.e-7 or min(wc.min(),q.min())<0 or not np.isfinite(q).all():raise ArithmeticError(('imbalance',balance))
            donor=(rec==target)&(rec!=np.arange(len(idx)))
            hidden_q=q[donor&hidden].sum()/SECOND
            active=emergence(rec,q,hidden,m.sea,m.entry,ext)
            changed=rec!=m.rec
            possible.update(idx[changed].tolist());destination.update(idx[terminal[(prior!=terminal)&(flux>0)]].tolist())
            source=q[target]/SECOND;src.append(source);ref.append(original[target]/SECOND)
            out.append(dict(day=t,source=source,frozen=ref[-1],origin_start=int(active[target]),
                remaining=int((old[ix]>0.).sum()),
                prior_start=int(emergence(m.rec,original,pr,m.sea,m.entry,ext)[target]),
                cross8=np.sum((~m.sea)&((original>=.008*SECOND)!=(q>=.008*SECOND))),
                cross30=np.sum((~m.sea)&((original>=.030*SECOND)!=(q>=.030*SECOND))),
                delta=abs(q[~m.sea]-original[~m.sea]).max()/SECOND,
                hidden=hidden_q,abovedonor=int(source>=.008 and not active[target] and not hidden[target]),
                largest=q[active].max(initial=0.)/SECOND,supply=flux.sum(),other_terminal=flux[prior!=terminal].sum(),
                sea_l1=abs(q[ocean]-original[ocean]).sum(),sea_net=(q[ocean]-original[ocean]).sum(),
                qualifying_max=abs(q[bio]-original[bio]).max(initial=0.)/SECOND,
                inventory=wc[~m.old].sum(),prisms=new.sum(),edges=changed.sum(),closure=abs(balance)))
    results=report(out,np.array(src),np.array(ref),ocean)
    results.update(affected_links=sorted(possible),alternate_terminals=sorted(destination),repeat_error_m3=full,
            selected_mouths=idx[bio].tolist())
    label=name+'-'+('opening' if opening else 'closing')+'-'+('stored' if delay else 'bypass')
    with (d/(label+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    print(label,full,len(possible),round(float(sum(v['other_terminal'] for v in out)),3),flush=True)
    return label,results

def run_all(release,build,out,seed,ny=5):
    d=out/str(seed)
    plan=json.loads((d/'matched.json').read_text());a=unpack(d/'domain.npz')
    raw=release/str(seed)/'stage6.npz'
    assert model.sha(raw)==plan['sha'] and len(plan['years'])>=ny
    g=mesh(raw,build/'engine'/'land.so');m=matrix(g,a);del g
    records=dict(seed=seed,domain=plan,days=365*ny,results={})
    variants=[('frozen',False,True)]+[(n,o,r) for n in FACTORS for o,r in [(False,True),(True,True),(False,False)]]
    for case in variants:
        label,result=run_case(d,m,a,plan,*case,ny)
        records['results'][label]=result
    (d/f'head-{ny}.json').write_text(json.dumps(records,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['release','build','out']:p.add_argument(k,type=Path)
    p.add_argument('seed',type=int);p.add_argument('--ny',type=int,default=5)
    run_all(**vars(p.parse_args()))
