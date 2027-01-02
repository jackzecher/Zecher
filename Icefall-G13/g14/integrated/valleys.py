"""Independent drainage, deep scar and saddle observations on completed islands."""
import argparse,json
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from numba import njit
from scipy.ndimage import map_coordinates
from audit import write,SEEDS,digest,rooted,YEAR
from gauge import load,read
from spatial import connected
from summits import profile

FLOW=(8,30,300)
DROP=(25,50,100)

def ring(i,tri):
    rows=tri[(tri==i).any(1)]
    pairs=rows[rows!=i].reshape((-1,2))
    adj={}
    for a,b in pairs:
        adj.setdefault(a,[]).append(b)
        adj.setdefault(b,[]).append(a)
    if len(adj)<3 or any(len(set(a))!=2 or len(a)!=2 for a in adj.values()):return None
    seq=[min(adj)]
    for _ in range(len(adj)):
        values=adj[seq[-1]]
        j=min(values) if len(seq)==1 else next(v for v in values if v!=seq[-2])
        if j==seq[0]:return np.array(seq) if len(seq)==len(adj) else None
        if j in seq:return None
        seq.append(j)
    return None

def arcs(b,i,r):
    z=b.f_bed
    if r is None:return 'open',[]
    if (b.l_ocean[r]!=0).any():return 'coastal',[]
    if (z[r]==z[i]).any():return 'tie',[]
    low=z[r]<z[i]
    starts=np.flatnonzero(low&~np.roll(low,1))
    if len(starts)!=2:return 'low_arcs_'+str(len(starts)),[]
    winners=[]
    for j in starts:
        a=[]
        while low[j]:
            a.append(r[j])
            j=(j+1)%len(r)
        grades=(z[i]-z[a])/np.linalg.norm(b.xy[a]-b.xy[i],axis=1)
        winners.append(a[np.lexsort((a,-grades))[0]])
    return 'saddle',winners

def path(i,r,sea):
    route=[]
    while not sea[i]:
        if len(route)>=len(r):raise ValueError('cycle')
        route.append(i)
        i=r[i]
    return np.array(route,dtype=np.int32)

def downstream(i,starts,b,exposed,q,owner):
    z=b.f_bed
    a,c=[path(v,b.l_rec,b.l_ocean) for v in starts]
    _,ia,ic=np.intersect1d(a,c,return_indices=True)
    u=ia.min(initial=len(a))
    v=ic.min(initial=len(c))
    if u<len(a) and not np.array_equal(a[u:],c[v:]):raise ArithmeticError('downstream split')
    def side(w):
        if not len(w):return dict(links=0,usable=0,reason='shared start',first={})
        prior=np.r_[i,w[:-1]]
        up=z[w]>z[prior]
        bad=np.flatnonzero((~exposed[w])|up)
        n=bad[0] if len(bad) else len(w)
        m=w[:n]
        gain=z[i]-z[m]
        first={}
        for flow in FLOW:
            for h in DROP:
                k=np.flatnonzero((q[m]>=flow/1000.)&(gain>=h))
                if len(k):
                    j=m[k[0]]
                    first[f'{flow}_{h}']=dict(id=j,drop_m=z[i]-z[j],q_ls=q[j]*1000,xy_m=b.xy[j])
        return dict(start=w[0],links=len(w),usable=n,reason='clear' if n==len(w) else
            ('impounded or ice' if not exposed[w[n]] else 'bed rise'),
            interruption=None if n==len(w) else w[n],last=w[-1],max_drop_m=z[i]-z[w].min(),
            clear_drop_m=gain.max(initial=0.),exit=owner[w[0]],first=first)
    left=side(a[:u])
    right=side(c[:v])
    both=sorted(left['first'].keys()&right['first'].keys())
    return dict(arms=[left,right],meet=a[u] if u<len(a) else None,
                different_exits=owner[starts[0]]!=owner[starts[1]],both=both)

def passes(b,exposed,q,owner,h):
    z=b.f_bed
    masks,sz=connected(b.l_ocean==0,b.p,b.nb,b.area)
    col,line,drop=profile(z,b.p,b.nb,masks==sz.argmax())
    peaks=np.flatnonzero(drop>=150.)
    original=[x for x in h['at_least_140m'] if x['drop_m']>=150.]
    if sorted(x['id'] for x in original)!=list(peaks):raise ValueError('peak identities')
    records=[]
    for peak in original:
        key=peak['col']
        if key is None:continue
        i=key['id']
        if i!=col[peak['id']] or line[peak['id']]!=key['joined_to']:raise ValueError('col identity')
        r=ring(i,b.tri)
        state,starts=arcs(b,i,r)
        a=dict(peak=peak['id'],col=i,joined=key['joined_to'],height_m=z[i],xy_m=b.xy[i],
               fan=r,kind=state,exposed=exposed[i],visible_ring=r is not None and exposed[r].all())
        if starts:a.update(downstream(i,starts,b,exposed,q,owner))
        records.append(a)
    # A degenerate multiple join may have several peaks at a common col.
    unique=list({item['col']:item for item in records}.values())
    eligible=[p for p in unique if p['kind']=='saddle' and p['exposed'] and p['visible_ring']]
    counts={}
    for rate in FLOW:
        for ht in DROP:
            k=f'{rate}_{ht}'
            yes=[p for p in eligible if k in p['both']]
            counts[k]=dict(distinct=len(yes),separate_sea_exits=sum(p['different_exits'] for p in yes))
    return dict(peaks=len(peaks),joins=len(records),cols=len(unique),ordinary=sum(p['kind']=='saddle'
         for p in unique),eligible=len(eligible),counts=counts,records=records)

@njit(cache=True)
def integrate(rec,order,land,area):
    exit_id=np.arange(len(rec),dtype=np.int32)
    sums=area.copy()
    for i in order:
        if land[i] and land[rec[i]]:exit_id[i]=exit_id[rec[i]]
    for i in order[::-1]:
        if land[i] and land[rec[i]]:sums[rec[i]]+=sums[i]
    return exit_id,sums

def bands(area,ids):
    a=area[ids]/1.e6
    result={}
    for cut in [0.,.01,.1,1.,10.]:
        x=a>=cut
        result[str(cut)]=dict(n=x.sum(),sum_km2=a[x].sum(),maximum_km2=a.max(initial=0.)
             if x.any() else None,largest_node=ids[a.argmax()] if x.any() else None)
    return result

def drainage(b,exposed,q):
    r,order,area=b.l_rec,b.l_ord,b.area
    sea=b.l_ocean!=0
    land=~sea
    owner=rooted(r,order,sea)
    other,sums=integrate(r,order,land,area)
    np.testing.assert_array_equal(other,owner)
    exits=np.flatnonzero(land&sea[r])
    actual=np.bincount(owner[land],weights=area[land],minlength=len(area))
    np.testing.assert_allclose(actual[exits],sums[exits],rtol=2.e-12)
    np.testing.assert_allclose(actual[exits].sum(),area[land].sum(),rtol=2.e-12)
    np.testing.assert_allclose(area+np.bincount(r[land&land[r]],weights=sums[land&land[r]],
        minlength=len(area)),sums,rtol=2.e-12)
    result=dict(land_m2=area[land].sum(),marine_exits=bands(sums,exits),nested={})
    for limit in FLOW:
        live=exposed&(q>=limit/1000)
        join=np.flatnonzero(live&(np.bincount(r[live],minlength=len(r))>=2))
        result['nested'][limit]=bands(sums,join)
    return owner,result

def rainfall(R,xy):
    return map_coordinates(R,xy[:,::-1].T/240.-.5,order=1,mode='nearest')

def sectors(b,exposed,q,forest):
    from audit import local_slopes
    z=b.f_bed
    area=b.area
    if b.R.shape!=(160,160):raise ValueError('weather grid')
    rain=rainfall(b.R,b.xy)
    slope=local_slopes(vars(b))
    idx=np.flatnonzero(exposed)
    rank=idx[np.argsort(rain[idx],kind='stable')]
    weight=np.cumsum(area[rank])
    lo,hi=rain[rank[weight.searchsorted(weight[-1]*np.array([.25,.75]))]]
    if lo>=hi:raise ArithmeticError('rainfall ties')
    def measure(mask):
        a=area[mask].sum()
        if a==0:return None
        def mean(x):return np.average(x[mask],weights=area[mask])
        rec=dict(area_km2=a/1.e6,precipitation_m=mean(rain),elevation_m=mean(z),
            steepest_degree=mean(slope),loose_m=mean(b.f_sed),forest=mean(forest),
            channels={})
        for level in FLOW:
            m=mask&(q>=level/1000)
            km=b.l_len[m].sum()/1000
            rec['channels'][level]=dict(edges=m.sum(),length_km=km,km_per_km2=km*1.e6/a)
        return rec
    result=dict(lower_m=lo,upper_m=hi)
    for name,cl in dict(all=exposed,drier=rain<=lo,wetter=rain>=hi,middle=(rain>lo)&(rain<hi)).items():
        use=cl&exposed
        result[name]={a:measure(use&mask) for a,mask in dict(all=exposed,low=z<200.,
            middle=(z>=200.)&(z<600.),high=z>=600.).items()}
    for metric in ['area_km2']+list(FLOW):
        total=lambda m:m[metric] if isinstance(metric,str) else m['channels'][metric]['length_km']
        np.testing.assert_allclose(total(result['all']['all']),
          sum(total(result[key]['all']) for key in ('drier','wetter','middle') if result[key]['all']),rtol=1.e-10)
    return result

def scars(b,exposed,last):
    age=b.f_scar
    land=b.l_ocean==0
    if (age<0).any() or not np.isfinite(age).all():raise ArithmeticError('clock')
    def one(mask):
        a=b.area
        raw=mask&land
        co=raw&exposed
        lab,sz=connected(raw,b.p,b.nb,a)
        return dict(vertices=raw.sum(),m2=a[raw].sum(),exposed_m2=a[co].sum(),
               thin_exposed_m2=a[co&(b.f_sed<.05)].sum(),groups=len(sz),
               largest_m2=sz.max(initial=0.),no_removal_m2=a[raw&(b.f_slid<=0)].sum(),
               first_id=np.flatnonzero(raw)[0] if raw.any() else None)
    return dict(years_on_mesh=last,zero=one(age==0.),
                older={k:one((age>0)&(age<=k)) for k in (500,2000,10000)})

def run(w,s,peaks,out):
    raw=w/'primary'/str(s)/'stage6.npz'
    mobile=w/'supply'/f'{s}-new.npz'
    cover=w/'audits'/str(s)/'cover.npz'
    terrain=digest(raw)
    h=read(peaks)
    src=load(mobile,keys=['Q','input_sha256'])
    plants=load(cover,keys=['forest','input_sha256'])
    if terrain!=h['terrain'] or terrain!=str(plants.input_sha256) or terrain!=str(src.input_sha256):
        raise ValueError('terrain mismatch')
    q=src.Q/YEAR
    b=load(raw,keys='l_rec l_ord l_mode l_H l_ocean l_w l_len f_sed f_slid f_scar f_bed xy tri p nb L area R'.split())
    exposed=(b.l_ocean==0)&(b.l_mode!=1)&(b.l_w<=b.f_bed+b.l_H)
    if (w/'season'/str(s)/'network.npz').exists():
        with np.load(w/'season'/str(s)/'network.npz') as a:
            np.testing.assert_array_equal(exposed,(b.l_ocean==0)&(b.l_mode!=1)&(a['members']<0))
    owner,summary=drainage(b,exposed,q)
    details=passes(b,exposed,q,owner,h)
    print(s,summary['marine_exits']['1.0'],details['eligible'],details['counts']['8_50'],flush=True)
    climates=sectors(b,exposed,q,plants.forest)
    age=-read(raw.with_name('stage5.json'))['time']
    history=scars(b,exposed,age)
    print(s,history['zero'],[(k,climates[k]['all']['channels'][8]) for k in ['drier','wetter']],flush=True)
    write(out,dict(seed=s,terrain=terrain,mobile=digest(mobile),cover=digest(cover),peaks=digest(peaks),
            code=digest(Path(__file__)),basins=summary,saddles=details,climate=climates,scars=history))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('peaks',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
