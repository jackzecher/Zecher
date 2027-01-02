"""Compare integrated forcing to a former coast without identifying terraces."""
from pathlib import Path
import sys,ast,json,hashlib
import numpy as np
from scipy.ndimage import binary_propagation, map_coordinates
from history import area,baseline,mean
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'engine'))
import world

def schedule(factor):
    # Parse the literal in the release entry point, not the engine's finer plan.
    plan=next(ast.literal_eval(x.value) for x in ast.parse((ROOT/'run.py').read_text()).body
              if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='PLAN')
    t=plan[0][0][3]
    segments=[]
    for j,stage in enumerate(plan):
        for pitch,end,dt,*_ in stage:
            while t<end-1:
                u=min(end,t+dt/(factor if j<3 else 1))
                segments.append((t,u))
                t=u
    assert t==0.
    return segments

def describe(a):
    if len(a)==0:return {'n':0}
    out=dict(n=len(a),mean=float(a.mean()))
    for k,v in zip(('min','p05','median','p95','max'),np.quantile(a,[0,.05,.5,.95,1])):
        out[k]=float(v)
    return out

def ocean(z):
    below=z<0.
    edge=below.copy()
    edge[1:-1,1:-1]=False
    return binary_propagation(edge,mask=below)

def crossings(z):
    sea=ocean(z)
    sites=[]
    for k in (0,1):
        i,j=np.where(np.diff(sea,axis=k))
        low=z[i,j]
        diff=z[i+(1-k),j+k]-low
        t=-low/diff
        assert ((0<=t)&(t<=1)).all()
        sites.append(np.array([i+(1-k)*t,j+k*t]))
    return np.concatenate(sites,axis=1)

def observe(folder,dest,seed):
    dest.mkdir(exist_ok=True,parents=True)
    src=folder/str(seed)/'stage6-hist.npz'
    with np.load(src) as f:t,z,sl=f['t'],f['bed'].astype(float),f['sea']
    assert t[-1]==0 and sl[-1]==0. and z.shape[1:]==(320,320)
    now=z[-1]
    geo=world.Geology(seed)
    y,x=(np.indices((320,320))+.5+80)*80
    xy=np.c_[x.ravel(),y.ravel()]
    g=geo.at(xy)
    weights=np.array(g['fu'])
    output=dict(seed=seed,archive_sha=hashlib.sha256(src.read_bytes()).hexdigest(),schedules={},snapshots=[])
    reference=np.array([area(q,-1.1e7,0.) for q in geo.faults])
    versions={}
    for factor in (1,2):
        steps=schedule(factor)
        coef=np.array([sum(baseline(q,a,b) for a,b in steps) for q in geo.faults])
        for a,b in steps[::7]+[steps[-1]]:
            u=geo.rate({**g,'z0':g['z0'][::701],'fu':weights[:,::701]},a,b)
            v=geo.sub+np.array([baseline(q,a,b) for q in geo.faults])@weights[:,::701]/(b-a)
            np.testing.assert_allclose(u,v,rtol=1e-12,atol=1.e-18)
        accum=np.array([sum(area(q,a,b) for a,b in steps) for q in geo.faults])
        truncation=np.max(abs((accum-reference)@weights))
        assert truncation<1.e-9
        versions[factor]=(coef-reference)@weights
        output['schedules'][factor]=dict(steps=len(steps),error_m=describe(versions[factor]),
            absolute_m=describe(abs(versions[factor])),exact_split_peak_m=float(truncation),
            coeff_error_yr=(coef-reference).tolist())
    output['schedule_change_m']=describe(abs(versions[1]-versions[2]))
    sample=lambda v,site:map_coordinates(v,site,order=1,mode='nearest')
    for age in (130000,125000,120000,0):
        j=int(np.argmin(abs(t+age)))
        start=float(t[j]);sites=crossings(z[j]-sl[j])
        a=start if age else -124750.
        uplift=mean(geo,g,a,0.).reshape(now.shape)
        rate=uplift*1000.
        low=(now>=2)&(now<60)
        high=(now>=200)&(now<600)
        # Exact source field at the subpixel crossings. Report grid interpolation error too.
        pos=((sites[::-1].T+.5+80)*80)
        coast=mean(geo,geo.at(pos),a,0.)*1000
        predicted=sl[j]-coast*start/1000
        present=sample(now,sites)
        result=dict(t_yr=int(start),interval_yr=int(-a),sea_m=float(sl[j]),
            coast_mm_yr=describe(coast),coast_over_044=int((coast>=.44).sum()),
            field_interp_peak_mm_yr=float(np.max(abs(coast-sample(rate,sites)))),
            low_mm_yr=describe(rate[low]),high_mm_yr=describe(rate[high]),
            high_low_ratio=float(np.median(rate[high])/np.median(rate[low])),
            land_mm_yr=describe(rate[now>0]),present_m=describe(present),
            predicted_m=describe(predicted),offset_m=describe(present-predicted),
            now_negative=int((present<0).sum()) if age else None,near_prediction_2m=int((abs(present-predicted)<=2).sum()))
        output['snapshots'].append(result)
        if age==125000:
            np.savez(dest/f'{seed}-map.npz',now=now,rate=rate,sites=sites,change=present-predicted,
                     error=versions[1].reshape(now.shape))
    (dest/f'{seed}.json').write_text(json.dumps(output,indent=1,allow_nan=False)+'\n')
    print(seed,output['schedules'][1]['absolute_m']['max'],
          [(r['t_yr'],r['coast_mm_yr']['median'],r['high_low_ratio']) for r in output['snapshots']],flush=True)

if __name__=='__main__':observe(*map(Path,sys.argv[1:3]),int(sys.argv[3]))

