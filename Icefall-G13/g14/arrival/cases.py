"""Fixed cases. The source triangle and its clocks are from the earlier probe."""
from decimal import Decimal as D
from pathlib import Path
from random import Random
from hashlib import sha256
import csv
import gzip
import json
from moments import ONE,ZERO,Jet,State,stores,hold

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'front/evidence'
OUT=HERE/'evidence'
GAPS=tuple(D(10)**(-i) for i in range(2,13,2))
TOL=D('1e-8')
SCALES=(1,2,4,7)
CLOCKS=('25','50')
SEED=594006


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open('r')) as stream:
        return list(csv.DictReader(stream))


def encode(x):
    if isinstance(x,D):
        return '0' if x==ZERO else format(x,'.19g')
    return x


def table(path,items):
    columns=list(dict.fromkeys(n for row in items for n in row))
    import io
    s=io.StringIO()
    w=csv.DictWriter(s,columns,lineterminator='\n')
    w.writeheader()
    for row in items:
        w.writerow({k:encode(v) for k,v in row.items()})
    content=gzip.compress(s.getvalue().encode(),compresslevel=9,mtime=0)
    assert len(content)<148000
    path.write_bytes(content)


def actual():
    info=json.loads((SOURCE/'spot.json').read_text(),parse_float=D)
    paths=['spot.json','spot.csv.gz','limit.csv.gz','manifest.json']
    hashes={k:sha(SOURCE/k) for k in paths}
    for key,val in info['outputs'].items():
        assert hashes[key]==val
    assert hashes['manifest.json']==info['manifest']
    archive=json.loads((SOURCE/'manifest.json').read_text())
    records={x['key']:x for x in archive['records']}
    windows=read(SOURCE/'spot.csv.gz')
    cuts=read(SOURCE/'limit.csv.gz')
    states={}
    original={}
    for item in info['records']:
        k=item['key']
        assert records[k]['snapshot']==item['snapshot'] and records[k]['work']==item['work']
        assert item['triangle']==50 and item['full']==[0]
        tag=k.split('-')[-2]
        assert tag in CLOCKS
        z=tuple(t[2] for t in item['xyz'])
        for x in windows:
            if x['key']!=k:
                continue
            offset=int(x['relative'])
            h=tuple(D(x[f'h{i}']) for i in range(3))
            f=tuple(D(x[f'f{i}']) for i in range(6))
            v=tuple(D(x[f'v{i}']) for i in range(3))
            states[tag,offset]=(State(h,z,f,item['area']),v,x)
        for x in cuts:
            if x['key']==k:
                original[tag,D(x['gap'])]=D(x['work'])
    assert len(original)==len(states)==14
    return states,original,hashes


def fixed_controls(measured):
    """Functions of reach returning exact states at fixed assigned volumes."""
    def factory(s,water,index):
        def evaluate(t):
            f=list(s.f)
            f[index]=t
            return hold(s.z,tuple(f),s.area,water)
        return evaluate
    cases={}
    for tag in CLOCKS:
        s,v,_=measured[tag,0]
        cases[tag]=factory(s,v,0)
    synthetic=State((D('.35'),D('.05'),ZERO),(ZERO,D('.2'),D('1.6')),
                    (ONE,D('.25'),ONE,ONE,ZERO,ZERO))
    cases['pair']=factory(synthetic,stores(synthetic),2)
    return cases


def joint(a,b,gap):
    return State((ONE,ONE,ZERO),(ZERO,ZERO,D(2)),
                 (ONE,ONE-a*gap,ONE-b*gap,ONE,ZERO,ZERO))


def lake(level):
    z=(ZERO,D('.35'),ONE)
    x=level.x if isinstance(level,Jet) else level
    h=(level,level-z[1],level-ONE if x>ONE else ZERO)
    f=((ONE,level,(level-z[1])/(ONE-z[1]),ONE,ZERO,ZERO) if x<ONE
       else (ONE,ONE,ONE,ONE,ZERO,ZERO) if x==ONE else (ONE,)*6)
    return State(h,z,f)


def lake_reference(level):
    c=D('.65')
    deficit=max(ZERO,ONE-level)
    area=ONE-deficit**2/c
    volume=level-D('1.35')/3+deficit**3/(3*c)
    square=(D('1.35')**2+D('.35')**2+ONE)/12
    potential=(level**2-square)/2+(deficit**3/3-deficit**4/4)/c
    return area,volume,potential


def geometries(measured,controls):
    for tag in CLOCKS:
        for j,name in [(-1,'before'),(0,'after')]:
            yield tag+'-'+name,measured[tag,j][0]
    yield 'pair',controls['pair'](ONE)
    yield 'pair-small-gap',controls['pair'](ONE-GAPS[1])
    yield 'joint',joint(1,1,GAPS[3])
    yield 'lake',lake(D('.8'))
    yield 'almost-full',lake(ONE-GAPS[-1])
    yield 'full',lake(D('1.2'))
    yield 'dry',State((ZERO,)*3,(ZERO,ONE,ONE),(ZERO,)*6)
    rng=Random(SEED)
    def uniform(low,high):
        return D(rng.randint(low,high))/100000
    for i in range(72):
        z=tuple(uniform(-500000,500000) for _ in range(3))
        h=[uniform(1000,180000) for _ in range(3)]
        lo,hi=[(3000,97500),(1000,40000),(55000,99999),(3000,97500)][i%4]
        f=[uniform(lo,hi) for _ in range(6)]
        if i%4==0:
            f[::2]=[ONE,ONE,ONE]
        if i%4==3:
            h[2]=ZERO
            f[4:]=[ZERO,ZERO]
        yield f'seeded-{i:02d}',State(tuple(h),z,tuple(f))
