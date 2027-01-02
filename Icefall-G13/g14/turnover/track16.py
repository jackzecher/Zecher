"""T16. Follow successive stocks on actual collapsing footprints without feedback."""
from pathlib import Path
import sys
import numpy as np
import chronology
from account13 import Account,NAMES
from candidate12 import history,BUILD,REF,HERE,Grade,digest,cycle_for,restore
from record import read,SEEDS
from pulses5 import frozen

STAGES = ('delivery','spread')+NAMES[:9]+('next_wave',)
FIELDS = ('least','most','low_loss','high_loss','fixed','live','dry','intact','cut','added')


class Pile:
    def __init__(self,idx,area,old,now,sed,sea,f):
        self.i,self.a,self.sea = idx,area[idx],sea
        self.z = now[idx].copy()
        self.u = sed[idx].copy()
        self.low,self.high = self.u.copy(),self.u.copy()
        self.initial = self.u.copy()
        self.height = np.maximum(0.,self.z-sea)
        self.wet = self.height<=0.
        self.cover = self.height.copy()
        placed = f*(old[idx]-(sea-.6))
        assert min(self.u,default=0.)>=0. and np.all(placed>=self.u-1.e-8)
        np.testing.assert_allclose(self.z-self.u,sea-.6,rtol=0.,atol=1.e-8)
        v = self.volume
        self.row = dict(count=len(idx),sea=sea,placed=v(placed),post=v(self.u),
            elevated=v(self.height),area=v(~self.wet),stages=[])
        self.detail = [np.stack([self.z,self.u,self.low,self.high],axis=1)]

    def volume(self,x):
        return float(self.a@x)

    def observe(self,name,z,u,sea):
        assert name==STAGES[len(self.row['stages'])]
        b = z[self.i]
        s = u[self.i]
        assert np.all(s>=0.)
        cut = np.maximum(0.,self.u-s)
        added = np.maximum(0.,s-self.u)
        low = np.maximum(0.,self.low-cut)
        high = np.minimum(self.high,s)
        assert np.all(low<=high+1.e-8)
        fixed = np.maximum(0.,b-self.sea)
        self.cover = np.minimum(fixed,self.cover)
        live = np.maximum(0.,b-sea)
        amounts = (low,high,self.low-low,self.high-high,fixed,live,(live>0.)&~self.wet,
                   self.cover,cut,added)
        self.row['stages'].append([self.volume(x) for x in amounts])
        self.low,self.high,self.u = low,high,s
        self.detail.append(np.stack([b,s,low,high],axis=1))

    def finish(self):
        assert len(self.detail) in (3,len(STAGES)+1)
        examples = []
        if len(self.a):
            for reason,score in [('initial',self.initial*self.a),
                    ('spread',(self.detail[1][:,3]-self.detail[2][:,3])*self.a)]:
                j = int(score.argmax())
                examples.append(dict(reason=reason,i=int(self.i[j]),area=float(self.a[j]),
                    score=float(score[j]),samples=[d[j].tolist() for d in self.detail]))
        return dict(self.row,examples=examples)


class Observer(Account):
    def __init__(self,s,f):
        super().__init__(s,[])
        self.f,self.cohort,self.finished = f,None,[]

    def start(self,x):
        self.sea = float(x['sea'])
        super().start(x)

    def mark(self,name):
        b,u = self.s.f['bed'],self.s.f['sed']
        if self.cohort is not None:
            self.cohort.observe('next_wave' if name=='waves' else name,b,u,self.sea)
        if name=='waves':
            if self.cohort is not None:
                self.finished.append(self.cohort.finish())
            z = self.previous
            # A fresh T12 failure places the bottom at sea minus 0.6 m.
            # Underwater wear lacks both the original elevation and exposed rock.
            ids, = np.where((self.substrate>=self.sea)&(z>self.sea)&(b-u<self.sea))
            self.cohort = Pile(ids,self.s.mesh.area,z,b,u,self.sea,self.f)
            r = self.cohort.row
            r['rock'] = self.cohort.volume(self.substrate[ids]-(self.sea-.6))
        super().mark(name)

    def close(self,row):
        super().close(row)
        record = self.cohort.row
        record.update(t=self.s.t,bed=digest(self.s.f['bed']))
        verify_start(record,row)


def verify_start(p,r):
    m = r['marine']
    d = m['debris']
    assert p['count']==d['failures'] and p['sea']==m['records'][0]['sea']
    tol = max(1.e-4,1.e-10*d['placed_m3'])
    assert abs(p['placed']-d['placed_m3'])<tol
    assert abs(p['post']+d['cleared_m3']-p['placed'])<tol
    assert abs(p['rock']-d['broken_m3'])<tol
    assert 0<=p['elevated']<=p['post']+tol


def replay(work,build,dest,seed,n,f):
    assert seed in SEEDS and (n,f) in ((8,.5),(8,1.),(16,1.))
    expected = read(HERE/'talus',f'talus{seed}_{round(100*f)}_{n}')['steps']
    _,form,_ = history.setup(BUILD,REF,0)
    top = work/f't{seed}_0'
    chronology.cycle = cycle_for(build,f)
    model = chronology.Chronology(form)
    dest.mkdir(exist_ok=False,parents=True)
    start = form.Island(seed,dest,log=False)
    start.pitch = 120.
    start.start(120.,-11.e6)
    s = restore(np,start,top/'pre320.npz')
    stock = np.zeros(s.mesh.N)
    with np.load(top/'stages320.npz') as x:
        ref = Grade(x)
    track = Observer(s,f)
    for i,original in enumerate(expected):
        stock,r = track.step(model,n,ref,stock)
        r.update(seed=seed,k=320+i//n,j=1+i%n,n=n,bed=digest(s.f['bed']),
                 stock_m3=float(stock.sum()),t1_flow=ref.flow)
        assert r==original,(i,[k for k in r if r[k]!=original[k]])
        if (i+1)%n==0:
            print(seed,n,f,r['k'],track.cohort.row['count'],flush=True)
    assert len(track.finished)==13*n-1
    track.finished.append(track.cohort.finish())
    return dict(seed=seed,n=n,f=f,stages=list(STAGES),fields=list(FIELDS),rows=track.finished)


def check(rec):
    n,f,seed = rec['n'],rec['f'],rec['seed']
    assert rec['fields']==list(FIELDS) and rec['stages']==list(STAGES)
    r = rec['rows']
    a = read(HERE/'talus',f'talus{seed}_{round(100*f)}_{n}')['steps']
    assert len(r)==len(a)==13*n
    for i,(p,t) in enumerate(zip(r,a)):
        verify_start(p,t)
        assert p['bed']==t['bed'] and p['t']==t['ledger'][0]
        length = len(STAGES) if i+1<len(r) else 2
        assert len(p['stages'])==length
        low = high = p['post']
        intact = p['elevated']
        for v in p['stages']:
            assert len(v)==len(FIELDS)
            least,most,a1,a2,fixed,live,dry,left,cut,added = v
            eps = max(1.e-5,p['post']*1.e-10)
            assert min(v)>=-eps and least<=most+eps and dry<=p['area']+eps
            assert max(abs(least+a1-low),abs(most+a2-high))<eps
            assert a1<=cut+eps and a2<=cut+eps
            assert left<=min(fixed,intact)+eps
            low,high,intact = least,most,left
        for z in p['examples']:
            b = z['samples']
            assert len(b)==length+1
            for h,u,low,high in b:
                assert 0<=low<=high+1.e-8 and high<=u+1.e-8
            measure = b[0][1] if z['reason']=='initial' else b[1][3]-b[2][3]
            assert abs(z['score']-z['area']*measure)<1.e-5
    closed = r[:-1]
    totals = np.sum([p['stages'] for p in closed],axis=0)
    post = sum(p['post'] for p in closed)
    assert post>0.
    print(seed,n,f,'observed, post, final excluded, local stock range before next wave, spread minimum loss',
          sum(p['count'] for p in closed),post,r[-1]['post'],totals[-2,:2]/post,totals[1,3]/post)
    print('retained at most by stage',totals[:,1]/post)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    folder = Path(sys.argv[1])
    if len(sys.argv)==2:
        for file in sorted(folder.glob('pile*.json.gz')):
            check(read(folder,file.name[:-8]))
    else:
        work,build,out = map(Path,sys.argv[2:5])
        seed,n = map(int,sys.argv[5:7])
        f = float(sys.argv[7])
        item = replay(work,build,out,seed,n,f)
        check(item)
        folder.mkdir(exist_ok=True,parents=True)
        frozen(folder,f'pile{seed}_{round(100*f)}_{n}',item)
