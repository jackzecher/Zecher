"""Small positive-gradient river trees. No terrain, iteration or solver imports."""
import hashlib
import json
import math
from random import Random
from pathlib import Path


def fixture(name,kind,receiver,initial,area,length,runoff,supply,cover,ks,kr,qc,dt):
    n = len(receiver)
    assert all(i<j<=n for i,j in enumerate(receiver))
    assert all(initial[i]> (initial[j] if j<n else 0.) for i,j in enumerate(receiver))
    q = list(map(float,runoff))+[0.]
    for i,j in enumerate(receiver):
        q[j] += q[i]
    assert min(q)>.001 and min(qc)>1.e-6 and min(cover)>=0. and min(supply)>=0.
    return dict(name=name,kind=kind,n=n,receiver=receiver,initial=list(map(float,initial))+[0.],
                area=list(map(float,area)),length=list(map(float,length)),q=q,
                supply=list(map(float,supply)),cover=list(map(float,cover)),
                Ks=list(map(float,ks)),Kr=list(map(float,kr)),qc=list(map(float,qc)),
                dt=float(dt),m=.5,Kt=4.e-6)


def controls():
    T,A,L,q,qc = 25000.,18000.,120.,200000.,500000.
    ks,kr = 9.6e-6,2.3e-6
    s,d = .15,.23
    P = math.sqrt(q)*(-math.expm1(-q/qc))/L
    drop = d+((s/ks+(d-s)/kr)+A*d/(q*4.e-6))/(P*T)
    yield fixture('analytic','control',[1],[drop],[A],[L],[q],[0.],[s],[ks],[kr],[qc],T)
    yield fixture('empty','control',[1,2],[1.01,1.],[A]*2,[L]*2,[8000.]*2,
                  [0.,1.],[.32]*2,[ks]*2,[2.e-7]*2,[1.e6]*2,T)
    yield fixture('fed','control',[2,2,3,4],[2.25,2.8,1.01,1.],[A]*4,[L]*4,
                  [8000.,8000.,9000.,15000.],[0.,.01,.02,1.5],
                  [.05,.11,.32,.31],[ks]*4,[kr]*4,[9.e4,1.4e5,7.e5,1.e6],T)


def draw(index):
    rng = Random(20270101+index)
    def log(a,b):
        return math.exp(rng.uniform(math.log(a),math.log(b)))
    n = 3+index%3
    kind = ('unsupplied','pulse','mixed')[(index//3)%3]
    rec = [rng.randrange(i+1,n) for i in range(n-3)]+[n-1,n-1,n]
    T = rng.choice([200.,1000.,5000.,25000.])
    area = [log(6000.,46000.) for _ in range(n)]
    length = [rng.uniform(60.,190.) for _ in range(n)]
    runoff = [a*log(.22,4.8) for a in area]
    cover = [0. if rng.random()<.2 else log(.0002,5.) for _ in range(n)]
    ks = [log(6.e-6,1.5e-5) for _ in range(n)]
    kr = [k*log(.015,2.9) for k in ks]
    qc = [log(18000.,1.e6) for _ in range(n)]
    if kind=='unsupplied':
        drop = [log(.5,min(40.,.4*L)) for L in length]
        supply = [0.]*n
    elif kind=='pulse':
        drop = [log(.001,.05) for _ in range(n-1)]+[log(.05,.8)]
        supply = [0. if rng.random()<.6 else log(.0005,.1)*a/T for a in area]
        supply[-1] = log(2.,12.)*area[-1]/T
    else:
        drop = [log(.01,min(30.,.4*L)) for L in length]
        supply = [rng.choice([0.,.03,1.,4.])*a/T for a in area]
    z = [0.]*(n+1)
    for i in reversed(range(n)):
        z[i] = z[rec[i]]+drop[i]
    return fixture(f'r{index:02d}',kind,rec,z[:-1],area,length,runoff,supply,cover,ks,kr,qc,T)


def panel():
    return list(controls())+[draw(i) for i in range(72)]


def frozen(group='primary'):
    # Use the archived binary64 inputs to isolate comparisons from libm variation.
    path = Path(__file__).resolve().parent/'evidence'/'fixtures.json'
    return json.loads(path.read_text())[group]


def digest(tree):
    raw = json.dumps(tree,sort_keys=True,separators=(',',':'),allow_nan=False)
    return hashlib.sha256(raw.encode('ascii')).hexdigest()


if __name__=='__main__':
    cases = panel()
    print(len(cases),'trees',sum(t['n'] for t in cases),'ordinary reaches')
    print(digest(cases))

