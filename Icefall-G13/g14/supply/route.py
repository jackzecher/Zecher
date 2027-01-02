"""Couple annual surface routing to conservative distributed groundwater returns.

Every unit of slow water enters the aquifer once and returns once. An ocean
arrival is terminal. The model evaluates the modern state, holding geometry,
lake volume, the soil budget, and the direction of surface flow fixed.
"""
from pathlib import Path
from dataclasses import replace
import sys,json,hashlib,argparse
import numpy as np
from numba import njit
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'ecology'))
from aquifer import network,equilibrium
from provenance import replay
from observer import snapshot

YR=31560000.
DRAW=.008

@njit
def assign(rec,order,ocean):
    n=len(order)
    basin=np.full(n,-1,dtype=np.int32)
    for i in order:
        if i<0 or i>=n or basin[i]!=-1:raise ValueError('invalid node order')
        j=rec[i]
        if j<0 or j>=n:raise ValueError('invalid receiver')
        if ocean[i]:basin[i]=i
        elif j==i or basin[j]<0:raise ValueError('missing terminal or invalid order')
        else:basin[i]=basin[j]
    return basin

@njit
def route(rec,order,ocean,local):
    q=local.copy()
    for i in order[::-1]:
        if not ocean[i]:
            q[rec[i]]+=q[i]
    return q

@njit
def exchange(basin,p,nb,g,h,trans,decay,cap,fixed):
    """Enumerate actual cross-basin transfers once, from higher to lower head."""
    n=len(basin)
    exports=np.zeros(n)
    imports=np.zeros(n)
    for i in range(n):
        if fixed[i]:continue
        rel=np.exp((h[i]-cap[i])/decay[i])
        for e in range(p[i],p[i+1]):
            j=nb[e]
            if basin[j]!=basin[i] and h[i]>h[j]:
                conductance=g[e]*2./(1./trans[i]+1./trans[j])
                q=conductance*(h[i]-h[j])*rel
                exports[basin[i]]+=q
                imports[basin[j]]+=q
    return exports,imports


def ledger(basin,outlet,terms,ex,im,arrival):
    """Soil, aquifer and surface budgets summed independently per first sea cell."""
    n=len(basin)
    def agg(x):
        return np.bincount(basin,weights=x,minlength=n)
    rain=agg(terms['precip'])
    evaporation=agg(terms['evap'])
    dstore=agg(terms['storage_change'])
    supply=agg(terms['slow']+terms['fast'])
    given=rain+im
    leaving=evaporation+ex+arrival
    residual=given-leaving-dstore
    scale=np.maximum(np.maximum(given,leaving),np.abs(dstore))
    residual2=supply+im-arrival-ex
    scale2=np.maximum(supply+im,arrival+ex)
    def errors(err,scale):
        if np.any((scale==0)&(err!=0)):raise ValueError('unbudgeted node')
        active=outlet&(scale>0)
        r=np.abs(err[active])/scale[active]
        return dict(active=int(active.sum()),max_m3_per_year=float(np.max(np.abs(err))),
                    max_ratio=float(r.max(initial=0.)),over_point_one_percent=int((r>.001).sum()),
                    global_m3_per_year=float(err.sum()),l1_m3_per_year=float(np.abs(err).sum()))
    if np.any((~outlet)&((scale!=0)|(scale2!=0))):raise ValueError('transfer credited to nonterminal')
    return dict(annual=errors(residual,scale),delivered=errors(residual2,scale2),
                gross_boundary_m3yr=float(ex.sum()),net_reassignment_m3yr=float(.5*np.abs(ex-im).sum()),
                cross_border_imports_m3yr=float(im.sum()),marine_arrival_m3yr=float(arrival.sum()),
                marine_surface_basins=int((supply>0).sum()),
                marine_groundwater_only=int(((supply==0)&(arrival>0)).sum()),
                original_wet_now_dry=int(((supply>0)&(arrival==0)).sum()))


def census(rec,mode,ocean,q,local,old,length):
    n=len(q)
    drawn=(q>=YR*DRAW)&(~ocean)&(mode!=1)
    prev=(old>=YR*DRAW)&(~ocean)&(mode!=1)
    donors=np.bincount(rec[drawn],minlength=n)
    first=drawn&(donors==0)
    # Attribute flow on the first mapped link, including tributaries below
    # the display threshold and discharge passing through ice.
    def incoming(active):
        return np.bincount(rec[active],weights=q[active],minlength=n)
    ice=incoming((~ocean)&(mode==1))
    weak=incoming((~ocean)&(~drawn)&(mode!=1))
    jump=first&(q>=.03*YR)
    delta=q-local-ice-weak-incoming(drawn)
    if np.max(abs(delta))>1.e-5:raise ArithmeticError('local attribution')
    def counts(mask):
        return {'nodes':int(mask.sum()),'length_km':float(length[mask].sum()/1.e3)}
    top=np.flatnonzero(first)
    top=top[np.argsort(-q[top],kind='stable')[:10]]
    rows=[dict(node=int(i),local_Ls=1e3*local[i]/YR,small_Ls=1e3*weak[i]/YR,
               ice_Ls=1e3*ice[i]/YR,out_Ls=1e3*q[i]/YR) for i in top]
    return dict(visible=counts(drawn),prior=counts(prev),gained=counts(drawn&~prev),lost=counts(prev&~drawn),
                first_links=counts(first),first_over_30_Ls=counts(jump),first_from_ice=counts(first&(ice>0)),
                highest_starts=rows,worst_node_error_m3yr=float(np.max(abs(delta))),
                length_changed_over_ten_percent_km=float(length[prev&(abs(q-old)>.1*old)].sum()/1000.),
                max_discharge_change_m3s=float(np.max(abs(q[prev]-old[prev]),initial=0.)/YR))


def leakage(net,returns,mode,ocean,old):
    """Classify outlet returns using the frozen G13 map for observation only."""
    q=old/YR
    drawn=(q>=DRAW)&(~ocean)&(mode!=1)
    obs={'ocean':ocean,'ice':(~ocean)&(mode==1),'pond':(~ocean)&(mode==2),
         'large_drawn':drawn&(mode==0)&(q>.15),
         'small_drawn':drawn&(mode==0)&(q<=.15),
         'unmapped':(~ocean)&(mode==0)&(q<DRAW)}
    if not np.all(sum(obs.values())==1):raise ValueError('reporting partition')
    return {k:dict(all_m3yr=float(returns[v].sum()),from_mobile_m3yr=float(returns[v&(net.drain==0)].sum()))
            for k,v in obs.items()}


def process(root,seed,out):
    out.mkdir(parents=True,exist_ok=True)
    raw=root/str(seed)/'stage6.npz'
    obj=snapshot(root,seed)
    with np.load(raw,allow_pickle=False) as f:
        obj.f['gw']=f['f_gw']
        obj.mesh.fw=f['fw']
        l=obj.last
        for key in ('Qfast','rec','ord','len'):
            l[key]=f['l_'+key]
    net,legacy=network(obj)
    rec,order,old,mode,length=(l[k] for k in ('rec','ord','Q','mode','len'))
    ocean=l['ocean'].astype(bool)
    basin=assign(rec,order,ocean)
    terms,err=replay(obj,net.source)
    natural=terms['fast']+terms['slow']
    if np.min(natural)<0:raise ArithmeticError('negative yield')
    q0=route(rec,order,ocean,natural)
    # Marine cells in G13 can drain to another marine cell. Here stop at the
    # very first ocean cell and compare the entire *terrestrial* network.
    np.testing.assert_allclose(q0[~ocean],old[~ocean],atol=1.e-5,rtol=1.e-11)
    zeros=np.zeros(len(old))
    dry=ledger(basin,ocean,terms,zeros,zeros,np.where(ocean,q0,0.))
    with raw.open('rb') as fd:identity=hashlib.file_digest(fd,'sha256').hexdigest()
    summary=dict(seed=seed,legacy_depth_max_m=legacy,slow_source_error_m3yr=err,
                 input_sha256=identity,
                 ice_nodes=int(np.count_nonzero(mode==1)),sources_m3yr={k:float(v.sum()) for k,v in terms.items()},
                 terrestrial_reproduction_m3yr=float(np.max(abs(q0[~ocean]-old[~ocean]))),
                 control=dict(ledger=dry,surface=census(rec,mode,ocean,q0,natural,old,length)))
    print('verified',seed,summary['terrestrial_reproduction_m3yr'],flush=True)
    # The head at a mobile site is capped by its bed. No fixed rate or
    # prescribed stream threshold enters the released drainage boundary.
    cap=np.where(ocean,0.,np.where(mode==2,l['w'],obj.f['bed']))
    drains=np.where(ocean,1,np.where(mode==2,2,0)).astype('u1')
    free=replace(net,bed=cap,drain=drains,source=terms['slow'].copy())
    for label,n,factor in [('E2',net,1.),('new',free,1.),('low',free,.1),('high',free,10.)]:
        depth,returns,check=equilibrium(n,factor)
        if np.min(returns)<0:raise ArithmeticError('negative groundwater return')
        ex,im=exchange(basin,n.p,n.nb,n.geometry,n.bed-depth,n.saturated*factor,n.decay,n.bed,n.drain)
        local=terms['fast']+returns
        q=route(rec,order,ocean,local)
        received=np.where(ocean,q,0.)
        budget=ledger(basin,ocean,terms,ex,im,received)
        flux=census(rec,mode,ocean,q,local,old,length)
        entry=dict(hydraulic=check,ledger=budget,surface=flux,
                   marine_direct_m3yr=float(returns[ocean].sum()),
                   returns_by_original_map=leakage(n,returns,mode,ocean,old))
        if label=='new':
            np.savez_compressed(out/f'{seed}-new.npz',Q=q,returns=returns,depth=depth,fast=terms['fast'],
                                Qfast=route(rec,order,ocean,terms['fast']),basin=basin,imports=im,exports=ex,
                                sea_arrivals=received,input_sha256=summary['input_sha256'])
        summary[label]=entry
        print(label,check['iterations'],budget['annual']['max_ratio'],budget['delivered']['max_ratio'],
              flux['visible'],flush=True)
        tmp=out/f'{seed}.part'
        tmp.write_text(json.dumps(summary,indent=1,allow_nan=False)+'\n')
        tmp.replace(out/f'{seed}.json')
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('seed',type=int,choices=[321492,281115])
    a=p.parse_args()
    process(a.root,a.seed,a.out)
