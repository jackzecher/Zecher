"""G13 evidence inventory and per-item summary. Reads complete snapshots only.

From the source folder run
    python engine/inventory.py --states runs/281115/stage6.npz runs/321492/stage6.npz --out evidence/inventory.csv
Optionally append --falls path1.json path2.json and --summary evidence/inventory.md.
Use '-' for a missing falls file. --summarize path.csv rebuilds the Markdown only.

No physical state is changed. Descriptive thresholds are observer definitions,
never production constraints or replacements for acceptance tests.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import sys
from collections import Counter
import numpy as np
try:
    from . import morphometry as topo
except ImportError:
    import morphometry as topo
from scipy import ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from tempfile import TemporaryDirectory
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
EIGHT=np.ones((3,3),bool)
VERSION='G13-observer-2'
S_PER_Y=3.156e7
PIX=.0004
EXPECTED=[str(i) for i in range(1,169)]+[f'A{i:02d}' for i in range(1,17)]

def specification():
    text=(ROOT/'SPEC.md').read_text(encoding='utf-8').split('## Inventory\n',1)[1].split('## Evidence\n',1)[0]
    req={}
    for line in text.splitlines():
        if line.startswith('### '):
            section=line[4:].strip()
        if not re.match(r'^\| (A?\d+) \|',line):continue
        key,name,*criteria=[k.strip() for k in line.strip('| ').split('|')]
        if key in req: raise ValueError('Duplicate specification ID '+key)
        req[key]=(section,name,' / '.join(criteria))
    if list(req)!=EXPECTED:
        raise ValueError('Expected the complete ordered 168 + 16 item inventory')
    return req

def patches(x,area=PIX,neighbors=EIGHT):
    p,n=nd.label(x,neighbors)
    return np.sort(np.bincount(p.ravel())[1:]*area)[::-1]

def largest(x):
    return np.max(x,initial=0) if len(x) else 0

def fraction(n,d):
    return f'{100*n/d:.2f}%' if d else 'undefined, no eligible sample'

def flow_evidence(path):
    if not path or str(path)=='-': return {k:('MISSING','No matching waterfall observer file supplied.') for k in ('64','65','77','86')}
    with open(path,encoding='utf-8') as f:rows=json.load(f)
    if not isinstance(rows,list):raise ValueError('Expected a list of waterfall records')
    def finite(v):return isinstance(v,(float,int)) and np.isfinite(v)
    eligible=[r for r in rows if finite(r.get('flow_m3s')) and r['flow_m3s']>=.03]
    paired=[]
    for r in eligible:
        a,b=(r.get('free_fall_m_at_'+s+'m') for s in ('1.0','0.5'))
        if finite(a) and finite(b) and min(a,b)>=0:paired.append((r,a,b))
    first=[min(a,b) for r,a,b in paired if r.get('rank') in (1,2,3)]
    valid=[r for r,a,b in paired if min(a,b)>=30 and abs(a-b)<=.1*max(a,b)
           and r.get('verdict_30m')=='geometry agrees']
    def best(vals):return f'{max(vals):.2f} m' if vals else 'unknown'
    info=(f'{len(eligible)}/{len(rows)} records at or above 0.03 m³/s. '
          f'{len(paired)} with two usable flight heights. '
          f'Largest lower value across 1 and 0.5 m samples in original ranks 1–3 is {best(first)}, '
          f'in the extended sample {best([min(a,b) for r,a,b in paired])}. '
          f'{len(valid)} reported geometric matches clearing 30 m on both, within 10%. '
          'Same-ledge contact coordinates, sustained jet supply and representativeness unverified.')
    out={k:('PROXY' if paired else 'MISSING',info) for k in ('65','77')}
    drops=[r for r in eligible if finite(r.get('drop_over_40m'))]
    if drops:
        r=max(drops,key=lambda x:x['drop_over_40m'])
        for k in ['64','86']:
            out[k]=('PROXY',f"Maximum sampled 40 m approach loss {r['drop_over_40m']:.2f} m at {r['flow_m3s']:.3f} m³/s. Cascade geometry unmeasured.")
    return out

def snapshot(path):
    import form
    # Island.load opens a log. Keep it outside the recorded simulation.
    with TemporaryDirectory() as tmp:
        I=form.Island.load(path,tmp)
        if I.log:I.log.close()
    with np.load(path,allow_pickle=False) as arr:
        I.last={key[2:]:arr[key] for key in arr.files if key.startswith('l_')}
        I.expo=arr['expo']
        I.rainN=I.mesh.node(I.R)
        I.obs_level=float(arr['level']) if 'level' in arr else None
    return I

def nodes(I,record):
    """Whole native mesh. Keep lakes intact and use the saved annual routing."""
    M,L,F=I.mesh,I.last,I.f
    oc=L['ocean']==1
    lake=(L['mode']==2)&~oc
    ordinary=(L['mode']==0)&~oc
    q=L['Q']/S_PER_Y
    rec=L['rec']
    a=M.area*(~oc)
    import form
    ar=np.empty(M.N)
    form.lib.accum(M.N,form.v(rec),form.v(L['ord']),form.v(a),form.v(ar))
    outlets=(~oc)&oc[rec]
    river=ordinary&(q>.05)
    lens=L['len']
    donors=np.bincount(rec[river],minlength=M.N)
    joins=river&(donors>=2)
    big=outlets&(ar>1e6)
    record(10,f"{big.sum()} sea outlets draining >1 km². Largest observed outlet area {largest(ar[outlets])/1e6:.3f} km².")
    record(140,f"{(outlets&(q>.03)).sum()} mesh links enter the ocean above 0.03 m³/s, {(outlets&(ar>=1e6)&(q>.03)).sum()} also drain ≥1 km². Links may share a mouth.")
    record(41,f"{(river&(donors==0)).sum()} heads and {lens[river].sum()/1e3:.2f} km of routed links above 0.05 m³/s excluding lakes and ice.")
    record(42,f"{joins.sum()} nodes with two or more incoming river links above 0.05 m³/s. Branch shape untested.",'PROXY')
    record(74,f"{joins.sum()} junctions at the 0.05 m³/s threshold, excluding lake and ice cells.")
    if 'run' in L and joins.any():
        incoming=np.bincount(rec,weights=q*(~oc),minlength=M.N)
        local=a*L['run']/S_PER_Y
        mismatch=np.abs(q-incoming-local)
        record(43,f"{joins.sum()} junctions. Maximum absolute residual of outgoing minus incoming and local runoff {mismatch[joins].max():.3g} m³/s. Snapshot only.")
    if 'Qfast' in L and outlets.any() and q[outlets].sum()>0:
        fast=L['Qfast']/S_PER_Y
        base=(q-fast)[outlets].sum()
        record('A11',f'Slow component {base:.4f} m³/s across {outlets.sum()} outlet links, {fraction(base,q[outlets].sum())} of outlet flow. Seep locations and losing reaches unverified.','PROXY')
    if river.any():
        w=7.8*np.sqrt(q[river])
        record(50,f'Width scaling 7.8√Q gives {np.percentile(w,10):.2f} to {max(w):.2f} m, p10 to maximum. Within-reach widening unverified.','PROXY')
        grade=(F['bed']-F['bed'][rec])/np.maximum(lens,1e-6)
        record('A06',f"{fraction(lens[river&(grade>=0)&(grade<.03)].sum(),lens[river].sum())} of river-link length has downhill grade under 3%. Obstructions untested.",'PROXY')
    if lake.any():
        li=np.flatnonzero(lake)
        src=np.repeat(np.arange(M.N,dtype='i4'),np.diff(M.p))
        mask=lake[src]&lake[M.nb]
        ids=np.full(M.N,-1,'i4')
        ids[li]=np.arange(len(li))
        graph=csr_matrix((np.ones(mask.sum(),dtype='u1'),(ids[src[mask]],ids[M.nb[mask]])),shape=(len(li),len(li)))
        n,labels=connected_components(graph,directed=False)
        ids[li]=labels
        into=river&lake[rec]
        leave=lake&~lake[rec]&(q>0)
        inlet=np.bincount(ids[rec[into]],minlength=n)
        outlet=np.bincount(ids[leave],minlength=n)
        record(48,f'{((inlet>0)&(outlet>0)).sum()} of {n} raw mesh lake components receive river flow above 0.05 m³/s and have routed outflow. No storage test.','PROXY')
        record(101,f'{(inlet>1).sum()} of {n} lake components receive at least two links above 0.05 m³/s. Distinct tributaries require inspection.','PROXY')
        record(102,f'{(outlet==1).sum()} of {n} raw mesh lake components have one positive-flow outlet link. {(outlet==0).sum()} have none, {(outlet>1).sum()} have several. Sill selection and lake storage untested.','PROXY')
        # Trace lake outlets until a different lake, the sea or an unresolved end.
        path={}
        for i in np.flatnonzero(leave):
            j=rec[i]
            while not (lake[j] or oc[j] or j==rec[j] or j in path):
                if q[j]<=0:break
                j=rec[j]
            if lake[j] and ids[j]!=ids[i]:
                path[i]=j
        record(96,f'{len(path)} positive-flow lake outlet links reach another mesh lake. Independent persistent basins unverified.','PROXY')
    if 'floodfreq' in F and 'overbank' in F:
        flood=(F['floodfreq']>=1/365)&(F['overbank']>0)&ordinary
        if flood.any() and 'wtdepth' in F:
            shallow=flood&(F['wtdepth']<=.3)
            record('A10',f"{M.area[shallow].sum()/1e6:.4f} km² of {M.area[flood].sum()/1e6:.4f} km² flood-exposed alluvium with effective water table ≤0.30 m. Levees and origin unverified.",'PROXY')
    return ar,river

def measure(path,falls=None,sites=None):
    import kinds
    I=snapshot(path)
    M,L,F=I.mesh,I.last,I.f
    info=dict(island=I.seed,time_years=I.t,nominal_pitch_m=I.pitch,precipitation_factor=I.obs_level,
              state=Path(path).name,observer=VERSION)
    out={}
    if sites is None:sites=[]
    def put(key,s,status='OBSERVED'):
        if str(key) in out: raise ValueError('Duplicate inventory entry '+str(key))
        out[str(key)]=(status,s)
    def proxy(key,s):put(key,s,'PROXY')
    def append_proxy(key,s):
        if str(key) not in out:proxy(key,s)
        else:
            t,v=out[str(key)]
            if t!='PROXY':raise ValueError('Mixing observation and proxy in one entry')
            out[str(key)]=(t,v+' '+s)
    ar,river=nodes(I,put)
    Q=L['Q']/S_PER_Y
    oc=L['ocean']==1
    if oc.all():
        put(5,'No above-water land in this snapshot.','ZERO')
        return info,out
    # Material and vegetation observations from the identical unfiltered state.
    K,h,o,eco=kinds.kinds(I,with_habitat=True)
    # Compact the central raster into a single sparse interpolation operator.
    # The source triangulation and its barycentric weights stay unchanged.
    M.grid(1920,h)
    def window(x):return x.reshape(1920,1920)[320:1600,320:1600].ravel()
    ti,wa,wb=map(window,M.maps[1920])
    if np.min(ti)<0:raise ValueError("Invalid interpolation cell in observation window")
    weights=np.column_stack((wa,wb,1.-wa-wb))
    indices=M.tri[ti].ravel()
    mapper=csr_matrix((weights.ravel(),indices,np.arange(0,len(indices)+1,3,dtype='i4')),shape=(len(ti),M.N))
    del ti,wa,wb
    M.maps.pop(1920)
    def grid(x):
        return (mapper@np.asarray(x,dtype='f4')).reshape(1280,1280)
    def mean60(x):
        return x[64:-64,64:-64].reshape(384,3,384,3).mean((1,3),dtype=float)
    def angle(x,pitch):
        return np.rad2deg(np.arctan(np.hypot(*np.gradient(np.maximum(x,0.),pitch))))
    def area(mask):return mask.sum()*PIX
    z=grid(h)
    depth=grid(np.where((~oc)&(L['mode']!=1),np.maximum(0.,L['w']-F['bed']),0.))
    sea=grid(oc)>.5
    land=(z>0)&~sea
    dry=land&(depth<.05)
    slope=angle(z,20.)
    if not np.any(land):
        put(5,'No above-water land in the evaluation window.','ZERO')
        return info,out
    sed=grid(F['sed'])
    rain=grid(I.rainN)
    lake=grid((L['mode']==2)&~oc)>.5
    # Keep the historic lowland bend thresholds, listing the raw values
    # alongside the G12 1.09 mesh-wander divisor, which remains unvalidated.
    rec=L['rec']
    ordinary=(L['mode']==0)&~oc
    ii=np.flatnonzero(ordinary&(Q>.5)&(h<200))
    ii=np.random.default_rng(0).choice(ii,min(400,len(ii)),replace=False)
    bend=[]
    for i in ii:
        j=i
        length=0.
        while length<800 and rec[j]!=j and ordinary[j]:
            length+=L['len'][j]
            j=rec[j]
        if length>=780:
            bend.append(length/max(1.,np.linalg.norm(M.xy[j]-M.xy[i])))
    if bend:
        su=np.array(bend)
        for k in (51,68):
            proxy(k,f'{len(su)} lowland 800 m samples over 0.5 m³/s. Median raw sinuosity {np.median(su):.2f}, legacy corrected {np.median(su)/1.09:.2f}. {fraction((su/1.09>1.5).sum(),len(su))} over 1.5 after legacy correction. Samples overlap.')
    # Geometry from the engineering mask, preserving the fixed 60 m check.
    z60=mean60(z)
    grad=angle(z60,60.)
    nonsea=(mean60(sea)<=.5)&(mean60(depth)<.05)&(z60>0)
    gentle=nonsea&(z60<200)&(grad<8)
    steep=nonsea&(grad>50)
    gentlemax=largest(patches(gentle,.0036))
    cliffmax=int(largest(patches(steep,1)))
    put(167,f'60 m engineering check. Gentle patch {gentlemax:.4f} km² (minimum 1), largest steep patch {cliffmax} cells (minimum 3). True cliff geometry uninspected.')
    low=dry&(z<200)&(slope<8)
    put(5,f'{area(low):.3f} km² of gentle land at 20 m. Largest connected patch {largest(patches(low)):.3f} km².')
    grass=mean60(grid(eco['grass']))
    grassy=gentle&(grass>=.50)
    gp=patches(grassy,.0036)
    put(166,f'At 60 m, gentle {gentle.sum()*.0036:.3f} km², grass equivalent {grass[gentle].sum()*.0036:.3f} km², modeled fraction ≥50% on {gp.sum():.3f} km², largest patch {largest(gp):.3f} km².')
    proxy('A03',f'{len(gp)} connected low grass candidates, largest {largest(gp):.3f} km². Confinement, access and persistence unverified.')
    del grass,grassy
    ground=(~oc)&(L['mode']==0)&(h>0)
    mask=ground&(h<200)
    if np.any(mask):
        forests=[]
        for title,zone in [('below 200 m',mask),('200 to 600 m',ground&(h>=200)&(h<600)),('higher',ground&(h>=600))]:
            if zone.any():
                forest,shrub=[fraction(np.sum(M.area[zone]*eco[v][zone]),M.area[zone].sum()) for v in ('forest','shrub')]
                forests.append(f'{title} {forest} / {shrub}')
        put('A04','Modeled forest / shrub by mesh area, '+', '.join(forests)+'. Distinguishing open woodland requires direct review.')
        if 'drought' in F and 'wtdepth' in F:
            aq=grid(F['wtdepth'])
            wet=dry&(aq<=.30)
            wp=patches(wet)
            proxy('A02',f'{wp.sum():.3f} km² estimated water table within 30 cm of ground, largest patch {largest(wp):.3f} km². Saturation duration and wetland complex boundaries unverified.')
            if lake.any():
                near=nd.binary_dilation(wet,EIGHT)&lake
                proxy(98,f'{area(near&(depth>0)&(depth<=1.)):.4f} km² of lake edge ≤1 m deep next to shallow groundwater. Wetland types unverified.')
    if 'overbank' in F and 'floodfreq' in F:
        days=grid(F['floodfreq'])*365
        ff=dry&(days>=1)&(grid(F['overbank'])>0)
        eligible=M.area[ground&(F['floodfreq']>=1/365)&(F['overbank']>0)]
        put(55,f'{area(ff):.4f} km² with ≥1 modeled flood day/yr and recorded overbank input. Largest patch {largest(patches(ff)):.4f} km². Native area {eligible.sum()/1e6:.4f} km². Exposure is a smoothed proxy.')
        del days,ff
    if 'gw' in F:
        proxy(47,f"{np.sum(M.area[ground]*F['gw'][ground]):.1f} m³ of aquifer water beneath nonlake land nodes. Spring emergence unlocated.")
    del eco
    # The water records are native model outputs. These observations do not
    # use the filtered standing-water layer or generated display geometry.
    if dry.any():
        q5,q95=np.percentile(rain[dry],[5,95])
        stress=''
        if 'drought' in F and ground.any():
            a,b=np.percentile(F['drought'][ground],[5,95])
            stress=f' Native water stress p5–p95 {a:.3f}–{b:.3f}.'
        put(6,f'Precipitation p5–p95 across above-water cells {q5:.2f}–{q95:.2f} m/yr.'+stress)
        put('A05',f'{fraction((dry&(slope>=8)&(slope<25)).sum(),dry.sum())} of exposed land slopes from 8° to below 25°.')
        proxy(107,f'{fraction((dry&(sed<.1)).sum(),dry.sum())} under 10 cm of loose cover. Lithology and actual exposure require inspection.')
        if 'cover' in L:
            proxy(21,f"{fraction(((grid(L['cover'])>.5)&dry&(sed<.1)).sum(),dry.sum())} of dry land has the sedimentary cover unit and under 10 cm loose material. Exposed bands unverified.")
        wetq,dryq=np.percentile(I.rainN[ground],[75,25]) if ground.any() else (np.inf,-np.inf)
        if wetq>dryq and ground.any():
            ratios=[]
            for sel in [ground&(I.rainN>wetq),ground&(I.rainN<dryq)]:
                if not sel.any():break
                ratios.append(L['len'][sel&river].sum()*1000./M.area[sel].sum())
            if len(ratios)==2:put(11,f'Flow above 0.05 m³/s, {ratios[0]:.3f} km/km² wettest node quartile and {ratios[1]:.3f} driest, using mesh area.')
        big=river&(Q>.5)
        if big.any():
            dist=nd.distance_transform_edt(grid(big)<.3,sampling=20)
            proxy(12,f'{area(dry&(dist>1500)):.3f} km² more than 1.5 km from rasterized river links above 0.5 m³/s.')
        else:
            proxy(12,f'No river links above 0.5 m³/s. Exposed area {area(dry):.3f} km².')
    eligible=(~oc)&(L['mode']==0)&(Q>.03)&(ar>=1e6)
    if eligible.any():
        line=grid(eligible)>.3
        if line.any():
            d,ix=nd.distance_transform_edt(~line,sampling=20,return_indices=True)
            delta=z-z[tuple(ix)]
            bench=dry&~line&(slope<3)&(z<200)&(d<=300)&(delta>=0)&(delta<=5)
            proxy('A09',f'{area(bench):.3f} km² candidate benches 0–5 m above nearby rasterized channel bed, within 300 m, under 3° and 200 m. No terrace history.')
            del d,ix,delta,bench
    # Keep the historic routed-relief diagnostics separate from inundation.
    on=(Q>.2)&~oc
    if on.any():
        hand=np.full(M.N,np.inf)
        hand[on]=0.
        for i in L['ord'].tolist():
            if not on[i] and not oc[i]:
                hand[i]=hand[rec[i]]+max(0.,h[i]-h[rec[i]])
        flood=(grid((~oc)&(hand<3)&~on&(F['sed']>1))>.5)&(slope<5)
        old=(grid((~oc)&(hand>5)&(hand<40)&(F['sed']>2))>.5)&(slope<6)
        for k,screen in [('55',f'{area(flood):.3f} km² under 3 m with sediment >1 m and slope <5°'),
                         ('A09',f'{area(old):.3f} km² between 5 and 40 m with sediment >2 m and slope <6°')]:
            status,text=out.get(k,('PROXY','History unverified.'))
            out[k]=(status,text+' G12 routed relief above links over 0.2 m³/s, '+screen+'.')
        del hand,flood,old
    # Radius from the centroid in five-degree bins.
    yy,xx=np.nonzero(land)
    y,x=yy-yy.mean(),xx-xx.mean()
    radius=np.zeros(72)
    np.maximum.at(radius,np.floor(np.mod(np.arctan2(y,x),2*np.pi)*36/np.pi).astype(int)%72,np.hypot(y,x)*.02)
    if radius.mean()>0:put(1,f'Radial extent {radius.min():.2f}–{radius.max():.2f} km, coefficient of variation {radius.std()/radius.mean():.3f} in 72 sectors.')
    islands=patches(land)
    proxy(8,f'{(islands[1:]>.0016).sum()} secondary land components over four 20 m cells. Reef and peninsula types unresolved.')
    coast=land&nd.binary_dilation(sea,EIGHT)
    if coast.any():
        near=nd.maximum_filter(z,9)
        wall=coast&(nd.maximum_filter(slope,5)>45)&(near>30)
        proxy(125,f'{fraction(wall.sum(),coast.sum())} of coastal pixels near slopes above 45° and elevations above 30 m.')
        proxy('A07',f'{fraction((coast&~wall).sum(),coast.sum())} of coastal pixels outside steep-face proxy. Landmark inventory incomplete.')
        proxy(7,f'{fraction((coast&(nd.maximum_filter(z,51)>300)).sum(),coast.sum())} of coastal cells within a 51-cell square of terrain over 300 m.')
    # Equivalent orientation to G12 40-iteration cross-shaped closing.
    padded=np.pad(land,60)
    close=nd.distance_transform_cdt(nd.distance_transform_cdt(~padded,metric='taxicab')<=40,metric='taxicab')>40
    filled=close[60:-60,60:-60]&sea
    coves=patches(filled)
    proxy(9,f'{(coves>.1).sum()} coastal indentations over 0.1 km² in a morphological closing. Shelter not established.')
    if (sea&(z<-30)).any():
        subsea=np.degrees(np.arctan(np.hypot(*np.gradient(np.maximum(z,-50),20.))))
        proxy(144,f'Seabed slope p99 below 30 m water depth {np.percentile(subsea[sea&(z<-30)],99):.2f}° with G12 elevation clamp at −50 m.')
    proxy(145,f'{area(sea&(z>-130)):.3f} km² of water shallower than 130 m in this window.')
    for idx,k,desc in [(129,3,'beach candidates'),('A14',4,'modeled dune cover >0.5 m'),(142,2,'tidal-flat or salt-marsh candidates'),('A15',2,'combined intertidal class without tidal creek identification'),(139,1,'combined lagoon, estuary and lake class without isolation history')]:
        proxy(idx,f'{M.area[K==k].sum()/1e6:.4f} km² in {desc}.')
    if 'marine' in F:
        mar=grid(F['marine'])
        proxy(56,f'{area(dry&(mar>1.5)&(sed>1.5)):.4f} km² dry with net marine-stage change and cover both >1.5 m. No provenance attribution.')
        proxy('A16',f'{area(sea&(mar>2)&(z>-30)):.4f} km² of shallow seabed with net marine-stage change >2 m. No bar geometry identified.')
        del mar
    put(168,'No matched pre-deposition ocean mask and uniquely river-derived emergent deposit record. Net marine change alone is insufficient.','MISSING')
    # Single-threshold equivalent of the former summit prominence search.
    # The nearby higher summit must be absent above the 150 m saddle.
    zs=nd.gaussian_filter(z,1.5)
    candid=(zs==nd.maximum_filter(zs,15))&(zs>300)
    peak_labels,mx=nd.label(candid)
    peaks=[]
    if mx:
        for y,x in nd.maximum_position(zs,peak_labels,np.arange(1,mx+1)):
            v=zs[y,x]
            component=nd.label(zs>v-150.)[0]
            if np.max(zs[component==component[y,x]])<=v:
                peaks.append(v)
    proxy(4,f'{len(peaks)} local peaks above 300 m with at least 150 m prominence on the smoothed grid. Highest {largest(peaks):.1f} m.' if peaks else 'No peaks over 300 m cleared 150 m prominence on the smoothed grid.')
    if (ROOT/'validation/reference/benchmark/evaluate.py').exists() and (z60>60).any():
        sys.path.insert(0,str(ROOT/'validation/reference/benchmark'))
        import evaluate as E
        sys.path.pop(0)
        raw=mean60(np.where(lake,z+depth,z))[::-1]
        _,_,js=E.macro(raw)
        proxy(33,f'{len(js)} unequal D8 junctions on the 60 m surface. Native river junctions are counted separately.')
        if len(js):
            delta=js[:,7]-js[:,6]
            proxy(32,f'{(delta>60).sum()} of {len(js)} unequal junctions with the smaller arm rising over 60 m more within 300 m. Difference p10/50/90 {topo.stats(delta)} m. Glacial origin unverified.')
            for y,x,ht,ac,large,small,lb,sb in js:
                sites.append(dict(kind='D8 junction',x_m=60*(x-191.5),y_m=60*(191.5-y),z_m=ht,drained_km2=ac,larger_km2=large,smaller_km2=small,larger_rise_m=lb,smaller_rise_m=sb))
    # High relief and ice. Use true peak field only, never the decaying maximum.
    faces=dry&(slope>50)
    lab,n=nd.label(faces,EIGHT)
    heights=nd.maximum(z,lab,np.arange(1,n+1))-nd.minimum(z,lab,np.arange(1,n+1)) if n else np.array([])
    put(19,f'{area(faces):.3f} km² steeper than 50° at 20 m sampling.')
    proxy(20,f'{(heights>100).sum()} connected steep patches exceed 100 m relief. Patch extent alone does not establish face continuity.')
    proxy(38,f'{(heights>200).sum()} steep patches exceed 200 m relief, largest relief {largest(heights):.1f} m.')
    topo.cliffs(z,faces&(sed<.10)&(grid(L['H'])<=5)&~lake,append_proxy,sites)
    current=grid(L['H'])
    ilab,n=nd.label(current>5,EIGHT)
    heights=nd.maximum(z,ilab,np.arange(1,n+1))-nd.minimum(z,ilab,np.arange(1,n+1)) if n else np.array([])
    proxy(28,f"{area(current>5):.3f} km² with more than 5 m ice at this time. {n} patches, largest underlying relief {largest(heights):.1f} m. Ice motion, budget and valley context unverified.")
    ice=None
    if 'peakice' in F:
        ice=grid(F['peakice'])
        proxy(126,f'{area(filled&(z<-20)&(ice>40)):.3f} km² indented coast below −20 m with peak ice >40 m. Excavation origin unverified.')
        proxy(29,f'{area(dry&(ice>100)&(slope<8)):.3f} km² gently sloping with peak ice >100 m. Shape classification unverified.')
        proxy(150,f"{area(dry&(ice>50)&(current<1)):.3f} km² formerly under >50 m ice, now under <1 m. Valley form unverified.")
        rr=patches(dry&(ice>40)&(slope<20)&(nd.maximum_filter(z,41)-z>250)&(z>500))
        for k,a in [(18,.02),(37,.1)]:
            proxy(k,f'{(rr>a).sum()} ice-covered-in-past floor candidates over {a} km² at >500 m below ≥250 m local relief. Bowl geometry unverified.')
    # Assign categorical outlet identities with no averaging of the IDs.
    # The dominant barycentric node is sampled at the 60 m cell centre.
    labels,outlets=topo.basins(rec,oc,ar)
    c=np.s_[65:-64:3,65:-64:3,:]
    ids=indices.reshape(1280,1280,3)[c]
    w=weights.reshape(1280,1280,3)[c]
    divide=labels[np.take_along_axis(ids,np.argmax(w,axis=2,keepdims=True),axis=2)[:,:,0]]
    topo.mountains(z60,mean60(sed),grad,nonsea&(mean60(current)<=5),divide,append_proxy,sites)
    topo.valleys(I,z,river,ar,outlets,grid,ice,append_proxy,sites)
    lakes=patches(lake,PIX,None)
    put(95,f'{(lakes>.01).sum()} raw lake patches >1 ha and {len(lakes)} total, maximum {largest(lakes):.4f} km². Four neighbors, before viewer filtering. Shape unverified.','PROXY' if len(lakes) else 'ZERO')
    if len(lakes):
        l,n=nd.label(lake)
        high=nd.maximum(z,l,np.arange(1,n+1))
        proxy(93,f'{(high>500).sum()} raw lake patches with maximum bed above 500 m. Tarn origin unverified.')
    if 'scar' in F:
        scar=grid(F['scar'])
        proxy(25,f'{area(dry&(scar<500)):.4f} km² of mesh scar-age field under 500 yr.')
        proxy(148,f'{area(dry&(scar>5000)&(scar<60000)):.4f} km² last disturbed 5–60 kyr ago. Edge softening unmeasured.')
    debris=area(dry&(slope>25)&(sed>3))
    for k in (26,'A13'):proxy(k,f'{debris:.4f} km² with cover over 3 m and slope >25°. Provenance unverified.')
    if 'peakice' in F and 'glac' in F and 'river' in F:
        mixed=ground&(F['glac']>0)&(np.abs(F['river'])>0)
        proxy(157,f'{M.area[mixed].sum()/1e6:.4f} km² with nonzero cumulative ice cutting and river-stage change. Order and causal overlap unverified.')
    out.update(flow_evidence(falls))
    return info,out

DISPLAY={58,62,67,109,110,111,112,119,121}
MISSING_PHYSICS={
    '113':'The heightfield cannot establish an overhang.',
    '114':'A single-valued surface cannot establish a recessed undercut.',
    '115':'No enclosed rock void represented.',
    '116':'A single-valued surface cannot establish a rock bridge.',
    '133':'A single-valued surface cannot establish a sea arch.',
    '134':'No enclosed sea cave represented.',
    '84':'Three-dimensional airborne water clearance behind the curtain unresolved.',
}

def gap(key):
    if key in MISSING_PHYSICS:return 'UNRESOLVED',MISSING_PHYSICS[key]
    if key.isdigit() and 158<=int(key)<=165:
        return 'REVIEW REQUIRED','No linked multi-view, repeatability and scale agreement record. Render availability alone is insufficient.'
    if key.isdigit() and int(key) in DISPLAY:
        return 'DISPLAY ONLY','Subgrid detail is descriptive. No directly measured formation-scale detector.'
    return 'NO DETECTOR','This observer has no validated integrated detector for this requirement.'

def display_table(path,outpath):
    """Render an inventory without reloading the expensive terrain data."""
    spec=specification()
    with open(path,encoding='utf-8') as stream:rows=list(csv.DictReader(stream))
    per={}
    for row in rows:
        k=row['id']
        group=per.setdefault(row['run'],{})
        if k in group:raise ValueError(f'Repeated inventory ID {k}')
        group[k]=row
    if not per or any(set(group)!=set(spec) for group in per.values()):raise ValueError('Incomplete inventory')
    def clean(s):return str(s).replace('|','&#124;').replace('\n',' ')
    def table(cells):return '| '+' | '.join(map(clean,cells))+' |'
    md=['# Icefall G13 · Evidence index','',
        f'{len(spec)} requirements per snapshot. The 176 geographic entries and eight direct inspection scales retain their identifiers in SPEC.md.',
        '', '**Every item remains unverified.** Observations describe individual snapshots. Capability needs integrated causal evidence. Population rates need independent runs and matched controls. Direct inspection scales need linked visual and repeatability evidence.',
        '', '## Coverage by evidence type','',
        table(['Snapshot','Observed','Proxy','Zero','Missing','Other gaps','Verified']),table(['---']+['---:']*6)]
    for run,group in per.items():
        n=Counter(r['evidence_status'] for r in group.values())
        ns=[n[j] for j in ('OBSERVED','PROXY','ZERO','MISSING')]
        md.append(table([run,*ns,len(group)-sum(ns),0]))
    md.extend(['','Observed means a direct measurement of the stated quantity. Proxy marks an indirect indication. Zero refers only to a scoped search. Missing includes unavailable inputs or invalid samples. Other gaps include absent detectors, unresolved mechanisms, display-only details and unrecorded inspections.',
       '', 'The full CSV also preserves each evaluation rule, input identity, physical time and status. Native observations use the stored flow mesh and unfiltered lake components. Unless otherwise stated, raster observations cover the central 25.6 km square at 20 m. The 60 m screens use the central 23.04 km. Coarse states are interpolated for these diagnostics. Interpolation cannot recover finer landforms.',
       '', 'A negative year indicates an intermediate simulation snapshot. The series is developmental. Repeated snapshots of one seed do not add independent evidence.',''])
    for run,group in per.items():
        first=group['1']
        md.extend([f"**{run}** · physical year {first['time_years']} · native pitch {first['nominal_pitch_m']} m · precipitation scale {first['precipitation_factor']} · {first['observer']}",''])
    if any(v['1']['observer']==VERSION for v in per.values()):
        site_file=Path(path).stem+'-sites.csv'
        md.extend(['## Reading the topography measurements','',
           f'Use `{site_file}` to revisit the measurements. Horizontal coordinates are metres east and north of map centre. Heights are relative to sea level at the snapshot time. Blank entries are undefined or inapplicable.',
           '',
           'The 60 m summit tree follows the highest point in each connected region as the elevation threshold descends. At a merge, the lower summit’s prominence equals its elevation minus the joining level. Separate islands use sea level. Edge-censored maxima are excluded. The legacy count uses a smoothed 20 m raster.',
           '',
           'Basin labels come from routed ocean outlets on the native mesh. Each 60 m cell takes the outlet of the largest-weight interpolation node at its centre. The divide graph joins shared cell edges above 300 m. The two-sweep path approaches the graph diameter and may underestimate it in loops.',
           '',
           'The main stem follows the largest upstream drainage area from each outlet draining ≥1 km². Stations are spaced 120 m along ordinary reaches above 0.05 m³/s, omitting the first and last 180 m of each reach. Profiles are perpendicular to the 360 m chord, rejecting chords under 120 m. Left and right face upstream. Overlapping stations are correlated.',
           '',
           'The 20 m interpolated bed profiles extend 720 m on either side. W30 and W100 are the distances between the first bank crossings at 30 m and 100 m above the centre. Missing crossings censor the width, so open valleys are underrepresented. Historical ice thickness is sampled at the centre only. Width distributions are descriptive and unmatched for drainage area, relief or geology. The separate D8 junction sample follows the original 60 m screen.',
           '',
           'For steep faces, a ray runs in one of eight grid directions through adjacent dry cells over 50° with less than 10 cm of loose cover, excluding mapped lakes and ice thicker than 5 m. Every step must descend more steeply than 50°. A parallel span of zero means that a width was unresolved.',
           ''])
    section=None
    for key,(heading,title,criteria) in spec.items():
        if section!=heading:
            section=heading
            md.extend(['','## '+heading,'',table(['ID','Requirement',*per]),table(['---']*(2+len(per)))])
        detail=[f"**{data[key]['evidence_status']}** {data[key]['observation']}" for data in per.values()]
        md.append(table([key,title,*detail]))
    Path(outpath).parent.mkdir(parents=True,exist_ok=True)
    Path(outpath).write_text('\n'.join(md)+'\n',encoding='utf-8')

def process(files,falls,out,summary):
    spec=specification()
    if not files:raise ValueError('At least one snapshot is required')
    if falls and len(falls)!=len(files):raise ValueError('Supply one falls path per state, using - for a missing file')
    result=[]
    all_sites=[]
    used=set()
    for fn,fp in zip(files,falls or [None]*len(files),strict=True):
        sites=[]
        metadata,inventory=measure(fn,fp,sites)
        key=f"{metadata['island']} · {Path(fn).stem}"
        if key in used:raise ValueError(f'Repeated snapshot name {key}. Use distinct input filenames for repeated runs.')
        used.add(key)
        if not inventory.keys()<=spec.keys():raise ValueError('Unknown detector ID')
        metadata['run']=key
        for site in sites:
            rec={'run':key}
            for k,v in site.items():
                if isinstance(v,(float,np.floating)):
                    v=round(float(v),4) if np.isfinite(v) else ''
                rec[k]=v
            all_sites.append(rec)
        metadata['observer_date_utc']=datetime.now(timezone.utc).date().isoformat()
        metadata['falls_input']=Path(fp).name if fp and fp!='-' else ''
        metadata['snapshot_scope']='intermediate' if float(metadata['time_years']) else 'present'
        n=Counter()
        for k,(section,name,criterion) in spec.items():
            status,text=inventory.get(k,gap(k))
            n[status]+=1
            scale=k.isdigit() and 158<=int(k)<=165
            result.append(dict(island=metadata['island'],id=k,requirement=name,
                        evidence_status=status,observation=text,verdict='UNVERIFIED',
                        capability_or_scale='UNVERIFIED',
                        population='SCALE TEST' if scale else 'UNVERIFIED',
                        evidence_required=criterion,section=section,**{k:v for k,v in metadata.items() if k!='island'}))
        print(key,dict(n),'unverified',sum(n.values()),flush=True)
        del inventory
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    with open(out,'w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(result[0]))
        writer.writeheader()
        writer.writerows(result)
    file=Path(out)
    with open(file.with_name(file.stem+'-sites.csv'),'w',newline='',encoding='utf-8') as stream:
        names=dict.fromkeys(['run','kind','x_m','y_m','z_m'])
        for row in all_sites:names.update(dict.fromkeys(row))
        writer=csv.DictWriter(stream,fieldnames=list(names))
        writer.writeheader()
        writer.writerows(all_sites)
    display_table(out,summary)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('legacy',nargs='*')
    p.add_argument('--states',nargs='+')
    p.add_argument('--falls',nargs='+')
    p.add_argument('--out',type=Path)
    p.add_argument('--summary',type=Path)
    p.add_argument('--summarize',type=Path)
    a=p.parse_args()
    if a.summarize:
        display_table(a.summarize,a.summary or a.summarize.with_suffix('.md'))
        return
    if a.legacy:
        if len(a.legacy)%2!=1 or len(a.legacy)<3 or a.states or a.falls:
            p.error('Expected state(s), falls file(s) in the same order, and output CSV')
        n=len(a.legacy)//2
        a.states,a.falls,a.out=a.legacy[:n],a.legacy[n:-1],Path(a.legacy[-1])
    if not a.states:p.error('Use --states <state.npz> [...].')
    out=a.out or ROOT/'evidence'/'inventory.csv'
    process(a.states,a.falls,out,a.summary or out.with_suffix('.md'))

if __name__=='__main__':main()
