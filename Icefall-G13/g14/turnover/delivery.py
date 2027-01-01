"""T4. Water and grains at a moving boundary. All transfers use physical neighbors."""
from math import expm1
import numpy as np
from trace import fresh
from mouth import settle


def retain(water,grains,space,dt,area,ks,kt,qc,m,slope):
    """Return water held and deposition (m³) in a former boundary reach.

    A rise displaces water. Deposition is the non-eroding branch of the
    original stream law at the opening energy gradient. Deeper ponds pay
    for their fill before passing water. At zero flow all grains settle.
    """
    if min(water,grains,space,slope)<0 or min(dt,area,ks,kt,qc)<=0:
        raise ValueError('invalid reach')
    if grains==0:
        return min(water,space),0.
    if water+grains<=space or water==0:
        return water,grains
    def deposit(through):
        q = through/dt
        drive = q**m*(-expm1(-q/qc))*slope
        return max(0.,(grains-dt*kt*q*drive)/(1.+kt*q/(ks*area)))
    low = deposit(water)
    if space<=low:
        return 0.,low
    high = min(space,grains)
    # In this interval F(d) = d - deposit(water - max(0,space-d))
    # is increasing. Bracket the unique retained volume with through-flow.
    low = max(low,space-water)
    for _ in range(54):
        mid = .5*(low+high)
        if mid<deposit(max(0.,water-(space-mid))):
            low = mid
        else:
            high = mid
    solid = .5*(low+high)
    return min(water,max(0.,space-solid)),solid


def convey(M,x,bed,route,river,water,dt,par,carry=False):
    """Threshold fill along a drainage tree. No second extraction of hillslope runoff."""
    ocean,w,r,L,order = route
    stored,drop = np.zeros(M.N),np.zeros(M.N)
    load,flow = river.copy(),water.copy()
    moved,travel,count = 0.,0.,0
    ice = x['H']
    # Only the paths downstream from inputs can be active. Build the
    # downstream paths in reverse topological order using a sparse heap.
    from heapq import heapify, heappop, heappush
    rank = np.empty_like(order)
    rank[order] = np.arange(M.N)
    queued = (ocean==0)&((flow>0)|(load>0))
    heap = [-int(k) for k in rank[queued]]
    heapify(heap)
    while heap:
        i = order[-heappop(heap)]
        j = r[i]
        assert rank[j]<rank[i] and w[i]>=w[j]
        space = M.area[i]*max(0.,w[i]-bed[i]-ice[i])
        if carry and flow[i]>space:
            retained,deposited = space,0.
        elif carry:
            # No carrier after filling. Allow local sediment to displace
            # water but do not send grains onward without a wet path.
            deposited = load[i]
            retained = min(flow[i],max(0.,space-deposited))
        else:
            retained,deposited = retain(flow[i],load[i],space,dt,M.area[i],
                                         x['Ks'][i],par['Kt'],x['qc'][i],
                                         par['m'],(w[i]-w[j])/L[i])
        stored[i] = retained
        drop[i] = deposited
        flux = load[i]-deposited
        release = flow[i]-retained
        assert release>=0. and flux>=0.
        if release<=0. and flux>1.e-8:
            raise ArithmeticError('dry grain transfer')
        load[j] += flux
        flow[j] += release
        moved += flux
        travel += flux*L[i]
        count += 1
        if ocean[j]==0 and not queued[j] and (flow[j]>0 or load[j]>0):
            heappush(heap,-int(rank[j]))
            queued[j] = True
    load[ocean==0] = 0.
    flow[ocean==0] = 0.
    info = dict(active=count,advected_edge_m3=float(moved),work_m4=float(travel),
                arriving_m3=float(load.sum()),river_drop_m3=float(drop.sum()),
                passed_water_m3=float(flow.sum()),stored_m3=float(stored.sum()))
    return stored,drop,load,flow,info


def slump(form,M,sea,b,s,loose):
    """Relax only the new stranded stock. Existing substrate is immobile."""
    v,d = form.v,form.d
    volume = float(loose.sum())
    if not volume:
        return 0.,0
    heap = loose/M.area
    b += heap
    moved = 0.
    # Re-enter the inherited active-front solver until a fresh full scan
    # finds no transfer at its own thickness and slope tolerances.
    for calls in range(1,201):
        amount = form.lib.repose(M.N,*map(v,(M.p,M.nb,M.L,M.area)),
                                d(sea),d(.68),d(.12),60,v(b),v(heap),None)
        moved += amount
        if amount==0.:
            break
    else:
        raise ArithmeticError(('gravity iteration exhausted',amount))
    assert heap.min()>=0. and abs(heap@M.area-volume)<=max(1.e-5,1.e-11*volume)
    s += heap
    return moved,calls


def deliver(form,M,x,b,s,rule,parts=1,water0=None):
    """One complete mouth interval. Keep one distributed water stock between calls."""
    assert isinstance(parts,int) and parts>=1 and rule in ('gravity','water','carry')
    sea = x['sea']
    H = x['H']
    dt = 25000./parts
    storage = np.zeros(M.N) if water0 is None else water0.copy()
    river = x['river']/parts
    wave = x['wave']/parts
    # Every parcel is introduced exactly once at its original sea outlet.
    inflow = np.where(x['ocean']!=0,x['Q']*dt,0.)
    assert not np.any(river[x['ocean']==0])
    assert abs(float(inflow.sum())-float((x['run']*M.area*(x['ocean']==0)).sum())*dt)<max(1.e-6,float(inflow.sum())*1.e-11)
    book = np.zeros(8)
    records = []
    b0,s0 = b.copy(),s.copy()
    for k in range(parts):
        route = fresh(np,form,M,b,H,sea+.5)
        o,w,_,_,_ = route
        dry = o==0
        assert np.all((b[M.rim!=0]<sea+.5)&(H[M.rim!=0]<1.12*(sea+.5-b[M.rim!=0])))
        info = dict(river_in_m3=float(river.sum()),wave_in_m3=float(wave.sum()),
                    blocked_river_m3=float(river[dry].sum()),blocked_wave_m3=float(wave[dry].sum()))
        old = float(storage.sum())
        if rule!='gravity':
            storage,deposit,arrival,flow,extra = convey(M,x,b,route,river,storage+inflow,dt,form.PAR,
                                                        carry=rule=='carry')
            info.update(extra)
            assert abs(float((deposit+arrival-river).sum()))<max(1.e-5,river.sum()*1.e-11)
            orphan = deposit+np.where(dry,wave,0.)
            marine = arrival+np.where(dry,0.,wave)
        else:
            orphan = np.where(dry,river+wave,0.)
            marine = np.where(dry,0.,river+wave)
        # The inherited plume uses the original donor directions. A displaced
        # parcel gains no invented donor jet at its destination.
        sub = settle(form,M,x,b,s,marine)
        if sub[4]>1.e-6:
            raise ArithmeticError(('missed isolation',sub[4]))
        # Preserve sediment class totals and original input and isolation
        # diagnostics separately. Every stranded grain left here is retained.
        held = float(orphan.sum())
        sub[1] += held*form.PAR['coarse']
        sub[2] += held*(1.-form.PAR['coarse'])
        sub[3] += held
        sub[4] = info['blocked_river_m3']+info['blocked_wave_m3']
        sub[7] = sub[3]-sub[1]-sub[2]-sub[0]
        book += sub
        moved,sweeps = slump(form,M,sea,b,s,orphan)
        info.update(local_m3=held,slumped_edge_m3=moved,relax_calls=sweeps,
                    exported_m3=float(sub[0]),max_rise_m=float((b-b0).max()))
        if rule!='gravity':
            # Displaced water can drain or fill another reach. Empty ponds
            # receive no new water unless it arrives on the new path.
            displaced = 0.
            if storage.any():
                after = fresh(np,form,M,b,H,sea+.5)
                storage,_,_,release,_ = convey(M,x,b,after,np.zeros(M.N),storage,dt,form.PAR)
                displaced = float(release.sum())
            net = old+float(inflow.sum())-float(flow.sum())-displaced-float(storage.sum())
            info.update(displaced_m3=displaced,end_storage_m3=float(storage.sum()),
                        initial_m3=old,supplied_m3=float(inflow.sum()),water_error_m3=net)
            assert abs(net)<max(1.e-6,(old+inflow.sum())*1.e-11)
        records.append(info)
    source = x['total'].sum()
    error = float((s-s0)@M.area+book[0]-source)
    assert abs(error)<max(1.e-5,source*1.e-10)
    assert abs(book[3]-source)<max(1.e-5,source*1.e-10)
    assert s.min()>=0. and np.max(abs((b-s)-(b0-s0)))<1.e-8
    return book,storage,dict(parts=parts,rule=rule,solid_error_m3=error,records=records)
