"""Standalone diagnostic. Never writes simulation states, packed maps or viewer files."""
import sys,os,json,hashlib,math,time
from pathlib import Path
sys.dont_write_bytecode=True
for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[name]='1'
ROOT=Path(__file__).resolve().parents[2]
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'viewer'))
import numpy as np
from scipy.spatial import cKDTree
from convey import unpack
def dot(u,v):return (u*v).sum(axis=-1)
def cross(u,v):return u[...,0]*v[...,1]-u[...,1]*v[...,0]
def length(x):return np.sqrt(dot(x,x))
def angles(u,v):return np.degrees(np.arctan2(abs(cross(u,v)),dot(u,v)))
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def faces(xy,tri,rec,A,B):
    # Every oriented channel segment is one preserved edge of the planar mesh.
    slot=np.full(len(xy),-1,np.int32)
    slot[A]=np.arange(len(A))
    assert len(np.unique(A))==len(A) and np.array_equal(rec[A],B)
    rows=[]
    for k in range(3):
        i=tri[:,k];j=tri[:,(k+1)%3];c=tri[:,(k+2)%3]
        for u,v in [(i,j),(j,i)]:
            mask=(slot[u]>=0)&(rec[u]==v)
            rows.append(np.column_stack((slot[u[mask]],c[mask])))
    array=np.concatenate(rows)
    assert (np.bincount(array[:,0],minlength=len(A))==2).all()
    return array[:,0],array[:,1]

def turn_metrics(curves,joins,selected):
    v=np.diff(curves,axis=1)
    inside=angles(v[:,:-1],v[:,1:])
    ends=angles(v[joins-1,-1],v[joins,0])
    mask=selected[joins]&selected[joins-1]
    data=ends[mask]
    arc=length(v).sum(1)
    totals=inside.sum(1)
    totals[joins]+=ends
    worst=np.max(inside,axis=1)
    worst[joins]=np.maximum(worst[joins],ends)
    return dict(knots=len(data),edges=int(selected.sum()),
        native_knot_turn_deg_p50_90_99_max=np.percentile(data,[50,90,99,100]).tolist() if len(data) else None,
        native_above45=int((data>45).sum()),native_above60=int((data>60).sum()),
        all_turns_above45=int((inside[selected]>45).sum()+(data>45).sum()),
        all_turns_above60=int((inside[selected]>60).sum()+(data>60).sum()),
        arc_length_km=float(arc[selected].sum()/1000),absolute_turn_deg_per_km=float(totals[selected].sum()*1000/arc[selected].sum()))

def matched_turns(released,candidate,joins,q):
    # Compare identical receiver knots with equal physical arm lengths.
    # Curvature diagnostics based on adjacent segments alone reward oversampling.
    def network(lines):
        step=lines.shape[1]-1
        centers=np.arange(len(lines))*step
        s=np.r_[0.,np.cumsum(length(np.diff(lines,axis=1)).ravel())]
        breaks=np.ones(len(lines),dtype=bool)
        breaks[joins]=False
        begin=np.maximum.accumulate(np.where(breaks,centers,0))
        end=np.minimum.accumulate(np.where(np.r_[breaks[1:],True],centers+step,len(s))[::-1])[::-1]
        head=s[centers]-s[begin];tail=s[end]-s[centers]
        pieces=lines[:,:-1].reshape(-1,2)
        deltas=np.diff(lines,axis=1).reshape(-1,2)
        def sample(t):
            j=np.searchsorted(s,t,side='right')-1
            j=np.clip(j,0,len(s)-2)
            return pieces[j]+deltas[j]*((t-s[j])/(s[j+1]-s[j]))[:,None]
        return head,tail,lines[:,0],s[centers],sample
    left=network(released);right=network(candidate)
    out={}
    for distance in [10.,20.,40.]:
        ok=np.minimum.reduce([left[0],left[1],right[0],right[1]])>distance
        def read(mask):
            details=[]
            for _,_,c,s,fn in [left,right]:
                a=c[mask]-fn(s[mask]-distance)
                b=fn(s[mask]+distance)-c[mask]
                degrees=angles(a,b)
                details.append(dict(median_deg=float(np.median(degrees)),p90_deg=float(np.percentile(degrees,90)),
                    above45=int((degrees>45.).sum()),mean_deg=float(np.mean(degrees))))
            return dict(matched_count=int(mask.sum()),release=details[0],candidate=details[1])
        out[str(int(distance))]=dict(all=read(ok),high_discharge=read(ok&(q>=.5)))
    return out

def test(seed):
    start=time.perf_counter()
    path=ROOT/'release'/str(seed)/'stage6.npz'
    binary=ROOT/'out'/f'{seed}.bin'
    h,_,a=unpack(binary);origin=np.array(h['origin'])
    native_k=np.concatenate([np.arange(i,j-1,2) for i,j,k in h['rivers']])
    turns=np.concatenate([np.arange(i+2,j-1,2) for i,j,k in h['rivers']]).astype(int)
    joins=np.searchsorted(native_k,turns)
    assert (native_k[joins-1]==turns-2).all()
    old=np.column_stack((a['rx'],a['ry']))+origin
    with np.load(path) as f:
        xy=f['xy'];tri=f['tri'];rec=f['l_rec'];sed=f['f_sed'];bed=f['f_bed'];mode=f['l_mode']
        ocean=f['l_ocean']==1;q=f['l_Q']/3.156e7;fast=f['l_Qfast']/3.156e7
    active=np.flatnonzero((~ocean)&(mode==0)&(q>=.008))
    dist,k=cKDTree(xy[active]).query(old[native_k])
    A=active[k];B=rec[A]
    assert len(A)==len(active)
    assert np.array_equal(q[A].astype('f4'),a['rq'][native_k].astype('f4'))
    error=max(dist.max(),length(xy[B]-old[native_k+2]).max())
    assert error<.01
    print('loaded',seed,len(A),len(joins),round(error,6),flush=True)
    i,C=faces(xy,tri,rec,A,B)
    del tri
    v=xy[B]-xy[A];L=length(v);e=v/L[:,None];normal=np.column_stack((-e[:,1],e[:,0]))
    AC=xy[C]-xy[A[i]]
    alpha=dot(AC,e[i])/L[i]; H=dot(AC,normal[i])
    assert np.min(abs(H))>0
    side=(H>0).astype(int)
    assert len(np.unique(i*2+side))==2*len(A)
    # In each incident triangle, the centroid splits its area three ways.
    # A narrower symmetric diamond in the edge's subtriangle has slope k.
    k=np.zeros((len(A),2));rock=np.zeros_like(k)
    k[i,side]=abs(H)/(L[i]*np.maximum(1+alpha,2-alpha))
    z=bed-sed
    rock[i,side]=(z[C]-z[A[i]]-alpha*(z[B[i]]-z[A[i]]))/abs(H)
    # Bankfull depth is used as an upper bound on incision at either end.
    dep=np.column_stack([a['rbank'][native_k+delta] for delta in [0,2]])
    width=np.column_stack([a['rw'][native_k+delta] for delta in [0,2]])
    capacity=np.column_stack((sed[A],sed[B]))-dep
    eligible=(capacity.min(1)>0)&~ocean[B]&(mode[B]==0)
    # Momentum fluxes give the compromise tangent. Use the effective
    # section-forming discharge and the existing parabolic section areas.
    Q=q[A]+3*fast[A]
    impulse=Q**2/(4*width[:,0]*dep[:,0]/3)
    prev=joins-1
    axis=e[prev]*impulse[prev,None]+e[joins]*impulse[joins,None]
    start_tangent=np.zeros_like(L);end_tangent=np.zeros_like(L)
    start_tangent[joins]=cross(e[joins],axis)/np.maximum(1e-12,dot(e[joins],axis))
    end_tangent[prev]=cross(e[prev],axis)/np.maximum(1e-12,dot(e[prev],axis))
    # Cubic Bezier transverse offsets. Axial coordinates stay at 0, L/3,
    # 2L/3, L. Each side is limited before evaluating the curve.
    free=np.column_stack([start_tangent,-end_tangent])*L[:,None]/3
    controls=np.zeros_like(free)
    for j,t in enumerate((1/3,2/3)):
        sign=(free[:,j]>0).astype(int);rows=np.arange(len(A))
        budget=capacity[:,0]*(1-t)+capacity[:,1]*t
        channel_width=width[:,0]*(1-t)+width[:,1]*t
        rock_gradient=rock[rows,sign]
        clearance=np.where(rock_gradient>0,budget/np.maximum(1.e-30,rock_gradient),np.inf)
        wedge=.999*k[rows,sign]*L/3
        mag=np.minimum.reduce([abs(free[:,j]),wedge,clearance,channel_width])
        controls[:,j]=np.where(eligible,np.sign(free[:,j])*mag,0.)
    # Changing sign crosses the chord. At fixed t the lesser transverse
    # distance to either side is inside that side's linear constraints.
    def offsets(t):
        return 3*t[None,:]*(1-t[None,:])*((1-t[None,:])*controls[:,0,None]+t[None,:]*controls[:,1,None])
    t=np.linspace(0,1,9)
    d=offsets(t)
    new=xy[A,None,:]+v[:,None,:]*t[None,:,None]+normal[:,None,:]*d[:,:,None]
    new[:,0]=xy[A];new[:,-1]=xy[B]
    released=old[native_k[:,None]+np.arange(3)]
    assert np.array_equal(new[:,0],xy[A]) and np.array_equal(new[:,-1],xy[B])
    assert ((np.diff(new,axis=1)*e[:,None,:]).sum(2)>0).all()
    assert np.array_equal(B[prev],A[joins])
    # Dense independent check against the triangle barycentric coordinates
    # of the actual native bedrock and centroid corridors.
    tcheck=np.linspace(0,1,65)
    offset=offsets(tcheck)
    near=offset[i]*np.sign(H)[:,None]>0
    gamma=np.maximum(0,offset[i]/H[:,None])
    beta=tcheck[None,:]-gamma*alpha[:,None]
    lam=1.-beta-gamma
    outside=near&((gamma>beta+1e-10)|(gamma>lam+1e-10))
    r=lam*z[A[i],None]+beta*z[B[i],None]+gamma*z[C,None]
    budget=(1-tcheck)*(bed[A]-dep[:,0])[:,None]+tcheck*(bed[B]-dep[:,1])[:,None]
    collisions=near&(r>budget[i]+1e-8)
    assert not outside.any() and not collisions.any()
    # Independent crossing test by projected Bézier polyline segment pairs.
    crossing=check_intersections(new)
    assert not crossing
    m=~ocean[B]&(mode[B]==0)
    outlet=json.loads((ROOT/'evidence/validation'/f'{seed}-river.json').read_text())['mouth_xy']
    masks={'all':np.ones(len(A),bool),'high_discharge':q[A]>=.5,
           'within_750m_of_largest_mouth':length(xy[A]-outlet)<=750,
           'eligible':eligible,'confined':m&~eligible}
    table={}
    for name,mask in masks.items():
        if not mask.any():continue
        table[name]=dict(release=turn_metrics(released,joins,mask),
            candidate=turn_metrics(new,joins,mask),candidate_at_same_sample_count=turn_metrics(new[:,::4],joins,mask),
            moved_edges=int((mask&(np.max(abs(d),axis=1)>1e-6)).sum()),eligible=int((mask&eligible).sum()))
    # Retain donor flow on the open edge and allow a change precisely at
    # its downstream knot. Reference knot values include pond boundaries.
    knot_q=a['rq'][native_k+2]
    flow=np.repeat(q[A,None].astype('f4'),len(t),axis=1)
    flow[:,-1]=knot_q
    assert np.all(flow[:,:-1]==a['rq'][native_k,None])
    assert np.all(flow[prev,-1]==flow[joins,0])
    for x,y,j in h['rivers']:
        if j>=0:
            assert np.array_equal(old[y-1],old[j])
            assert a['rq'][y-1]==a['rq'][j]
    from picture import draw
    focus=draw(seed,xy,A,B,joins,q,controls,eligible,released,new,outlet,table)
    report=dict(arm_length_m=matched_turns(released,new,joins,q[A]),focus=focus,seed=seed,source=sha(path),packed=sha(binary),nodes=len(xy),chains=len(h['rivers']),
        outlet=outlet,active_native_edges=len(A),native_subdivision_knots=len(joins),
        max_packed_endpoint_precision_m=float(error),chordwise_monotonic=True,
        q_donor_exact_f32=True,edge_adjacent_faces=2,all_incident_endpoint_checks=True,
        centreline_nonincident_crossings=crossing,
        subtriangle_violations=int(outside.sum()),new_rock_violations=int(collisions.sum()),
        geometric_test_samples=len(tcheck),max_lateral_m=float(abs(d).max()),
        time_s=time.perf_counter()-start,turns=table)
    (HOME/f'{seed}.json').write_text(json.dumps(report,indent=2)+'\n')
    print(seed,json.dumps({k:[v['release']['native_above45'],v['candidate']['native_above45'],v['candidate_at_same_sample_count']['native_above45'],v['moved_edges'],v['eligible']] for k,v in table.items()}),flush=True)


def check_intersections(lines):
    # Disjointness for all segments also follows from centroid-strip containment.
    # Test every nonincident overlap candidate in a uniform grid of bounding boxes.
    a=lines[:,:-1].reshape(-1,2);b=lines[:,1:].reshape(-1,2)
    n=lines.shape[1]-1
    grid={}
    low=np.floor(np.minimum(a,b)/6).astype(int)
    high=np.floor(np.maximum(a,b)/6).astype(int)
    rows=[]
    for j,((x0,y0),(x1,y1)) in enumerate(zip(low,high)):
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                nearby=grid.setdefault((x,y),[])
                rows.extend((p,j) for p in nearby if p//n!=j//n)
                nearby.append(j)
    if not rows:return 0
    i,j=np.unique(rows,axis=0).T
    c,d=a[j],b[j];a,b=a[i],b[i]
    v=b-a;w=d-c
    crosses=((cross(v,c-a)*cross(v,d-a)<0)&(cross(w,a-c)*cross(w,b-c)<0))
    return int(crosses.sum())


if __name__=='__main__':
    for v in sys.argv[1:] or ['281115','321492']:test(int(v))
