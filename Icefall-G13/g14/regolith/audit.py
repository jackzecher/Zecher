"""Read-only native depth tracers and fixed terminal cohorts."""
import gc
import hashlib
import json
from pathlib import Path
import resource
import time
import zlib

import numpy as np

BASE = Path(__file__).resolve().parent.parent
BANDS = ('under200','hills','mountains','high')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def content(x):
    return hashlib.sha256(memoryview(np.ascontiguousarray(x))).hexdigest()


def used():
    report = {}
    for line in Path('/proc/self/status').read_text().splitlines():
        key, _, v = line.partition(':')
        if key in ('VmRSS','VmSize','VmPeak','VmHWM'):
            report[key] = int(v.split()[0])
    return report


def singleton(nodes, degree, l, r, x):
    """l is barer, r more vegetated. Keep complete one-rings only."""
    use = x[l]-x[r] >= .50
    a, b = l[use], r[use]
    d = len(nodes)
    eligible = (degree>=4)
    high = eligible & (np.bincount(a,minlength=d)==degree)
    low = eligible & (np.bincount(b,minlength=d)==degree)
    return high, low, a, b


def cohort(release, work, seed):
    src = release/str(seed)/'stage6.npz'
    v1 = work/str(seed)/'cover.npz'
    ref = json.loads((BASE/'succession'/f'V1-{seed}.json').read_text())
    raw = sha(src)
    if ref['input_sha256']!=raw:
        raise ValueError('stage 6 identity')
    with np.load(v1) as f:
        soil, bare = f['soil'].astype(bool), f['bare'].astype(float)
        if f['input_sha256'].item()!=raw:
            raise ValueError('vegetation identity')
    with np.load(src) as f:
        h = f['f_bed']
        ids = np.flatnonzero(soil & (h>=200.) & (h<600.))
        deg = np.diff(f['p'])
        nb = f['nb']
        idx = np.full(len(h),-1,np.int32)
        idx[ids] = np.arange(len(ids))
        i = np.repeat(idx,deg)
        j = idx[nb]
        use = (i>=0) & (j>=0) & (i<j)
        l,r = i[use],j[use]
        del nb,idx,i,j,use
    high, low, a, b = singleton(ids, deg[ids], np.r_[l,r], np.r_[r,l], bare[ids])
    claims = ref['pattern']['bands']['hills']
    assert len(l)==claims['edges'] and len(a)==claims['jump_50']
    assert claims['v1_singletons']=={'higher':int(high.sum()), 'lower':int(low.sum())}
    # Each singleton contributes exactly one centre and its full neighbour ring.
    groups = dict(barer=np.flatnonzero(high), vegetated=np.flatnonzero(low),
                  barer_ring=b[high[a]], vegetated_ring=a[low[b]],
                  barer_end=a, vegetated_end=b)
    return ids, groups, dict(stage6_sha256=raw, v1_sha256=sha(v1), counts={k:len(v) for k,v in groups.items()})


class Trace:
    """A process can write the soil. The observer reads neighbouring values only."""
    def __init__(self, path, ids, groups):
        self.path = path
        self.ids = ids
        self.groups = groups
        self.tags = {}
        self.time = 0
        self.prev = None
        self.calls = []
        self.previous_sample = {}
        self.last = {}
        self.peak = {}
        self.record = {}
        self.parked = {}
        for k in ('thin', 'thick', 'zero'):
            self.last[k] = np.zeros(len(ids),np.int16)

    def pack(self, state):
        # Waves and wind have no role in the next terrestrial solve. Pack
        # their C-contiguous arrays losslessly until the next coastal step.
        assert not self.parked
        for key in ("T","expo","gale"):
            if not hasattr(state,key):
                continue
            x = getattr(state,key)
            if key!="T":
                x = [x]
            delattr(state,key)
            assert all(v.flags.c_contiguous and v.dtype==np.float64 for v in x)
            self.parked[key] = [(v.shape, zlib.compress(memoryview(v),1)) for v in x]

    def unpack(self,state):
        for key, packed in self.parked.items():
            v = [np.frombuffer(zlib.decompress(buf),np.float64).reshape(shape).copy()
                 for shape,buf in packed]
            setattr(state,key,v if key=="T" else v[0])
        self.parked.clear()

    def memory(self, name):
        value = used()
        self.peak[name] = max(value['VmRSS'],self.peak.get(name,0))
        if self.time == -21500 or self.time==0:
            print('at', name, value, flush=True)

    def start(self, t, sed):
        self.time = int(t)
        self.take('initial',sed)
        self.memory('input')

    def input(self, op, f, **extras):
        # These small compressed stocks are only retained at the terminal step.
        self.memory(op)
        dest = self.path/(op+'.npz')
        np.savez_compressed(dest, bed=f['bed'], sed=f['sed'], **extras)
        self.record[op] = {'input_sha256':sha(dest)}
        if sum(p.stat().st_size for p in self.path.glob('*.npz')) > 61000000:
            raise ArithmeticError('terminal input store exceeds allowance')

    def creep(self,t,f,skip,prod,Dc,Sc,dt,sub):
        if not t:
            self.input('creep',f,skip=skip,prod=prod,Dc=Dc,Sc=Sc,dt=dt,sub=sub)
        # Independent reconstruction of the local analytical conversion.
        # Small differences in exp/log1p between libm and NumPy are possible.
        z = f['sed'][self.ids]
        live = skip[self.ids]==0
        z[live] += .45*np.log1p(prod[self.ids[live]]*dt*np.exp(-z[live]/.45)/.45)
        self.take('production',z,subset=True)

    def match(self,kind,f):
        if self.time==0:
            self.record[kind].update(bed_sha256=content(f['bed']),soil_sha256=content(f['sed']))

    def take(self,kind,sed,subset=False):
        value = sed if subset else sed[self.ids]
        if value.min() < -1.e-9 or not np.isfinite(value).all():
            raise ArithmeticError('invalid soil')
        if kind=='initial' and self.prev is not None:
            np.testing.assert_array_equal(value,self.prev)
            return
        n = len(self.calls)
        old = value if self.prev is None else self.prev
        for key,cross in (('thin',(old>.03)&(value<=.03)),
                          ('thick',(old<.15)&(value>=.15)),
                          ('zero',(old>0.)&(value<=0.))):
            self.last[key][cross] = n
        bare = np.exp(-value/.09)
        row = {}
        for group,ids in self.groups.items():
            z, u, v = value[ids], old[ids], bare[ids]
            row[group] = [float(z.mean()), float(v.mean()), int((z<=.03).sum()),
                          int((z>=.15).sum()), int((z<=0.).sum()),
                          int(((u>.03)&(z<=.03)).sum()), int(((u<.15)&(z>=.15)).sum()),
                          int(((u<=.03)&(z>=.15)).sum()), int(((u>=.15)&(z<=.03)).sum())]
        self.calls.append([-22000 if kind=="initial" else self.time,kind,row])
        self.prev = value

    def save(self):
        self.record['column_order'] = ['mean_H_m','mean_exp_H','thin','thick','exhausted',
                                     'enter_thin','enter_thick','thin_to_thick','thick_to_thin']
        self.record['last'] = {}
        for group,ids in self.groups.items():
            self.record['last'][group] = {}
            for key,ok in (('thin',self.prev<=.03), ('thick',self.prev>=.15), ('zero',self.prev<=0.)):
                counts = {}
                years = {}
                indices = self.last[key][ids[ok[ids]]]
                for index, count in zip(*np.unique(indices,return_counts=True)):
                    year,op,_ = self.calls[index]
                    counts[op] = counts.get(op,0)+int(count)
                    years[year] = years.get(year,0)+int(count)
                self.record['last'][group][key] = dict(by_stage=counts, by_end_year=years)
        self.record['resident_kib'] = self.peak
        (self.path/'depth.json').write_text(json.dumps(self.calls,allow_nan=False,separators=(',',':'))+'\n')
        return self.record
