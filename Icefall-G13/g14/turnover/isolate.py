"""T2 matched closing-call and temporal comparisons, from exact T1 restarts."""
from pathlib import Path
import json, sys
import numpy as np
from trace import history, BUILD, REF, LINEAR, DATES, fresh
from wetbed import fields, summary
from minimax import mesh
from finite import solve, graph
from krylov import GMRES


def compare(M, arr, old):
    delta = np.abs(arr-old)
    return dict(max_m=float(delta.max()),abs_m3=float(delta@M.area),
                changed_km2=float(M.area[delta>.01].sum()/1e6))


def closing(form,M,x,rule,division,rebuild,gm,footprint='original'):
    b0,s0 = x['z_mouths13'],x['s_mouths13']
    bed,sed = b0,s0
    dt = 25000./division
    info = []
    for index in range(division):
        if index==0 or rebuild:
            mob,pot,fw = fields(np,form,M,form.PAR,x,bed,sed,rule)
            c = dict(p=M.p,nb=M.nb,L=M.L,area=M.area,fw=fw,
                     bed=bed,sed=sed,mob=mob,pot=pot)
            nodes,u,v,g = graph(c,25000.,footprint)
            # Keep the 25 kyr eligibility test fixed. Only time in fluxes scales.
            subgraph = nodes,u,v,g/division
        gm.iterations.clear()
        bed,sed,result = solve(dict(c,bed=bed,sed=sed),dt=dt,linear=gm,support=subgraph)
        result.pop('seconds')
        result['iterations'] = sum(gm.iterations)
        info.append(result)
    rock = np.abs((bed-sed)-(b0-s0)).max()
    assert rock<1.e-8 and sed.min()>=0.
    gap = float(M.area@(sed-s0))
    assert abs(gap)<max(1.e-6*division,1.e-11*sum(r['absolute_volume_m3'] for r in info))
    report = dict(rule=rule,parts=division,rebuild=rebuild,footprint=footprint,
                  net_m3=gap,rock_m=float(rock),final=summary(np,form,M,x,bed),
                  departure=compare(M,bed,x['z_spread_pc']),solves=info)
    return bed,sed,report


def matched(form,M,x):
    b0,s0 = x['z_mouths13'],x['s_mouths13']
    m0,h0,_ = fields(np,form,M,form.PAR,x,b0,s0,'original')
    now,w,r,_,_ = fresh(np,form,M,b0,x['H'],x['sea'])
    draining = (now==0)&(x['H']<=5)&(w<=b0+x['H'])
    def km2(mask):
        return float(M.area[mask].sum()/1e6)
    ref = x['z_spread_pc']
    before = summary(np,form,M,x,b0)
    for rule in ('original','inland','full'):
        m,h,_ = fields(np,form,M,form.PAR,x,b0,s0,rule)
        bed,sed,report = closing(form,M,x,rule,1,False,GMRES(LINEAR))
        if rule=='original':
            assert np.array_equal(ref,bed)
            assert np.array_equal(sed,x['s_spread_pc'])
        report.update(before=before,activated=km2((m0==0)&(m>0)),
                      lost=km2((m0>0)&(m==0)),retuned=km2((m0>0)&(m>0)&(m!=m0)),
                      potential=km2(h!=h0),drained=km2(draining&(m>0)),
                      dry_erosion_m3=float(np.maximum(b0-bed,0)[draining]@M.area[draining]),
                      dry_deposition_m3=float(np.maximum(bed-b0,0)[draining]@M.area[draining]))
        yield report


def refined(form,M,x,maximum):
    assert maximum in (2,4,8,16,32,64)
    gm = GMRES(LINEAR)
    initial,_,single = closing(form,M,x,'full',1,False,gm)
    yield single
    previous = {False:initial,True:initial}
    for parts in (2,4,8,16,32,64):
        if parts>maximum:
            break
        for adaptive in (False,True):
            bed,_,out = closing(form,M,x,'full',parts,adaptive,gm)
            out['previous'] = compare(M,bed,previous[adaptive])
            out['vs_one'] = compare(M,bed,initial)
            previous[adaptive] = bed
            if adaptive:
                out['vs_fixed'] = compare(M,bed,previous[False])
            yield out


def trial(source,aux,seed,maximum,dates):
    _,form,_ = history.setup(BUILD,REF,0)
    M = mesh(form,seed)
    for step in dates:
        assert step in DATES
        with np.load(source/f'stages{step}.npz') as data, np.load(aux/f'coast{step}.npz') as extra:
            x = {**data,**extra}
        x['sea'] = float(x['sea'])
        trials = matched(form,M,x) if maximum==1 else refined(form,M,x,maximum)
        for item in trials:
            item.update(step=step,seed=seed)
            print(json.dumps(item,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    trial(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),
          list(map(int,sys.argv[5:])))
