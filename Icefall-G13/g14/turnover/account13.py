"""Replay the published island with independent signed process accounts."""
import sys,json
from pathlib import Path
import numpy as np
import chronology,turns
from record import read,SEEDS
from island11 import history,BUILD,REF,HERE,digest,restore,Grade
from seagate import root

DAYS = (320,326,331,332)
NAMES = ('uplift','channels','dump','lateral','chutes','slips','creep','slides','repose',
         'waves','delivery','spread')
OPS = NAMES[2:9]


def points(base,other):
    """Select sites only from completed atlas comparisons."""
    place = []
    for k in DAYS:
        with np.load(base/f'ground{k}.npz') as a,np.load(other/f'ground{k}.npz') as b:
            gap = abs(a['bed']-b['bed'])
        with np.load(base/f'water/water{k}.npz') as w:
            path = w['main']
            basin = np.flatnonzero(root(w['rec'])==path[-1])
            for label,nodes in zip(('global','basin','river'),(np.arange(len(gap)),basin,path)):
                v = nodes[gap[nodes].argmax()]
                place.append(dict(k=k,group=label,id=int(v),error_m=float(gap[v])))
    return place


class Account:
    def __init__(self,s,sites):
        self.s = s
        self.sites = sorted(set(r['id'] for r in sites))
        self.b0 = s.f['bed'].copy()
        self.r0 = self.b0-s.f['sed']
        self.acc = np.zeros((len(NAMES),len(self.b0)))
        self.solid = np.zeros_like(self.acc)
        self.previous,self.substrate = self.b0.copy(),self.r0.copy()
        self.log = []

    def mark(self,name):
        k = NAMES.index(name)
        assert self.order==list(NAMES[:k])
        self.order.append(name)
        z,u = self.s.f['bed'],self.s.f['sed']
        r = z-u
        self.acc[k] += z-self.previous
        self.solid[k] += r-self.substrate
        self.previous[:] = z
        self.substrate[:] = r
        self.samples.append(z[self.sites].tolist())
        flag = self.current.flag(z)
        self.entry[flag&~self.bad] = k
        self.bad = flag

    def start(self,x):
        self.order,self.samples = [],[]
        self.current = Grade(x)
        self.bad = np.zeros(len(self.current.i),bool)
        self.entry = np.full(len(self.bad),-1,dtype=np.int8)
        self.mark('uplift')

    def close(self,row):
        self.mark('spread')
        g = self.current
        assert row['current']==g.count(self.bad) and g.flow==row['flow']
        assert np.all(self.entry[self.bad]>=0)
        idx = self.entry[self.bad]
        weight = np.bincount(idx,weights=g.q[self.bad],minlength=len(NAMES))
        assert abs(weight.sum()-row['current'][1])<max(1.e-5,g.flow*1.e-11)
        error = np.max(np.abs(self.b0+self.acc.sum(axis=0)-self.previous))
        rock = np.max(np.abs(self.r0+self.solid.sum(axis=0)-self.substrate))
        assert max(error,rock)<1.e-8
        self.log.append(dict(t=self.s.t,bed=digest(self.previous),sites=self.samples,
            counts=np.bincount(idx,minlength=len(NAMES)).tolist(),last=weight.tolist(),
            flow=g.flow,flagged=row['current'],error_m=float(error),rock_error_m=float(rock)))


    def step(self,model,n,ref,old):
        lib = model.form.lib
        methods = {name:getattr(lib,name) for name in OPS}
        flux,cycle,absorb = model.flux,chronology.cycle,turns.absorb
        def channel(*args):
            # Chronology intercepts fluvial13. Its caller has the opening network.
            loc = sys._getframe(2).f_locals
            assert loc['s'] is self.s
            self.start(loc)
            code = flux(*args)
            self.mark('channels')
            return code
        def wrapper(name):
            def call(*args):
                if name=='lateral' and 'dump' not in self.order:
                    self.mark('dump')
                # T4 may call repose again on freshly stranded material.
                # Its temporary heap is booked inside delivery, after waves.
                if name=='repose' and self.order[-1]=='waves':
                    assert sys._getframe(1).f_code.co_name=='slump'
                    return methods[name](*args)
                result = methods[name](*args)
                self.mark(name)
                return result
            return call
        def settle(*args):
            self.mark('waves')
            result = absorb(*args)
            self.mark('delivery')
            return result
        model.flux = channel
        turns.absorb = settle
        for key in methods:
            setattr(lib,key,wrapper(key))
        try:
            stock,row = model.step(self.s,n,ref,old)
            self.close(row)
        finally:
            model.flux = flux
            turns.absorb = absorb
            for key,func in methods.items():
                setattr(lib,key,func)
        assert chronology.cycle is cycle
        return stock,row


def replay(work,base,finer,dest,seed,n):
    assert n in (8,16) and seed in SEEDS
    place = points(base,finer)
    published = read(HERE/'atlas-data',f'rivers{seed}')['cases'][str(n)]['steps']
    _,form,_ = history.setup(BUILD,REF,0)
    top = work/f't{seed}_0'
    model = chronology.Chronology(form)
    dest.mkdir(parents=True,exist_ok=False)
    start = form.Island(seed,dest,log=False)
    start.pitch = 120.
    start.start(120.,-11.e6)
    s = restore(np,start,top/'pre320.npz')
    stock = np.zeros(s.mesh.N)
    with np.load(top/'stages320.npz') as x:
        ref = Grade(x)
    with np.load(base/'start.npz') as a:
        np.testing.assert_array_equal(a['bed'],s.f['bed'])
        np.testing.assert_array_equal(a['sed'],s.f['sed'])
    account = Account(s,place)
    for idx,original in enumerate(published):
        k,j = 320+idx//n,1+idx%n
        stock,row = account.step(model,n,ref,stock)
        row.update(seed=seed,k=k,j=j,n=n,bed=digest(s.f['bed']),
                   stock_m3=float(stock.sum()),t1_flow=ref.flow)
        assert row==original,(k,j,[key for key in original if original[key]!=row.get(key)])
        if j==n:
            if k in DAYS:
                with (dest/f'sum{k}.npz').open('xb') as out:
                    np.savez_compressed(out,dz=account.acc,rock=account.solid)
            print(seed,n,k,row['bed'][:16],flush=True)
    assert s.t==-2700000. and len(account.log)==13*n
    with (dest/'account.json').open('x') as out:
        json.dump(dict(seed=seed,n=n,points=place,sites=account.sites,names=NAMES,
                       steps=account.log),out,allow_nan=False,separators=(',',':'))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    replay(*map(Path,sys.argv[1:5]),*map(int,sys.argv[5:]))
