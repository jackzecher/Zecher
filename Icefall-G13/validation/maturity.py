"""Read-only connected lowland, habitat and shoreline diagnostics.

From G13 run python -B validation/maturity.py release/*/stage6.npz
Evidence in evidence/maturity/SEED-STAGE. No terrain changes or pass grades.
"""
import os
for k in ('NUMBA_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import csv,sys,json,types
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from measure import Field,_accumulate
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
import world,kinds,habitat,inventory
E=np.ones((3,3),bool)


def function_copy(fn,**overrides):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,**overrides),fn.__name__,
                              fn.__defaults__,fn.__closure__)


def potential(I):
    # Keep the real observer, including the shore and water exclusions. Capture
    # its independent keyword fields locally, without touching production globals.
    kw={}
    def collect(**fields):
        kw.update(fields)
        return habitat.succession(**fields)
    observer=function_copy(kinds.kinds,habitat=types.SimpleNamespace(succession=collect))
    base=observer(I,with_habitat=True)[3]['grass']
    return base,kw


def sensitivity(kw):
    # Counterfactuals only in the last potential-cover calculation. Absolute
    # deviations in process coefficients are unspecified and are not posteriors.
    for name in ['woody_recruitment','woody_loss','effective_depth','flood_duty']:
        for factor in (.75,1.25):
            f=habitat.succession
            if name.startswith('woody'):
                def closure(rate,turnover,age):
                    return habitat.closure(rate*factor if name=='woody_recruitment' else rate,
                         turnover*factor if name=='woody_loss' else turnover,age)
                e=function_copy(f,closure=closure)(**kw)
            else:
                key='depth' if name=='effective_depth' else 'floodfreq'
                e=f(**dict(kw,**{key:kw[key]*factor}))
            yield name+' x'+str(factor),e['grass']
            del e


def xy(mask,p):
    row,col=np.nonzero(mask)
    return np.column_stack(((col+.5-mask.shape[1]/2)*p,(mask.shape[0]/2-row-.5)*p))


def ocean(z):
    below=z<=0
    edge=below.copy()
    edge[1:-1,1:-1]=False
    return nd.binary_propagation(edge,structure=E,mask=below)


def share(n,d):
    return float(n/d) if d else None


def patch(mask,p=60):
    a=(p/1000.)**2
    label,n=nd.label(mask,E)
    sizes=np.bincount(label.ravel())[1:]
    q=np.sort(sizes)[::-1]
    four=nd.label(mask)[0]
    q4=np.bincount(four.ravel())[1:]
    m=int(sizes.argmax()+1) if n else 0
    peak=sizes.max(initial=0)
    site={}
    if m:
        radius=nd.distance_transform_edt(np.pad(label==m,1))[1:-1,1:-1]
        r,c=np.unravel_index(radius.argmax(),radius.shape)
        site=dict(interior_point_E_m=(c+.5-mask.shape[1]/2)*p,
                  interior_point_N_m=(mask.shape[0]/2-r-.5)*p,
                  centre_to_nearest_outside_cell_m=float(radius[r,c]*p))
    return dict(km2=float(mask.sum()*a),patches=int(n),largest_km2=float(peak*a),
                largest_share=share(peak,mask.sum()),top_three_km2=float(q[:3].sum()*a),
                largest_four_neighbor_km2=float(q4.max(initial=0)*a),
                area_weighted_patch_km2=share(a*np.sum(sizes**2),mask.sum()),
                largest_touches_edge=bool(n and ((label[[0,-1],:]==m).any() or (label[:,[0,-1]]==m).any())),**site)


def shoreline_file(path,I,sites):
    file=path.with_name(path.stem+'-hist.npz')
    if not file.exists():return dict(reason='No historical surfaces')
    with np.load(file,allow_pickle=False) as a:
        times=a['t']
        if times[-1]!=I.t:return dict(reason='Last history is not this snapshot')
        prior=np.flatnonzero((I.t-times>=2000)&(I.t-times<=12000))
        if not len(prior):return dict(reason='No historical surface 2–12 kyr earlier')
        sea=a['sea']
        # Exclude the first and last 8 cells in quantitative summaries only.
        # Connectivity is always tested on all 320 × 320 pixels.
        pick=prior[np.argmin(abs(sea[prior]-sea[-1]))]
        bed=a['bed'][:,::-1,:] # archive rows increase northward, observer rows southward
        shore0=ocean(bed[pick]-sea[pick])
        fixed=ocean(bed[pick]-sea[-1])
        now=bed[-1]-sea[-1]
        valid=np.zeros_like(shore0)
        valid[8:-8,8:-8]=True
        dry=(now>0)&(a['pond'][-1,::-1]<.05)&(a['ice'][-1,::-1]<=5)&valid
        old_edge=shore0&nd.binary_dilation(~shore0,E)&valid
        exposed=dry&shore0
        emerged=exposed&fixed
        out=dict(previous_year=int(times[pick]),previous_sea_m=float(sea[pick]),
                 present_sea_m=float(sea[-1]),old_shore_km2=float(old_edge.sum()*.0064),
                 earlier_ocean_now_dry=patch(exposed,80),also_under_final_datum=patch(emerged,80),
                 old_seafloor_already_above_final_datum_km2=float((exposed&(bed[pick]>sea[-1])).sum()*.0064))
        for name,mask in [('earlier_coast',old_edge),('emergent',emerged)]:
            out[name+'_fraction_near_mouth']=float((cKDTree(sites).query(xy(mask,80))[0]<=500).mean()) if len(sites) and mask.any() else None
        return out


def run(path):
    I=inventory.snapshot(path)
    M,F,L=I.mesh,I.f,I.last
    outdir=ROOT/'evidence'/'maturity'/(str(I.seed)+'-'+path.stem)
    outdir.mkdir(parents=True,exist_ok=True)
    base,kw=potential(I)
    sea=L['ocean']==1
    area,_,o=_accumulate(L['ord'],L['rec'],M.area,L['run'],sea)
    q=L['Q']/3.156e7
    mouth=(~sea)&sea[L['rec']]&(area>=1e6)&(q>.03)
    sites=M.xy[mouth]-world.C
    hist=shoreline_file(path,I,sites)
    field=Field(M.xy,M.tri,origin=7680.,n=1152,dx=20.)
    def blocks(a):return a.reshape(384,3,384,3).mean((1,3))
    def grid(v):return blocks(field(v))
    h=field(F['bed'])-world.sealevel(I.t)
    wet=field(np.where(L['mode']==1,0.,np.maximum(0.,L['w']-F['bed'])))
    sea20=field(sea)>.5
    def gentle(z,w,s,p):
        return (z>0)&(z<200)&(w<.05)&(s<=.5)&(np.hypot(*np.gradient(np.maximum(z,0),p))<np.tan(np.deg2rad(8)))
    low20=gentle(h,wet,sea20,20)
    low=gentle(blocks(h),blocks(wet),blocks(sea20),60)
    g20=field(base)
    gr=blocks(g20)
    grass=low&(gr>=.5)
    response=[]
    stable=grass.copy()
    possible=grass.copy()
    def experiment(name,g):
        mask=low&(g>=.5)
        response.append(dict(test=name,grass_eq_km2=float(g[low].sum()*.0036),
                intersection_over_union=share((grass&mask).sum(),(grass|mask).sum()),
                lost_km2=float((grass&~mask).sum()*.0036),gained_km2=float((mask&~grass).sum()*.0036),**patch(mask)))
        stable[:]&=mask
        possible[:]|=mask
    experiment('baseline',gr)
    for name,g in sensitivity(kw):
        experiment(name,grid(g))
    # Test flood-land connectivity on the native graph to avoid interpolation
    # of isolated deposits into sheets. A river may supply more than one patch.
    base_flood=(~sea)&(L['mode']==0)&(F['bed']>world.sealevel(I.t))&(F['overbank']>0)
    ch=(q>.05)&(L['mode']==0)&~sea
    rows=[]
    for days in [.1,1.,5.]:
        rows.extend(flood_graph(M,L,F,o,q,base_flood&(F['floodfreq']>=days/365.)&~ch,ch,days,base))
    flood_summary=[]
    for days in [.1,1.,5.]:
        a=[v for v in rows if v['days']==days]
        flood_summary.append(dict(days=days,patches=len(a),km2=sum(v['area_km2'] for v in a),
            largest_km2=max([v['area_km2'] for v in a],default=0.),
            with_river_neighbor_km2=sum(v['area_km2'] for v in a if v['river_contact_m']>0),
            outlet_count=len({v['outlet_node'] for v in a})))
    low_sides={}
    aquifer=grid(F['wtdepth'])
    days=grid(F['floodfreq'])*365
    rain=grid(I.rainN)
    for name,mask in [('table_30cm_or_less',aquifer<=.30),('deeper',aquifer>.30),
                      ('flood_day_or_more',days>=1),('less_than_day',days<1),
                      ('wetter_half',rain>=np.median(rain[low]) if low.any() else low),
                      ('drier_half',rain<np.median(rain[low]) if low.any() else low)]:
        local=low&mask
        low_sides[name]=dict(low_km2=float(local.sum()*.0036),mean_fraction=share(gr[local].sum(),local.sum()),
                             majority=patch(local&grass))
    out=dict(seed=int(I.seed),time_year=int(I.t),mesh_pitch_m=float(I.pitch),qualifying_outlets=len(sites),
         gentle_60=patch(low),gentle_60_no_thick_ice=patch(low&(grid(L['H'])<=5)),gentle_20=patch(low20,20),grass_60=patch(grass),grass_20=patch(low20&(g20>=.5),20),
         grass_all_scenarios=patch(stable),grass_any_scenario=patch(possible),cover_sensitivity=response,
         lowland_context=low_sides,flood_network=flood_summary,shoreline_history=hist,
         delta_status='UNVERIFIED. No tagged sediment provenance or pre-deposition coastline.')
    dump(outdir,out,rows)
    print(outdir,flush=True)


def flood_graph(M,L,F,outlet,q,mask,ch,days,cover):
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    cells=np.flatnonzero(mask)
    if not len(cells):return []
    start=M.p[cells]
    k=M.p[cells+1]-start
    src=np.repeat(np.arange(len(cells)),k)
    edge=np.repeat(start-np.r_[0,np.cumsum(k)[:-1]],k)+np.arange(len(src))
    nb=M.nb[edge]
    same=outlet[nb]==outlet[cells[src]]
    valid=mask[nb]&same
    graph=csr_matrix((np.ones(valid.sum(),dtype='u1'),(src[valid],np.searchsorted(cells,nb[valid]))),shape=(len(cells),len(cells)))
    n,labels=connected_components(graph,directed=False)
    a=M.area[cells]
    total=lambda x:np.bincount(labels,weights=a*x,minlength=n)
    area=total(1.)
    mean=lambda x:total(x[cells])/area
    x,y=mean(M.xy[:,0])-world.C,mean(M.xy[:,1])-world.C
    f=mean(F['floodfreq'])*365
    g=mean(cover)
    contact=ch[nb]&same
    length=np.bincount(labels[src[contact]],weights=M.fw[edge[contact]],minlength=n)
    term=np.full(n,-1,int)
    term[labels]=outlet[cells]
    return [dict(days=days,outlet_node=int(term[i]),outlet_m3s=q[term[i]],area_km2=area[i]/1e6,
           centroid_E_m=x[i],centroid_N_m=y[i],mean_days=f[i],mean_grass=g[i],
           river_contact_m=length[i]) for i in np.argsort(-area)]


def dump(root,out,rows):
    (root/'maturity.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    with open(root/'flood_patches.csv','w',newline='') as file:
        w=csv.DictWriter(file,fieldnames='days outlet_node outlet_m3s area_km2 centroid_E_m centroid_N_m mean_days mean_grass river_contact_m'.split())
        w.writeheader()
        w.writerows(rows)
    report(root,out)


def report(root,out):
    p=lambda x: f'{100*x:.1f}%' if x is not None else 'undefined'
    m=[f"# Mature terrain survey · {out['seed']}",'',
       f"Physical year {out['time_year']}, nominal mesh pitch {out['mesh_pitch_m']:.0f} m. This is a descriptive survey. All acceptance decisions remain open.",
       '', '## Lowlands and open cover','',
       'The central 23.04 km square is sampled at 20 m and block averaged to 60 m. Gentle ground lies between 0 and 200 m at less than 8°, excluding ocean and standing water 5 cm or deeper. Grass requires at least 50% modeled cover. The standard patch includes diagonal neighbours. The edge-only check exposes corner connections. The area-weighted mean is the expected patch area for a uniformly sampled eligible cell.',
       '', '| Mask | Total km² | Patches | Largest km² | Edge-only largest km² | Area-weighted mean km² |',
       '|---|---:|---:|---:|---:|---:|']
    for k in ('gentle_60','gentle_60_no_thick_ice','gentle_20','grass_60','grass_20','grass_all_scenarios','grass_any_scenario'):
        a=out[k]
        m.append(f"| {k.replace('_',' ')} | {a['km2']:.4f} | {a['patches']} | {a['largest_km2']:.4f} | {a['largest_four_neighbor_km2']:.4f} | {a['area_weighted_patch_km2']:.4f} |" if a['patches'] else f"| {k.replace('_',' ')} | 0 | 0 | 0 | 0 | undefined |")
    m+=['','The separate no-thick-ice row excludes cells averaging over 5 m of ice. A patch touching the survey boundary can extend beyond this window. The largest 60 m gentle patch '+('touches' if out['gentle_60']['largest_touches_edge'] else 'does not touch')+' that boundary.']
    m+=['','## Habitat sensitivity','',
        'Each experiment changes one ecological response while holding terrain, routing, ages and supplies fixed. Both shrub and tree recruitment or loss terms change together. Effective water depth means water table depth beneath the ground. The 25% perturbations probe sensitivity and have no probability weights. All/any scenarios use intersection/union with the baseline. An empty union makes overlap undefined.',
        '', '| 60 m scenario | Grass equivalent km² | Majority km² | Largest km² | Overlap / union with baseline |',
        '|---|---:|---:|---:|---:|']
    for a in out['cover_sensitivity']:
        m.append(f"| {a['test'].replace('_',' ')} | {a['grass_eq_km2']:.4f} | {a['km2']:.4f} | {a['largest_km2']:.4f} | {p(a['intersection_over_union'])} |")
    m+=['','## Geographic setting','',
        'Rows describe overlapping subsets of gentle land. The rain split uses the median over the same mask. Comparisons do not identify causes.',
        '', '| 60 m context | Gentle km² | Mean grass cover | Largest majority patch km² |',
        '|---|---:|---:|---:|']
    for name,a in out['lowland_context'].items():
        m.append(f"| {name.replace('_',' ')} | {a['low_km2']:.4f} | {p(a['mean_fraction'])} | {a['majority']['largest_km2']:.4f} |")
    m+=['','## Flood exposure networks','',
       'Native mesh patches require a shared land outlet, nonzero past overbank deposition and a minimum smoothed annual duty. Ocean, lakes, ice and channel nodes over 0.05 m³/s are excluded. Contact area counts the whole patch if any edge touches a channel in its own basin. Historical deposits may have eroded. Days of exposure do not count flood events.',
       '', '| Days per year at least | Patches | Outlets | Total km² | Largest km² | Touching a river km² |',
       '|---:|---:|---:|---:|---:|---:|']
    for a in out['flood_network']:
        m.append(f"| {a['days']} | {a['patches']} | {a['outlet_count']} | {a['km2']:.5f} | {a['largest_km2']:.5f} | {a['with_river_neighbor_km2']:.5f} |")
    a=out['shoreline_history']
    m+=['', '## Newly exposed shore and delta uncertainty','']
    if 'reason' in a:m.append(a['reason'])
    else:
        m+=[f"Among stored surfaces 2–12 kyr earlier, the closest sea level is {a['previous_sea_m']:.2f} m in year {a['previous_year']}. The current datum is {a['present_sea_m']:.2f} m. At 80 m, {a['earlier_ocean_now_dry']['km2']:.3f} km² previously open to the ocean is dry today. The old bed was already above the current datum on {a['old_seafloor_already_above_final_datum_km2']:.3f} km².",
            '',f"Requiring open ocean on the earlier bed at both datums leaves {a['also_under_final_datum']['km2']:.3f} km². Within 500 m of {out['qualifying_outlets']} current outlets draining ≥1 km² above 0.03 m³/s, the share is {p(a['emergent_fraction_near_mouth'])} of that area and {p(a['earlier_coast_fraction_near_mouth'])} of the earlier seaward shore strip.",
            '', 'Ocean connectivity includes diagonals in the archived 25.6 km square. The outer 640 m are excluded from summaries. The final mask excludes standing water ≥5 cm and ice >5 m. Archive boundaries can truncate connections. Uplift, waves, transport and erosion can all contribute to shoreline change.']
    m+=['',out['delta_status'],'']
    (root/'survey.md').write_text('\n'.join(m),encoding='utf-8')


if __name__=='__main__':
    if not sys.argv[1:]:raise SystemExit(__doc__)
    for s in sys.argv[1:]:run(Path(s))
