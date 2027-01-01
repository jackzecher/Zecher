"""T17. Limit the geological update to forcing before the boundary jump."""
from pathlib import Path
from contextlib import contextmanager
import sys,json
import numpy as np
from trace import history,BUILD,REF,save_initial
from island11 import digest,restore,HERE,SEEDS,read,write_bed,Grade
from chronology import Chronology
from network11 import survey
from outlets10 import level

T = -2700000.
RULES = ('original','left','cold_fixed')


def forcing(world):
    left = float(level(T))
    end = float(world.sealevel(T))
    assert abs(world.sealevel(np.nextafter(T,-np.inf))-left)<1.e-9
    assert end<left and world.cold(T)==max(0.,-end/125.)
    return left,end


@contextmanager
def interval(world,rule):
    assert rule in RULES
    left,end = forcing(world)
    actual,original = world.sealevel,world.cold
    cold0 = original(T)
    sea = end if rule=='original' else left
    thermal = cold0 if rule=='cold_fixed' else max(0.,-sea/125.)
    seen = [0,0]

    def boundary(t):
        if t==T:
            seen[0] += 1
            return sea
        return actual(t)

    def cold(t):
        if t==T:
            seen[1] += 1
            return thermal
        return original(t)

    world.sealevel,world.cold = boundary,cold
    try:
        yield sea,thermal
        assert seen[0]>=2 and seen[1]>=1
    finally:
        world.sealevel,world.cold = actual,original


class BankMeter:
    """Measure one unmodified bank call, including the previously unknown maxima."""
    def __init__(self,op):
        self.native = op
        self.rows = []

    def __call__(self,*args):
        from chronology import view
        n = args[0]
        area = view(args[5],n)
        a,b,s,p = [view(q,n) for q in args[-4:]]
        z,u,v,credit = b.copy(),s.copy(),p.copy(),a.copy()
        amt = self.native(*args)
        loss = z-b
        rock = loss-(u-s)
        tol = max(1.e-4,1.e-10*amt)
        assert min(loss.min(),rock.min(),(u-s).min(),(p-v).min())>=-1.e-9
        assert max(abs((p-v).sum()-amt),abs(area@loss-amt))<tol
        i = int(loss.argmax())
        self.rows.append(dict(m3=amt,rock_m3=float(area@rock),loose_m3=float(area@(u-s)),
            delivered_m3=float((p-v).sum()),peak=i,peak_m=float(loss[i]),
            old_m=float(z[i]),new_m=float(b[i]),credit=float(credit[i]),seed=args[17].value))
        return amt


def advance(model,s,n,q,old,index):
    stock,row = model.step(s,n,q,old)
    row.update(seed=s.seed,k=320+index//n,j=1+index%n,n=n,bed=digest(s.f['bed']),
               stock_m3=float(stock.sum()),t1_flow=q.flow)
    return stock,row


def inspect(form,M,root,lo,hi,r):
    with np.load(root/'ground332.npz') as f:
        x = dict(f)
    assert digest(x['bed'])==r['bed'] and float(x['sea'])==r['ledger'][1]
    i = np.repeat(np.arange(M.N),np.diff(M.p))
    keep = i<M.nb
    edges = i.astype(np.int64)*M.N+M.nb
    nodes = np.arange(M.N)
    surveys = {}
    for name,sea in [('before',lo),('after',hi)]:
        info,fields = survey(form,M,dict(x,sea=sea),i[keep],M.nb[keep],M.L[keep])
        for p in (x['rec'],fields['rec']):
            live = nodes!=p
            assert np.all(np.isin(nodes[live]*M.N+p[live],edges))
        assert info['flow']==r['flow'] and info['flagged']==r['current']
        info.update(step=332,n=r['n'],seed=r['seed'],sea=sea)
        surveys[name] = info
        with (root/(name+'.npz')).open('xb') as out:
            np.savez_compressed(out,**fields)
    return surveys


def run(work,dest,seed,n):
    assert seed in SEEDS and n in (4,8,16)
    original = read(HERE/'atlas-data','rivers%d'%seed)['cases'][str(n)]
    published = original['steps']
    assert len(published)==13*n
    _,form,_ = history.setup(BUILD,REF,0)
    lo,hi = forcing(form.world)
    top = work/f't{seed}_0'
    model = Chronology(form)
    measure = BankMeter(form.lib.lateral)
    form.lib.lateral = measure
    dest.mkdir(parents=True,exist_ok=False)
    base = form.Island(seed,dest,log=False)
    base.pitch = 120.
    base.start(120.,-11.e6)
    s = restore(np,base,top/'pre320.npz')
    M = s.mesh
    stock = np.zeros(M.N)
    with np.load(top/'stages320.npz') as x:
        ref = Grade(x)
    for i,old in enumerate(published[:-1]):
        stock,row = advance(model,s,n,ref,stock,i)
        assert row==old,(i,[k for k in row if row[k]!=old[k]])
        if (i+1)%n==0:
            print(seed,n,row['k'],row['bed'][:16],flush=True)
    assert s.t==T-25000./n
    checkpoint = dest/'incoming.npz'
    save_initial(np,s,checkpoint)
    out = dict(seed=seed,n=n,before=lo,after=hi,prefix=len(published)-1,
               start=digest(s.f['bed']),cases={})
    for rule in RULES:
        folder = dest/rule
        folder.mkdir(exist_ok=False)
        branch = restore(np,base,checkpoint)
        for k,x in s.f.items():
            np.testing.assert_array_equal(x,branch.f[k])
        with interval(form.world,rule) as (sea,cold):
            branch.boundary_stock,r = advance(model,branch,n,ref,stock.copy(),len(published)-1)
        assert r['ledger'][1]==sea and branch.t==T and form.world.sealevel(T)==hi
        if rule=='original':
            assert r==published[-1],[k for k in r if r[k]!=published[-1][k]]
        write_bed(branch,folder,332)
        surveys = inspect(form,M,folder,lo,hi,r)
        if rule=='original':
            a = original['water'][-1]
            assert all(surveys['after'][key]==val for key,val in a.items())
        rain = branch.rainN
        case = dict(advance=r,cold=cold,surveys=surveys,ice_m3=float(branch.last['H']@M.area),
            rain=digest(rain),rain_range=[float(rain.min()),float(rain.max())],
            gw_m3=float(branch.f['gw']@M.area),stock=digest(branch.boundary_stock))
        out['cases'][rule] = case
        print(rule,sea,cold,r['marine']['rock_m3'],r['current'][1]/r['flow'],
              surveys['after']['land_km2'],flush=True)
    form.lib.lateral = measure.native
    assert len(measure.rows)==13*n-1+len(RULES)
    out['banks'] = measure.rows[:13*n-1]
    for key,bank in zip(RULES,measure.rows[13*n-1:],strict=True):
        out['cases'][key]['bank'] = bank
    with (dest/'closing.json').open('x') as stream:
        json.dump(out,stream,allow_nan=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    run(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
