"""Read-only checks of I1. The generator and its shared objects are never imported."""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

HOME=Path(__file__).resolve().parents[2]
YEAR=31560000.
SEEDS=(281115,321492)
OLD_LINKS={281115:(15175,15177),321492:(23466,23468)}

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def write(file,obj):
    def scalar(x):
        if isinstance(x,np.generic):return x.item()
        if isinstance(x,np.ndarray):return x.tolist()
        raise TypeError(type(x))
    with file.open('x') as f:
        json.dump(obj,f,indent=2,default=scalar,allow_nan=False)
        f.write('\n')

def at_stage(folder,n):
    meta=json.loads((folder/f'stage{n}.json').read_text())
    for name,h in meta['files'].items():
        if digest(folder/name)!=h:raise ValueError('changed file '+name)
    with np.load(folder/f'stage{n}.npz',allow_pickle=False) as a:
        data=dict(a)
    with np.load(folder/f'stage{n}-restart.npz',allow_pickle=False) as z:
        data.update({k:z[k] for k in z.files if k.startswith('old_')})
    if any(not np.isfinite(a).all() for a in data.values()):raise ValueError('nonfinite input')
    if hashlib.sha256(data['f_bed'].tobytes()).hexdigest()!=meta['bed_sha256']:
        raise ValueError('bed hash')
    return data,meta

def rooted(rec,order,sea):
    # Verify topological order, including duplicate indices. Pointer doubling
    # labels every donor by its last terrestrial vertex without trusting order.
    n=len(rec)
    if len(order)!=n or rec.min()<0 or rec.max()>=n or order.min()<0 or order.max()>=n:
        raise ValueError('out of bounds')
    ind=np.arange(n,dtype=np.int32)
    if (np.bincount(order,minlength=n)!=1).any():raise ValueError('bad permutation')
    place=np.empty_like(ind)
    place[order]=ind
    if (place[rec[~sea]]>=place[~sea]).any() or (rec[sea]!=ind[sea]).any():
        raise ValueError('internal termination or cycle')
    basin=np.where(sea[rec],ind,rec)
    for _ in range(n.bit_length()):
        new=basin[basin]
        if np.array_equal(basin,new):break
        basin=new
    if not sea[rec[basin]].all():raise ValueError('incomplete drainage')
    return basin

def grades(z,sea,mode,r,q):
    land=(~sea)&(mode==0)
    eligible=land&land[r]&(r!=np.arange(len(r)))
    rise=z[r]-z
    bad=eligible&(rise>.08)
    return dict(eligible=eligible.sum(),positive_links=np.sum(eligible&(q>0)),
                over_8cm=bad.sum(),over_5cm=np.sum(eligible&(rise>.05)),
                over_1um=np.sum(eligible&(rise>1.e-6)),
                maximum_rise_m=rise[eligible].max(initial=0.),
                flow_weighted=q[bad].sum()/max(q[eligible].sum(),1.e-9)),eligible,rise

def ocean_test(x,sea_level):
    z=x['f_bed']
    ice=np.where(x['l_H']>5,x['l_H'],0)
    rim=x['rim']!=0
    eligible=rim|((z<sea_level)&(ice<1.12*(sea_level-z)))
    # Flood rim-connected submerged components on the undirected adjacency.
    p=x['p']; nb=x['nb']
    g=csr_matrix((np.ones(len(nb),'u1'),nb,p),shape=(len(z),)*2)
    _,labels=connected_components(g[eligible][:,eligible],directed=False)
    wet=np.zeros(len(z),bool)
    wet[eligible]=np.isin(labels,np.unique(labels[rim[eligible]]))
    return wet, np.count_nonzero(rim&(z>=sea_level))

def equations(x):
    q=x['l_Q']; r=x['l_rec']; sea=x['l_ocean']>0
    area=x['area']; land=~sea
    src=x['l_run']*area*land
    basin=rooted(r,x['l_ord'],sea)
    mouth=land&sea[r]
    net=src+np.bincount(r[land],q[land],minlength=len(r))-q
    by_basin=np.bincount(basin,src,minlength=len(r))
    residual=q[mouth]-by_basin[mouth]
    return dict(local_source_m3yr=src.sum(),delivered_m3yr=q[mouth].sum(),
                local_max_abs_m3yr=np.abs(net).max(initial=0.),
                basin_max_abs_m3yr=np.abs(residual).max(initial=0.),
                negative_Q=(q<0).sum(),negative_inputs=(src<0).sum(),
                basin_count=mouth.sum(),positive_basin_count=(q[mouth]>0).sum(),
                missing_receiver=np.sum((r<0)|(r>=len(r))),
                interior_terminations=np.sum(land&(r==np.arange(len(r))))),net,basin

def maximum_source_path(x,basin):
    q,r,sea=x['l_Q'],x['l_rec'],x['l_ocean']!=0
    mouth=np.flatnonzero((~sea)&sea[r])
    outlet=mouth[q[mouth].argmax()]
    trunk=[int(outlet)]
    members=np.flatnonzero(basin==outlet)
    # Stable donor lists, with vertex order as tie break.
    order=members[np.argsort(r[members],kind='stable')]
    rs=r[order]
    for _ in range(len(order)):
        i=trunk[-1]
        choices=order[np.searchsorted(rs,i):np.searchsorted(rs,i,side='right')]
        if not len(choices):break
        trunk.append(int(choices[q[choices].argmax()]))
    ids=np.asarray(trunk[::-1])
    if not np.array_equal(r[ids[:-1]],ids[1:]):raise ArithmeticError('gap')
    return dict(outlet=int(outlet),marine_receiver=int(r[outlet]),source=int(ids[0]),
                vertices=len(ids),area_km2=x['area'][members].sum()/1e6,
                length_to_marine_vertex_m=x['l_len'][ids].sum(),q_m3s=q[outlet]/YEAR,
                source_direct_m3s=x['l_run'][ids[0]]*x['area'][ids[0]]/YEAR,
                ids=ids.tolist())

def audit(x,meta):
    z=x['f_bed']; area=x['area']; r=x['l_rec']; sea=x['l_ocean']!=0
    q=x['l_Q']; w=x['l_w']; mode=x['l_mode']; land=~sea
    wet,border=ocean_test(x,meta['survey_sea'])
    budget,net,basin=equations(x)
    old,eo,ro=grades(z,x['old_ocean']!=0,x['old_mode'],x['old_rec'],x['old_Q'])
    new,en,rn=grades(z,sea,mode,r,q)
    for k,g in [('reversed_step',old),('reversed_routed',new)]:
        if abs(float(x[k])-g['flow_weighted'])>1.e-12:raise ValueError(k+' drift')
    if abs(old['flow_weighted']-x['led'][-1,20])>1.e-12:raise ValueError('ledger drift')
    rise=w[r]-w
    down=r==x['old_rec']
    problem=eo&(ro>.08)
    m=np.where(sea,0,w-z)
    summary=dict(stage=meta['stage'],step=meta['step'],time=meta['time'],bed_sha256=meta['bed_sha256'],
         seed=int(x['seed']),nodes=len(r),survey_sea_m=meta['survey_sea'],step_sea_m=meta['step_sea'],
         nonmarine_km2=area[land].sum()/1.e6,crest_m=z.max(),min_sed_m=x['f_sed'].min(),
         area_error_m2=area.sum()-38400.**2,rim_at_or_above_sea=border,
         ocean_mismatches=np.sum(sea!=wet),opening=old,current=new,
         old_over_8cm_still_same_dry_edge=np.sum(problem&down&en),
         old_over_8cm_now_marine=np.sum(problem&(sea|sea[x['old_rec']])),
         uphill_hydraulic_count_1um=np.sum(land&(rise>1.e-6)),
         uphill_hydraulic_max_m=rise[land].max(initial=0),
         local_annual=budget,highest_outlet=maximum_source_path(x,basin) if land.any() else None)
    return summary,basin,dict(opening_rise=(eo,ro),current_rise=(en,rn),
        hydraulic_rise=(land,rise),local_abs_residual=(land,np.abs(net)),
        loose_depth=(land,x['f_sed']),spill_depth=(land&(mode!=1),m),
        supplied_descent=(en&(q>=.03*YEAR),-rn))

def local_slopes(x):
    p,nb,L=x['p'],x['nb'],x['L']
    z=x['f_bed']
    if (np.diff(p)<=0).any() or (L<=0).any():raise ValueError('degenerate mesh')
    grade=np.abs(z[nb]-np.repeat(z,np.diff(p)))/L
    return np.rad2deg(np.arctan(np.maximum.reduceat(grade,p[:-1])))

def chosen(x,meta,worst,folder):
    import csv
    seed=int(x['seed']); xy=x['xy']; z=x['f_bed']; area=x['area']
    slope=local_slopes(x)
    sea=x['l_ocean']!=0
    coast=np.logical_or.reduceat(sea[x['nb']],x['p'][:-1])
    land=~sea
    pond=land&(x['l_mode']!=1)&(x['l_w']-z>=.05)
    dry=land&~pond&(x['l_H']<=5)
    loose=x['f_sed']; q=x['l_Q']/YEAR
    strata={'Shore':land&coast,'Gentle lowland':dry&(z<200)&(slope<8),
        'Sloping lowland':dry&(z<200)&(slope>=8),'Mid elevation':dry&(z>=200)&(z<=600),
        'High ground':dry&(z>600),'Steep':dry&(slope>50),'Thick cover':dry&(loose>=1),
        'Thin cover':dry&(loose<.05),'Former or present ice':land&(x['f_peakice']>5),
        'Spill basin':pond,'Small river':dry&(q>=.03)&(q<.3),'Larger river':dry&(q>=.3)}
    def site(i,label,**kw):
        return dict(label=label,node=int(i),x_m=xy[i,0],y_m=xy[i,1],z_m=z[i],**kw)
    def draw(group,masks,n):
        rng=np.random.Generator(np.random.PCG64([20270101,seed,group]))
        seen=np.zeros(len(xy),bool)
        rows=[]; missing=[]
        for j in range(n*len(masks)):
            name=list(masks)[j%len(masks)]
            ix=np.flatnonzero(masks[name]&~seen)
            if not len(ix):
                if j<len(masks):missing.append(name)
                continue
            weights=area[ix]; base=weights.sum()
            i=rng.choice(ix,p=weights/base)
            seen[i]=True
            rows.append(site(i,name,eligible_area_m2=base,draw_weight=area[i]/base))
            if len(rows)==n:break
        if len(rows)!=n:raise ValueError('insufficient unique sites')
        return rows,missing
    random,_=draw(1,{'Area draw':land},12)
    layers,missing=draw(2,strata,12)
    bad=[]
    for name,(mask,v) in dict(**worst,slope_deg=(land,slope)).items():
        ix=np.flatnonzero(mask)
        if len(ix):
            i=ix[v[ix].argmax()]
            bad.append(site(i,name,value=v[i]))
        else:bad.append(dict(label=name,node=None))
    anchors=[]
    with np.load(folder/'stage1.npz',allow_pickle=False) as past:
        for i in OLD_LINKS[seed]:anchors.append(('T19 edge '+str(i),past['xy'][i]))
        for i in ({281115:[19980,21705],321492:[14979,21372]}[seed]):
            anchors.append(('Early mesh '+str(i),past['xy'][i]))
    prior=HOME/'evidence/validation'/f'{seed}-sites.json'
    origin=json.loads((HOME/f'evidence/hydrograph/{seed}-stage6/audit.json').read_text())['origin_m']
    for a in json.loads(prior.read_text()):
        if a.get('x') is not None:
            anchors.append(('Earlier '+a['n'],np.array([a['x'],a['y']])+origin))
    with (HOME/'g14/terraincheck/evidence/sites.csv').open() as f:
        for row in csv.DictReader(f):
            if row['seed']==str(seed) and row['column'] in ('G13','F1'):
                anchors.append((row['case']+' '+row['column'],(float(row['x_m']),float(row['y_m']))))
    # The 30 m control mesh differs from the closing mesh. Use the surveyed
    # coordinates from the actual published inventory, never equal node numbers.
    import gzip
    with gzip.open(HOME/'g14/till/evidence/inventory.json.gz','rt') as f:
        inventory=json.load(f)
    need={281115:{280493,232999},321492:{237598,241412,170718}}[seed]
    points={}
    def extract(v):
        if isinstance(v,list):
            for a in v:extract(a)
        elif isinstance(v,dict):
            if {'node','x','y'}<=v.keys() and v['node'] in need:
                value=v['x'],v['y']
                if points.setdefault(v['node'],value)!=value:raise ValueError('ambiguous inventory')
            for a in v.values():extract(a)
    extract(inventory)
    if need!=points.keys():raise ValueError('missing archived control')
    for k in sorted(points):anchors.append(('Ice load '+str(k),points[k]))
    if seed==281115:
        # Prior watershed field kit, float32 mesh positions, and review site.
        anchors.extend([('Earlier ice source 510681',(19211.515625,19079.359375)),
                        ('Glacial depression',(21500.,17300.))])
    known=[]; used=set()
    for label,coord in anchors:
        if tuple(coord) in used:continue
        used.add(tuple(coord))
        d=np.hypot(*(xy-coord).T)
        i=d.argmin()
        if d[i]>60:raise ValueError(('prior outside two 30 m samples',label,d[i]))
        known.append(site(i,label,requested_xy_m=coord,offset_m=d[i]))
    return dict(seed=seed,bed_sha256=meta['bed_sha256'],area=random,stratified=layers,missing=missing,
                worst=bad,prior=known)

def main(folder,out,n):
    out.mkdir(exist_ok=True,parents=True)
    try:
        x,meta=at_stage(folder,n)
        report,basin,worst=audit(x,meta)
    except Exception as e:
        write(out/f'audit{n}-failed.json',dict(stage=n,error=repr(e)))
        raise
    if n==6:
        write(out/'sites.json',chosen(x,meta,worst,folder))
    write(out/f'audit{n}.json',report)
    print(folder.name,n,report['nonmarine_km2'],report['crest_m'],report['opening']['over_8cm'],
          report['current']['over_8cm'],report['ocean_mismatches'],report['local_annual']['local_max_abs_m3yr'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('n',type=int,choices=range(1,7))
    main(**vars(p.parse_args()))
