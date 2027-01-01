"""Read-only topography and drainage diagnostics for the G13 evidence index.

These measurements use the model's saved terrain, receivers and process fields.
All thresholds here define descriptive observables, with no acceptance bands or
feature targets. Site coordinates in metres east/north of the map centre. Keep
60 m map diagnostics separate from the 20 m interpolation of native channels.
"""
from collections import defaultdict, deque
import numpy as np
from scipy import ndimage as nd

EIGHT=np.ones((3,3),bool)


def persistence(z):
    """Exact superlevel merge tree on the eight-connected positive raster.

    Descend through cells ordered high to low. At each union the lower summit
    dies at the current cell's level. Equal summits use row-major order.
    Separate land components join at sea level. Flag boundary censored results.
    """
    if not np.isfinite(z).all():raise ValueError('nonfinite observation raster')
    h,w=z.shape
    v=z.ravel().tolist()
    p=[-1]*len(v)
    boundary=[False]*len(v)
    def root(i):
        while p[i]!=i:
            p[i]=p[p[i]]
            i=p[i]
        return i
    out=[]
    for cell in np.argsort(-z.ravel(),kind='stable').tolist():
        level=v[cell]
        if level<=0:break
        y,x=divmod(cell,w)
        boundary[cell]=not (0<y<h-1 and 0<x<w-1)
        # Merging in a single group makes simultaneous multi-way joins use
        # the highest adjacent parent. Equal-level paths may have several cols.
        adj=set()
        for a in range(max(0,y-1)*w,min(h,y+2)*w,w):
            for j in range(a+max(0,x-1),a+min(w,x+2)):
                if p[j]>=0:adj.add(root(j))
        if not adj:
            p[cell]=cell
            continue
        peak=min(adj,key=lambda j:(-v[j],j))
        p[cell]=peak
        for j in sorted(adj):
            if j==peak:continue
            if v[j]>level:out.append((j,cell,peak,v[j]-level,boundary[j]))
            p[j]=peak
            boundary[peak]|=boundary[j]
        boundary[peak]|=boundary[cell]
    out.extend((i,None,None,v[i],boundary[i]) for i,r in enumerate(p) if r==i)
    return sorted(out,key=lambda row:(-row[3],row[0]))


def sample(a,x,y):
    return nd.map_coordinates(a,[y,x],order=1,mode='constant',cval=np.nan)


def stats(x,digits=0):
    x=np.asarray(x)
    x=x[np.isfinite(x)]
    if not x.size:return 'unmeasured'
    return '/'.join(f'{a:.{digits}f}' for a in np.percentile(x,[10,50,90]))


def patch_stats(mask):
    lab,n=nd.label(mask,EIGHT)
    sizes=np.bincount(lab.ravel())[1:]*.0036
    return n,sizes.max(initial=0.),sizes.sum()


def crests(z,basin,proxy,sites):
    """Trace basin edges. Unit steps connect corners of the 60 m cells.
    A two-sweep graph distance is a lower bound for cyclic components."""
    graph=defaultdict(set)
    ids=np.arange((z.shape[0]+1)*(z.shape[1]+1)).reshape(np.array(z.shape)+1)
    upland=(z>=300)&(basin>0)
    for axis in [0,1]:
        a,b=(slice(1,None),slice(None)) if not axis else (slice(None),slice(1,None))
        c,d=(slice(None,-1),slice(None)) if not axis else (slice(None),slice(None,-1))
        mask=(basin[a,b]!=basin[c,d])&upland[a,b]&upland[c,d]
        y,x=np.nonzero(mask)
        for i,j in zip(ids[y+1-axis,x+axis].tolist(),ids[y+1,x+1].tolist()):
            graph[i].add(j)
            graph[j].add(i)
    if not graph:
        proxy(2,'No adjacent sampled outlets each draining ≥1 km² across a divide above 300 m at 60 m spacing. Smaller catchments excluded.')
        return
    def traverse(start):
        pred={start:None}
        q=deque([start])
        while q:
            node=q.popleft()
            for i in sorted(graph[node]):
                if i not in pred:
                    pred[i]=node
                    q.append(i)
        return node,pred
    seen=set()
    best=[]
    components=0
    for node in graph:
        if node in seen:continue
        components+=1
        first,tree=traverse(node)
        seen.update(tree)
        last,pred=traverse(first)
        path=[]
        while last is not None:
            path.append(last)
            last=pred[last]
        if len(path)>len(best):best=path
    junctions=sum(len(v)>=3 for v in graph.values())
    km=sum(map(len,graph.values()))*.03
    path_km=(len(best)-1)*.06
    proxy(2,f'{km:.2f} km of mapped divides between ≥1 km² outlet basins above 300 m. {junctions} branch vertices in {components} components. A dominant mountain range is unconfirmed.')
    proxy(14,f'Longest two-sweep path on 60 m basin boundaries {path_km:.2f} km. Grid stair-stepping inflates path length. Summit continuity unverified.')
    if len(best)<7:return
    y,x=(v.astype(float)-.5 for v in np.unravel_index(best,ids.shape))
    # Estimate orientation over six graph steps, rather than each jagged edge.
    dx,dy=x[6:]-x[:-6],y[6:]-y[:-6]
    span=np.hypot(dx,dy)
    cx,cy=x[3:-3],y[3:-3]
    nx,ny=-dy/np.maximum(span,1),dx/np.maximum(span,1)
    peak=sample(z,cx,cy)
    flank=np.minimum(*[peak-sample(z,cx+s*nx*2,cy+s*ny*2) for s in [-1,1]])
    valid=np.isfinite(flank)&(span>=3)
    if valid.any():
        proxy(15,f'{((flank>=120)&valid).sum()} of {valid.sum()} interior samples on the longest divide descend ≥120 m on both sides in 120 m. Subcell crest width unresolved.')
    for i in range(len(cx)):
        if valid[i]:
            sites.append(dict(kind='divide',x_m=(cx[i]+.5-z.shape[1]/2)*60,
                      y_m=(cy[i]+.5-z.shape[0]/2)*60,z_m=peak[i],distance_m=60*(i+3),
                      minimum_drop_at_120m_m=flank[i]))


def mountains(z,sed,grad,dry,basins,proxy,sites):
    """60 m ground topography, dry exposure mask and independent relief samples."""
    crests(z,basins,proxy,sites)
    peaks=persistence(z)
    nclip=sum(q[-1] for q in peaks)
    majors=[q for q in peaks if not q[-1] and q[3]>=150 and z.flat[q[0]]>300]
    p=[z.flat[q[0]] for q in majors]
    cols=[z.flat[q[1]] for q in majors if q[1] is not None]
    highrelief=0
    opposed=0
    for i,j,parent,prom,clip in majors:
        y,x=np.unravel_index(i,z.shape)
        v=z[y,x]
        win=z[max(0,y-5):y+6,max(0,x-5):x+6]
        highrelief+=int(win.shape==(11,11) and dry[y,x] and sed[y,x]<.1 and v-win.min()>=250)
        site=dict(kind='summit',x_m=(x+.5-z.shape[1]/2)*60,y_m=(y+.5-z.shape[0]/2)*60,z_m=v,
                  prominence_m=prom,sediment_m=sed[y,x])
        if j is not None:
            a,b=np.unravel_index(j,z.shape)
            phi=np.arange(8)*np.pi/8
            dx,dy=5*np.cos(phi),5*np.sin(phi)
            lower=np.minimum(*[z[a,b]-sample(z,b+s*dx,a+s*dy) for s in [-1,1]])
            opposed+=int((lower>=60).any())
            site.update(saddle_x_m=(b+.5-z.shape[1]/2)*60,saddle_y_m=(a+.5-z.shape[0]/2)*60,
                        saddle_z_m=z[a,b],opposed_descent_60m=int((lower>=60).any()),
                        higher_component_summit_z_m=z.flat[parent])
        sites.append(site)
    proxy(3,f'{len(cols)} subordinate summits over 300 m with ≥150 m prominence. Linking col p10/50/90 {stats(cols)} m. Merge-tree groups need valley inspection.')
    proxy(4,f'60 m, eight neighbors, sea base. {len(p)} summits above 300 m with ≥150 m prominence. Height p10/50/90 {stats(p)} m. {nclip} edge-censored maxima excluded. Equal heights use row-major order.')
    if p:proxy(13,f'{highrelief}/{len(p)} such summits are dry with <10 cm sediment and ≥250 m local relief in 11×11 cells. Fracture and crest detail unresolved.')
    if cols:proxy(16,f'{opposed}/{len(cols)} summit merges with opposing 60 m descents at 300 m radius. Crossing into distinct valleys needs inspection.')
    if majors:
        seeds=np.zeros(z.shape,bool)
        seeds.flat[[row[0] for row in majors]]=True
        d,ix=nd.distance_transform_edt(~seeds,sampling=60,return_indices=True)
        relief=z[tuple(ix)]-z
        shoulder=dry&(z>300)&(grad<15)&(d<=600)&(relief>=60)&(relief<=240)
        n,m,a=patch_stats(shoulder)
        proxy(17,f'{a:.3f} km² of dry upland >300 m sloping <15° within 600 m of and 60–240 m below nearest prominent summit. Largest patch {m:.3f} km². Continuity unverified.')
    # Radial enclosure from the ground, independent of the peak ice signal.
    # A single circle cannot demonstrate a closed basin or a glacial origin.
    y,x=np.nonzero(dry&(grad<20)&(z>0))
    if not len(y):return
    counts=np.zeros(len(x),int)
    complete=np.ones(len(x),bool)
    walls=[]
    for phi in np.arange(16)*np.pi/8:
        height=sample(z,x+12*np.cos(phi),y+12*np.sin(phi))
        counts+=height-z[y,x]>=100
        walls.append(height-z[y,x]>=250)
        complete &=np.isfinite(height)
    enclosed=np.zeros(z.shape,bool)
    enclosed[y,x]=complete&(counts>=12)
    n,m,a=patch_stats(enclosed)
    proxy(18,f'{n} connected dry candidate hollows with slope <20° and ≥100 m rise at ≥12/16 bearings 720 m away. Largest patch {m:.3f} km². Outlets untested.')
    # Nine consecutive bearings span a semicircle. An open side must remain.
    walls=np.array(walls)
    half=nd.minimum_filter1d(walls.astype('u1'),9,axis=0,mode='wrap').any(axis=0)
    bowls=np.zeros_like(enclosed)
    bowls[y,x]=half&complete&(z[y,x]>500)&(counts<16)
    regions,_=nd.label(bowls,EIGHT)
    areas=np.bincount(regions.ravel())[1:]*.0036
    proxy(37,f'{(areas>.1).sum()} dry patches over 0.1 km² above 500 m with ≥250 m rise over a sampled semicircle at 720 m and some rise <100 m opposite or aside. Headwall continuity unverified.')
    n,m,a=patch_stats(enclosed&(grad<5)&(sed>1))
    proxy(36,f'{a:.3f} km² in {n} dry patches under 5° with >1 m sediment and 12/16 raised bearings at 720 m. Largest {m:.3f} km². Basin fill and drainage history unverified.')


def basins(receivers,sea,area):
    """Terminal land node per ocean-going watershed, excluding local sinks."""
    idx=np.arange(len(sea))
    r=np.where(sea|sea[receivers],idx,receivers)
    for _ in range(len(r).bit_length()+1):
        nxt=r[r]
        if np.array_equal(nxt,r):break
        r=nxt
    if not np.array_equal(r, np.where(sea|sea[receivers],idx,receivers)[r]):
        raise ValueError('cycle in drainage graph')
    outlets=(~sea)&sea[receivers]&(area>=1e6)
    return np.where(outlets[r],r+1,0),np.flatnonzero(outlets)


def first_cross(rise,height,dx=20.):
    """Full transect from centre outward on one bank. Censor missing edges."""
    above=rise>=height
    i=np.argmax(above,axis=1)
    j=np.arange(len(rise))
    v,u=rise[j,i],rise[j,np.maximum(i-1,0)]
    result=np.full(len(i),np.nan)
    good=(i>0)&(v>u)
    result[good]=(i[good]-1+(height-u[good])/(v[good]-u[good]))*dx
    return result


def longest_run(good):
    edges=np.diff(np.r_[False,good,False].astype(int))
    a,b=np.flatnonzero(edges==1),np.flatnonzero(edges==-1)
    if not len(a):return slice(0,0)
    i=np.argmax(b-a)
    return slice(a[i],b[i])


def valleys(I,z,river,ar,outlets,grid,ice,proxy,sites):
    """Main stem of each >=1 km² basin. No upstream extrapolation across gaps."""
    M,L=I.mesh,I.last
    r=L['rec']
    sel=np.flatnonzero((L['ocean']==0)&(r!=np.arange(len(r))))
    up=np.full(M.N,-1,dtype=int)
    if not len(sel):return
    order=np.lexsort((-sel,ar[sel],r[sel]))
    donors=sel[order]
    end=np.r_[np.diff(r[donors])!=0,True]
    up[r[donors[end]]]=donors[end]
    # Collect independent receiving basins but correlated transects within them.
    # Distances ascend along the channel. Offsets sampled on the left and right
    # as seen upstream. Results describe partial, not whole, catchment coverage.
    samples=[]
    segments=[]
    center=float(__import__('world').C)
    s_idx=0
    for outlet in outlets:
        path=[]
        i=outlet
        while i>=0:
            path.append(i)
            i=up[i]
        path=np.asarray(path)
        length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(M.xy[path],axis=0),axis=1))]
        runs=np.diff(np.r_[False,river[path],False].astype(int))
        for start,stop in zip(np.flatnonzero(runs==1),np.flatnonzero(runs==-1)):
            dist=length[start:stop]
            if len(dist)<2 or dist[-1]-dist[0]<360:continue
            d=np.arange(dist[0]+180,dist[-1]-180+1e-8,120)
            orig=M.xy[path[start:stop]]-center
            def interp(t):return np.column_stack([np.interp(t,dist,v) for v in orig.T])
            x0,xy,x1=interp(d-180),interp(d),interp(d+180)
            samples.append(np.column_stack((x0,xy,x1,d,np.full(len(d),outlet),np.full(len(d),len(segments)))))
            segments.append(slice(s_idx,s_idx+len(d)))
            s_idx+=len(d)
    if not samples:return
    records=np.vstack(samples)
    x0,y0,x,y,x1,y1,distance,oid,seg=records.T
    vx,vy=x1-x0,y1-y0
    span=np.hypot(vx,vy)
    nx,ny=-vy/np.maximum(span,1),vx/np.maximum(span,1)
    gx,gy=x/20.+(z.shape[1]-1)/2,y/20.+(z.shape[0]-1)/2
    center_z=sample(z,gx,gy)
    along=(x-x0)*(x1-x)+(y-y0)*(y1-y)
    cross=(x-x0)*(y1-y)-(y-y0)*(x1-x)
    turn=np.rad2deg(np.arctan2(cross,along))
    offsets=np.arange(37)
    left,right=[sample(z,gx[:,None]+j*nx[:,None]*offsets,gy[:,None]+j*ny[:,None]*offsets)
                -center_z[:,None] for j in [1,-1]]
    valid=(span>=120)&np.isfinite(left).all(1)&np.isfinite(right).all(1)
    if not valid.any():return
    lo=np.minimum(np.min(left[:,:7],1),np.min(right[:,:7],1))
    rise=np.minimum(np.max(left[:,:19],1),np.max(right[:,:19],1))
    l100,r100=first_cross(left,100),first_cross(right,100)
    l30,r30=first_cross(left,30),first_cross(right,30)
    w100=l100+r100
    w30=l30+r30
    width_ok=valid&np.isfinite(w100)&np.isfinite(w30)
    ratio=w30/w100
    mid=(l100-r100)/2
    hist=sample(ice,gx,gy) if ice is not None else np.full(len(gx),np.nan)
    basincount=np.unique(oid[valid]).size
    proxy(44,f'{valid.sum()} main-stem transects in {basincount} basins. Bed at routed centre >5 m above minimum within ±120 m on {(valid&(lo < -5)).sum()}. Centre excess p10/50/90 {stats(-lo[valid],1)} m. 20 m raster and interpolation error apply.')
    if width_ok.any():
        def width(mask):
            sel=width_ok&mask
            return f'n={sel.sum()}, W100 {stats(w100[sel])} m, W30/W100 {stats(ratio[sel],2)}'
        proxy(30,'Paired bank crossings at 30/100 m above bed. All '+width(width_ok)+'. Narrowing alone cannot establish a V profile or river origin.')
        if ice is not None:
            proxy(29,'Peak ice >100 m '+width(hist>100)+'. Peak ≤5 m '+width(hist<=5)+'. Width p10/50/90. U shape and carving history unverified.')
    # Relative erodibility is the saved model coefficient, not a laboratory
    # rock strength. The higher the value, the easier to erode in this scheme.
    kin=kout=np.full(len(gx),np.nan)
    if 'K' in L:
        K=grid(L['K'])
        kin,kout=[sample(K,gx+j*np.sign(turn)*nx*5,gy+j*np.sign(turn)*ny*5) for j in [1,-1]]
        bends=valid&(np.abs(turn)>20)&np.isfinite(kin+kout)
        if bends.any():
            proxy(45,f"{bends.sum()} main-stem turns >20° on 180 m arms. Saved erodibility 100 m inside versus outside p10/50/90 {stats(kin[bends],2)} vs {stats(kout[bends],2)}. Causality and actual exposure unverified.")
    # Include adjacent-site changes only within a continuous reach.
    gorge=valid&(rise>=150)
    current=slice(0,0)
    shifts=[]
    alternations=0
    pairs=0
    for segslice in segments:
        a=longest_run(gorge[segslice])
        if a.stop-a.start>current.stop-current.start:
            current=slice(a.start+segslice.start,a.stop+segslice.start)
        good=width_ok[segslice]
        mask=good[1:]&good[:-1]
        shifts.extend(abs(np.diff(w100[segslice]))[mask])
        bend=mid[segslice]
        offset=mask&(np.minimum(abs(bend[1:]),abs(bend[:-1]))>60)
        pairs+=offset.sum()
        alternations+=(offset&(bend[1:]*bend[:-1]<0)).sum()
    n=current.stop-current.start
    text=f'{gorge.sum()}/{valid.sum()} stations rise ≥150 m on both sides within 360 m.'
    if n>=2:
        chord=np.hypot(x[current][-1]-x[current][0],y[current][-1]-y[current][0])
        text+=f' Longest sampled run {(n-1)*120} m along route, chord {chord:.0f} m, {np.sum(abs(turn[current])>20)} stations turning >20°.'
    proxy(31,text+' No continuous-wall claim.')
    if len(shifts):
        proxy(34,f'Absolute changes in width 100 m above bed, {len(shifts)} adjacent pairs 120 m apart. p10/50/90 {stats(shifts)} m. Floor margins unresolved.')
    if pairs:
        proxy(35,f'{alternations} sign reversals in {pairs} pairs 120 m apart with opposing-wall midpoint >60 m off channel on both sections at +100 m. Spur geometry unverified.')
    for i in np.flatnonzero(valid):
        row=dict(kind='river',x_m=x[i],y_m=y[i],z_m=center_z[i],distance_m=distance[i],
                 outlet_node=int(oid[i]),segment=int(seg[i]),turn_degrees=turn[i],normal_x=nx[i],normal_y=ny[i],
                 peak_ice_m=hist[i],left30_m=l30[i],right30_m=r30[i],left100_m=l100[i],right100_m=r100[i],
                 min_wall_rise_by_360m_m=rise[i],above_low_m=-lo[i],K_inside=kin[i],K_outside=kout[i])
        for side,profile in [('left',left),('right',right)]:
            for j in [3,6,12,18,24,30,36]:
                row[side+f'_rise_at_{j*20}m']=profile[i,j]
        sites.append(row)


def cliffs(z,exposed,proxy,sites):
    """Separate broad component relief from uninterrupted downslope drops.

    Follow straight rays down the raster in all eight directions. Each segment
    must exceed 50 degrees with both endpoints in the steep dry exposure mask.
    Adjacent parallel rays give a conservative sampled width for the tallest
    such run. Avoid joining independent headwalls across broad relief patches.
    """
    h,w=z.shape
    y,x=np.nonzero(exposed)
    if not len(x):return
    best,span,head=0.,0.,None
    for sy,sx in [(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)]:
        step=20*np.hypot(sy,sx)
        cut=step*np.tan(np.deg2rad(50.))
        gain=np.zeros(len(y))
        i=np.arange(len(y))
        count=0
        while i.size:
            a,b=y[i]+count*sy,x[i]+count*sx
            c,d=a+sy,b+sx
            valid=(c>=0)&(d>=0)&(c<h)&(d<w)
            i=i[valid]
            a,b,c,d=a[valid],b[valid],c[valid],d[valid]
            next_ok=exposed[c,d]&((z[a,b]-z[c,d])>cut)
            i=i[next_ok]
            gain[i]=z[y[i],x[i]]-z[c[next_ok],d[next_ok]]
            count+=1
        j=gain.argmax()
        if gain[j]>best:
            best=gain[j]
            a,b=y[j],x[j]
            p=(gain>100)&(np.abs(z[y,x]-z[a,b])<=40)
            starts=set((y[p]*w+x[p]).tolist())
            span=0.
            if best>100:
                for sign in (-1,1):
                    ya,xb=a+sign*sx,b-sign*sy
                    while 0<=ya<h and 0<=xb<w and ya*w+xb in starts:
                        span+=step
                        ya,xb=ya+sign*sx,xb-sign*sy
            head=dict(kind='steep face',x_m=(b+.5-w/2)*20,y_m=(a+.5-h/2)*20,
                      z_m=z[a,b],down_dx=sx,down_dy=sy,ray_drop_m=best,parallel_span_m=span)
    if head is not None:sites.append(head)
    width=f'Span of adjoining parallel >100 m rays with start levels within 40 m of tallest {span:.1f} m.' if best>100 else 'No sampled width above 100 m.'
    proxy(20,f'Largest eight-direction straight drop with every segment >50°, both endpoints dry and sediment <10 cm, {best:.1f} m. '+width)
    proxy(38,f'Maximum uninterrupted drop on the same exposed-ray screen {best:.1f} m. Orientation and raster spacing limit this measurement.')
