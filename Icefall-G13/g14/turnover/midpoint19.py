"""Sample sea and cold at a common physical instant in every whole update."""
from contextlib import contextmanager
from pathlib import Path
import sys,json
import numpy as np
from trace import DATES,BUILD,REF,fresh,history
from hashlib import sha256
from bench9 import Chronology,restore,Grade
from island11 import SEEDS,HERE,read,MODES
from record9 import check,direct
from isolate import compare
from wetbed import summary


def run(model,s,n,clock,rain,x):
    assert clock=='dated' and rain=='native'
    M = s.mesh
    op = model.form
    ref = Grade(x)
    touched = np.zeros(M.N,bool)
    persisted = np.ones(len(ref.i),bool)
    w = np.zeros(M.N)
    records = []
    start = s.t
    level = op.world.sealevel
    sea = level(s.t+25000.)
    assert sea==x['sea']
    for turn in range(n):
        w,r = model.step(s,n,ref,w)
        if turn==0:
            first = Grade(s.last)
            held = s.rainN.copy()
        r['rain_change'] = float(abs(s.rainN-held).max())
        i,j = ref.i,ref.j
        last = s.last
        touched |= last['ocean']!=0
        m = fresh(np,op,M,s.f['bed'],last['H'],last['sea'])[0]
        touched |= m!=0
        land = (last['ocean']==0)&(last['mode']==0)
        persisted &= (last['rec'][i]==j)&land[i]&land[j]
        records.append(r)
    assert s.t==start+25000. and sea==level(s.t)
    assert s.last['sea']==level(s.t-(1.-model.phase)*25000./n)
    assert model.samples[-1][1]==s.last['sea']
    # No second geological update. Restore the physical survey waterline
    # only for the closing diagnostic. Retain every working level above.
    bed = s.f['bed']
    bad = ref.flag(bed)
    wet = touched[i]|touched[j]
    final = summary(np,op,M,dict(x,H=s.last['H']),bed)
    assert final['bad']==ref.count(bad)==records[-1]['spread']['after']
    return dict(turns=n,clock=clock,rain=rain,records=records,final=final,
                sha256=sha256(bed.tobytes()).hexdigest(),max_m=float(bed.max()),
                original_first=first.count(first.flag(bed)),first_flow=first.flow,
                visited=ref.count(wet),visited_bad=ref.count(wet&bad),
                persisted=ref.count(persisted),persisted_bad=ref.count(persisted&bad))



@contextmanager
def sample(world,end,dt,phase):
    if phase not in (.5,1.) or dt<=0.:
        raise ValueError('invalid sampling')
    level,cold = world.sealevel,world.cold
    t = end-(1.-phase)*dt
    sea,index = level(t),cold(t)
    assert index==max(0.,-sea/125.)
    calls = [0,0]

    def working(u):
        assert u==end
        calls[0] += 1
        return sea

    def temperature(u):
        assert u==end
        calls[1] += 1
        return index

    world.sealevel,world.cold = working,temperature
    try:
        yield t,sea,index
        assert calls[0]>=2 and calls[1]>=1
    finally:
        world.sealevel,world.cold = level,cold


class Coupled(Chronology):
    def step(self,s,n,ref,w):
        dt = 25000./n
        with sample(self.form.world,s.t+dt,dt,self.phase) as applied:
            stock,row = super().step(s,n,ref,w)
            t,sea,_ = applied
            assert s.last['sea']==row['ledger'][1]==row['marine']['records'][0]['sea']==sea
            self.samples.append(applied)
        return stock,row


def distance(M,left,right):
    a,ma = left
    b,mb = right
    d = compare(M,b,a)
    d['sea_delta_km2'] = float(M.area[ma!=mb].sum()/1.e6)
    d['signed_m3'] = float(M.area@(b-a))
    return d

def experiment(work,out,seed,dates):
    assert seed in SEEDS
    _,form,_ = history.setup(BUILD,REF,0)
    out.mkdir(parents=True,exist_ok=False)
    model = Coupled(form)
    master = form.Island(seed,out,log=False)
    master.pitch = 120.
    master.start(120.,-11.e6)
    M = master.mesh
    saved = {n:read(HERE/'chronicles',MODES[n]+str(seed)) for n in (8,16)}
    for k in dates:
        assert k in DATES
        folder = work/f't{seed}_0'
        with np.load(folder/f'stages{k}.npz') as f:
            x = {u:f[u] for u in ('Q','ocean','mode','rec','H')}
            x['sea'] = float(f['sea'])
        beds = {}
        results = []
        for n in (8,16):
            group = MODES[n]
            ctrl, = [r for r in saved[n] if r['clock']=='dated' and r['step']==k]
            prev = direct(work,seed,group,ctrl)
            with np.load(work/f'sync_{seed}_{group}_73'/f'{k}_{n}_dated.npz') as f:
                ice = f['H']
            assert summary(np,form,M,dict(x,H=ice),prev)==ctrl['final']
            sea = fresh(np,form,M,prev,ice,x['sea'])[0]
            beds[n,1.] = prev,sea
            for phase in ((1.,.5) if k==150 and n==8 else (.5,)):
                s = restore(np,master,folder/f'pre{k}.npz')
                model.phase,model.samples = phase,[]
                row = run(model,s,n,'dated','native',x)
                row.update(seed=seed,step=k)
                check(row)
                assert row['final']['flow']==ctrl['final']['flow']
                assert s.t==-11.e6+25000.*k
                assert len(model.samples)==n
                if phase==1.:
                    assert row=={a:b for a,b in ctrl.items() if a!='seconds'}
                    np.testing.assert_array_equal(prev,s.f['bed'])
                    np.testing.assert_array_equal(ice,s.last['H'])
                    print(seed,k,'matched control',row['sha256'][:16],flush=True)
                    continue
                bed,H = s.f['bed'],s.last['H']
                water = fresh(np,form,M,bed,H,x['sea'])[0]
                beds[n,phase] = bed.copy(),water
                row.update(samples=model.samples,endpoint=x['sea'],control=ctrl['sha256'],
                           shift=distance(M,beds[n,1.],beds[n,phase]))
                with (out/f'bed{k}_{n}.npz').open('xb') as f:
                    np.savez_compressed(f,bed=bed,H=H,sed=s.f['sed'],water=water)
                results.append(row)
        summary_pair = [distance(M,beds[8,p],beds[16,p]) for p in (1.,.5)]
        compare_case = dict(seed=seed,k=k,refinement=summary_pair,rows=results)
        with (out/f'case{k}.json').open('x') as f:
            json.dump(compare_case,f,separators=(',',':'),allow_nan=False)
        print(seed,k,*[(d['sea_delta_km2'],d['abs_m3']) for d in summary_pair],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    work,out,seed,*dates = sys.argv[1:]
    experiment(Path(work),Path(out),int(seed),list(map(int,dates)) or [150,332,73,237,288,320])
