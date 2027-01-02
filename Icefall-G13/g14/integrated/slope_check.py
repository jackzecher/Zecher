"""Independent footprint, terminal, volume and matched-route checks."""
import argparse
from pathlib import Path
from audit import SEEDS,digest,write
from gauge import read
from wedge import TRIALS
from runout import RUNS
import numpy as np
def coast(d):
    sea=d["sea"]
    q0,q1=d['oldflow'],d['flow']
    i,j=d['oldrec'],d['rec']
    u=sea & (np.abs(q1-q0)>1.e-10)
    flows=(q1-q0)[u]
    marked=sea & (np.maximum(q1,q0)>=.03)
    A=~sea & sea[i] & (q0>=.03)
    B=~sea & sea[j] & (q1>=.03)
    if not np.array_equal(i[sea],j[sea]):raise ValueError('coastal terminals')
    old=np.where(sea,np.arange(len(i)),i)
    new=np.where(sea,np.arange(len(i)),j)
    for _ in range(int(np.ceil(np.log2(len(i))))):
        old=old[old];new=new[new]
    moved=old!=new
    if not (sea[old].all() and sea[new].all()):raise ValueError('unreached sea')
    return dict(vertices_reassigned=int(moved.sum()),old_sea_destinations=len(np.unique(old[moved])),
        new_sea_destinations=len(np.unique(new[moved])),
        changed_marine_cells=int(u.sum()),changed_above_30Ls=int((u&marked).sum()),
        shift_m3s=abs(flows).sum()*.5,outlet_links_30Ls_before=int(A.sum()),outlet_links_30Ls_after=int(B.sum()),
        gained=int((~A&B).sum()),lost=int((A&~B).sum()),reconnected=int((A&B&(i!=j)).sum()))

def footprint(rows,n,coarse):
    # The centroid coordinates of an upright unit cell have residue (1/3,1/3).
    # For its inverted neighbour they have residue (2/3,2/3). A nested
    # refinement has no cell crossing any coarser boundary.
    if coarse>n or n%coarse:raise ValueError('non-nested')
    face,b,c,d=rows[:,:4].astype('i8').T
    denom=3*(n//coarse)
    u=3*b+1+d
    v=3*c+1+d
    i,j=u//denom,v//denom
    a,b=u%denom,v%denom
    if np.any((a==0)|(b==0)|(a+b==denom)):raise ValueError('ambiguous centroid')
    return ((face*coarse+i)*coarse+j)*2+(a+b>denom).astype('i8')

def overlap(a,n,b,m):
    if n>m:
        r=overlap(b,m,a,n)
        r['only_a_m2'],r['only_b_m2']=r['only_b_m2'],r['only_a_m2']
        return r
    ia=footprint(a,n,n)
    ib=footprint(b,m,n)
    if len(np.unique(ia))!=len(ia):raise ValueError('overlapping input')
    both=b[np.isin(ib,ia),5].sum()
    x,y=a[:,5].sum()-both,b[:,5].sum()-both
    if min(x,y)<-1.e-6:raise ArithmeticError('intersection')
    x,y=max(x,0.),max(y,0.)
    return dict(both_m2=both,only_a_m2=x,only_b_m2=y,symmetric_difference_m2=x+y,
                jaccard=both/(both+x+y) if both+x+y else None)

def control():
    for n in (1,2,4,8):
        a=np.array([(f,x,y,d,0,.5/n**2) for f in [1,3000000] for x in range(n)
                    for y in range(n-x) for d in [0,1] if x+y+d<n])
        mask=a[:,0]==1
        cell=footprint(a,n,n)
        assert len(np.unique(cell))==len(cell)
        assert overlap(a[mask],n,a[~mask],n)['jaccard']==0.
        for m in (1,2,4,8):
            if n>=m:
                key,cnt=np.unique(footprint(a,n,m),return_counts=True)
                assert len(key)==2*m*m and np.all(cnt==(n//m)**2)
        if n>1:
            left=3*a[:,1]+1+a[:,3]
            right=3*a[:,2]+1+a[:,3]
            center=(left<1.5*n)&(right<1.5*n)&(left+right>1.5*n)
            b=np.array([(1,0,0,1,0,.125)])
            assert overlap(b,2,a[center&mask],n)['jaccard']==1.
            assert overlap(b,2,a,n)['jaccard']==.125

def run(w,s,out):
    control()
    home=w/'slide'/str(s)
    trials={}
    controls={}
    sam={}
    for name in TRIALS:
        p=home/'a'/name
        r=read(p.with_suffix('.json'))
        if digest(p.with_suffix('.npz'))!=r['output'] or r['trial']!=name:raise ValueError(name)
        if trials and r['input']!=trials['primary']['input']:raise ValueError('sources')
        trials[name]=r
        with np.load(p.with_suffix('.npz')) as f:sam[name]=(f['release'],r['n'])
        if name!='primary':controls['primary_vs_'+name]=overlap(*sam['primary'],*sam[name])
    controls['coarse_vs_fine']=overlap(*sam['coarse'],*sam['fine'])
    motion={k:read(home/'b'/f'{k}.json') for k in RUNS}
    for k,m in motion.items():
        if m['release']!=trials['primary']['output'] or m['mode']!=k:raise ValueError('motion')
    m=motion['mobile']
    base=m['account']
    if digest(home/'b/mobile.npz')!=m['archive']:raise ValueError('transfer')
    if motion['stationary']['account']['net_cut']!=0:raise ArithmeticError('null')
    folder=w/'wood'/str(s)
    mesh=read(folder/'slope1/mesh.json')
    fine=read(folder/'slope1/fine.json')
    outdir=folder/'riverSlide1'
    river=read(outdir/'after.json')
    if not mesh['source']==m['archive'] or not mesh['mesh']==fine['surface']==river['mesh']==digest(folder/'slope1/mesh.npz'):
        raise ValueError('terrain')
    if not digest(outdir/'route.npz')==river['route'] or not digest(outdir/'contacts.json')==river['contacts']:
        raise ValueError('water')
    with np.load(outdir/'route.npz') as f:
        if str(f['mesh'])!=mesh['mesh']:raise ValueError('surface')
        sea=coast(f)
        if sea['vertices_reassigned']!=river['event_effect']['terminal_changes']:raise ArithmeticError('terminal')
    with np.load(home/'b/mobile.npz') as f:
        r=f['receipts']
        pending=dict(count=len(r),largest_m3=r[:,4].max(initial=0.),
                     top=r[np.argsort(-r[:,4])[:10]],columns=['id','x','y','bed_m','pending_m3'])
        b=f['budget']
        losses=np.maximum(-b[:,5],0)*b[:,3]
        deposit=np.maximum(b[:,5],0)*b[:,3]
        np.testing.assert_allclose([losses.sum(),deposit.sum(),r[:,4].sum()],
                [base['net_cut'],base['net_deposition'],base['receipt']],atol=1.e-5,rtol=0.)
        if abs(mesh['survey']['net_m3']+r[:,4].sum())>1.e-5:raise ArithmeticError('retention')
    links=river.pop('above_30Ls')
    if len(links)!=mesh['crossing']['above_30Ls']:raise ArithmeticError('flow contacts')
    stats=dict(count=len(links),new_bypass=sum(v['control']['rejoins'] and not v['post']['rejoins'] for v in links),
               recovered=sum(v['post']['rejoins'] and not v['control']['rejoins'] for v in links),
               changed_first=sum(v['control']['first']!=v['post']['first'] for v in links),
               largest=sorted(links,key=lambda v:-v['old_q'])[:3])
    print(s,[(k,round(v['jaccard'],4),round(v['only_a_m2']),round(v['only_b_m2'])) for k,v in controls.items()])
    print(sea)
    print('capacity',river['after']['volume_m3']-river['refined']['volume_m3'],stats['new_bypass'],stats['recovered'])
    write(out,dict(seed=s,trial=trials,overlap=controls,motion=motion,mesh=mesh,pending=pending,
        fine=fine,river=river,marine=sea,annual_30Ls=stats,account_hash=digest(outdir/'after.json'),
        source=digest(Path(__file__))))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
