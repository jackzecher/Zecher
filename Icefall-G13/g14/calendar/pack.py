"""Compress the complete daily S1 observation network without discarding dry days."""
from pathlib import Path
from argparse import ArgumentParser
import json,hashlib,gzip
import numpy as np

INTERVALS=((1e-6,38),(.001,20),(.004,10),(.008,20),(.03,18),(.1,34),(1.,34),(10.,34),(100.,27),(1000.,18))
def edges():
    # Zero gets code zero, all measurable positive values a separate interval.
    cuts=[np.nextafter(0.,1.)]
    for (l,n),(r,_) in zip(INTERVALS,INTERVALS[1:]):
        cuts.extend(np.geomspace(l,r,n,endpoint=False))
    cuts.append(INTERVALS[-1][0])
    if len(cuts)>255 or any(a>=b for a,b in zip(cuts,cuts[1:])):raise ValueError('edge count')
    return np.asarray(cuts)

def codes(q):
    e=edges()
    if not np.isfinite(q).all() or q.min()<0 or q.max()>=e[-1]:raise ValueError('out of range')
    b=np.searchsorted(e,q,side='right').astype('u1')
    if not np.array_equal(b==0,q==0):raise ValueError('dry')
    for v in (.001,.004,.008,.03,.1,1.,10.):
        if not np.array_equal(q.astype('f8')>=v,b>np.searchsorted(e,v)):raise ValueError(v)
    return b

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def fetch(path):
    with np.load(path,allow_pickle=False) as d:return {k:d[k] for k in d.files}
def make(hist,root,rasters,seed,out):
    dest=out/str(seed)
    dest.mkdir(parents=True,exist_ok=True)
    source=hist/str(seed)
    plan=json.loads((source/'plan.json').read_text())
    raw=root/str(seed)/'stage6.npz'
    raster=json.loads((rasters/str(seed)/'raster.json').read_text())
    if (plan['steps'],plan['seed'],plan['years'],plan['instant'],plan['dry'],plan['reverse'],plan['mobility'])!=(1,seed,5,False,False,False,1.):raise ValueError('protocol')
    if not (sha(raw)==raster['identity']==plan['input_sha256'] and raster['seed']==seed):raise ValueError('terrain')
    a=fetch(source/'sites.npz')
    ids=a['ids'];n=len(ids)
    if np.any(np.diff(ids)<=0) or n!=plan['traces']:raise ValueError('IDs')
    with np.load(raw,allow_pickle=False) as z:
        for k,x in zip(('xy','f_bed','l_mode','l_rec','l_Q'),('xy','bed','mode','rec','legacy')):
            np.testing.assert_array_equal(z[k][ids],a[x])
        xy2=z['xy'][a['rec']]
        sea=z['l_ocean'][a['rec']].astype(bool)
        inv=np.full(len(z['area']),-1,dtype='i4')
        inv[ids]=np.arange(n)
        rec=inv[a['rec']]
        rec[sea]=-2
    b=np.empty((1095,n),'u1')
    series={k:[] for k in ('precip','snowmelt','icemelt','ocean','direct')}
    daily_lengths=[]; hashes={}
    annual=a['annual']/31560000.
    old=a['legacy']/31560000.
    ordinary=a['mode']==0
    marked=ordinary&(annual>=.008)
    # Calculate summary fields in 64-bit arithmetic on the archived f32 values.
    count=np.zeros(n,'i4')
    zero=np.zeros(n,'i4')
    total=np.zeros(n)
    peak=np.zeros(n)
    peakdate=np.zeros(n,'i4')
    site=np.searchsorted(ids,plan['first'])
    if ids[site]!=plan['first']:raise ValueError('source id')
    checks=[]; peak_check=[]
    all_sources=np.r_[plan['first'],plan['mouths']]
    sentinels=np.unique(np.r_[np.searchsorted(ids,all_sources),np.random.default_rng(343311).choice(n,32,replace=False)])
    for yr in [2,3,4]:
        pth=source/f'q-{yr}.npy'
        q=np.load(pth,allow_pickle=False,mmap_mode='r')
        year=fetch(source/f'year-{yr}.npz')
        if q.shape!=(365,n) or q.dtype!=np.float32:raise ValueError('shape')
        np.testing.assert_array_equal(q[:,site],year['source'][:,0].astype('f4'))
        sl=(yr-2)*365
        for j in range(0,365,40):
            group=q[j:j+40].astype('f8')
            block=codes(group)
            b[sl+j:sl+j+len(group)]=block
            count+=(group>=.008).sum(0).astype('i4')
            zero+=(group==0).sum(0).astype('i4')
            total+=group.sum(0)
            d=group.max(0); take=d>peak
            peakdate[take]=sl+j+np.argmax(group,axis=0)[take]
            peak=np.maximum(peak,d)
            daily_lengths.extend(((group[:,ordinary]>=.008)@a['length'][ordinary]).tolist())
        for key in series:
            series[key].extend(year['budgets'][:,plan['ledger_names'].index(key)].tolist())
        hashes[pth.name]=sha(pth)
        peak_check.append(q[:,sentinels].copy())
        del q
    peak_check=np.vstack(peak_check).astype('f8')
    np.testing.assert_allclose(total[sentinels],peak_check.sum(0),rtol=1e-12)
    np.testing.assert_array_equal(peakdate[sentinels],np.argmax(peak_check,axis=0))
    np.testing.assert_array_equal(count[sentinels],(peak_check>=.008).sum(0))
    np.testing.assert_array_equal(codes(peak_check),b[:,sentinels])
    for k in sentinels:
        checks.append(dict(index=int(k),native=int(ids[k]),peak=int(peakdate[k]),n8=int(count[k]),
            series=hashlib.sha256(b[:,k].tobytes()).hexdigest()))
    series['length']=daily_lengths
    series['temperature']=a['met'][730:,3].tolist()
    centre=19200.
    payload=dict(id=ids,x=a['xy'][:,0]-centre,y=a['xy'][:,1]-centre,
        ex=xy2[:,0]-centre,ey=xy2[:,1]-centre,rc=rec,z=a['bed'],area=a['area']/1e6,mode=a['mode'],
        annual=annual,old=old,mean=total/1095,days=count,zero=zero,peak=peak,peakdate=peakdate)
    for name,y in series.items():
        payload[name]=np.asarray(y)
    payload['rates']=b
    entries={}
    pos=0
    target=dest/'days.gz'
    with gzip.GzipFile(filename=str(target),mode='wb',mtime=0,compresslevel=5) as o:
        for k,data in payload.items():
            f='u1' if k=='rates' else ('<i4' if k in ('id','mode','rc','days','zero','peakdate') else '<f4')
            src=np.ascontiguousarray(data,dtype=f).ravel()
            entries[k]=[pos,len(src),f]
            rawbytes=src.tobytes();o.write(rawbytes);pos+=len(rawbytes)
    order=np.searchsorted(ids,plan['mouths'])
    np.testing.assert_array_equal(ids[order],plan['mouths'])
    if not sea[order].all():raise ValueError('marine order')
    metadata=dict(seed=seed,land=plan['land_m2'],n=n,days=1095,entries=entries,bytes=pos,source=int(site),
      maximum=int(np.argmax(peak)),outlets=order[np.argsort(-annual[order])].tolist(),
      cuts=edges().tolist(),raster=raster,weather=plan['weather'],identity=sha(target))
    (dest/'meta.json').write_text(json.dumps(metadata,allow_nan=False))
    summary=dict(seed=seed,count=n,values=n*1095,files=hashes,samples=checks,
      n_annual=int(marked.sum()),always_above=int((marked&(count==1095)).sum()),
      sometimes_below=int((marked&(count<1095)).sum()),sometimes_zero=int((marked&(zero>0)).sum()),
      always_zero=int((marked&(zero==1095)).sum()),unobserved_receiver=int((rec==-1).sum()),
      first=int(ids[site]),source_days=int(count[site]),mean_m3s=float(total[site]/1095),
      longest_network_km=float(max(daily_lengths)/1000),shortest_network_km=float(min(daily_lengths)/1000),
      peak_m3s=float(peak.max()),static_km=float(a['length'][marked].sum()/1000),
      min_month=int(a['met'][730,0]),identity=sha(target))
    (dest/'measurements.json').write_text(json.dumps(summary,indent=1,allow_nan=False)+'\n')
    print({k:v for k,v in summary.items() if k!='samples' and k!='files'},target.stat().st_size,flush=True)
if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('hist','root','rasters'):p.add_argument(key,type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    make(**vars(p.parse_args()))
