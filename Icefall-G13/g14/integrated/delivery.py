"""Read a delivered I7 HTML without invoking the encoder, renderer or simulator."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json
import numpy as np
from audit import digest,write,SEEDS,YEAR

D=Path(__file__).resolve().parent

def require(test,name):
    if not test:raise ValueError(name)

def unpack(path):
    html=path.read_bytes()
    def script(key):
        start=b'<script id="'+key+b'" type="'
        require(html.count(start)==1,'script')
        return html.split(start,1)[1].split(b'>',1)[1].split(b'</script>',1)[0]
    m=json.loads(script(b'index'))
    raw=base64.b64decode(script(b'pack'),validate=True)
    require(hashlib.sha256(raw).hexdigest()==m['compressed_sha256'],'payload')
    fields={}
    pos=0
    for name,code,n,delta,size in m['index']:
        require(code in ('i4','f4','i2','u2','u1') and name not in fields,'type or key')
        dtype=np.dtype('<'+code)
        data=gzip.decompress(raw[pos:pos+size])
        pos+=size
        p=np.frombuffer(data,dtype=np.uint8).reshape(dtype.itemsize,n)
        a=p.T.copy().view(dtype).ravel()
        if delta:a=np.cumsum(a,dtype=dtype)
        require(np.isfinite(a).all(),name)
        fields[name]=a
    require(pos==len(raw),'unread data')
    for key in ('b','c'):fields[key]=fields[key].astype(np.int64)+fields['a']
    fields['rec']=fields['rec']+np.arange(m['n'])
    return m,fields

def faces(t,n):
    require(n<(1<<21) and t.min()>=0 and t.max()<n,'face bounds')
    a,b,c=t.astype(np.int64).T
    require(np.all((a!=b)&(b!=c)&(c!=a)),'degenerate indices')
    # Lexicographically least cyclic rotation, preserving winding.
    keys=np.minimum.reduce([(u<<42)+(v<<21)+w for u,v,w in ((a,b,c),(b,c,a),(c,a,b))])
    keys.sort()
    require(np.all(np.diff(keys)>0),'duplicate geometry')
    return keys

def flood(rec,sea,added):
    """Peel all incoming trees from the leaves, including channels under ice and water."""
    n=len(rec)
    require(added.shape[0]==n and len(sea)==n and np.all(np.isfinite(added)) and
            np.min(added)>=0,'input')
    land=np.flatnonzero(~sea)
    require(rec[land].min()>=0 and rec[land].max()<n,'receiver')
    remain=np.bincount(rec[land],minlength=n)
    front=np.flatnonzero((remain==0)&~sea)
    total=added.astype(np.float64).copy()
    seen=0
    depth=0
    while len(front):
        seen+=len(front)
        parent=rec[front]
        np.add.at(total,parent,total[front])
        parents,counts=np.unique(parent,return_counts=True)
        remain[parents]-=counts
        front=parents[(remain[parents]==0)&~sea[parents]]
        depth+=1
    require(seen==len(land) and not remain.any(),'cycle')
    return total,depth

def flow(rec,sea,fast,slow,q,shown):
    exact,depth=flood(rec,sea,np.column_stack([fast,slow]))
    # Bound rounding each nonnegative term, accumulating and rounding the sum.
    bound=(depth+4)*8*np.finfo(float).eps
    require(np.allclose(exact.sum(axis=1),q,rtol=bound,atol=0.),'annual total')
    mobile,_=flood(rec,sea,np.column_stack([shown['fast'],shown['returnQ']]))
    single=mobile.sum(axis=1)
    gap=abs(single-shown['flow'])
    allowed=(np.finfo(np.float32).eps+bound)*q
    require(np.all(gap<=allowed),'round-trip total')
    return dict(longest_chain=depth,annual_max_abs_m3s=max(abs(exact.sum(axis=1)-q)),
                viewer_max_abs_m3s=max(gap),viewer_max_relative=float(np.max(np.divide(
                gap,q,where=q>0,out=np.zeros_like(q)))),input_m3s=fast.sum()+slow.sum(),
                marine_arrival_m3s=single[sea].sum())

def trace(rec,sea,q,i):
    """Follow largest donor, choosing smallest index in a tie."""
    ids=np.flatnonzero(~sea)
    best=np.zeros(len(rec))
    np.maximum.at(best,rec[ids],q[ids])
    chosen=ids[q[ids]==best[rec[ids]]]
    first=np.full(len(rec),len(rec))
    np.minimum.at(first,rec[chosen],chosen)
    route=[int(i)]
    while first[route[-1]]<len(rec):
        route.append(int(first[route[-1]]))
        require(len(route)<=len(rec),'path cycle')
    return route[::-1]

def controls():
    rec=np.array([2,2,3,3,5,5])
    sea=np.array([0,0,0,1,0,1],bool)
    x=np.array([1,1,0,2,3,0],float)
    y=np.array([2,2,1,0,1,1],float)
    q=np.array([3,3,7,9,4,5],float)
    data=dict(fast=x,returnQ=y,flow=q)
    flow(rec,sea,x,y,q,data)
    require(trace(rec,sea,q,2)==[0,2],'tie')
    def rejects(fn,reason):
        try:fn()
        except ValueError as exc:
            require(str(exc)==reason,'wrong negative control')
            return
        raise ValueError('accepted '+reason)
    rejects(lambda:flood(np.array([1,0,3,3,5,5]),sea,x),'cycle')
    rejects(lambda:flood(np.array([1,-1,3,3,5,5]),sea,x),'receiver')
    rejects(lambda:flood(rec,sea,-x),'input')
    rejects(lambda:flow(rec,sea,x,y,q+1,data),'annual total')
    rejects(lambda:flow(rec,sea,x,y,q,dict(data,flow=q+.01)),'round-trip total')
    tri=np.array([[0,1,2],[3,2,1]])
    orig=faces(tri,4)
    require(np.array_equal(orig,faces(tri[::-1][:,[2,0,1]],4)),'cyclic invariance')
    require(not np.array_equal(orig,faces(tri[:,::-1],4)),'winding')
    rejects(lambda:faces(np.vstack([tri,tri]),4),'duplicate geometry')

def census(cut,rec,state,q,d,xy,z,fast,slow):
    land=state!=3
    # JS compares a Float32 value promoted to double with a double literal.
    display=d['flow'].astype(float)
    stored=land&(display>=cut)
    wet=land&(q>=cut)
    child=np.bincount(rec[stored],minlength=len(rec))
    heads=stored&(child==0)
    strongest=np.zeros(len(q))
    np.maximum.at(strongest,rec[land],q[land])
    def details(i):
        upstream=np.flatnonzero(land&(rec==i))
        return dict(node=int(i),xy_m=xy[i],z_m=z[i],state=int(state[i]),flow_ls=q[i]*1.e3,
                    fast_ls=fast[i]*1.e3,return_ls=slow[i]*1.e3,upstream_ls=q[upstream].sum()*1.e3,
                    donors=len(upstream),largest_ls=strongest[i]*1.e3)
    largest=details(np.argmax(np.where(heads,q,-1.))) if heads.any() else None
    both=stored&(state==0)&(state[rec]==0)
    descent=z-z[rec]
    bed=None
    if both.any():
        i=int(np.argmax(np.where(both,descent,-np.inf)))
        j=int(rec[i])
        bed=dict(upstream=details(i),receiver=j,receiver_xy_m=xy[j],drop_m=descent[i],
                 plan_m=np.linalg.norm(xy[i]-xy[j]),path=trace(rec,~land,q,i))
    return dict(cut_ls=1000*cut,native=wet.sum(),display_precision=stored.sum(),
                changed=(wet!=stored).sum(),breaks=np.count_nonzero(stored&land[rec]&~stored[rec]),
                first=heads.sum(),first_by_state=np.bincount(state[heads],minlength=3),
                largest_first=largest,exposed_links=both.sum(),largest_bed_step=bed)

def run(work,s,src,out):
    controls()
    raw=work/'primary'/str(s)/'stage6.npz'
    water=work/'supply'/f'{s}-new.npz'
    root=work/'audits'/str(s)
    def read(p):return json.loads(p.read_text())
    survey=read(root/'screens.json')
    c=read(D/'i7'/f'{s}-course.json')
    m,d=unpack(src)
    require(m['seed']==s==survey['seed']==c['seed'],'seed')
    require(digest(raw)==m['id']==survey['file_sha256']==c['terrain'],'source')
    require(digest(water)==c['mobile'],'water')
    n=m['n']
    with np.load(raw,allow_pickle=False) as b,np.load(water,allow_pickle=False) as g:
        xy=b['xy']
        z=b['f_bed']
        rec=b['l_rec']
        sea=b['l_ocean'].astype(bool)
        state=np.where(sea,3,b['l_mode'])
        require(str(g['input_sha256'])==m['id'] and len(xy)==n,'archive')
        require(np.array_equal(state,d['state']) and np.array_equal(rec,d['rec']),'edges')
        require(hashlib.sha256(z.tobytes()).hexdigest()==m['bed'],'bed')
        require(np.all((rec>=0)&(rec<n)),'index')
        q=g['Q']/YEAR
        fast=g['fast']/YEAR
        slow=g['returns']/YEAR
        require(m['origin']==[19200,19200],'datum')
        expected=dict(x=xy[:,0]-19200.,y=xy[:,1]-19200.,z=z,flow=q,fast=fast,returnQ=slow,
                      area=b['area'],pond=np.where(state==2,b['l_w']-z,0.),
                      ice=np.where(b['l_H']>5,b['l_H'],0.))
        errors={}
        for name,a in expected.items():
            require(np.array_equal(d[name],np.float32(a)),name)
            errors[name]=np.max(abs(a.astype(float)-d[name]))
        decoded=np.stack([d[k] for k in 'abc'],axis=1)
        require(len(decoded)==m['faces'] and np.array_equal(faces(b['tri'],n),faces(decoded,n)),'faces')
    sites=m['sites']
    require(sites==read(D/'i7'/f'{s}-sites.json'),'sites')
    counts={}
    for group in ('area','stratified','worst','prior'):
        rows=[r for r in sites[group] if r['node'] is not None]
        counts[group]=len(rows)
        for r in rows:
            i=r['node']
            require([r['x_m'],r['y_m'],r['z_m']]==[*xy[i],z[i]],'site coordinate')
    check=flow(rec,sea,fast,slow,q,d)
    outlet=np.argmax(np.where((~sea)&sea[rec],q,-1))
    require(outlet==m['outlet']==c['outlet'],'outlet')
    true=trace(rec,sea,q,outlet)
    show=trace(rec,sea,d['flow'],outlet)
    require(len(true)==c['n'] and true[0]==c['head'],'donors')
    cases=[census(cut,rec,state,q,d,xy,z,fast,slow) for cut in (.008,.03,.3)]
    profiles=survey['macro']['profiles']
    require(digest(root/'supports.npz')==survey['support_sha256'],'profiles')
    with np.load(root/'supports.npz') as f:
        sections=f['sections']
        for z0 in (60,400):
            a=sections[sections[:,2]>z0]
            stats=profiles[f'above_{z0}m']
            require(len(a)==stats['sections_n'],'numerator')
            if len(a):
                for name,vals in [('left',a[:,4]),('right',a[:,5]),('mean_of_sides',a[:,4:6].mean(axis=1))]:
                    require(np.isclose(np.median(vals),stats[name]['median_m'],rtol=1.e-10),'shoulder '+name)
    write(out,dict(seed=s,observer=digest(Path(__file__)),terrain=m['id'],viewer=digest(src),
           mobile=c['mobile'],checked_faces=m['faces'],checked_nodes=m['n'],sites=counts,
           maximum_export_errors=errors,flow=check,thresholds=cases,main_outlet=outlet,
           raw_nodes=len(true),map_nodes=len(show),identical_main_path=true==show,
           grid=survey['support_sha256'],profiles=profiles,bench_proxy_km2=survey['native_bench_proxy_km2']))
    print(s,n,counts,check,len(true),true==show,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
