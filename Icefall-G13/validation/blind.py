"""Prospectively matched terrain diagnostics at 60 m support. No repeat crops.
Only the images in plates/ and RATE.md go to the reviewers. Never send the key first.
"""
import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.spatial import cKDTree
from reference.benchmark import evaluate as B
ROOT=Path(__file__).resolve().parents[1]
SEED=130917
TOL=np.array([.035,.035,4.5,.30])
STAGES=((160,'both'),(80,'both'),(40,'both'))
# Area and gentle shares, mean positive-cell slope, natural log of elevation SD.
def candidates(z,n):
    z=np.maximum(0,z.astype(float))
    s=B.angles(z,60.)
    starts=np.arange(0,len(z)-n+1,4)
    y,x=np.meshgrid(starts,starts,indexing='ij')
    y=y.ravel();x=x.ravel()
    def count(a):
        summed=np.pad(a.astype(float),((1,0),(1,0))).cumsum(axis=0).cumsum(axis=1)
        return summed[y+n,x+n]-summed[y,x+n]-summed[y+n,x]+summed[y,x]
    k=count(z>0);safe=np.maximum(k,1)
    f=np.column_stack([k/(n*n),count((z>0)&(s<8))/safe,count((z>0)*s)/safe,
       .5*np.log(np.maximum(1.,count(z*z)/safe-(count(z)/safe)**2))])
    good=f[:,0]>=.55
    return np.column_stack([y,x])[good],f[good]

def admissible(which,coords,n,occupied):
    ok=np.ones(len(coords),bool)
    for src,y,x,size in occupied:
        if src==which:
            ok&=((coords[:,0]>=y+size)|(coords[:,0]+n<=y)|(coords[:,1]>=x+size)|(coords[:,1]+n<=x))
    return ok

def match(name,models,real,occupied,n,coast,rng):
    scene='coast' if coast else 'inland'
    loc,feat=models[name]
    allowed=(feat[:,0]<1)==coast
    choice=allowed&admissible(name,loc,n,occupied)
    eligible=np.flatnonzero(choice)
    cf=[];cr=[];cs=[]
    for key,(coords,f) in real.items():
        valid=((f[:,0]<1)==coast)&admissible(key,coords,n,occupied)
        if valid.any():
            cf.append(f[valid]);cr.append(coords[valid]);cs.extend([key]*int(valid.sum()))
    info=dict(model=name,scene=scene,side_m=n*60,original_candidates=int(allowed.sum()),
              nonoverlapping_models=len(eligible),available_controls=len(cs),
              matching_model_windows=0,paired=False)
    if not len(eligible) or not cf:return info,None
    ref=np.vstack(cf)
    chart=cKDTree(ref/TOL)
    dist,idx=chart.query(feat[eligible]/TOL,p=np.inf,distance_upper_bound=1.)
    ok=eligible[np.isfinite(dist)]
    info['matching_model_windows']=len(ok)
    if not len(ok):return info,None
    # Uniform conditional sample over eligible generated windows. Use closest accepted control.
    a=int(rng.choice(ok))
    nearby=chart.query_ball_point(feat[a]/TOL,r=1.,p=np.inf)
    score=np.sum(((ref[nearby]-feat[a])/TOL)**2,axis=1)
    b=nearby[int(np.argmin(score))]
    ms=tuple(map(int,loc[a]));rs=tuple(map(int,np.vstack(cr)[b]))
    delta=feat[a]-ref[b]
    assert (abs(delta)<=TOL+1e-10).all()
    info.update(paired=True,difference=delta.tolist(),eligible_control_windows=len(nearby))
    occupied.extend([(name,*ms,n),(cs[b],*rs,n)])
    return info, [dict(source=name,model=True,top_left_rc=ms,features=feat[a].tolist()),
                  dict(source=cs[b],model=False,top_left_rc=rs,features=ref[b].tolist())]

def shade(z,dx,azimuth):
    altitude,az=np.deg2rad([40.,azimuth])
    y,x=np.gradient(np.maximum(z,0.),dx)
    dot=(np.sin(altitude)+np.cos(altitude)*(np.cos(az)*y-np.sin(az)*x))/np.sqrt(1+x*x+y*y)
    gray=np.clip(45+202*dot,14,247).astype('u1')
    a=np.repeat(gray[...,None],3,axis=2)
    a[z<=0]=np.array([21,51,69],dtype='u1')
    return Image.fromarray(a)

def plate(out,fields,n,crops,rng):
    if not crops:return {}
    size=314;dw=size*2+13;pad=21
    img=Image.new('RGB',(2*dw+3*pad,61+math.ceil(len(crops)/2)*(size+53)),(248,248,245))
    draw=ImageDraw.Draw(img)
    def font(px):
        try:return ImageFont.truetype('DejaVuSans.ttf',px)
        except OSError:return ImageFont.load_default(size=px)
    draw.text((pad,13),f'{n*.06:.1f} km squares    /    60 m samples    /    two lights per site',fill='#1a232a',font=font(24))
    ids={}
    for i,idx in enumerate(rng.permutation(len(crops))):
        site=crops[idx]
        label=f'{n*60}'+chr(65+i)
        row,col=site['top_left_rc']
        z=fields[site['source']][row:row+n,col:col+n]
        turns=int(rng.integers(4));mirror=bool(rng.integers(2))
        data=np.rot90(z[:,::-1] if mirror else z,turns)
        x=pad+(i%2)*(dw+pad);y=61+(i//2)*(size+53)
        draw.text((x,y),label,fill='#162835',font=font(19))
        for j,az in enumerate([315,65]):
            img.paste(shade(data,60,az).resize((size,size),Image.Resampling.BILINEAR),(x+j*(size+13),y+28))
        ids[label]=dict(**site,mirror=mirror,quarter_turns_ccw=turns,
           z_sha256_f64le=B.evidence(np.maximum(data,0)))
    img.save(out/f'plates/{n*60}m.png')
    return ids

def summary(items):
    if not items:return None
    a=np.array([x['features'] for x in items.values()])
    y=np.array([x['model'] for x in items.values()])
    # Repeat the Gen12 post hoc label leakage check on new data. It is a warning, never a filter.
    heuristic=(a[:,0]<1)&(a[:,1]>.154)
    sep=[]
    for i in range(a.shape[1]):
        pred=a[:,i,None]>a[None,:,i]
        acc=(pred==y[:,None]).mean(axis=0)
        sep.append(float(max(acc.max(),1.-acc.min())))
    return dict(gen12_leak_test=float((heuristic==y).mean()),best_posthoc_threshold_accuracy=sep,
        generated_mean=a[y].mean(0).tolist(),observed_mean=a[~y].mean(0).tolist())

def render(folder,seeds,out):
    grids={s:np.load(folder/f'{s}-grid.npz')['z'] for s in seeds}
    with np.load(B.ROOT/'controls.npz') as f:controls={n:z.astype(float) for n,z in f.items()}
    (out/'plates').mkdir(parents=True,exist_ok=True)
    occupied=[];stats=[];labels={}
    rng=np.random.default_rng(SEED)
    for n,_ in STAGES:
        models={k:candidates(z,n) for k,z in grids.items()}
        real={k:candidates(z,n) for k,z in controls.items()}
        chosen=[]
        requests=[(k,coast) for coast in (False,True) for k in grids]
        for j in rng.permutation(len(requests)):
            k,coast=requests[j]
            info,pair=match(k,models,real,occupied,n,coast,rng)
            info.update(id=len(stats))
            stats.append(info)
            if pair:
                for place in pair:chosen.append(dict(**place,pair=info['id']))
        labels.update(plate(out,{**grids,**controls},n,chosen,rng))
    for i,(k,y,x,n) in enumerate(occupied):
        assert admissible(k,np.array([[y,x]]),n,occupied[:i])[0]
    record={'salt':SEED,'calipers':TOL.tolist(),'variables':['land','gentle_among_land','mean_land_slope_deg','log_land_sd_m'],
        'key':labels,'all_requests':stats,'feature_leakage':summary(labels),
        'protocol':'Diagnostic, no matched fine-scale claims. Unsampled environments are missing evidence.'}
    (out/'key.json').write_text(json.dumps(record,indent=2)+'\n')
    print('Requested and obtained pairs at each side length')
    for n,_ in STAGES:
        valid=[r for r in stats if r['side_m']==n*60]
        print(n*60,len(valid),sum(r['paired'] for r in valid))
    print('Label leakage diagnostic',record['feature_leakage'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,default=ROOT/'evidence'/'validation')
    p.add_argument('--seeds',nargs='+',default=['281115','321492'])
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    render(args.folder,args.seeds,args.out or args.folder/'blind')
