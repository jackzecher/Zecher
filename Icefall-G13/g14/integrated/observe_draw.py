"""Read-only P1 observers, run separately on archived states. No physics imports."""
import json,argparse
from pathlib import Path
import numpy as np
import audit
from audit import digest,write,YEAR
from gauge import read

ROSTER=(67522974,987628098,479094126,443250569,926909753,339434402)
TASKS=('state','grid','paired','summits','fine','annual','habitat','valleys')

# Same selection as the first part of audit.chosen. Fresh draws have no
# earlier defect coordinates. Keep the full random, strata and worst groups.
def locations(x,worst):
    from audit import local_slopes,YEAR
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
    return dict(area=random,stratified=layers,missing=missing,worst=bad)

def state(w,s,raw,a):
    from types import SimpleNamespace
    from valleys import drainage,scars
    with np.load(raw,allow_pickle=False) as f:x=dict(f)
    if any(not np.isfinite(z).all() for z in x.values()):raise ValueError('nonfinite')
    if not (x['t']==0 and int(x['seed'])==s and x['pitch']==20. and x['step']==865 and x['level']==1.):
        raise ValueError('world')
    z=x['f_bed']
    m=x['l_mode']
    sea=x['l_ocean']!=0
    land=~sea
    r=x['l_rec']
    q=x['l_Q']
    wt,border=audit.ocean_test(x,0.)
    balance,net,basin=audit.equations(x)
    grade,dry,diff=audit.grades(z,sea,m,r,q)
    if abs(grade['flow_weighted']-x['reversed_routed'])>1.e-12:raise ArithmeticError('receivers')
    head=x['l_w']
    exposed=land&(m!=1)&(head<=z+x['l_H'])
    view=SimpleNamespace(**x)
    owner,summary=drainage(view,exposed,q/YEAR)
    np.testing.assert_array_equal(owner,basin)
    age=-read(raw.with_name('stage5.json'))['time']
    history=scars(view,exposed,age)
    led=x['led']
    residual=np.abs(led[:,5])
    scale=np.maximum.reduce([abs(led[:,3]),abs(led[:,4]),abs(led[:,3]-led[:,4]+led[:,5])])
    levels=head[r]-head
    report=dict(seed=s,input=digest(raw),nodes=len(r),land_km2=x['area'][land].sum()/1.e6,
        highest_m=z.max(),area_error_m2=x['area'].sum()-38400.**2,negative_stock=(x['f_sed']<0).sum(),
        rim_high=border,sea_disagreement=(wt!=sea).sum(),closing=grade,water=balance,
        adverse_head_1um=np.sum(land&(levels>1.e-6)),largest_head_rise_m=levels[land].max(initial=0.),
        clipping_m3=led[:,8].sum(),steps_clipped=(led[:,8]>0).sum(),max_passes=led[:,9].max(),
        over_solid_limit=(residual>.001*scale).sum(),basins=summary,scars=history)
    write(a/'state.json',report)
    worst=dict(current_rise=(dry,diff),hydraulic_rise=(land,levels),local_abs_residual=(land,np.abs(net)),
        loose_depth=(land,x['f_sed']),spill_depth=(land&(m!=1),np.where(sea,0.,head-z)),
        supplied_descent=(dry&(q>=.03*YEAR),-diff))
    write(a/'sites.json',dict(seed=s,input=report['input'],**locations(x,worst)))

def grid(w,s,raw,a):
    from screens import measure
    files=measure.check_reference()
    ref,_=measure.B.load_reference()
    data,grids,sections,junctions=measure.native(raw,s,ref)
    data.update(source='I5 archived mesh. Original G13 evaluator.',reference_files=files)
    with (a/'supports.npz').open('xb') as f:
        np.savez_compressed(f,**grids,sections=sections,junctions=junctions)
    data['support_sha256']=digest(a/'supports.npz')
    write(a/'screens.json',data)

def fine_grid(raw,a):
    from fine_native import plane_test,sample,fine,measure
    plane_test()
    ref=measure.check_reference()
    sites=fine.rank(raw)
    with np.load(raw) as x:
        xy=x['xy'];tri=x['tri'];z=x['f_bed'];land=xy[x['l_ocean']==0]
    offset=80.*np.rint(((land.min(0)+land.max(0))*.5-12800.)/80.)
    grids={}
    for p in sites:
        if p['node'] is None:continue
        np.testing.assert_allclose(np.array(p['original_xy_m'])+offset,xy[p['node']],rtol=0.,atol=1.e-9)
        x,y=np.array([p['x'],p['y']])+offset
        f,_=sample(xy,tri,z,x,y,p['N'],p['dx'])
        grids[p['n']]=f.astype('<f4')
    r=fine.measure(sites,grids)
    r.update(source=digest(raw),reference=ref,offset_m=offset,method='Original site rules on the resampled native I5 mesh.')
    write(a/'fine.json',r)

def run(w,s,task):
    raw=w/'primary'/str(s)/'stage6.npz'
    a=w/'audits'/str(s)
    a.mkdir(parents=True,exist_ok=True)
    sha=digest(raw)
    if sha!=read(raw.with_suffix('.json'))['files'][raw.name]:raise ValueError('state identity')
    if s in ROSTER:
        r=read(raw.with_name('finished.json'))
        if r['state']!=sha or r['seed']!=s:raise ValueError('incomplete formation')
    if task=='state':state(w,s,raw,a)
    elif task=='grid':grid(w,s,raw,a)
    elif task=='paired':
        import pairing
        pairing.run(w,s,a/'pair.json')
    elif task=='summits':
        import summits
        summits.run(w,s,a/'summits.json')
    elif task=='fine':fine_grid(raw,a)
    elif task=='annual':
        import water
        water.run(w,s,True)
    elif task=='habitat':
        import cover
        cover.run(w/'primary',w/'supply',s,a)
    elif task=='valleys':
        import valleys
        valleys.run(w,s,a/'summits.json',a/'valleys.json')
    else:raise ValueError(task)
    if digest(raw)!=sha:raise ValueError('changed terrain')
    print('checked',s,task,sha,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=ROSTER+audit.SEEDS)
    p.add_argument('task',choices=TASKS)
    run(**vars(p.parse_args()))
