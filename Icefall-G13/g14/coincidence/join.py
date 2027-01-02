"""Match the S6 record to the unaltered native graph and the original studies."""
from pathlib import Path
from types import SimpleNamespace
from collections import defaultdict
from hashlib import file_digest,sha256
import csv, gzip, io, json, math, sys
import numpy as np
from disk import G

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
COMBO=HERE.parent/'lakes/combo'
CLIFF=HERE.parent/'escarpment/evidence'
FIELD=HERE.parent/'field/evidence'
sys.path.insert(0,str(ROOT))
from connected.sections import solve,capacity

SEEDS=(281115,321492)
YEAR=31560000.
MODES=('s1','s2','groups','storage','whole','saddle')
DAYS=335
CUT=.030


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()


def data(path):
    return json.loads(path.read_bytes())


def durations(seed):
    h=sha256()
    rows={}
    for j,p in enumerate(sorted(COMBO.glob(f'{seed}-duration-*.csv.gz'))):
        text=gzip.decompress(p.read_bytes())
        h.update(text if j==0 else text.split(b'\n',1)[1])
        for r in csv.DictReader(io.StringIO(text.decode())):
            k=int(r['vertex'])
            assert k not in rows
            row={m:int(r[m+'_30']) for m in MODES}
            assert all(0<=v<=DAYS for v in row.values())
            rows[k]=dict(**row,length=float(r['m']))
    record=data(COMBO/f'{seed}-census.json')
    assert record['raw_csv_sha256']==h.hexdigest()
    assert len(rows)==record['stations'] and DAYS==record['days']
    return rows,h.hexdigest()


def source(s,release,runs):
    path=release/str(s)/'stage6.npz'
    identity=sha(path)
    cliff=data(CLIFF/'native.json')[f'{s}-original']
    field=data(FIELD/f'{s}-native.json')
    book=data(COMBO/f'{s}-coupled.json')
    assert identity==cliff['input_sha256']==field['native_sha256']==book['check']['sha']
    with np.load(path,allow_pickle=False) as f:
        assert f['seed']==s and f['pitch']==20 and f['t']==0
        z=f['f_bed']
        sea=f['l_ocean'].astype(bool)
        mode=f['l_mode']
        rec=f['l_rec']
        lev=np.maximum(z,f['l_w'])
        ice=f['l_H']
        water=np.maximum.reduce([lev,z+np.where(ice>5.,ice,0.),np.where(sea,0.,z)])
        length=f['l_len']
        q=f['l_Q']/YEAR
        fast=f['l_Qfast']/YEAR
        xy=f['xy']
        depth=f['f_sed']
    ordinary=~sea&(mode==0)
    links=np.flatnonzero(~sea)
    assert np.max(np.abs(np.linalg.norm(xy[links]-xy[rec[links]],axis=1)-length[links]))<1e-6
    assert np.all(length[links]>0.)
    best=np.zeros(len(z))
    np.maximum.at(best,rec[links],q[links])
    eligible=links[q[links]==best[rec[links]]]
    donor=np.full(len(z),-1,np.int32)
    np.maximum.at(donor,rec[eligible],eligible)
    field_s=np.divide(lev-lev[rec],length,where=length>0.,out=np.zeros_like(z))
    pair=ordinary&ordinary[rec]
    field_set=pair&(q>=.08)&(q<=1.86)&(field_s>=.08)&(field_s<=.21)
    assert (pair&(q>=.008)).sum()==field['geometry']['ordinary_links']
    assert field_set.sum()==field['geometry']['event_check']['S08_21_Q']['N']
    landdrop=z-z[rec]
    assert (ordinary&(landdrop>=30)).sum()==cliff['all_land_30']['n']
    rows,digest=durations(s)
    ids=np.array(sorted(rows))
    folder=runs/'g14-lakes/s6'
    p1=runs/'g14-seasons/primary'/str(s)/'q-2.npy'
    p2=folder/f'{s}-stations.npy'
    gp=folder/f'{s}-graph.npz'
    with np.load(gp,allow_pickle=False) as g:
        gauges=g['gauges']
        members=g['members']
        assert np.array_equal(rec,g['rec']) and np.array_equal(mode[gauges],g['mode'])
        assert np.array_equal(sea,g['sea']) and np.array_equal(gauges[ordinary[gauges]&(members[gauges]<0)],ids)
        assert np.array_equal(length[gauges],g['length'])
    with np.load(p1.parent/'sites.npz',allow_pickle=False) as f:
        assert np.array_equal(f['ids'],gauges)
    assert np.allclose(length[ids],[rows[int(v)]['length'] for v in ids],atol=1.e-8,rtol=1e-12)
    ix=np.full(len(z),-1,np.int32)
    ix[gauges]=np.arange(len(gauges))
    flags=np.zeros(len(z),bool)
    flags[ids]=True
    dates=np.full((len(z),len(MODES)),-1,np.int16)
    for col,key in enumerate(MODES):
        dates[ids,col]=[rows[int(v)][key] for v in ids]
    meta=dict(archive=identity,durations=digest,graph=sha(gp),s1=sha(p1),s2=sha(p2),
              sites=len(gauges),reservoir=int(np.sum(members[gauges]>=0)))
    daily=[]
    for col,p in enumerate((p1,p2)):
        values=np.load(p,mmap_mode='r')
        assert values.shape==(365,len(gauges))
        values=values[30:,:]
        for j in range(0,len(ids),2000):
            u=ids[j:j+2000]
            # S6 uses float64 for both comparisons, including the stored S1 values.
            a=values[:,ix[u]].astype(float)
            assert np.all(a>=0.) and np.isfinite(a).all()
            assert np.array_equal((a>=CUT).sum(axis=0),dates[u,col])
        daily.append(values)
    valid=ordinary&(water<=z+1.e-6)
    return SimpleNamespace(seed=s,ids=ids,meta=meta,cut=cliff['cuts']['0.03'],z=z,
            rec=rec,water=water,length=length,q=q,fast=fast,sea=sea,mode=mode,flags=flags,
            donors=donor,field_s=field_s,field=field_set,members=members,ix=ix,annual=ordinary&(q>=CUT),
            d1=landdrop,ordinary=ordinary,valid=valid,dates=dates,daily=daily,depth=depth,path=path)


def status(a,k):
    if k<0:return 'none'
    if a.flags[k]:return 'ordinary'
    if a.sea[k]:return 'ocean'
    if a.members[k]>=0:return 'reservoir'
    if a.mode[k]!=0:return 'mode'+str(a.mode[k])
    return 'ungauged'


def path40(a,ids):
    # Include the last edge up to its receiving water, then stop.
    x=np.zeros(len(ids))
    out=np.full(len(ids),np.nan)
    peak=out.copy()
    keep=np.flatnonzero(a.valid[ids])
    peak[keep]=0.
    j=ids[keep]
    while len(j):
        k=a.rec[j]
        dx=a.length[j]
        remain=40.-x[keep]
        d0=a.z[ids[keep]]-a.water[j]
        d1=a.z[ids[keep]]-a.water[k]
        loss=d0+(d1-d0)*np.minimum(dx,remain)/dx
        peak[keep]=np.maximum(peak[keep],loss)
        done=dx>=remain
        out[keep[done]]=loss[done]
        x[keep]+=dx
        active=(~done)&a.valid[k]
        j,keep=k[active],keep[active]
    return out,peak


def select(a):
    # The independent geometry counts must agree with both earlier audits.
    ids=np.union1d(a.ids,np.flatnonzero(a.annual))
    a.d40=np.full(len(a.z),np.nan)
    a.max40=a.d40.copy()
    a.d40[ids],a.max40[ids]=path40(a,ids)
    for key,m in [('total',a.annual),('loss30_1link',a.annual&(a.d1>=30)),
                  ('loss40_known',a.annual&np.isfinite(a.d40)),('loss30_in40',a.annual&(a.d40>=30))]:
        assert a.cut[key]['n']==int(m.sum()),(key,m.sum(),a.cut[key])
    selected=defaultdict(list)
    hold=np.flatnonzero(a.dates[:,1]==DAYS)
    extra=hold[a.dates[hold,0]!=DAYS]
    leading=a.cut['nominal_max_m']
    assert a.donors[leading['node']]==leading['donor']
    selected[leading['node']].append('leader')
    profiles=data(CLIFF/f'inputs-{a.seed}.json')
    for p in profiles['profiles']:
        assert p['donor']==a.donors[p['node']]
        selected[p['node']].append('prior_section')
    if a.seed==321492:
        for v in (332955,332967):selected[v].append('weak')
    for j in np.flatnonzero(a.annual&(a.d1>=30.)):
        selected[int(j)].append('annual_drop')
    for mode,vv in [('all_s2',hold),('added',extra)]:
        for name,y in [('one',a.d1),('forty',a.d40)]:
            k=np.nanargmax(y[vv])
            selected[int(vv[k])].append(mode+'_'+name)
    for name,y in [('one',a.d1),('forty',a.d40)]:
        pool=a.ids[y[a.ids]>=30.]
        if len(pool):
            n=a.dates[pool,1].max()
            for j in pool[a.dates[pool,1]==n]:
                selected[int(j)].append('most_days_'+name)
    extra_nodes=set(selected)
    for j in list(selected):
        extra_nodes.add(int(a.rec[j]))
        if a.donors[j]>=0:extra_nodes.add(int(a.donors[j]))
    v=np.array(sorted(extra_nodes))
    a.d40[v],a.max40[v]=path40(a,v)
    print(a.seed,len(a.ids),len(hold),len(extra),len(selected),len(extra_nodes),flush=True)
    return dict(selected),v


def gaps(valid):
    r=np.flatnonzero(np.diff(np.r_[0,valid,0]))
    d=r[1::2]-r[0::2]
    if len(d)==0:return (0,'')
    j=int(np.argmax(d))
    return int(d[j]),int(r[2*j]+30)


def series(a,v,col):
    assert v>=0 and a.flags[v]
    return a.daily[col][:,a.ix[v]].astype(float)


def station(a,v):
    row=dict(vertex=v,status=status(a,v),mean=a.q[v],sediment_m=a.depth[v])
    if not a.flags[v]:return row
    for j in range(2):
        key=MODES[j]+'_'
        q=series(a,v,j)
        k=int(q.argmin())
        high=q>=CUT
        assert high.sum()==a.dates[v,j]
        length,first=gaps(~high)
        row.update({key+x:y for x,y in dict(min_day=k+30,minimum=q[k],maximum=q.max(),
                   average=q.mean(),ok=int(high.sum()),spell=gaps(high)[0],gap=length,
                   gap_start=first,mask=np.packbits(high).tobytes().hex()).items()})
    return row


def watch(a,selected):
    result=[]
    for v,labels in selected.items():
        j,k=int(a.donors[v]),int(a.rec[v])
        row=dict(vertex=v,donor=j,receiver=k,tags=' '.join(labels),d1=a.d1[v],d40=a.d40[v],
                 source=status(a,j),origin=status(a,v),out=status(a,k),incoming=a.q[j] if j>=0 else None)
        for col in (0,1):
            if j>=0 and a.flags[v] and a.flags[j]:
                u=series(a,j,col)>=CUT
                w=series(a,v,col)>=CUT
                row[MODES[col]+'_both']=int((u&w).sum())
                if a.flags[k]:
                    row[MODES[col]+'_all']=int((u&w&(series(a,k,col)>=CUT)).sum())
        result.append(row)
    return result


def available(a,ids):
    """Minimum day on the original largest incoming branch, symmetric G13 section."""
    j=a.donors[ids]
    states=np.array([status(a,int(k)) for k in j],dtype='U24')
    rows=[dict(vertex=int(i),donor=int(k),branch=t) for i,k,t in zip(ids,j,states)]
    ok=(states=='ordinary')
    for k in np.flatnonzero(ok):
        t=series(a,int(j[k]),1)
        p=int(np.argmin(t))
        rows[k].update(low=t[p],date=p+30,days=int((t>=CUT).sum()))
    for key,bad in [('covered',~a.valid[ids]|~a.valid[j]),('nonpositive',a.d1[j]<=0),
                    ('partition',(a.q[j]<=0.)|(a.fast[j]<0.)|(a.fast[j]>a.q[j]+1e-10))]:
        for k in np.flatnonzero(ok&bad):rows[k]['branch']=key
        ok&=~bad
    if not ok.any():return rows
    u=np.flatnonzero(ok)
    v=j[u]
    q=a.q[v]
    fast=np.minimum(q,a.fast[v])
    s=a.d1[v]/a.length[v]
    w,H,h=solve(q,fast,s)
    slope=np.maximum(.00025,s)
    qmin=np.array([rows[i]['low'] for i in u])
    event=q+3*fast
    normal=(qmin>0.)&(qmin<=event)
    lo=np.zeros_like(q)
    hi=H.copy()
    for _ in range(55):
        middle=(lo+hi)*.5
        below=capacity(w*np.sqrt(middle/H),middle,slope)<qmin
        lo,hi=np.where(below,middle,lo),np.where(below,hi,middle)
    hday=.5*(lo+hi)
    width=w*np.sqrt(hday/H)
    U=qmin/(2*width*hday/3)
    residual=capacity(width,hday,slope)-qmin
    assert abs(residual[normal]).max(initial=0.)<1.e-9
    for p,k in enumerate(u):
        r=rows[k]
        r.update(dz=a.d1[v[p]],length=a.length[v[p]],q=q[p],fast=fast[p],W=w[p],H=H[p])
        if not normal[p]:
            r['branch']='overbank' if qmin[p]>0 else 'empty'
            continue
        r.update(h=hday[p],U=U[p],energy=a.d1[v[p]]+hday[p]+U[p]**2/(2*G))
    return rows
