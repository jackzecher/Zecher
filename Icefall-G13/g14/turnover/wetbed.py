"""T2. Change only the last loose-transport call in a C2+C7 stage-one replay."""
from pathlib import Path
import sys, json, ctypes as ct
from trace import BUILD, REF, ROOT, LINEAR, DATES, history, layer_history, fresh, partition


def fields(np, form, M, par, x, b, s, rule):
    """Compute mobility, potential and conductance with no change to stocks."""
    sea,H,expo = x['sea'],x['H'],x['expo']
    depth = np.maximum(sea-b,0)
    o = x['ocean']
    coast = x['oc2']
    fw = M.fw
    if rule=='original':
        level = x['w']-b
        lake = (x['mode']==2) | ((o==0) & (level>.08))
    elif rule in ('inland','full'):
        new,w,_,_,_ = fresh(np,form,M,b,H,sea)
        if rule=='full':
            o = coast = new
        level = w-b-H
        blocked = (new==0) & (H>5.)
        lake = (new==0) & ~blocked & (level>.05)
        if blocked.any():
            donor = np.repeat(blocked,np.diff(M.p))
            fw = np.where(donor|blocked[M.nb],0.,fw)
    else:
        raise ValueError(rule)
    water = par['Kw']*expo*np.exp(-depth/par['zw'])+.6*np.exp(-depth/30.)
    mob = np.where(o==1,water,np.where(lake,6.*np.clip(level/3.,0,1),0.))
    adjacent = np.zeros(M.N,bool)
    form.lib.g14_adjacent(M.N,*map(form.v,(M.p,M.nb,o,adjacent)))
    swash = (o==0) & adjacent & (b<sea+2.2) & (s>.8)
    mob[swash] = .5*par['Kw']*expo[swash]+4.
    zone = (((depth<25)&(coast==1))|adjacent) & (b<sea+4)
    pot = form.shoreface(M,None,b,sea,zone,120.)
    return mob,pot,fw


def summary(np,form,M,x,b):
    r,q,H = x['rec'],x['Q'],x['H']
    dry = (x['ocean']==0)&(x['mode']==0)
    i = np.flatnonzero(dry & dry[r] & (r!=np.arange(M.N)))
    j = r[i]
    bad = b[i]<b[j]-.08
    m,w,rec,_,_ = fresh(np,form,M,b,H,x['sea'])
    kind = partition(np,i,j,b,H,m,w,rec)
    def pair(mask):
        return [int(mask.sum()),float(q[i[mask]].sum())]
    return dict(n=len(i),flow=float(q[i].sum()),bad=pair(bad),
                dry_divert=pair(kind==4),changed=pair(rec[i]!=j),
                fate=[pair(bad & (kind==k)) for k in range(6)],
                area_km2=float(M.area[m==0].sum()/1e6),
                spill_space_m3=float(M.area@np.where((m==0)&(H<=5),np.maximum(w-b-H,0),0)))


def integrate(work, seed, draw, steps=332, rule='full'):
    assert seed in (281115,321492) and draw in (0,1)
    work.mkdir(exist_ok=False,parents=True)
    base_setup = history.setup

    def setup(build,reference,d):
        np,form,folder = base_setup(build,reference,d)
        advance = form.Island.advance
        archive = ROOT / (('history' if seed==281115 else 'paired')+str(draw))
        control = np.load(archive/'bed.npy',mmap_mode='r')
        def replay(island,dt):
            step = island.step+1
            M = island.mesh
            old = form.lib.spread_pc
            row = dict(step=step,rule=rule)
            def spread(n,p,j,L,fw,A,mob,pot,years,limit,z,sed,relax,metrics):
                loc = sys._getframe(1).f_locals
                assert loc['s'] is island and n==M.N and dt==years.value==25000.
                x = {k:loc[k] for k in ('sea','ocean','oc2','mode','rec','H','w','Q')}
                x['expo'] = island.expo
                b0 = island.f['bed'].copy()
                s0 = island.f['sed'].copy()
                def view(ptr):
                    return np.ctypeslib.as_array(ct.cast(ptr,ct.POINTER(ct.c_double)),shape=(n,))
                assert np.array_equal(b0,view(z)) and np.array_equal(s0,view(sed))
                m0,h0,_ = fields(np,form,M,island.par,x,b0,s0,'original')
                assert np.array_equal(view(mob),m0) and np.array_equal(view(pot),h0)
                m1,h1,w1 = fields(np,form,M,island.par,x,b0,s0,rule)
                assert 'opening' not in row
                row['opening'] = summary(np,form,M,x,b0)
                row['switch_off_km2'] = float(M.area[(m0>0)&(m1==0)].sum()/1e6)
                row['switch_on_km2'] = float(M.area[(m1>0)&(m0==0)].sum()/1e6)
                row['modified_km2'] = float(M.area[m1!=m0].sum()/1e6)
                row['potential_km2'] = float(M.area[h1!=h0].sum()/1e6)
                result = old(n,p,j,L,form.v(w1),A,form.v(m1),form.v(h1),years,limit,z,sed,relax,metrics)
                b,s = view(z),view(sed)
                row['closing'] = summary(np,form,M,x,b)
                row['moved_m3'] = float(np.abs(s-s0)@M.area*.5)
                row['imbalance_m3'] = float((s-s0)@M.area)
                row['rock_error_m'] = float(abs((b-s)-(b0-s0)).max())
                assert s.min()>=0 and row['rock_error_m']<1.e-8
                return result
            form.lib.spread_pc = spread
            try:
                result = advance(island,dt)
            finally:
                form.lib.spread_pc = old
            if rule=='original':
                assert control[step].tobytes()==island.f['bed'].tobytes(),step
            err = abs(control[step]-island.f['bed'])
            row.update(peak_m=float(err.max()),integral_m3=float(M.area@err),
                       relative_solid=float(result[6]),warning=float(result[20]))
            close = row['closing']
            assert close['bad'][1]/max(1.e-9,close['flow'])==row['warning']
            with (work/'impact.jsonl').open('a') as f:
                print(json.dumps(row,separators=(',',':'),allow_nan=False),file=f)
            return result
        form.Island.advance = replay
        return np,form,folder
    history.setup = setup
    try:
        layer_history.run(BUILD,REF,LINEAR,ROOT,work/'history',draw,steps,seed)
    finally:
        history.setup = base_setup


if __name__=='__main__':
    integrate(Path(sys.argv[1]),*map(int,sys.argv[2:5]),*sys.argv[5:])
