"""Matched bare-relief plates. Keep key.json and input files hidden until ratings lock."""
from pathlib import Path
import argparse,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
from evaluate import ROOT,angles,evidence

def shade(z,dx,azimuth):
    """Single light at 40 degrees, no AO, colour, per-image equalization or z scaling."""
    az=np.deg2rad(azimuth)
    alt=np.deg2rad(40)
    dy,dz=np.gradient(z.astype(float),dx)
    dot=(np.sin(alt)+np.cos(alt)*(np.cos(az)*dy-np.sin(az)*dz))/np.sqrt(1+dy**2+dz**2)
    return Image.fromarray(np.rint(np.clip(45+202*dot,14,247)).astype(np.uint8))
def font(pt):
    try:return ImageFont.truetype('DejaVuSans.ttf',pt)
    except OSError:return ImageFont.load_default(size=pt)
def annotate(path,images,title,dx,tags,two=True):
    n=len(images)
    N=360 if two else 384
    width=2*N+18 if two else N
    gap=24
    rows=math.ceil(n/2)
    plate=Image.new('L',((width+gap)*2+gap,76+(N+64)*rows),color=247)
    d=ImageDraw.Draw(plate)
    d.text((gap,16),title,font=font(25),fill=22)
    for i,z in enumerate(images):
        x=gap+(i%2)*(width+gap)
        y=66+(i//2)*(N+64)
        d.text((x,y),tags[i],font=font(21),fill=16)
        for j,az in enumerate([315,65] if two else [315]):
            sample=shade(z,dx,az)
            plate.paste(sample.resize((N,N),Image.Resampling.BILINEAR),(x+j*(N+18),y+33))
    plate.save(path)
def control_page():
    with np.load(ROOT/'controls.npz') as a:
        annotate(ROOT/'references.png',list(a.values()),'23.04 km per panel   /   60 m grid   /   NW light',60,list(a.keys()),False)
def crop(z,y,x,n):
    return z[y-n//2:y+n//2,x-n//2:x+n//2]
def select_region(z,rng,target=None):
    """Draw a >400 m centre. In real controls, match highland fraction as closely as possible."""
    z=np.maximum(z,0)
    eligible=np.argwhere(z[80:305,80:305]>400)+80
    if not len(eligible): raise ValueError('No eligible upland centre')
    if target is not None:
        cover=ndi.uniform_filter((z>60).astype(float),size=160)
        diff=np.abs(cover[tuple(eligible.T)]-target)
        eligible=eligible[diff<=diff.min()+.02]
    y,x=map(int,eligible[rng.integers(len(eligible))])
    square=crop(z,y,x,160)
    return square,{'center_rc':[y,x],'upland_share':float((square>60).mean())}
def context(z):
    return float(np.median(angles(ndi.gaussian_filter(z.astype(float),10),1)[40:-40,40:-40]))
def render(seeds,runs,reach,out):
    out.mkdir(exist_ok=True,parents=True)
    hidden={}
    rng=np.random.default_rng(961204)
    region=[]
    local=[]
    with np.load(ROOT/'controls.npz') as d:
        for i,seed in enumerate(seeds):
            with np.load(runs/f'{seed}.npz') as source:
                assert float(source['dx'])==60.
                z=source['z']
            name=['Milford','Doubtful','Clinton','Haast'][i%4]
            model,place=select_region(z,rng)
            ref,realplace=select_region(d[name],rng,place['upland_share'])
            region.extend([(model,{'source':seed,'kind':'model',**place}),
                           (ref,{'source':name,'kind':'control',**realplace})])
    complete=sorted((ROOT/'cache').glob('patch_*.npy'))
    if not complete: raise ValueError('Run derive_linz.py once before rendering')
    bank={}
    for p in complete:
        patch=np.load(p)
        if (patch>0).mean()>=.95:
            bank[p.stem]=(patch,context(patch))
    for seed in seeds:
        filename=reach/f'{seed}_1.npz'
        with np.load(filename) as d: z=d['z'].astype(float)
        if z.shape==(601,601): z=.25*(z[:-1,:-1]+z[1:,:-1]+z[:-1,1:]+z[1:,1:])
        assert z.shape==(600,600)
        sample=crop(z,300,300,360)
        angle=context(sample)
        name=min(bank,key=lambda k:abs(bank[k][1]-angle))
        counterpart,ca=bank.pop(name)
        _,x,y=name.split('_')
        local.extend([(sample,{'source':seed,'kind':'model','rank':1,'local_center_rc':[300,300],'broad_median_deg':angle}),
                      (counterpart,{'source':'CB08_10000_0104','kind':'control','tile_center_rc':[int(y)+300,int(x)+300],'broad_median_deg':ca})])
    for key,name,dx,width,items in [('R','9.60 km',60,160,region),('V','360 m',1,360,local),('L','96 m',1,96,local)]:
        order=np.random.default_rng(314594+ord(key)).permutation(len(items))
        tags=[f'{key}{j+1}' for j in range(len(items))]
        images=[]
        for j,index in enumerate(order):
            z,info=items[index]
            zz=crop(z,*[s//2 for s in z.shape],width)
            hidden[tags[j]]={**info,'dx_m':dx,'width_m':dx*width,'z_sha256_f64le':evidence(zz)}
            images.append(zz)
        annotate(out/f'{key}.png',images,f'{name} per view    /    {dx} m grid    /    left NW light    /    right ENE light',dx,tags)
    (out.parent/'key.json').write_text(json.dumps(hidden,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--runs',type=Path,default=ROOT.parent/'runs')
    p.add_argument('--reach',type=Path,default=ROOT.parent/'reach'/'out')
    p.add_argument('--seeds',nargs='+')
    p.add_argument('--out',type=Path,default=ROOT/'blind')
    args=p.parse_args()
    control_page()
    if args.seeds: render(args.seeds,args.runs,args.reach,args.out)
