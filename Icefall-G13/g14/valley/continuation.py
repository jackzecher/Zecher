"""Nested control volumes and conservative downstream destination bounds."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse
import json
import resource
import numpy as np
from scipy.spatial import cKDTree
from terrain import SEEDS, DEFAULT, HERE, Terrain, state, digest, emit
from windows import read


def reference(work, seed, label, radius):
    path = work/'pulses'/str(seed)/label/f'{radius}-2-0.5-ref.json'
    m = read(work,seed,label,radius,2)
    r = json.loads(path.read_text())
    if r['signature']['network'] != str(m.record):
        raise ValueError('unpaired route')
    with np.load(path.with_suffix('.npz'),allow_pickle=False) as arrays:
        if arrays['signature'] != digest(path):
            raise ValueError('unpaired fields')
        return NS(mesh=m, wet=arrays['wet'], dry=arrays['dry'],
                  wet_flux=arrays['wet_edge'],dry_flux=arrays['dry_edge'],
                  result=r['result'],signature=digest(path))


def identify(inner,outer):
    """Identify exact matching children on the two native subdivisions."""
    x,y = [m.x[m.tri,:] for m in (inner,outer)]
    dist, ix = cKDTree(y[:,:,:2].mean(1)).query(x[:,:,:2].mean(1), workers=1)
    if dist.max()>1.e-9 or len(np.unique(ix)) != len(ix):
        raise ValueError('nested control volumes')
    np.testing.assert_allclose(x+inner.origin,y[ix]+outer.origin,atol=1.e-9,rtol=0.)
    take = np.zeros(len(y),bool)
    take[ix] = True
    np.testing.assert_allclose(inner.fan,outer.fan[ix],atol=1.e-12,rtol=0.)
    if outer.fan[~take].sum() > 0.:
        raise ValueError('source moved across the interface')
    return take


def account(take, conn, flux, start, end, source):
    i,j = conn[:,:2].T
    inside = j>=0
    def cross(a,b):
        ij = inside & a[i] & b[j]
        ji = inside & b[i] & a[j]
        return flux[ij,:3].sum(0)+flux[ji,3:6].sum(0)
    def region(t):
        return dict(exit=flux[(~inside)&t[i],:3].sum(0),
                    delta=(end[t,:3]-start[t,:3]).sum(0),
                    deposition=np.r_[0.,(end[t,3:5]-start[t,3:5]).sum(0)])
    out,back = cross(take,~take), cross(~take,take)
    a,b = region(take), region(~take)
    for r,got,gave in [(a,source+back,out),(b,out,back)]:
        r['residual'] = got-gave-r['exit']-r['deposition']-r['delta']
        norm = np.maximum.reduce([got, gave+r['exit']+r['deposition'], abs(r['delta'])])
        if (abs(r['residual']) > 1.e-13+.001*norm).any():
            raise ArithmeticError('nested control volume')
    return dict(source=source, out=out, back=back, inner=a, outer=b)


def nested(a,b):
    take = identify(a.mesh,b.mesh)
    z = np.zeros_like(b.wet)
    q = np.asarray(b.result['inputs'])
    pulse = account(take,b.mesh.conn,b.wet_flux,z,b.wet,q)
    recovery = account(take,b.mesh.conn,b.dry_flux,b.wet,b.dry,np.zeros(3))
    net = pulse['out']+recovery['out']-pulse['back']-recovery['back']
    direct = pulse['inner']['exit']+recovery['inner']['exit']
    return dict(pulse=pulse, recovery=recovery, inner_net=net+direct,
                isolated_exit=a.result['exits'], net_change=net+direct-a.result['exits'])


def boundary_map(o, raw, fine, index):
    """Associate each subdivided exterior edge with the exact native edge."""
    xyz = raw.x+raw.origin
    dist,ids = index.query(xyz[:,:2],workers=1)
    if dist.max() > 1.e-9:
        raise ValueError('native node')
    np.testing.assert_allclose(o.bed[ids], xyz[:,2],atol=1.e-9,rtol=0.)
    edges = raw.conn[raw.conn[:,1]<0,2:]
    x = raw.x[edges,:2]
    u = fine.conn[fine.conn[:,1]<0,2:]
    middle = fine.x[u,:2].mean(1)
    d = x[:,1]-x[:,0]
    r = middle[:,None,:]-x[None,:,0]
    tau = np.einsum('ijk,jk->ij',r,d)/(d*d).sum(1)
    error = np.linalg.norm(r-tau[:,:,None]*d,axis=2)
    matches = (error<1.e-8)&(tau>0.)&(tau<1.)
    if (matches.sum(1) != 1).any():
        raise ValueError('ambiguous boundary')
    target = matches.argmax(1)
    # Identify portions of the boundary where one adjacent face is outside
    # the dry domain (e.g. at an archived shoreline).
    interface = np.zeros(len(edges),bool)
    for edge in raw.limit_edges:
        interface |= np.linalg.norm(x.mean(1)-edge.mean(0),axis=1)<1.e-8
    return ids, ids[edges[target]], interface[target]


class Destination:
    """Locate reentry by actual crossed faces, not distance from the emitter."""
    def __init__(self, o,tin,raw,ids,planes):
        self.o,self.tin,self.planes = o,tin,planes
        pair = ids[raw.conn[raw.conn[:,1]>=0,2:]]
        self.internal = set(map(tuple,np.sort(pair,axis=1)))
        self.inside = set(map(tuple,np.sort(ids[raw.tri],axis=1)))
        self.cache = {}

    def reenters(self, leg):
        nodes = self.o.tri[int(leg[6])]
        if leg[7]:
            return tuple(sorted(nodes)) in self.inside
        # An edge leg can start at a crossing between the two endpoints.
        x = self.o.xy[nodes]
        p = leg[:2]-leg[3:5]
        v = x-leg[3:5]
        score = (v @ p)/np.sqrt(np.maximum(1.e-60,(v*v).sum(1)))
        j = nodes[np.argmin((v*v).sum(1))]
        k = nodes[np.argmax(score)]
        if not np.isclose(score.max(),np.linalg.norm(p),atol=1.e-8,rtol=0.):
            raise ArithmeticError('missing shared fold')
        return tuple(sorted((j,k))) in self.internal

    def __call__(self, i):
        path = []
        while i not in self.cache:
            if self.o.ocean[i]:
                self.cache[i] = int(i)
                break
            legs = self.tin.path(i,self.planes)
            if any(self.reenters(leg) for leg in legs):
                self.cache[i] = -1
                break
            j = self.o.next[i] if self.planes else self.o.rec[i]
            if self.o.w[j] > self.o.w[i] or i == j:
                raise ValueError('invalid head or receiver')
            path.append(i)
            i = j
            if len(path) > self.o.N:
                raise ValueError('cycle')
        for j in path:
            self.cache[j] = self.cache[i]
        return self.cache[i]


def follow(o,tin,raw,wide,index,planes,owner):
    ids, edge, fixed = boundary_map(o,raw,wide.mesh,index)
    hop = Destination(o,tin,raw,ids,planes)
    flux = wide.wet_flux+wide.dry_flux
    exterior = flux[wide.mesh.conn[:,1]<0,:3]
    tally = {}
    for uv,amount,margin in zip(edge,exterior,fixed):
        if amount[0] == 0.:
            if amount[1:].any():
                raise ArithmeticError('load without water')
            continue
        if margin or not o.dry[uv].all():
            target = -2
        elif o.bed[uv[0]] == o.bed[uv[1]]:
            target = -3
        else:
            start = uv[o.bed[uv].argmin()]
            target = hop(start)
        tally.setdefault(target,np.zeros(3))
        tally[target] += amount
    zero = np.zeros(3)
    same = tally.get(owner,zero)
    foreign = sum([v for k,v in tally.items() if k>=0 and k!=owner],zero)
    lost = sum([v for k,v in tally.items() if k<0],zero)
    store = wide.dry[:,:3].sum(0)
    settled = np.r_[0.,wide.dry[:,3:5].sum(0)]
    given = np.asarray(wide.result['inputs'])
    residual = given-store-settled-same-foreign-lost
    if (abs(residual) > .001*given).any():
        raise ArithmeticError('conditional outlet balance')
    return dict(same=same, other=foreign, reentry=tally.get(-1,zero),
                interface=tally.get(-2,zero), flat=tally.get(-3,zero),
                residual=residual, mouths=[dict(id=k,amount=v) for k,v in tally.items() if k>=0])


def run(states,work,seed):
    record = work/f'{seed}-network.json'
    network = json.loads(record.read_text())
    o = state(states,seed)
    if o.sha256 != network['state_sha256']:
        raise ValueError('foreign snapshot')
    index = cKDTree(o.xy)
    records = []
    with Terrain(o.xy,o.bed,o.tri,o.rec,o.dry,work) as tin:
        o.next = tin.walk().to
        old = tin.route(o.ord,o.ocean,o.local,o.rec).owner
        new = tin.route(o.ord,o.ocean,o.local,o.next).owner
        for site in network['sample']['sites']:
            i = site['donor']
            label = site['label']
            raw = read(work,seed,label,120,0)
            a,b = [reference(work,seed,label,r) for r in (60,120)]
            row = dict(label=label,donor=i, original=old[i], trajectory=new[i],
                       references=[a.signature,b.signature], nested=nested(a,b),
                       suspension=b.dry[:,1:3].sum(0), deposition=b.dry[:,3:5].sum(0),
                       stored=b.dry[:,0].sum(), exits=b.result['exits'])
            for mode,name in [(False,'edge'),(True,'planes')]:
                row[name] = follow(o,tin,raw,b,index,mode,old[i])
            records.append(row)
            print(seed,label,'exits',row['exits'][0],flush=True)
    emit(work/f'{seed}-nested.json',dict(seed=seed,code=digest(Path(__file__)),
        protocol=digest(HERE/'CONTINUATION.md'),network=digest(record),records=records))
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('--work',default=DEFAULT,type=Path)
    p.add_argument('--seed',type=int,choices=SEEDS)
    args = p.parse_args()
    for s in ((args.seed,) if args.seed else SEEDS):
        run(args.states,args.work,s)
