"""Independent archived-grid and triangular-state audits. Read only. Never import the generator.
See README.md for settings, caveats and original reference attributions.
"""
from pathlib import Path
import argparse,hashlib,csv,json
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from numba import njit
from reference.benchmark import evaluate as B
HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'evidence'/'validation'
YEAR=3.156e7
AREA20=.0004
AREA60=.0036

def save(path,x):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')

def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def check_reference():
    root=B.ROOT
    checked={}
    for line in (root/'B1.sha256').read_text().splitlines():
        expected,which=line.split()
        actual=digest(root/which)
        if actual!=expected:raise ValueError(f'B1 check failed for {which}')
        checked[which]=actual
    return checked

@njit
def _locate(xy,tri,origin,n,dx):
    """Test each cell centre against barycentric coordinates of candidate faces."""
    ij=np.full((n,n,3),-1,np.int32)
    ab=np.zeros((n,n,2),np.float64)
    for t in range(tri.shape[0]):
        a,b,c=tri[t]
        ax,ay=xy[a]
        bx,by=xy[b]
        cx,cy=xy[c]
        edge00=ax-cx
        edge01=bx-cx
        edge10=ay-cy
        edge11=by-cy
        det=edge00*edge11-edge01*edge10
        if det==0.:continue
        x0=max(0,int(np.ceil((min(ax,bx,cx)-origin)/dx-.5)))
        x1=min(n,int(np.floor((max(ax,bx,cx)-origin)/dx-.5))+1)
        y0=max(0,int(np.ceil((min(ay,by,cy)-origin)/dx-.5)))
        y1=min(n,int(np.floor((max(ay,by,cy)-origin)/dx-.5))+1)
        for y in range(y0,y1):
            row=n-1-y
            py=origin+dx*(y+.5)-cy
            for x in range(x0,x1):
                px=origin+dx*(x+.5)-cx
                u=(edge11*px-edge01*py)/det
                v=(edge00*py-edge10*px)/det
                if min(u,v,1.-u-v)>=-1e-9:
                    ij[row,x,0]=a
                    ij[row,x,1]=b
                    ij[row,x,2]=c
                    ab[row,x,0]=u
                    ab[row,x,1]=v
    return ij,ab

@njit
def _project(i,w,x):
    z=np.empty(i.shape[:2],np.float64)
    for r in range(z.shape[0]):
        for c in range(z.shape[1]):
            u,v=w[r,c]
            a,b,d=i[r,c]
            z[r,c]=u*x[a]+v*x[b]+(1-u-v)*x[d]
    return z

class Field:
    def __init__(self,xy,tri,origin=6400.,n=1280,dx=20.):
        if tri.min()<0 or tri.max()>=len(xy) or not np.isfinite(xy).all():raise ValueError('Invalid mesh')
        self.i,self.w=_locate(xy,tri,origin,n,dx)
        if (self.i<0).any():raise ValueError('Uncovered mesh cells')
        self.size=len(xy)
        # Independently verify registration in physical units with linear fields.
        expected=origin+(np.arange(n)+.5)*dx
        if max(abs(self(xy[:,0])-expected[None,:]).max(),abs(self(xy[:,1])-expected[::-1,None]).max())>1e-6:
            raise ValueError('Projection failed on affine fields')
    def __call__(self,x):
        if x.shape!=(self.size,):raise ValueError('Wrong shape for node field')
        return _project(self.i,self.w,np.ascontiguousarray(x,'f8'))

@njit
def _accumulate(order,rec,area,run,sea):
    """Each downstream edge must precede its donors. Attribute every supply to an outlet."""
    n=len(rec)
    done=np.zeros(n,np.uint8)
    mouth=np.full(n,-1,np.int64)
    drainage=np.zeros(n,np.float64)
    supply=np.zeros(n,np.float64)
    for i in order:
        r=rec[i]
        if done[i]:raise ValueError('Duplicate node')
        if not sea[i]:
            if r==i or not done[r]:raise ValueError('Broken path or routing cycle')
            mouth[i]=i if sea[r] else mouth[r]
            if mouth[i]<0:raise ValueError('No basin')
            drainage[i]=area[i]
            supply[i]=area[i]*run[i]
        done[i]=1
    for i in order[::-1]:
        r=rec[i]
        if not sea[i] and not sea[r]:
            drainage[r]+=drainage[i]
            supply[r]+=supply[i]
    return drainage,supply,mouth

def mesh_flow(a,xy,bed,sea,depth):
    rec=a['l_rec'].astype('i8')
    order=a['l_ord'].astype('i8')
    n=len(rec)
    if len(order)!=n or min(order.min(),rec.min())<0 or max(order.max(),rec.max())>=n:raise ValueError('Routing indices invalid')
    area=a['area']
    run=a['l_run']
    q=a['l_Q']
    mode=a['l_mode']
    drained,reconstructed,outlet=_accumulate(order,rec,area,run,sea)
    fresh=~sea
    m=fresh&sea[rec]
    annual=np.bincount(outlet[fresh],weights=run[fresh]*area[fresh],minlength=n)
    counted=float(q[m].sum())
    residual=annual[m]-q[m]
    valid=annual[m]>0
    mixed=(fresh&~sea[rec]&(mode==0)&(mode[rec]==0)&(q>0))
    hydro=a['l_w']
    down=hydro[rec]-hydro
    rise=bed[rec]-bed
    river=fresh&(q>.03*YEAR)&(drained>=1e6)
    seen=river&m
    bad=np.flatnonzero(mixed&(rise>1.e-7))
    stats=dict(nodes=n,area_km2=float(area.sum()/1e6),nonmarine_nodes=int(fresh.sum()),
       negative_source_nodes=int((run[fresh]<0).sum()),nonmarine_negative_Q=int((q[fresh]<0).sum()),
       unresolved_receivers=0,max_node_mismatch_m3s=float(np.abs(q[fresh]-reconstructed[fresh]).max(initial=0)/YEAR),
       basin_local_source_m3yr=float(annual.sum()),basin_ocean_delivery_m3yr=counted,
       basin_max_abs_error_m3yr=float(np.abs(residual).max(initial=0)),
       basin_max_relative_error_active=float(np.abs(residual[valid]/annual[m][valid]).max(initial=0)),
       zero_supply_outlets_with_flow=int((q[m][~valid]>0).sum()),positive_reaches=int((q[fresh]>0).sum()),
       flowing_surface_links=int(mixed.sum()),raw_uphill_over_1e_7m=len(bad),
       raw_uphill_over_5cm=int((mixed&(rise>.05)).sum()),raw_uphill_over_8cm=int((mixed&(rise>.08)).sum()),
       max_raw_uphill_m=float(rise[mixed].max(initial=0)),qualifying_outlets=int(seen.sum()),
       head_rise_over_1e_7m=int((fresh&(down>1.e-7)).sum()),
       max_head_rise_m=float(down[fresh].max(initial=0)),
       negative_stored_sediment=int((a['f_sed']<0).sum()),negative_groundwater=int((a['f_gw']<0).sum()),
       negative_overbank_total=int((a['f_overbank']<0).sum()),
       negative_ice=int((a['l_H']<0).sum()),
       fast_component_exceeds_total=int((fresh&(a['l_Qfast']>q+1.e-7)).sum()),
       peak_Q_m3s=float(q[fresh].max(initial=0)/YEAR),all_nonmarine_drained=True)
    # Nearest actual 1 km² river node. Do not invent a raster river receiver.
    active=np.flatnonzero(river)
    if active.size:
        dist,idx=cKDTree(xy[active]).query(xy)
        dz=bed-bed[active[idx]]
        stats['native_river_cells']=len(active)
    else:
        dist=dz=np.full(n,np.inf)
    # Surface nodes above visibility proxy, based on all instantaneous upstream contributions.
    mapped=(mode==0)&fresh&(q>=.02*YEAR)
    heads=mapped&(np.bincount(rec[mapped],minlength=n)==0)
    stats.update(mapped_heads=int(heads.sum()),head_max_m3s=float(q[heads].max(initial=0)/YEAR),
        mapped_head_area_min_km2=float(drained[heads].min()/1e6) if heads.any() else None,
        head_max_mismatch_m3s=float(np.abs(q[heads]-reconstructed[heads]).max(initial=0)/YEAR))
    # Separate re-emergence from a pond or ice field from a true runoff threshold.
    hide=fresh&(mode!=0)&(q>=.02*YEAR)
    hidden_upstream=np.bincount(rec[hide],weights=q[hide],minlength=n)
    renewed=heads&(hidden_upstream>0)
    stats.update(visible_proxy_below_pond_or_ice=int(renewed.sum()),
       head_max_excluding_pond_and_ice_m3s=float(q[heads&~renewed].max(initial=0)/YEAR),
       steepest_numeric_rise=[dict(node=int(i),xy=xy[i].tolist(),receiver=int(rec[i]),
           rise_m=float(rise[i]),water_rise_m=float(down[i]),Q_m3s=float(q[i]/YEAR))
           for i in bad[np.argsort(-rise[bad])[:10]]])
    # Retain all measured mouth coordinates for replay, saved in the simulation frame.
    stats['outlets']=[dict(node=int(i),xy=xy[i].tolist(),drained_km2=float(drained[i]/1e6),Q_m3s=float(q[i]/YEAR)) for i in np.flatnonzero(seen)]
    return stats,river,dist,dz,heads,seen

def record_plan(a,seed,xy,sea,bed,depth,gr,river,heads,mouths):
    """Select area and stratified witnesses before any picture is rendered."""
    area=a['area']
    q=a['l_Q']/YEAR
    sed=a['f_sed']
    mode=a['l_mode']
    f=~sea
    lo=(bed>=0)&(bed<=200)&(depth<.05)&(gr<8)&f
    classes={'high ridge':f&(bed>=600),'foothill':f&(bed>200)&(bed<600),
        'steep face':f&(gr>50),'lowland':lo,'open river':river&(mode==0),
        'flow threshold':heads,'basin mouth':mouths,'lake':f&(depth>=.05)&(mode!=1),
        'alluvium':lo&(sed>=4),'dry cliff':f&(sed<.15)&(gr>38),
        'low shore':f&(bed>=0)&(bed<10),'steep channel':river&(gr>20)}
    if 'f_overbank' in a:classes['alluvium']=lo&(a['f_overbank']>.01)
    rng=np.random.default_rng([seed,134017])
    used=np.zeros(len(xy),bool)
    origin=np.rint(((xy[f].min(0)+xy[f].max(0))/2-12800)/80)*80
    def draw(mask,tag):
        candidates=np.flatnonzero(mask&~used)
        if not len(candidates):return dict(tag=tag,node=None)
        p=area[candidates]
        i=int(rng.choice(candidates,p=p/p.sum()))
        used[i]=True
        return dict(tag=tag,node=i,xy=xy[i].tolist(),viewer_xy=(xy[i]-origin).tolist(),
            elevation_m=float(bed[i]),standing_depth_m=float(depth[i]),q_m3s=float(q[i]))
    random=[draw(f,'nonmarine area') for j in range(12)]
    strata=[draw(v,k) for k,v in classes.items()]
    extra=[draw(f,'area supplement to unavailable strata') for _ in range(sum(r['node'] is None for r in strata))]
    return dict(viewer_origin=origin.tolist(),random=random,strata=strata,supplements=extra)

def process_ledgers(led):
    out=dict(steps=len(led),last_t=float(led[-1,0]),
        first_t=float(led[0,0]-led[0,2]),
        solid_relative_recorded_max=float(abs(led[:,6]).max()),max_step_uphill_fraction=float(led[:,20].max()),
        steps_above_one_percent_uphill=int((led[:,20]>.01).sum()),
        peak_step_uphill_t=float(led[led[:,20].argmax(),0]),
        last_step_uphill_fraction=float(led[-1,20]),
        max_ice_residual_fraction=float(abs(led[:,21]).max()),
        largest_ice_km2=float(led[:,18].max()),peak_ice_m=float(led[:,17].max()))
    if led.shape[1]>=46:
        w=led[:,23:32];f=led[:,32:38];m=led[:,38:46]
        src=w[:,0]+w[:,5];sink=w[:,1]+w[:,2];stored=w[:,3]+w[:,4]
        scale=np.maximum.reduce([src,sink,np.abs(stored),np.ones(len(w))])
        # Additional strict account excludes unsupported ice imports, retaining the internal ledger too.
        native_scale=np.maximum.reduce([w[:,0],sink,np.abs(stored),np.ones(len(w))])
        out.update(water_relative_max=float((abs(src-sink-stored)/scale).max()),
            atmospheric_only_relative_max=float((abs(w[:,0]-sink-stored)/native_scale).max()),
            max_implied_ice_source_abs_m3=float(abs(w[:,5]).max()),
            implied_advected_ice_m3=float(w[:,5].sum()),groundwater_lost_at_ocean_m3=float(w[:,7].sum()),
            overbank_all_time_m3=float(f[:,0].sum()),mouth_in_m3=float(m[:,3].sum()),
            mouth_deposited_m3=float(m[:,1:3].sum()),mouth_export_m3=float(m[:,0].sum()),
            isolated_mouth_m3=float(m[:,4].sum()),
            isolated_share_of_mouth_in=float(m[:,4].sum()/max(1.,m[:,3].sum())),
            mouth_relative_max=float((np.abs(m[:,3]-m[:,1]-m[:,2]-m[:,0])/np.maximum(m[:,3],1.)).max()))
    # The native solid residual above uses the engine's sum of source + export;
    # this independent version uses the larger throughput, as required by M04.
    iv=led[:,3];ev=led[:,4];storage=iv-ev+led[:,5]
    scale=np.maximum.reduce([np.abs(iv),np.abs(ev),np.abs(storage)])
    ratio=abs(led[:,5])/np.maximum(scale,1e-30)
    out['solid_relative_max']=float(ratio.max())
    out['unscaled_numerical_floor_m3']=None
    return out

def avg(a):
    return a[64:-64,64:-64].reshape(384,3,384,3).mean(axis=(1,3))
def largest(a,diagonal=False):
    lb,n=ndi.label(a,B.FULL8 if diagonal else None)
    return np.sort(np.bincount(lb.ravel())[1:])[::-1]

def evaluate(bed,depth,lake,zsurf,sea,ref):
    # Match the Gen12 published whole-island diagnostic on the full 25.6 km, 20 m grid.
    dry=(bed>0)&(depth<.05)
    gentle=dry&(bed<200)&(B.angles(np.maximum(bed,0.),20)<8)
    a=largest(lake)*AREA20
    m20=dict(land_km2=float(dry.sum()*AREA20),lowland_km2=float(gentle.sum()*AREA20),
        lowland_largest_km2=float(largest(gentle,True).max(initial=0)*AREA20),
        above_600_km2=float((dry&(bed>600)).sum()*AREA20),above_800_km2=float((dry&(bed>800)).sum()*AREA20),
        lake_over_1ha=int((a>.01).sum()),lake_max_km2=float(a.max(initial=0)))
    z=avg(zsurf)
    mask=lake[65:-64:3,65:-64:3]
    dry60=(z>0)&~mask
    sl=B.angles(np.maximum(z,0.),60)
    low=dry60&(z<200)&(sl<8)
    table=dict(positive_km2=float((z>0).sum()*AREA60),summit_m=float(z.max()),
        lowland_percent=float(100*low.sum()/max(1,dry60.sum())),
        steep_percent=float(100*((sl>=25)&dry60).sum()/max(1,dry60.sum())),
        largest_patch_km2=float(largest(low).max(initial=0)*AREA60))
    macro,sec,jun=B.macro(z)
    screens={}
    for name,value in macro['metrics'].items():
        lim=ref['limits'][name]
        screens[name]=dict(value=value,benchmark=lim['median'],ratio=value/lim['median'] if value is not None else None,
           lo=lim['lo'],hi=lim['hi'],verdict=B.verdict(value,lim['lo'],lim['hi']))
    raw=avg(bed)
    standing=avg(depth)
    marine=avg(sea)>.5 if sea is not None else B.open_ocean(raw)
    mixed=B.inventory(dict(z=raw,dx=60,sea=marine,water=standing))
    conservative=B.inventory(dict(z=raw,dx=60,sea=marine|B.open_ocean(raw),water=(avg(depth>=.05)>0).astype(float)))
    open_mask=B.open_ocean(raw)
    out=dict(table60=table,grid20=m20,macro=macro,screens=screens,mixed=mixed,
        dry_mask_disagreement_cells=int((marine!=open_mask).sum()) if sea is not None else None,
        stricter_mask=conservative,elevation_sha256=B.evidence(z),
        macro_passes=sum(x['verdict']=='PASS' for x in screens.values()))
    return out,dict(z=z,bed=raw,water=standing,sea=marine,dx=60.),sec,jun,gentle

def archive(path,ref):
    with np.load(path,allow_pickle=False) as a:
        bed=a['height'].astype(float)
        level=a['water'].astype(float)
        lake=np.isfinite(level)
        surf=np.where(lake,level,bed)
        out,grids,sec,jun,lo=evaluate(bed,np.maximum(0,surf-bed),lake,surf,None,ref)
    out['source']='Archived Gen12 raster, 20 m. Standing water absent below storage cutoff. Mixed screen approximate.'
    out['file_sha256']=digest(path)
    return out,grids,sec,jun

def native(path,seed,ref):
    with np.load(path,allow_pickle=False) as a:
        if int(a['seed'])!=seed or float(a['t'])!=0:raise ValueError('Expected present-day complete release for specified seed')
        xy=a['xy'];b=a['f_bed'];sea=a['l_ocean']==1;mode=a['l_mode'];w=a['l_w']
        for name in a.files:
            field=a[name]
            if field.dtype.kind=='f' and not np.isfinite(field).all():
                raise ValueError(f'Nonfinite field {name}')
        del field
        lake=(~sea)&(mode==2)
        depth=np.where((~sea)&(mode!=1),np.maximum(0.,w-b),0.)
        project=Field(xy,a['tri'])
        bed=project(b)
        wet=project(lake)>.5
        standing=project(depth)
        surface=np.where(wet,project(np.where(lake,w,b)),bed)
        out,grids,sec,jun,gentle=evaluate(bed,standing,wet,surface,project(sea),ref)
        out.update(source='Gen13 raw triangle state before viewer pond filtering',file_sha256=digest(path),
            seed=seed,pitch_m=float(a['pitch']),land_nodes_outside_b1=int((~sea&np.any((xy<7680)|(xy>30720),axis=1)).sum()),
            land_nodes_outside_25km=int((~sea&np.any((xy<6400)|(xy>32000),axis=1)).sum()),
            final_routed_uphill_flow_fraction=float(a['reversed_routed']),
            ledgers=process_ledgers(a['led']),net_regrid_m3=float(a['remesh_dv'][:,1].sum()) if a['remesh_dv'].size else None)
        full={}
        for key in ('overbank','floodfreq','wtdepth','drought','peakice','sed','dune'):
            if 'f_'+key in a:
                x=a['f_'+key]
                y=project(x)
                sample=y[gentle]
                full[key]=dict(min=float(x.min()),max=float(x.max()),
                        lowland_p10_50_90=np.percentile(sample,[10,50,90]).tolist() if sample.size else None)
                if key=='overbank':
                    full[key]['lowland_cumulative_over_1cm_km2']=float((gentle&(y>.01)).sum()*AREA20)
                    full[key]['lowland_cumulative_over_1m_km2']=float((gentle&(y>1)).sum()*AREA20)
                if key=='floodfreq':full[key]['lowland_positive_floodfreq_km2']=float((gentle&(y>0)).sum()*AREA20)
                if key=='dune':
                    full[key]['exceeds_sediment_nodes']=int((x>a['f_sed']+1e-7).sum())
                    full[key]['dune_under_sea_nodes']=int(((x>1e-7)&sea).sum())
        out['state']=full
        out['flow'],river,dist,dz,heads,mouths=mesh_flow(a,xy,b,sea,depth)
        # Descriptive bench indicator on native simulation nodes. No raster receivers invented.
        source=np.repeat(np.arange(len(b)),np.diff(a['p']))
        grade=np.abs(b[a['nb']]-b[source])/a['L']
        theta=np.degrees(np.arctan(np.bincount(source,grade,len(b))/np.diff(a['p'])))
        bench=(~sea)&(~river)&(depth<.05)&(theta<3)&(b<200)&(dist<=300)&(dz>=0)&(dz<=5)
        out['native_bench_proxy_km2']=float(a['area'][bench].sum()/1e6)
        out['inspection']=record_plan(a,seed,xy,sea,b,depth,theta,river,heads,mouths)
    return out,grids,sec,jun
def history(path):
    with np.load(path,allow_pickle=False) as h:
        t=h['t'];b=h['bed'];ice=h['ice'];sea=h['sea'];pond=h['pond']
        if len(t)==0 or np.any(np.diff(t)<=0) or b.shape[1:]!=(320,320):
            raise ValueError('Missing or non-monotonic history')
        rows=[]
        for i,time in enumerate(t):
            m=(b[i]>sea[i])&(pond[i]<.05)
            rows.append(dict(time=int(time),sea_m=float(sea[i]),
                 land_approx_km2=float(m.sum()*.0064),max_z_m=float(b[i].max()),
                 ice_km2=float((ice[i]>5).sum()*.0064),standing_positive_km2=float(((pond[i]>=.05)&(b[i]>sea[i])).sum()*.0064)))
        return rows

def collect(seeds,out,archive_dir,runs):
    verified=check_reference()
    ref,_=B.load_reference()
    save(out/'reference-summary.json',dict(verified=verified,limits=ref['limits'],LINZ=ref['LINZ']))
    for seed in seeds:
        if archive_dir:
            path=archive_dir/f'gen12-{seed}.npz'
            outp=out/'g12'
            report,grids,sections,junctions=archive(path,ref)
        else:
            path=runs/str(seed)/'stage6.npz'
            outp=out
            report,grids,sections,junctions=native(path,seed,ref)
            timing=path.with_name('timing.json')
            if timing.is_file():
                data=json.loads(timing.read_text())
                reports=data.get('stages',[])
                report['timing']=dict(profile=data.get('profile'),measured_stages=len(reports),
                    stage_seconds=np.diff([0.]+[r['wall_s'] for r in reports]).tolist(),
                    generation_wall_s=reports[-1]['wall_s'] if reports else None,
                    generation_cpu_s=reports[-1]['cpu_s'] if reports else None)
            coast=path.with_name('littoral.csv')
            if coast.is_file():
                rows=np.loadtxt(coast,delimiter=',',skiprows=1,ndmin=2)
                if rows.shape[1]!=9 or not np.isfinite(rows).all():raise ValueError('Bad shore ledger')
                report['littoral']=dict(rows=len(rows),steps_recorded=report['ledgers']['steps'],
                    date_mismatches=int((np.diff(rows[:,0])<=0).sum()),first_t=float(rows[0,0]),last_t=float(rows[-1,0]),
                    peak_true_residual_m=float(rows[:,4].max()),
                    max_normalized_residual=float((rows[:,4]/rows[:,5]).max()),
                    excess_residual=int((rows[:,4]>=rows[:,5]).sum()),capped=int(rows[:,6].sum()),
                    peak_iterations=int(rows[:,8].max()),median_iterations=float(np.median(rows[:,8])),
                    asymmetric_ties_repaired=int(rows[:,3].sum()),odd_directed_counts=int(((rows[:,2]%2)>0).sum()))
            hist=path.with_name('stage6-hist.npz')
            if hist.is_file():
                rows=history(hist)
                # Resume files may include a suffix only. Keep the latest for overlapping dates.
                for j in range(5,0,-1):
                    older=path.with_name(f'stage{j}-hist.npz')
                    if rows[0]['time']<=report['ledgers']['first_t']+5e5:break
                    if older.is_file():rows=[r for r in history(older) if r['time']<rows[0]['time']]+rows
                report['history_80m']=rows
        save(outp/f'{seed}-audit.json',report)
        np.savez_compressed(outp/f'{seed}-profiles.npz',sections=sections,junctions=junctions)
        np.savez_compressed(outp/f'{seed}-grid.npz',**grids)
        print(f"{seed} macro {report['macro_passes']}/5, mixed {report['mixed']['gentle_screen']} {report['mixed']['steep_screen']}",flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seeds',nargs='+',type=int,default=[281115,321492])
    p.add_argument('--runs',type=Path,default=HERE.parent/'release')
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--archive',type=Path,help='Optional Gen12 data directory for independent replay')
    args=p.parse_args()
    collect(args.seeds,args.out,args.archive,args.runs)
