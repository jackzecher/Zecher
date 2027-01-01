"""Challenge the slowest aquifer case with a tighter fixed point.

The preregistered 10x solve may reach the sweep cap before the last active
face stops changing, including on 321492. Keep the original limited result.
"""
from pathlib import Path
import json,argparse
import numpy as np
from dataclasses import replace
from route import network, snapshot, replay, equilibrium, assign, route, exchange, ledger, census

def rerun(root,dest,seed):
    base=json.loads((dest/f'{seed}.json').read_text())['high']
    obj=snapshot(root,seed)
    l=obj.last
    with np.load(root/str(seed)/'stage6.npz',allow_pickle=False) as f:
        obj.f['gw']=f['f_gw']
        obj.mesh.fw=f['fw']
        for k in ('rec','ord','len','Qfast'):l[k]=f['l_'+k]
    ocean=l['ocean'].astype(bool)
    mode=l['mode']
    net,_=network(obj)
    terms,_=replay(obj,net.source)
    rec,order=l['rec'],l['ord']
    basin=assign(rec,order,ocean)
    cap=np.where(ocean,0.,np.where(mode==2,l['w'],obj.f['bed']))
    drains=np.where(ocean,1,np.where(mode==2,2,0)).astype('u1')
    free=replace(net,bed=cap,drain=drains,source=terms['slow'].copy())
    d,r,s=equilibrium(free,10.,tolerance=1.e-10,max_steps=30000)
    if s['iterations']>=30000:raise ArithmeticError('still limited')
    ex,im=exchange(basin,net.p,net.nb,net.geometry,cap-d,net.saturated*10.,net.decay,cap,drains)
    local=terms['fast']+r
    q=route(rec,order,ocean,local)
    budget=ledger(basin,ocean,terms,ex,im,np.where(ocean,q,0.))
    flux=census(rec,mode,ocean,q,local,l['Q'],l['len'])
    diff=dict(max_steps_original=5000,iterations_original=base['hydraulic']['iterations'],
              iterations_tighter=s['iterations'],
              marine_direct_change_m3yr=float(r[ocean].sum()-base['marine_direct_m3yr']),
              boundary_gross_change_m3yr=budget['gross_boundary_m3yr']-base['ledger']['gross_boundary_m3yr'],
              visible_count_difference=flux['visible']['nodes']-base['surface']['visible']['nodes'],
              visible_length_change_km=flux['visible']['length_km']-base['surface']['visible']['length_km'])
    print(seed,diff,flush=True)
    (dest/f'{seed}-limit.json').write_text(json.dumps(dict(seed=seed,delta=diff,hydraulic=s,
        surface=flux,ledger=budget),indent=1,allow_nan=False)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('seed',type=int,choices=(321492,281115))
    a=p.parse_args()
    rerun(a.root,a.dest,a.seed)
