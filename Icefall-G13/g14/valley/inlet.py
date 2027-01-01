"""Native inlet support and the conditional release of an existing inventory."""
import argparse
import json
from pathlib import Path
import resource
import numpy as np
from terrain import DEFAULT,HERE,SEEDS,YEAR,digest,emit,state,packed
from windows import read
from water import G,INLET,Water,audit
from pulses import distance
from refine import EXTRA
from rounding import cells

# Maxima observed on closed disk controls in test_water. No unrelated stock
# enters the throughput, including earlier cumulative deposition.
FLOOR = np.array([1.22124533e-15,2.77826807e-19,1.20278679e-19])


def polygon(x,h):
    """Independent wet polygon and exact monomial integration over its fans."""
    poly = []
    for a,b in zip(x,np.roll(x,-1,axis=0)):
        if a[2]<h:
            poly.append(a)
        if (a[2]<h)!=(b[2]<h):
            p = a+(b-a)*((h-a[2])/(b[2]-a[2]))
            p[2] = h
            poly.append(p)
    result = np.zeros(5)
    for j in range(2,len(poly)):
        p = np.array([poly[0],poly[j-1],poly[j]])
        area = np.linalg.det((p[1:,:2]-p[0,:2]))/2.
        d = h-p[:,2]
        v = area*d.sum()/3.
        integral = area*(d.sum()**2+d@d)/24.
        first = area*(d.sum()*p[:,:2].sum(0)+d@p[:,:2])/12.
        result += np.r_[v,area,integral,first]
    return result


def geometry(w,tri,h):
    data = np.array([w.geometry(t,[h])[0] for t in tri])
    independent = np.array([polygon(t,h) for t in tri])
    np.testing.assert_allclose(data[:,[0,1,2,4,5]],independent,rtol=1.e-9,atol=1.e-9)
    return data


def pool(w,m,V):
    """Return the horizontal level for precisely V in the incident fan."""
    active = np.flatnonzero(m.fan)
    tri = m.x[m.tri[active]]
    b = m.x[m.center,2]
    sill = geometry(w,tri,b)
    low = tri[:,:,2].min()
    high = tri[:,:,2].max()+V/m.area[active].sum()+1.e-10
    def column(h):
        return np.array([w.geometry(t,[h])[0,0] for t in tri]).sum()
    if column(low)!=0. or column(high)<V:
        raise ArithmeticError('pool bounds')
    for _ in range(64):
        h = .5*(low+high)
        if h==low or h==high:
            break
        if column(h)<V:
            low=h
        else:
            high=h
    # Stay on the side that asks for no new water. Book the last-bit remainder.
    v = geometry(w,tri,low)
    remainder = V-v[:,0].sum()
    if remainder<0. or remainder>1.e-10*V:
        raise ArithmeticError('pool inversion')
    return active,sill,low,v,remainder


def measure(w,m,dt,reference,E):
    V = 120.*float(m.q)
    active,sill,h,v,remainder = pool(w,m,V)
    B = m.x[m.center,2]
    fixed = sill[:,0].sum()
    work = (h*v[:,0]-v[:,2]).sum()
    actual = reference['pulse']
    original = actual['input_m4']
    high = B+reference['source_peak_excess_m']
    angles = m.fan[active]
    initial = np.zeros((len(m.tri),8))
    initial[:,5] = m.x[m.tri,2].min(1)
    initial[active] = np.column_stack((v[:,0,None]*np.r_[1.,INLET],np.zeros((len(v),2)),
                                      v[:,3],v[:,1],h*v[:,0]-v[:,2]))
    info = dict(volume=V,minimum_volume=fixed,minimum_potential=(B*sill[:,0]-sill[:,2]).sum(),
                minimum_over_input=fixed/V,minimum_over_first_step=fixed/(m.q*dt),
                first_step_aperture_short=angles[sill[:,0]>=angles*m.q*dt].sum(),
                retained_at_120=actual['stored'][0],
                enough_at_120=(actual['stored'][0]>fixed),
                connected=(h>B),input_remainder=remainder,depth=h-B,
                original_potential=original,pool_potential=work,
                mean_forced_head_offset=original/V-B,mean_pool_head_offset=work/V-B,
                forced_peak_offset=high-B,archive_head_offset=E-B,
                horizontal_shift=v[:,4:].sum(0)/V,within_supplied_work=work<=original,
                within_static_work=work<=B*V,within_peak=h<=high,within_archive=h<=E,
                eligible=(h>B and work<=original))
    return info,initial


def ledger(m,before,r):
    observed = audit(m,before,r)
    err,scale,ratio = cells(m,before,r)
    outside = abs(err)>.001*scale+FLOOR
    gross = (abs(observed['residual'])<=.001*np.maximum.reduce([
           observed['inlet'],observed['exit']+observed['settled'],
           abs(observed['stored']-before[:,:3].sum(0))])+FLOOR).all()
    fields = ('exit','settled','stored','residual','ratio','max_cell_error','max_cell_ratio',
              'large_cell_count','peak_pressure_ratio','max_contact_gap_m',
              'unresolved_width_m3','exit_m4','storage_delta_m4','dissipation_m4',
              'implicit_loss_m4')
    return dict({k:observed[k] for k in fields},patch_closed=gross,above_floor=outside.sum(0),flags=[
        [i,k,err[i,k],scale[i,k],ratio[i,k]] for i,k in zip(*np.where(ratio>.001))])


def exits(m,water,V):
    f = m.conn[:,1]<0
    x = m.x[m.conn[f,2:],:2]
    q = water[f,0]
    old = distance(x.mean(1),m.old)
    radius = np.linalg.norm(x[:,0]-x[:,1],axis=1)/2.
    lo = q[old-radius>m.reach_widths.max()].sum()/V
    hi = q[old+radius>m.reach_widths.min()].sum()/V
    use = q>0.
    def bounds(target,ok):
        if not ok or not use.any():
            return None
        y = water[f,6:8][use]/q[use,None]
        a = np.linalg.norm(y-target[-1],axis=1)
        b = np.linalg.norm(x[use]-target[-1],axis=2).max(1)
        if (a>b+1.e-6).any():
            raise ArithmeticError('exit moment')
        return np.r_[q[use]@a,q[use]@b]/q.sum()
    return dict(beyond=[lo,hi],edge=bounds(m.old,m.old_ok),planes=bounds(m.ray,m.ray_ok))


def release(w,m,dt,initial,V):
    off = np.zeros_like(m.fan)
    a = w.interval(m,initial,off,dt,120.)
    early = ledger(m,initial,a)
    # The sediment already settled in the first interval is held separately.
    start = a.state.copy()
    previous = start[:,3:5].sum(0)
    start[:,3:5] = 0.
    b = w.interval(m,start,off,dt,240.)
    late = ledger(m,start,b)
    final = b.state[:,:3].sum(0)
    settled = np.r_[0.,previous+b.state[:,3:5].sum(0)]
    export = early['exit']+late['exit']
    total = V*np.r_[1.,INLET]
    balance = total-export-settled-final
    work = initial[:,7].sum()
    released_energy = work-b.state[:,7].sum()-early['exit_m4']-late['exit_m4']
    closure = (abs(balance)<=.001*total+FLOOR).all()
    return dict(first=early,last=late,export_fraction=export/total,settled_fraction=settled/total,
                stored_fraction=final/total,balance=balance,
                closed=closure and early['patch_closed'] and late['patch_closed'] and not (early['above_floor'].any() or late['above_floor'].any()),
                released_energy=released_energy,
                first_exit=a.metrics[7] if a.metrics[7]>=0. else (
                    b.metrics[7]+120. if b.metrics[7]>=0. else None),
                **exits(m,a.edge+b.edge,V))


def heads(states,controls,seed,network):
    o = state(states,seed)
    donors,k,A = packed(controls/f'{seed}.bin',o)
    if network['pairing']!=o.pair or network['state_sha256']!=o.sha256:
        raise ValueError('archived geometry mismatch')
    index = A['ctlOffset'][k].astype(int)
    np.testing.assert_array_equal(index,A['ctlOffset'][k])
    speed = o.Q[donors]/YEAR/A['ctlArea'][index]
    stage = A['rz'][k].astype(float)+A['ctlRise'][index]
    return dict(zip(donors,stage+speed**2/(2.*G)))


def run(states,controls,work,seed):
    network = work/f'{seed}-network.json'
    data = json.loads(network.read_text())
    control = heads(states,controls,seed,data)
    w = Water(work)
    result = dict(seed=seed,network=digest(network),protocol=digest(HERE/'INLET.md'),
                  code={n:digest(HERE/n) for n in ('inlet.py','water.py','storage.cpp','windows.py',
                                                  'pulses.py','rounding.py','terrain.py')},
                  floor=FLOOR,records=[])
    for site in data['sample']['sites']:
        label = site['label']
        rates = [(0,.5),(1,.5),(2,.5)]+([(3,.25),(4,.125)] if label in EXTRA else [])
        for s,dt in rates:
            path = (work/'pulses'/str(seed)/label/f'60-{s}-0.5-ref.json' if s<=2 else
                    work/'refined'/str(seed)/label/f'{s}-{dt}.json')
            ref = json.loads(path.read_text())
            if (ref['site']!=site or ref['signature']['input']!=digest(work/f'{seed}-{label}-60.npz')
                  or ref['signature']['network']!=digest(network)):
                raise ArithmeticError('unmatched reference')
            m = read(work,seed,label,60,s)
            E = control[site['donor']]-m.origin[2]
            info,init = measure(w,m,dt,ref['result'],E)
            if not s:
                base = info['minimum_volume']
            np.testing.assert_allclose(info['minimum_volume']*8**s,base,atol=1.e-9,rtol=1.e-10)
            row = dict(label=label,division=2**s,dt=dt,reference=digest(path),**info)
            if info['eligible'] and s<=2:
                print(seed,label,2**s,'connected at',info['depth'],flush=True)
                row['release'] = release(w,m,dt,init,info['volume'])
            result['records'].append(row)
    path = work/f'{seed}-inlet.json'
    emit(path,result)
    print(seed,path.stat().st_size,'bytes, peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--work',type=Path,default=DEFAULT)
    args = p.parse_args()
    for seed in SEEDS:
        run(args.states,args.controls,args.work,seed)
