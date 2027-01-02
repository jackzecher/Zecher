"""T5. Couple the inherited moving attack to the T4 water-boundary operator."""
import numpy as np
from scipy.ndimage import distance_transform_edt
from trace import fresh
from delivery import convey, slump
from mouth import settle


def levels(curve,start,dt,turns,clock):
    if type(turns)!=int or turns<1 or dt<=0 or clock not in ('dated','fixed','inherited'):
        raise ValueError('clock')
    if clock=='inherited' and turns!=1:
        raise ValueError('single original attack only')
    end = curve(start+dt)
    if clock=='dated':
        return [curve(start+dt*i/turns) for i in range(1,turns)]+[end]
    return [end]*turns


def exposure(form,M,b,sea):
    """Repeat the stage-one fetch calculation with the current bathymetry."""
    m,n = 160,32
    dx = form.W/m
    depth = np.ascontiguousarray(sea-M.grid(m,b))
    wet = (depth>0.).astype('u1').copy()
    distance = distance_transform_edt(wet>0)*dx
    wet[(wet>0)&(distance>700.)&(depth>30.)] = 2
    angles = np.arange(n)*2*np.pi/n
    weights = .12+np.maximum(0,np.cos(angles-(np.pi+np.deg2rad(22))))**2
    weights /= weights.sum()
    fields = [np.zeros_like(depth) for _ in range(4)]
    d,v = form.d,form.v
    form.lib.fetch(m,d(dx),v(wet),n,v(weights),v(angles),d(9000.),v(depth),*map(v,fields))
    row,col = distance_transform_edt(wet!=1,return_indices=True,return_distances=False)
    near = (distance>0)|(distance_transform_edt(wet==0)*dx<2.5*dx)
    # No alongshore drift is invoked in stage one.
    e = form.gf(np.where(near,fields[0][row,col],0.),.7)
    return np.maximum(M.node(e),0.)


def absorb(form,M,x,b,s,stock,dt,river,wave,rule):
    """One parcel and a conserved water inventory. No implicit outer time step."""
    sea,H = x['sea'],x['H']
    route = fresh(np,form,M,b,H,sea+.5)
    dry = route[0]==0
    q = np.where(x['ocean']!=0,x['Q']*dt,0.)
    supply = float(q.sum())
    old = float(stock.sum())
    store,drop,load,passed,flow = convey(M,x,b,route,river,stock+q,dt,form.PAR,rule=='carry')
    orphan = drop+np.where(dry,wave,0.)
    waterborne = load+np.where(dry,0.,wave)
    bed = b.copy()
    bedrock = b-s
    book = settle(form,M,x,b,s,waterborne)
    if book[4]>1.e-6:
        raise ArithmeticError(('unexpected stranded marine load',book[4]))
    held = float(orphan.sum())
    book[1] += held*form.PAR['coarse']
    book[2] += held*(1.-form.PAR['coarse'])
    book[3] += held
    book[4] = river[dry].sum()+wave[dry].sum()
    book[7] = book[3]-book[1]-book[2]-book[0]
    moved,calls = slump(form,M,sea,b,s,orphan)
    store,release = discharge(form,M,x,b,store,dt)
    out = float(passed.sum())+release
    water_error = old+supply-out-float(store.sum())
    mass = float(river.sum()+wave.sum())
    solid_error = float((b-bed)@M.area+book[0]-mass)
    assert abs(water_error)<max(1.e-6,(old+supply)*1.e-11)
    assert abs(book[3]-mass)<max(1.e-5,mass*1.e-10)
    assert abs(solid_error)<max(1.e-5,mass*1.e-10)
    assert np.max(np.abs((b-s)-bedrock))<1.e-8 and s.min()>=0.
    assert abs(flow['river_drop_m3']+flow['arriving_m3']-river.sum())<max(1.e-5,mass*1.e-11)
    flow.update(water_in_m3=supply,water_out_m3=out,water_error_m3=water_error,
                solid_error_m3=solid_error,post_stock_m3=float(store.sum()),
                release_m3=release,blocked_river_m3=float(river[dry].sum()),
                blocked_wave_m3=float(wave[dry].sum()),export_m3=float(book[0]),
                loose_edge_m3=moved,relax_calls=calls,peak_load_m=float((b-bed).max()))
    return book,store,flow


def discharge(form,M,x,b,store,dt):
    if not store.any():
        return store,0.
    after = fresh(np,form,M,b,x['H'],x['sea']+.5)
    retained,_,_,release,_ = convey(M,x,b,after,np.zeros(M.N),store,dt,form.PAR)
    return retained,float(release.sum())


def cycle(form,M,x,b,s,notch,wear,stock,start,turns,clock,rule,attack=None,period=25000.):
    """Couple waves to each sediment pulse. Mutate the four physical stocks in place."""
    if rule not in ('water','carry'):
        raise ValueError('delivery')
    if attack is None:
        attack = form.lib.coast13
    tides = levels(form.world.sealevel,start,period,turns,clock)
    assert tides[-1]==x['sea']
    dt = period/turns
    v,d = form.v,form.d
    rate = form.PAR['wave']*np.minimum(x['K'],9.)**1.6
    river = x['river']/turns
    assert not np.any(river[x['ocean']==0])
    runoff = float((x['run']*M.area*(x['ocean']==0)).sum())*period
    book = np.zeros(8)
    details = []
    prior = b.copy()
    initial_stock = float(stock.sum())
    H = x['H']
    for sea in tides:
        if clock=='inherited':
            ocean,expo = x['ocean'].copy(),x['expo']
        else:
            ocean = fresh(np,form,M,b,H,sea)[0]
            expo = exposure(form,M,b,sea)
        assert np.all(ocean[M.rim!=0]) and np.all(b[M.rim!=0]<sea)
        ex2 = expo.copy()
        total = river.copy()
        bed0,soil0 = b.copy(),s.copy()
        volume = attack(M.N,*map(v,(M.p,M.nb,M.L,M.area,ocean,ex2,rate)),
                        d(sea),d(dt),*map(v,(notch,b,s,total,wear)))
        wave = total-river
        rock = (bed0-soil0)-(b-s)
        change = float((bed0-b)@M.area)
        assert rock.min()>-1.e-8 and wave.min()>=0.
        assert max(abs(change-volume),abs(volume-wave.sum()))<max(1.e-5,volume*1.e-10)
        sub = dict(x,oc2=ocean,ex2=ex2,sea=sea)
        mb,stock,row = absorb(form,M,sub,b,s,stock,dt,river,wave,rule)
        book += mb
        row.update(sea=sea,wave_m3=float(volume),rock_m3=float(rock@M.area),
                   cover_m3=float(change-rock@M.area),
                   attack_error_m3=change-volume)
        details.append(row)
    def summed(key):
        return sum(row[key] for row in details)
    source = float(x['river'].sum())
    net = float((b-prior)@M.area+book[0]-source)
    supplied = summed('water_in_m3')
    out = summed('water_out_m3')
    assert abs(net)<max(1.e-4,book[3]*1.e-10)
    assert abs(runoff-supplied)<max(1.e-5,supplied*1.e-11)
    assert abs(book[3]-source-summed('wave_m3'))<max(1.e-5,book[3]*1.e-10)
    stats = dict(turns=turns,clock=clock,rule=rule,net_m3=net,initial_m3=initial_stock,
                 input_m3=source,water_in_m3=supplied,water_out_m3=out,
                 wave_m3=summed('wave_m3'),rock_m3=summed('rock_m3'),
                 export_m3=float(book[0]),peak_load_m=max(t['peak_load_m'] for t in details),
                 closing_stock_m3=float(stock.sum()),records=details)
    return book,stock,stats,expo,ocean,ex2


def end_budget(form,M,x,b,stock,stats,period=25000.):
    stock,released = discharge(form,M,x,b,stock,period)
    available = stats['initial_m3']+stats['water_in_m3']
    output = stats['water_out_m3']+released
    err = available-output-float(stock.sum())
    assert abs(err)<max(1.e-5,available*1.e-11)
    stats.update(stored_m3=float(stock.sum()),post_release_m3=released,water_error_m3=err)
    return stock
