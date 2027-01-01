"""A sensitivity check around 30 L/s, plus topological component and storage audits."""
import numpy as np
import csv,gzip,json,hashlib,sys
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent


def component(n,rec,sea,ix,baseline,gained,length):
    # A component contains only newly continuous samples linked by one
    # direct receiver edge. No joining across an unsampled vertex.
    chosen=set(ix[gained].tolist())
    steady=set(ix[baseline].tolist())
    byid=dict(zip(ix.tolist(),length.tolist()))
    upstream={i:[] for i in chosen}
    for k in chosen|steady:
        if rec[k] in upstream:upstream[rec[k]].append(k)
    seen=set()
    table=[]
    for exit in sorted(i for i in chosen if rec[i] not in chosen):
        pending=[exit];path=set();contact=rec[exit] in steady
        while pending:
            i=pending.pop()
            assert i not in seen
            seen.add(i);path.add(i)
            for u in upstream[i]:
                if u in steady:contact=True
                else:pending.append(u)
        k=exit
        for _ in range(n):
            if sea[k]:break
            k=int(rec[k])
        else:raise ValueError('no terminal')
        table.append(dict(end=exit,marine_vertex=k,n=len(path),
                          internal_m=float(sum(byid[i] for i in sorted(path) if i!=exit)),
                          exit_m=float(byid[exit]),touches_S1=bool(contact)))
    assert chosen==seen
    return table


def get(seed,s1,s6,annual,out):
    g=SimpleNamespace(**dict(np.load(s6/f'{seed}-graph.npz')))
    mask=(g.members[g.gauges]<0)&(g.mode==0)&~g.sea[g.gauges]
    ids=g.gauges[mask]
    q=np.load(s1/str(seed)/'q-2.npy',mmap_mode='r')[30:,mask].astype(float)
    r=np.load(s6/f'{seed}-stations.npy',mmap_mode='r')[30:,mask]
    assert q.shape==r.shape==(335,len(ids))
    np.testing.assert_array_equal(r.astype('f4'),np.load(annual/f'{seed}-annual.npy',mmap_mode='r')[30:,mask])
    paired={}
    for part in sorted((HERE/'combo').glob(f'{seed}-duration-*.csv.gz')):
        with gzip.open(part,'rt') as f:
            for row in csv.DictReader(f):paired[int(row['vertex'])]=(int(row['s1_30']),int(row['s2_30']))
    durations=np.array([paired[v] for v in ids])
    np.testing.assert_array_equal(durations,np.stack([(q>=.03).sum(0),(r>=.03).sum(0)],axis=1))
    a,b=q.min(0),r.min(0)
    stock={}
    book=np.load(annual/f'{seed}-budgets.npz')
    for variant in ('s1','s2'):
        for interval,series in [('full',book[variant]),('scored',book[variant][30:])]:
            p,e,s,i,u,_,h,_,_,_,_,gw,y,_,_,pond,ev,sea,_=series.sum(0)
            assert abs(p-e-s-i-u-gw-pond-ev-sea)<.01 and abs(h-gw-y)<.01
            stock[variant+'_'+interval]=dict(precip_m3=p,recharge_m3=h,seepage_m3=y,
                    groundwater_delta_m3=gw,pond_delta_m3=pond,ocean_m3=sea,lake_evap_m3=ev)
    out.mkdir(parents=True,exist_ok=True)
    results={}
    for cut in (29,30,31):
        k=cut/1000
        steady=a>=k
        gains=(~steady)&(b>=k)
        stretches=component(len(g.rec),g.rec,g.sea,ids,steady,gains,g.length[mask])
        pieces=[t for t in stretches if t['touches_S1']]
        d=(q[:,gains]>=k).sum(0)
        data=results[cut]=dict(S1=int(steady.sum()),S2=int((b>=k).sum()),gained=int(gains.sum()),
                   lost=int((steady&(b<k)).sum()),stretches=len(stretches),touches=len(pieces),
                   extends=sum(t['n'] for t in pieces),first_marine=len(set(t['marine_vertex'] for t in stretches)),
                   internal_link_m=sum(t['internal_m'] for t in stretches),
                   including_exits_m=sum(t['internal_m']+t['exit_m'] for t in stretches),
                   days_before=np.quantile(d,[0,.5,1]).tolist(),station_days=[int((v>=k).sum()) for v in [q,r]])
        if cut==30:data['components']=stretches
    # Exact minima from both runs. Split after compression for small public files.
    raw=np.stack([a,b]).astype('<f8').tobytes()
    packed=gzip.compress(raw,mtime=0)
    count=0
    for offset in range(0,len(packed),145000):
        (out/f'{seed}-min-{count}.part').write_bytes(packed[offset:offset+145000])
        count+=1
    meta=dict(seed=seed,stations=len(ids),sha256=hashlib.sha256(raw).hexdigest(),parts=count,
              storage=stock,thresholds=results)
    (out/f'{seed}.json').write_text(json.dumps(meta,indent=1,allow_nan=False)+'\n')


def verify(root):
    for seed in (281115,321492):
        meta=json.loads((root/f'{seed}.json').read_bytes())
        raw=gzip.decompress(b''.join((root/f'{seed}-min-{i}.part').read_bytes() for i in range(meta['parts'])))
        assert hashlib.sha256(raw).hexdigest()==meta['sha256']
        a,b=np.frombuffer(raw,'<f8').reshape(2,meta['stations'])
        ids=[]
        for part in sorted((HERE/'combo').glob(f'{seed}-duration-*.csv.gz')):
            with gzip.open(part,'rt') as f:
                ids.extend([int(r['s1_30']),int(r['s2_30'])] for r in csv.DictReader(f))
        np.testing.assert_array_equal(np.array(ids)==335,np.stack([a>=.03,b>=.03],axis=1))
        for q,v in meta['thresholds'].items():
            x=a>=int(q)/1000;y=b>=int(q)/1000
            assert [v[k] for k in ['S1','S2','gained','lost']]==[x.sum(),y.sum(),(~x&y).sum(),(x&~y).sum()]
            assert v['gained']-v['lost']==v['S2']-v['S1']
            print(seed,q,v['S1'],v['S2'],v['gained'],v['lost'],v['stretches'],v['first_marine'])
        v=meta['thresholds']['30']
        assert sum(t['n'] for t in v['components'])==v['gained']


if __name__=='__main__':
    if len(sys.argv)>2:
        for seed in [281115,321492]:get(seed,*map(Path,sys.argv[1:]))
    verify(Path(sys.argv[-1]))
