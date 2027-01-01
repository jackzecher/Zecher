"""Flooded geometry at native support. Volumes in m³, projected area m²."""
from collections import defaultdict
from pathlib import Path
import numpy as np
import hashlib,json,csv,sys,gzip
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'seasons'))
from daily import lakes


def geometry(h,a):
    """For signed vertex depths relative to level, integrate positive part exactly."""
    lo,mid,hi=np.sort(h,axis=1).T
    wet=hi>0.
    full=lo>=0.
    area=np.zeros_like(a,dtype=float)
    volume=np.zeros_like(area)
    area[full&wet]=a[full&wet]
    volume[full]=area[full]*(lo[full]+mid[full]+hi[full])/3.
    one=wet&(mid<=0.)&~full
    area[one]=a[one]*hi[one]**2/((hi[one]-lo[one])*(hi[one]-mid[one]))
    volume[one]=area[one]*hi[one]/3.
    two=(lo<0.)&(mid>0.)
    # A trapezoid decomposed into two positive wedges. Avoid cancellation
    # on nearly dry faces with an isolated, very high vertex.
    u,v,w=lo[two],mid[two],hi[two]
    f=v/(v-u)
    g=w/(w-u)
    area[two]=a[two]*(f+(1.-f)*g)
    volume[two]=a[two]*(f*(v+w)+(1.-f)*g*w)/3.
    return area,volume


def polygon(xy,d):
    # Independent half-space clipping and fan quadrature in physical coordinates.
    pts=[]
    for i in range(3):
        j=i-1
        if (d[i]>0.)!=(d[j]>0.):
            t=d[j]/(d[j]-d[i])
            pts.append((xy[j]+t*(xy[i]-xy[j]),0.))
        if d[i]>0:pts.append((xy[i],d[i]))
    a=v=0.
    for i in range(2,len(pts)):
        u,w=pts[i-1][0]-pts[0][0],pts[i][0]-pts[0][0]
        da=abs(u[0]*w[1]-u[1]*w[0])*.5
        a+=da
        v+=da*(pts[0][1]+pts[i-1][1]+pts[i][1])/3.
    return a,v


def parts(nodes,near):
    ids=set(map(int,nodes))
    while ids:
        i=ids.pop()
        group=[i]
        for j in group:
            for k in near(j):
                if k in ids:
                    group.append(int(k))
                    ids.remove(k)
        yield np.array(sorted(group),np.int32)


def topology(nodes,near,tri):
    s=set(map(int,nodes))
    e=sum(i<j and j in s for i in s for j in near(i))
    f=sum(all(i in s for i in t) for t in tri)
    b=sum(1 for _ in parts(nodes,near))
    holes=int(b-len(nodes)+e-f)
    if holes<0:raise ArithmeticError('invalid Euler count')
    return b,holes


def shape(t,xy,ids,depth,near,drop,validate):
    delta=depth[t]-drop
    v,w=xy[t[:,1]]-xy[t[:,0]],xy[t[:,2]]-xy[t[:,0]]
    projected=.5*abs(v[:,0]*w[:,1]-v[:,1]*w[:,0])
    a,q=geometry(delta,projected)
    if validate:
        aa,qq=np.array([polygon(xy[idx],d) for idx,d in zip(t,delta)]).T
        np.testing.assert_allclose(a,aa,rtol=1.e-8,atol=1.e-7)
        np.testing.assert_allclose(q,qq,rtol=1.e-8,atol=1.e-7)
    b,h=topology(ids[depth[ids]>drop],near,t)
    return float(a.sum()),float(q.sum()),b,h


def runoff(q):
    # Same conversion from m³ per model year as the G13 station selection.
    return q/31560000.


def compute(raw):
    with np.load(raw) as f:
        assert f['t']==0
        sea=f['l_ocean'].astype(bool)
        ice=f['l_H']
        z=f['f_bed']
        stage=f['l_w']
        surface=z+np.where(ice>5.,ice,0.)
        active=(stage>surface)&~sea
        p,nb,xy,tri,area=f['p'],f['nb'],f['xy'],f['tri'],f['area']
        rec,order,mode,q=f['l_rec'],f['l_ord'][::-1].copy(),f['l_mode'],runoff(f['l_Q'])
        root,foot,legacy,sill=lakes(order,rec,mode,area,z,stage,p,nb,f['fw'])
    assert np.all(active[mode==2])
    def near(i):return nb[p[i]:p[i+1]]
    which=np.full(len(sea),-1,np.int32)
    wet=np.flatnonzero(active)
    groups=sorted(parts(wet,near),key=lambda x:x[0])
    for i,ids in enumerate(groups):
        which[ids]=i
        if np.ptp(stage[ids])>0:raise ValueError('unequal levels')
    cases=defaultdict(list)
    for t in tri[active[tri].any(axis=1)]:
        w=which[t]
        assert w.max()>=0 and np.all((w<0)|(w==w.max()))
        cases[int(w.max())].append(t)
    # Upstream boundary edges independent of assigned receiver subgroups.
    cross=np.flatnonzero((which[rec]!=which)&(which[rec]!=-1))
    incoming=defaultdict(list)
    for i in cross:incoming[int(which[rec[i]])].append(i)
    rows=[]
    subgroups=set()
    downstream=[]
    for j,ids in enumerate(groups):
        tag=int(ids[0])
        level=float(stage[tag])
        t=np.array(cases[j])
        border=np.setdiff1d(np.unique(t),ids)
        low=surface[border].min()
        if low!=level:raise ValueError((tag,low,level))
        roots=set(map(int,root[ids]))-{-1}
        assert not (subgroups & roots)
        subgroups.update(roots)
        vol=sum(legacy[k] for k in roots)
        vertices=int(len(ids))
        inlet=incoming[j]
        exits=ids[which[rec[ids]]!=j]
        receive=set(map(int,rec[exits]))
        reach=set()
        for start in receive:
            i=start
            for _ in range(len(sea)):
                if which[i]>=0 or sea[i]:break
                i=int(rec[i])
            else:raise ValueError('cycle')
            reach.add(int(which[i]))
        downstream.append(reach)
        row=dict(id=tag,n=vertices,level_m=level,depth_m=float(level-surface[ids].min()),
                 contact_ice=int((ice[t]>5).any()),sill_vertices=int((surface[border]==level).sum()),
                 exits=len(exits),outlets=len(receive),reaches=len(reach),
                 next_id=' '.join(str(int(groups[i][0])) if i>=0 else 'sea' for i in sorted(reach)),
                 legacy_n=len(roots),legacy_roots=' '.join(map(str,sorted(roots))),
                 legacy_area=float(sum(foot[k] for k in roots)),legacy_m3=float(vol),
                 incoming=len(inlet),incoming_8=int(sum(q[i]>=.008 for i in inlet)),
                 incoming_30=int(sum(q[i]>=.03 for i in inlet)))
        # Use only the participating vertices and the ring. No extrapolation
        # beyond this ring for stages above the sill.
        depth=np.empty_like(stage)
        depth[t]=level-surface[t]
        old=np.array([np.inf,np.inf])
        for drop,name in [(0.,'sill'),(.05,'d05'),(.50,'d50'),(1.,'d100')]:
            a,v,b,h=shape(t,xy,ids,depth,near,drop,drop==0)
            assert 0<=a<=old[0]+1.e-7 and 0<=v<=old[1]+1.e-7
            old=np.array([a,v])
            for k,x in zip(('area','m3','parts','holes'),(a,v,b,h)):row[name+'_'+k]=x
        assert row['sill_parts']==1 and row['sill_m3']>0
        rows.append(row)
    assert len(subgroups)==np.count_nonzero(foot)
    upstream=defaultdict(set)
    for k,ds in enumerate(downstream):
        for m in ds:
            if m>=0:upstream[m].add(k)
    def length(i,used):
        if i<0:return 0
        if i in used:raise ArithmeticError('basin cycle')
        return 1+max(length(j,used|{i}) for j in downstream[i])
    for i,x in enumerate(rows):
        x['upstream_groups']=len(upstream[i])
        x['chain']=length(i,set())
    return rows


def write(a,b,out):
    out.mkdir(exist_ok=True,parents=True)
    summary={}
    for label,base in [('G13',a),('F1',b)]:
        for seed in ('281115','321492'):
            path=base/seed/'stage6.npz'
            key=label+'-'+seed
            rows=compute(path)
            with gzip.open(out/(key+'.csv.gz'),'wt',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]))
                w.writeheader();w.writerows(rows)
            with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
            groups=[x for x in rows if x['legacy_n']>0]
            def count(condition,where=rows):return int(sum(bool(condition(x)) for x in where))
            a0=dict(source=digest,n=len(rows),old_groups=sum(x['legacy_n'] for x in rows),
                  missed=len(rows)-len(groups),split=count(lambda x:x['legacy_n']>1),
                  icy=count(lambda x:x['contact_ice']),over2=count(lambda x:x['legacy_m3']>2*x['sill_m3'],groups),
                  under_half=count(lambda x:x['legacy_m3']<.5*x['sill_m3'],groups),
                  legacy_m3=sum(x['legacy_m3'] for x in rows),sill_m3=sum(x['sill_m3'] for x in rows),
                  largest_m3=max(x['sill_m3'] for x in rows),multiple_exits=count(lambda x:x['exits']>1),
                  ambiguous=count(lambda x:x['reaches']!=1),multiple_sills=count(lambda x:x['sill_vertices']>1),
                  longest=max(x['chain'] for x in rows),at_least_two=count(lambda x:x['chain']>1),
                  holes=count(lambda x:x['sill_holes']),split_05=count(lambda x:x['d05_parts']>1),
                  multi8=count(lambda x:x['incoming_8']>=2),multi30=count(lambda x:x['incoming_30']>=2))
            summary[key]=a0
            print(key,a0,flush=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':write(*map(Path,sys.argv[1:]))
