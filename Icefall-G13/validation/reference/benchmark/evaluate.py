"""Independent diagnostic screens. No dependencies on generator code or hidden state."""
from pathlib import Path
import argparse,csv,json,hashlib,math,sys
import numpy as np
from scipy import ndimage as ndi

ROOT=Path(__file__).resolve().parent
BANDS=((8,20),(20,35),(35,50),(50,70))
SCALES=(2,10)
MARGINS={'median_slope_deg':.25,'p90_slope_deg':.20,'median_range_33_m':.30,
         'p90_abs_G120_m':.35,'median_D8_grade':.40}
FULL8=np.ones((3,3),dtype=bool)
def count(mask): return int(np.count_nonzero(mask))
def pct(values,p=50): return float(np.percentile(values,p)) if len(values) else None
def verdict(value,low,high):
    if value is None or not math.isfinite(value): return 'UNVERIFIED'
    return 'PASS' if low<=value<=high else 'FAIL'
def angles(z,dx):
    dy,dx_=np.gradient(z,dx)
    return np.rad2deg(np.arctan(np.hypot(dx_,dy)))
def fine_metrics(z):
    """At 1 m spacing, sample a 600 x 600 bare square. Pass gaps as NaN."""
    z=np.asarray(z,dtype=np.float64)
    if z.shape!=(600,600): raise ValueError('Expected 600×600 cell averages at 1 m')
    valid=np.isfinite(z)
    ok=valid.mean()>.6
    retained=valid.copy()
    retained[:40]=retained[-40:]=retained[:,:40]=retained[:,-40:]=False
    if ok and not valid.all(): retained&=ndi.distance_transform_edt(valid)>40.
    if not ok: retained[:]=False
    def smooth(sigma):
        if valid.all(): return ndi.gaussian_filter(z,sigma)
        w=ndi.gaussian_filter(valid.astype(float),sigma)
        return ndi.gaussian_filter(np.where(valid,z,0.),sigma)/np.maximum(w,1.e-15)
    band=angles(smooth(5),1) if ok else np.zeros_like(z)
    residual={s:np.abs(z-smooth(s)) for s in SCALES} if ok else {}
    bands={}
    for lo,hi in BANDS:
        mask=retained&(band>=lo)&(band<hi)
        n=count(mask)
        bands[f'{lo}-{hi}']={'n':n,**{f'p75_{s}m':pct(residual[s][mask],75) if n>=500 else None for s in SCALES}}
    return {'valid':count(valid),'accepted':bool(ok),'interior':count(retained),'bands':bands}
def fine_summary(squares):
    bands={}
    for lo,hi in BANDS:
        key=f'{lo}-{hi}'
        rows=[row['bands'][key] for row in squares if row and row['bands'][key]['n']>=500]
        bands[key]={'squares':len(rows),'n':sum(r['n'] for r in rows),
                    **{f'p75_{s}m':pct([r[f'p75_{s}m'] for r in rows]) for s in SCALES}}
    return bands
def fine_compare(squares,reference):
    bands=fine_summary(squares)
    screens={}
    for s in SCALES:
        key=f'p75_{s}m'
        pairs={b:bands[b][key]/reference[b][key] for b in bands if reference[b][key] and bands[b][key] is not None}
        ratio=pct(list(pairs.values()))
        screens[key]={'ratios':pairs,'median_ratio':ratio,'matched':len(pairs),
                      'screen':verdict(ratio,.5,2.) if len(pairs)>=2 else 'UNVERIFIED'}
    return {'bands':bands,'screens':screens}

def d8(z,dx):
    """Strictly descending, steepest grade, ties first clockwise from north."""
    z=np.asarray(z,float)
    h,w=z.shape
    idx=np.arange(z.size).reshape(z.shape)
    receiver=np.full(z.shape,-1,dtype=np.int64)
    grade=np.zeros_like(z)
    p=np.pad(z,1,constant_values=np.inf)
    for dr,dc in [(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1)]:
        g=(z-p[1+dr:1+dr+h,1+dc:1+dc+w])/(dx*np.hypot(dr,dc))
        mask=g>grade
        grade[mask]=g[mask]
        receiver[mask]=idx[mask]+dr*w+dc
    area=accumulate(receiver,np.ones_like(z,dtype=bool),dx)
    return receiver,area,grade
def accumulate(receiver,active,dx):
    """Topological passes over active cells only. Include self. Report any cycle."""
    r=receiver.astype(np.int64).ravel().copy()
    if np.any(r>=r.size) or np.any(r< -1): raise ValueError('Invalid receiver')
    a=active.ravel().astype(np.int64)
    r[~active.ravel()]=-1
    ins=np.bincount(r[r>=0],minlength=r.size)
    front=np.flatnonzero((ins==0)&active.ravel())
    n=0
    while front.size:
        n+=front.size
        to=r[front]
        k=to>=0
        np.add.at(a,to[k],a[front[k]])
        np.add.at(ins,to[k],-1)
        front=np.unique(to[k][ins[to[k]]==0])
        front=front[active.ravel()[front]]
    if n!=count(active): raise ValueError('Cycle in active receiver graph')
    return a.reshape(active.shape)*(dx*dx/1e6)
def profiles(z,r,area,dx):
    """D8 diagnostic only. Return all measured profiles as compact numeric matrices."""
    flat=z.ravel()
    h,w=z.shape
    r=r.ravel()
    area=area.ravel()
    valid=np.flatnonzero(r>=0)
    # Dominant tributary by area, falling back to smallest flat index on ties.
    def biggest(sources):
        result=np.full(flat.size,-1,dtype=int)
        order=np.lexsort((-sources,area[sources],r[sources]))
        a=sources[order]
        last=np.r_[np.diff(r[a])!=0,True] if a.size else np.array([],bool)
        result[r[a[last]]]=a[last]
        return result
    upstream=biggest(valid)
    second=biggest(valid[valid!=upstream[r[valid]]])
    def trace(i,meters,first=None):
        d=0
        while d<meters:
            j=first if first is not None else upstream[i]
            first=None
            if j<0: return None
            iy,ix=divmod(i,w)
            jy,jx=divmod(j,w)
            step=dx*math.hypot(iy-jy,ix-jx)
            if d+step>=meters:
                f=(meters-d)/step
                return iy+f*(jy-iy),ix+f*(jx-ix),float(flat[i]+f*(flat[j]-flat[i]))
            i=j
            d+=step
    pts=[]
    for i in np.flatnonzero((area>=1)&(area<=5)&(flat>60)):
        j=i
        for _ in range(3):
            j=r[j]
            if j<0: break
        if j<0: continue
        start=trace(i,180)
        if start is None: continue
        y,x=divmod(i,w)
        y1,x1=divmod(j,w)
        vy,vx=y1-start[0],x1-start[1]
        L=math.hypot(vy,vx)
        if L==0: continue
        if min(y-abs(vx)*720/(L*dx),h-1-y-abs(vx)*720/(L*dx),x-abs(vy)*720/(L*dx),w-1-x-abs(vy)*720/(L*dx))<0: continue
        pts.append((y,x,flat[i],area[i],-vx/L,vy/L))
    if pts:
        points=np.asarray(pts)
        offsets=np.arange(.5,720/dx+.25,.5)
        def shoulder(sign):
            ys=points[:,0,None]+sign*points[:,4,None]*offsets
            xs=points[:,1,None]+sign*points[:,5,None]*offsets
            return ndi.map_coordinates(z,[ys,xs],order=1,mode='nearest')-points[:,2,None]
        l=shoulder(1)
        rt=shoulder(-1)
        sections=np.column_stack([points[:,:4],l[:,-1],rt[:,-1],l.max(1),rt.max(1)])
    else: sections=np.empty((0,8))
    junctions=[]
    for i in np.flatnonzero((second>=0)&(flat>60)):
        a,b=upstream[i],second[i]
        if area[b]<.18 or area[b]>.60*area[a]: continue
        big=trace(i,300,a)
        small=trace(i,300,b)
        if big is None or small is None: continue
        y,x=divmod(i,w)
        junctions.append((y,x,flat[i],area[i],area[a],area[b],big[2]-flat[i],small[2]-flat[i]))
    return sections,np.array(junctions).reshape((-1,8))
def describe(sections,junctions):
    def dist(a):return {'median_m':pct(a),'p10_m':pct(a,10),'p90_m':pct(a,90)}
    ans={}
    for cut in (60,400):
        s=sections[sections[:,2]>cut]
        j=junctions[junctions[:,2]>cut]
        rec={'sections_n':len(s),'left':dist(s[:,4]),'right':dist(s[:,5]),
             'mean_of_sides':dist(s[:,4:6].mean(1)),'mean_maxima_within720':dist(s[:,6:8].mean(1))}
        for name,jj in [('all_junctions',j),('junctions_1to5',j[(j[:,3]>=1)&(j[:,3]<=5)])]:
            rec[name]={'n':len(jj),'small_minus_large':dist(jj[:,7]-jj[:,6]),
                       'absolute_gap':dist(np.abs(jj[:,7]-jj[:,6]))}
        ans[f'above_{cut}m']=rec
    return ans
def patches(mask,dx):
    labels,n=ndi.label(mask,structure=FULL8)
    sizes=np.bincount(labels.ravel())[1:]
    biggest=int(sizes.max()) if n else 0
    first=np.argwhere(labels==sizes.argmax()+1)[0].tolist() if n else None
    return {'cells':count(mask),'components':int(n),'largest_cells':biggest,
            'area_km2':count(mask)*dx**2/1e6,'largest_km2':biggest*dx**2/1e6,'first_rc_largest':first}
def macro(raw,dx=60):
    z=np.maximum(np.asarray(raw,dtype=float),0.)
    if z.shape!=(384,384) or dx!=60 or not np.isfinite(z).all():
        raise ValueError('Comparison needs 384×384 finite observations at 60 m')
    keep=ndi.binary_erosion(z>60,structure=FULL8)
    keep[:16]=keep[-16:]=keep[:,:16]=keep[:,-16:]=False
    slope=angles(z,dx)
    span=ndi.maximum_filter(z,33)-ndi.minimum_filter(z,33)
    noise=np.abs(z-ndi.gaussian_filter(z,120/dx))
    r,area,grade=d8(z,dx)
    channels=keep&(area>=.25)&(area<=2)&(grade>0)
    sections,junctions=profiles(z,r,area,dx)
    stats={'median_slope_deg':pct(slope[keep]),'p90_slope_deg':pct(slope[keep],90),
           'median_range_33_m':pct(span[keep]),'p90_abs_G120_m':pct(noise[keep],90),
           'median_D8_grade':pct(grade[channels])}
    summary={'metrics':stats,'retained':count(keep),'D8_n':count(channels),
             'context_2to200':patches((z>=2)&(z<=200)&(slope<8),dx),
             'profiles':describe(sections,junctions)}
    return summary,sections,junctions
def open_ocean(z):
    submerged=z<=0
    edge=submerged.copy()
    edge[1:-1,1:-1]=False
    return ndi.binary_propagation(edge,mask=submerged,structure=FULL8)
def inventory(data):
    z=np.asarray(data['z'],float)
    dx=float(data['dx'])
    slope=angles(np.maximum(z,0),dx)
    sea=data['sea'].astype(bool)
    dry=(~sea)&(data['water']<.05)
    gentle=dry&(z>=0)&(z<=200)&(slope<8)
    steep=dry&(slope>50)
    g,f=patches(gentle,dx),patches(steep,dx)
    result={'dry_km2':count(dry)*dx**2/1e6,'gentle':g,'steep':f,
            'gentle_screen':verdict(g['largest_km2'],1,math.inf),
            'steep_screen':verdict(f['largest_cells'],3,math.inf) if dx==60 else 'UNVERIFIED',
            'final_sea_disagreement_cells':count(open_ocean(z)!=sea)}
    if 'grass' in data:
        result['grass']=patches(gentle&(data['grass']>=.5),dx)
        result['grass_equivalent_km2']=float(np.sum(data['grass'][gentle],dtype=float))*dx**2/1e6
    if not {'receiver','q'}<=set(data):return result
    rec=data['receiver'].astype(int)
    drainage=accumulate(rec,~sea,dx)
    river=(~sea)&(data['q']>.03)&(drainage>=1)
    mouths=river&(rec>=0)&sea.ravel()[np.maximum(rec,0)]
    benches=np.zeros_like(sea)
    if river.any():
        d,rc=ndi.distance_transform_edt(~river,sampling=dx,return_indices=True)
        dz=z-z[tuple(rc)]
        benches=dry&(~river)&(slope<3)&(z<200)&(d<=300)&(dz>=0)&(dz<=5)
    result['bench']=patches(benches,dx)
    result['outlets']=np.argwhere(mouths).tolist()
    result['outlet_n']=count(mouths)
    if not {'presea','marine'}<=set(data):return result
    presea=data['presea'].astype(bool)
    if 'prez' in data:
        result['presea_disagreement_cells']=count(open_ocean(data['prez'])!=presea)
    new=dry&presea&(data['marine']>0)&(z>0)
    oldedge=presea&ndi.binary_dilation(~presea,structure=FULL8)
    close=ndi.distance_transform_edt(~mouths,sampling=dx)<=500 if mouths.any() else np.zeros_like(mouths)
    for key,mask in [('emergent',new),('old_ocean_strip',oldedge)]:
        result[key]={**patches(mask,dx),'near_cells':count(mask&close),
                     'fraction_near':count(mask&close)/count(mask) if mask.any() else None}
    return result

def group(seed):
    if not str(seed).isdigit(): return ('repeat','sensitivity')
    for start,series in [(720101,'First'),(812401,'Mature')]:
        i=int(seed)-start
        if 0<=i<12: return (series,['wet','dry','mild'][i//4])
    return ('development','development')
def evidence(z):
    return hashlib.sha256(np.ascontiguousarray(z,dtype='<f8')).hexdigest()
def load_reference():
    ref={}
    points={}
    with np.load(ROOT/'controls.npz') as d:
        for name,z in d.items():
            rec,s,j=macro(z)
            ref[name]={'z_sha256_f64le':evidence(z),**rec}
            points[name+'_sections']=s
            points[name+'_junctions']=j
    baseline={key:pct([ref[n]['metrics'][key] for n in ['Milford','Doubtful','Clinton']]) for key in MARGINS}
    limits={key:{'median':baseline[key],'lo':baseline[key]*(1-m),'hi':baseline[key]*(1+m)} for key,m in MARGINS.items()}
    fine=json.loads((ROOT/'linz.json').read_text())['summary']
    return {'limits':limits,'controls':ref,'LINZ':fine},points
def measure(seed,run_dir,reach_dir,ref,points):
    series,climate=group(seed)
    path=run_dir/f'{seed}.npz'
    record={'series':series,'climate':climate,'required_wet':climate=='wet'}
    if not path.is_file(): return {**record,'status':'UNVERIFIED','damage':'Missing run'}
    with np.load(path) as data:
        z=data['z']
        dx=float(data['dx'])
        record.update({'z_sha256_f64le':evidence(z),'shape':list(z.shape),'dx':dx})
        if z.shape==(768,768) and dx==30:
            z=z.astype(float).reshape(384,2,384,2).mean((1,3))
            record['sensitivity_only']='Mean 2×2 raw height for macro and profile comparisons. Inventory at native 30 m.'
        elif z.shape!=(384,384) or dx!=60: raise ValueError('Unknown measurement grid')
        rec,points[str(seed)+'_sections'],points[str(seed)+'_junctions']=macro(z)
        record.update(rec)
        record['inventory']=inventory(data)
    screens={}
    for key,lim in ref['limits'].items():
        value=record['metrics'][key]
        screens[key]={'ratio':value/lim['median'] if value is not None else None,'screen':verdict(value,lim['lo'],lim['hi'])}
    record['macro_screens']=screens
    reach_path=reach_dir/f'{seed}.json'
    fine_squares=[]
    if reach_path.is_file():
        sites=json.loads(reach_path.read_text()).get('sites',[])[:3]
        fine_squares=[x.get('fine') if x else None for x in sites]
    fine_squares.extend([None]*(3-len(fine_squares)))
    record['fine']=fine_compare(fine_squares,ref['LINZ'])
    record['fine']['squares']=fine_squares
    tests={k:v['screen'] for k,v in screens.items()}
    tests.update({k:v['screen'] for k,v in record['fine']['screens'].items()})
    tests.update({k:record['inventory'][k] for k in ['gentle_screen','steep_screen']})
    record['nine_screens']=tests
    record['status']='FAIL' if 'FAIL' in tests.values() else ('PASS' if set(tests.values())=={'PASS'} else 'UNVERIFIED')
    return record

def table(path,records):
    def summary(r):
        s=r.get('nine_screens',{})
        cols={k:r.get('metrics',{}).get(k) for k in MARGINS}
        for name in ['p75_2m','p75_10m']:
            cols[name+'_ratio']=r.get('fine',{}).get('screens',{}).get(name,{}).get('median_ratio')
        inv=r.get('inventory',{})
        cols['gentle_patch_km2']=inv.get('gentle',{}).get('largest_km2')
        cols['steep_face_cells']=inv.get('steep',{}).get('largest_cells')
        for name in [*MARGINS,'p75_2m','p75_10m','gentle_screen','steep_screen']:
            cols[name+'_result']=s.get(name,'UNVERIFIED')
        for cut in [60,400]:
            profile=r.get('profiles',{}).get(f'above_{cut}m',{})
            cols[f'profiles_{cut}m']=profile.get('sections_n')
            cols[f'rise720_{cut}m']=profile.get('mean_of_sides',{}).get('median_m')
            cols[f'jcts_{cut}m']=profile.get('all_junctions',{}).get('n')
            cols[f'diff300_{cut}m']=profile.get('all_junctions',{}).get('small_minus_large',{}).get('median_m')
        cols.update({k:inv.get(k) for k in ['grass_equivalent_km2','outlet_n','presea_disagreement_cells','final_sea_disagreement_cells']})
        for k in ['grass','bench','emergent','old_ocean_strip']:
            cols[k+'_km2']=inv.get(k,{}).get('area_km2')
            cols[k+'_largest_km2']=inv.get(k,{}).get('largest_km2')
        for k in ['emergent','old_ocean_strip']:
            cols[k+'_fraction_near']=inv.get(k,{}).get('fraction_near')
        return cols
    columns=['seed','series','climate','required_wet','nine_new_screens',*summary({})]
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns)
        w.writeheader()
        for seed,r in records.items():
            w.writerow({'seed':seed,**{k:r[k] for k in columns[1:4]},'nine_new_screens':r['status'],**summary(r)})
def main():
    import platform,datetime,scipy
    p=argparse.ArgumentParser()
    p.add_argument('--runs',type=Path,default=ROOT.parent/'runs')
    p.add_argument('--reach',type=Path,default=ROOT.parent/'reach'/'out')
    p.add_argument('--seeds',nargs='*',default=[])
    p.add_argument('--out',type=Path,default=ROOT/'development.json')
    opts=p.parse_args()
    reference,points=load_reference()
    report={'protocol':'B1','observer':'benchmark/evaluate.py','executable_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'date_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'versions':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__},
            'historical_replication':'UNVERIFIED. Exact original region windows and rank definition unavailable.',
            'scope':'Nine prospective B1 screens. Required separately on each wet case. Other climates and development runs descriptive.',
            'reference':reference,'runs':{}}
    failed=[]
    for seed in opts.seeds:
        try:
            rec=measure(seed,opts.runs,opts.reach,reference,points)
        except Exception as e:
            s,c=group(seed)
            rec={'series':s,'climate':c,'required_wet':c=='wet','status':'UNVERIFIED','damage':repr(e)}
        if 'damage' in rec: failed.append(seed)
        report['runs'][seed]=rec
        print(seed,rec['status'],rec.get('damage') or {k:v for k,v in rec['nine_screens'].items() if v!='PASS'},flush=True)
    out=opts.out
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    table(out.with_suffix('.csv'),report['runs'])
    np.savez_compressed(out.with_name(out.stem+'_profiles.npz'),**points)
    if failed: sys.exit('Missing or failed, retained: '+', '.join(failed))
if __name__=='__main__': main()
