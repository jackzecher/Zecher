"""Standard-library replay of the archived S6 join and conditional inequalities."""
from pathlib import Path
import csv, io, gzip, hashlib, json, math
from collections import Counter
from argparse import ArgumentParser

HERE=Path(__file__).resolve().parent
EVIDENCE=HERE/'evidence'
S6=HERE.parent/'lakes/combo'
CASES=('s1','s2','groups','storage','whole','saddle')
SIGNS=('one','at40','by40')


def fetch(p):
    return json.loads(p.read_text())


def compare(x,y,eps=1.e-7):
    assert abs(x-y)<=eps*max(1.,abs(y)),(x,y)


def linked(folder,seed,key):
    rows=[]
    digest=hashlib.sha256()
    for i,path in enumerate(sorted(folder.glob(f'{seed}-{key}-*.csv.gz'))):
        content=gzip.decompress(path.read_bytes())
        rows.extend(csv.DictReader(io.StringIO(content.decode())))
        digest.update(content if i==0 else content.split(b'\n',1)[1])
    return rows,digest.hexdigest()


def indexed(rows):
    result={int(r['vertex']):r for r in rows}
    assert len(result)==len(rows)
    return result


def at(folder,seed,key):
    return indexed(linked(folder,seed,key)[0])


def capacity(w,h,s):
    v=4*h/w
    p=.5*w*(math.hypot(1,v)+math.asinh(v)/v)
    a=2*w*h/3
    return a*(a/p)**(2/3)*math.sqrt(max(s,.00025))/.043


def head(row):
    if row['branch']!='ordinary':
        assert not row.get('energy')
        return
    q,f,w,H,h,v,low,dz,dx,E=(float(row[k]) for k in ('q','fast','W','H','h','U','low','dz','length','energy'))
    assert 0<h<=H and v>0. and dz>0. and dx>0.
    compare(w,3.8*math.sqrt(q+3*f))
    compare(capacity(w,H,dz/dx),q+3*f)
    compare(capacity(w*math.sqrt(h/H),h,dz/dx),low)
    compare(low/(2*w*math.sqrt(h/H)*h/3),v)
    compare(h+dz+v*v/(2*9.80665),E)


def plane(row):
    return [(float(row['x'+str(i)]),float(row['y'+str(i)]),float(row['z'+str(i)])) for i in range(3)]


def height(triangle,x,y):
    (a,b,c),(u,v,w),(r,s,t)=triangle
    area=(u-a)*(s-b)-(v-b)*(r-a)
    i=((x-a)*(s-b)-(y-b)*(r-a))/area
    j=((y-b)*(u-a)-(x-a)*(v-b))/area
    assert min(i,j,1-i-j)>-1e-7
    return c+i*(w-c)+j*(t-c)


def validate(b,faces):
    assert float(b['border'])>=60. and int(b['examined'])>0
    vertex=int(b['vertex'])
    def face(k):
        return faces[vertex,int(b[k])]
    x,y,w,need=(float(b[k]) for k in ('dx','dy','rise','head'))
    tri=face('triangle')
    delta=height(tri,x,y)+30.
    compare(w,max(delta,0.))
    compare(w+(x*x+y*y)/120.,need)
    # Certify convex optimality on the recorded plane, including a point
    # on the kink with any valid multiplier in the closed unit interval.
    lo,hi=float(delta>1.e-7),float(delta>=-1.e-7)
    for a,c,d in tri:
        slope=d+30.-delta
        residual=-(x*(a-x)+y*(c-y))/60.-1.e-6
        if slope>0:lo=max(lo,residual/slope)
        elif slope<0:hi=min(hi,residual/slope)
        else:assert residual<=0.
    assert lo<=hi+1e-7
    radius=float(b.get('radius') or 'inf')
    if math.isfinite(radius):
        p,q=float(b['near_x']),float(b['near_y'])
        compare(radius,math.hypot(p,q))
        compare(height(face('near_triangle'),p,q),-30.)
        assert need<=radius**2/120.+1.e-7
    for limit in ('40','60'):
        x,y=float(b['x'+limit]),float(b['y'+limit])
        h=float(b['loss'+limit])
        assert math.hypot(x,y)<=float(limit)+1.e-7
        compare(-height(face('face'+limit),x,y),h)
        assert (h>=30.)==(radius<=float(limit))
    assert 0.<=float(b['loss40'])<=float(b['loss60'])+1.e-8
    head(b)


def days(row,k):
    z=bytes.fromhex(row[k+'_mask'])
    a=''.join(format(u,'08b') for u in z)
    assert len(a)==336 and a[-1]=='0'
    a=a[:335]
    assert a.count('1')==int(row[k+'_ok'])
    assert max(map(len,a.split('0')))==int(row[k+'_spell'])
    gap=max(map(len,a.split('1')))
    assert gap==int(row[k+'_gap'])
    if gap:assert int(row[k+'_gap_start'])==30+a.index('0'*gap)
    n=int(row[k+'_min_day'])-30
    assert 0<=n<335
    assert (float(row[k+'_minimum'])>=.03)==(a[n]=='1')==(gap==0)
    return {t+30 for t,v in enumerate(a) if v=='1'}


def controls(seed,d,events,stations):
    masks={}
    for v,row in stations.items():
        if row['status']=='ordinary':
            for key in ('s1','s2'):
                masks[v,key]=days(row,key)
                assert len(masks[v,key])==int(d[v][key+'_30'])
        else:
            assert v not in d and not row.get('s2_mask')
    for v,row in events.items():
        j,k=int(row['donor']),int(row['receiver'])
        for i,t in ((v,'origin'),(j,'source'),(k,'out')):
            assert stations[i]['status']==row[t]
        for key in ('s1','s2'):
            if (j,key) in masks and (v,key) in masks:
                joint=masks[j,key]&masks[v,key]
                assert len(joint)==int(row[key+'_both'])
                if (k,key) in masks:assert len(joint&masks[k,key])==int(row[key+'_all'])
            else:assert not row.get(key+'_both')
    previous=fetch(HERE.parent/f'escarpment/evidence/inputs-{seed}.json')
    assert {(int(r['node']),int(r['donor'])) for r in previous['profiles']}=={
        (v,int(r['donor'])) for v,r in events.items() if 'prior_section' in r['tags']}
    peak=fetch(HERE.parent/'escarpment/evidence/native.json')[f'{seed}-original']['cuts']['0.03']['nominal_max_m']
    assert int(events[peak['node']]['donor'])==peak['donor']
    assert 'leader' in events[peak['node']]['tags']


def check(seed,folder):
    manifest=fetch(folder/f'{seed}.json')
    for target,items in [(HERE,manifest['code']),(folder,manifest['files'])]:
        for key,sig in items.items():
            assert hashlib.sha256((target/key).read_bytes()).hexdigest()==sig,key
    source=manifest['source']
    native=fetch(HERE.parent/'escarpment/evidence/native.json')[f'{seed}-original']
    field=fetch(HERE.parent/f'field/evidence/{seed}-native.json')
    combo=fetch(S6/f'{seed}-coupled.json')
    assert native['input_sha256']==source['archive']==field['native_sha256']==combo['check']['sha']
    raw,digest=linked(S6,seed,'duration')
    assert digest==source['durations']==fetch(S6/f'{seed}-census.json')['raw_csv_sha256']
    d=indexed(raw)
    origin=at(folder,seed,'origin')
    bounds=at(folder,seed,'bounds')
    events=at(folder,seed,'events')
    stations=at(folder,seed,'stations')
    assert set(origin)==set(d) and len(d)==source['ordinary']==combo['ordinary']
    faces={(int(r['vertex']),int(r['triangle'])):plane(r) for r in linked(folder,seed,'facets')[0]}
    assert {k:len(x) for k,x in [('origins',origin),('bounds',bounds),('events',events),('stations',stations),
                                ('facets',faces)]}==manifest['records']
    controls(seed,d,events,stations)
    for v,b in bounds.items():
        validate(b,faces)
        if b['days']:assert int(b['days'])==int(d[int(b['donor'])]['s2_30'])
    sets={k:{v for v in d if d[v][k+'_30']=='335'} for k in CASES}
    for key in CASES:
        result=combo[key.upper()] if key in ('s1','s2') else combo['results'][key]['surface']
        assert len(sets[key])==result['0.03']['always']
    assert set(bounds)==set.union(*sets.values(),set(events))
    sets.update(added=sets['s2']-sets['s1'],lost=sets['s1']-sets['s2'])
    drops={k:{v for v,r in origin.items() if float(r[key] or '-inf')>=30.}
           for k,key in zip(SIGNS,('d1','d40','max40'))}
    known={v for v,r in origin.items() if r['d40']}
    cohort={v for v,r in origin.items() if int(r['field'])}
    annual={v for v,r in origin.items() if int(r['annual'])}
    assert len(cohort)==field['geometry']['event_check']['S08_21_Q']['N']
    assert drops['at40']<=drops['by40']
    assert annual&drops['one']=={v for v,r in events.items() if 'annual_drop' in r['tags']}
    result=dict(gauges=len(d),field=len(cohort),known40=len(known),annual=len(annual),relief={},classes={})
    for k,vv in drops.items():
        result['relief'][k]=dict(count=len(vv),annual=len(vv&annual))
        for key in CASES:
            counts=[int(d[v][key+'_30']) for v in vv]
            result['relief'][k][key]=dict(maximum=max(counts),days=sum(counts),
                sites=sorted(v for v in vv if int(d[v][key+'_30'])==max(counts)))
    def maximum(ids,fn):
        if not ids:return None
        v=max(sorted(ids),key=fn)
        return [v,fn(v)]
    for name,ids in sets.items():
        stats=dict(n=len(ids),length_m=sum(float(d[v]['m']) for v in sorted(ids)),known40=len(ids&known),
                   field=len(ids&cohort),annual=len(ids&annual),receiver=dict(Counter(origin[v]['receiver'] for v in ids)),
                   donor=dict(Counter(origin[v]['donor'] for v in ids)),
                   **{k:len(ids&vv) for k,vv in drops.items()})
        for k in ('d1','d40','max40'):
            stats[k]=maximum([v for v in ids if origin[v][k]],lambda v:float(origin[v][k]))
        for n in ('40','60'):
            stats['disk'+n]=maximum(ids,lambda v:float(bounds[v]['loss'+n]))
            stats['disk'+n+'_pass']=sum(float(bounds[v]['loss'+n])>=30. for v in ids)
        if name in ('s2','added'):
            valid={v for v in ids if bounds[v]['energy']}
            def ratio(v):
                return float(bounds[v]['energy'])/float(bounds[v]['head'])
            stats.update(eligible=len(valid),branch=dict(Counter(bounds[v]['branch'] for v in ids)),
                         both=sum(bounds[v]['days']=='335' for v in valid),
                         min_need=min(float(bounds[v]['head']) for v in valid),best_ratio=maximum(valid,ratio),
                         survive=sorted(v for v in valid if ratio(v)>=1.))
        result['classes'][name]=stats
    return result


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,default=EVIDENCE)
    p.add_argument('--write',action='store_true')
    options=p.parse_args()
    summary={str(s):check(s,options.folder) for s in (281115,321492)}
    path=options.folder/'counts.json'
    if options.write:
        with path.open('x') as f:json.dump(summary,f,indent=1,sort_keys=True)
    assert summary==fetch(path)
    for seed,r in summary.items():
        print(seed,r['gauges'],'stations, additions',r['classes']['added'])
