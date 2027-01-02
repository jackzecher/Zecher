"""Map-site selection and rendering for L1."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont

import compare as c
import survey as s

ROOT=Path(__file__).resolve().parents[2]
STEP=60
RADIUS=24
BLOCK=2*RADIUS+1
NAMES=('G13','F1',*c.REFS)


class Grid:
    def __init__(self, raw, digest):
        from hashlib import sha256
        s.verify(sha256(raw.astype('<f8').tobytes()).hexdigest()==digest,'input differs')
        z=self.z=np.maximum(raw.astype(float),0.)
        self.slope=s.angles(z,STEP)
        self.bin=np.searchsorted(s.BREAKS,self.slope,side='right')
        self.high,self.low,self.key=s.parent(z,STEP)
        self.rms=s.plane(z)
        self.eligible=((z>=2)&(z<=200)&s.inset(z.shape,RADIUS)&
                       (ndi.minimum_filter(z,5)>=2)&(self.slope>=4)&(self.slope<12))

    def patch(self,pos):
        row,col=pos
        return np.s_[row-RADIUS:row+RADIUS+1,col-RADIUS:col+RADIUS+1]

    def describe(self,pos):
        patch=self.patch(pos)
        return dict(row=int(pos[0]),col=int(pos[1]),height_m=self.z[pos],
                    high=self.high[pos],low=self.low[pos],annulus_bin=f'{self.key[pos]:03}',
                    slope_deg=self.slope[pos],slope_bin=self.bin[pos],rms_m=self.rms[pos],
                    low_covered=bool(2<=self.z[pos]<=200),
                    ramp_eligible=bool(self.eligible[pos]),
                    relief_m=float(np.ptp(self.z[patch])))


def target(g,q):
    x=np.where(g.eligible,g.rms,np.nan)
    want=np.nanpercentile(x,q)
    return np.unravel_index(np.nanargmin(np.abs(x-want)), x.shape),want


def matched(ref,g,pos):
    valid=ref.eligible & (ref.bin==g.bin[pos]) & (ref.key==g.key[pos])
    if not valid.any():
        return None,0,None
    loss=((ref.z-g.z[pos])/20)**2+((ref.high-g.high[pos])/.1)**2+((ref.low-g.low[pos])/.1)**2
    pt=np.unravel_index(np.argmin(np.where(valid,loss,np.inf)),valid.shape)
    return pt,int(valid.sum()),loss[pt]


def choose(seed,grids):
    g=grids['G13']
    first={}
    for q in (50,10):
        pos,want=target(g,q)
        for name,grid in grids.items():
            point,n,loss=(pos,int(g.eligible.sum()),None) if name=='G13' else (
                (pos,None,None) if name=='F1' else matched(grid,g,pos))
            row=dict(seed=seed,q=q,target_rms_m=want,field=name,candidates=n,cost=loss)
            if point is not None:
                row.update(grid.describe(point))
                if name in first:
                    row['overlap_with_median']=np.prod([max(0,BLOCK-abs(i-j)) for i,j in zip(first[name],point)])/BLOCK**2
                if q==50:
                    first[name]=point
            yield row


def load(seed,summary,fabric):
    grids={}
    for role in NAMES[:2]:
        label=f'{role}-{seed}'
        record=c.read(summary/(label+'.json'),role,seed)
        with np.load(fabric/label/'support.npz',allow_pickle=False) as src:
            grids[role]=Grid(src['z'],record['surface_sha256'])
    with np.load(ROOT/'validation/reference/benchmark/controls.npz',allow_pickle=False) as src:
        for name in c.REFS:
            record=c.read(summary/(name+'.json'),name)
            grids[name]=Grid(src[name],record['surface_sha256'])
    return grids


PAPER = '#f9f8f1'
INK = '#142b34'
SOFT = '#41606b'
LINE = '#ccd7d7'
RULE = '#08747c'
SHADES = ('#04354b','#f7eaac','#e4b45a','#91c798','#369685','#265c58','#bc6949','#64394d')
CLASSES = ('≤ 0 m', '< 2°', '2–4°', '4–6°', '6–8°', '8–12°', '12–20°', '≥ 20°')


def plate(g,pos):
    # 315° clockwise from north. North corresponds to decreasing row.
    cut=g.patch(pos)
    dy,dx=np.gradient(g.z,STEP)
    h=np.radians(40.)
    dot=(np.sin(h)+(dx+dy)*np.cos(h)/np.sqrt(2))/np.sqrt(1+dx*dx+dy*dy)
    gray=np.rint(255*np.clip(.08+.9*dot[cut],.04,.98)).astype('u1')
    water=g.z[cut]<=0
    ramp=np.array([tuple(bytes.fromhex(k[1:])) for k in SHADES],np.uint8)
    shade=np.repeat(gray[:,:,None],3,2)
    shade[water]=ramp[0]
    color=ramp[np.where(water,0,1+g.bin[cut])]
    return [Image.fromarray(x).resize((196,196),Image.Resampling.NEAREST) for x in (shade,color)]


def label(ctx,x,y,text,px,bold=False,fill=INK,anchor='la'):
    face='DejaVuSans'+('-Bold' if bold else '')+'.ttf'
    font=ImageFont.truetype(face,px)
    ctx.text((x,y),text,fill,font=font,anchor=anchor)


def render(seed,g,rows,path):
    image=Image.new('RGB',(1800,990),PAPER)
    draw=ImageDraw.Draw(image)
    t=lambda *a,**kw:label(draw,*a,**kw)
    t(40,22,'Low hills at a common scale',36,True)
    t(1755,23,f'{seed}     /     60 m grid',26,True,RULE,'ra')
    t(42,75,'Two G13 sites selected by departure from a plane. F1 stays at the same coordinates. Mainland matches use the surroundings and centre slope.',20,False,SOFT)
    titles=['G13','F1','Haast','Milford']
    for i,q in enumerate((50,10)):
        y=126+i*344
        caption='Median departure' if q==50 else 'Low departure  ·  10th percentile'
        t(42,y,caption,24,True,RULE)
        draw.line((505,y+18,1758,y+18),LINE,2)
        for j,name in enumerate(titles):
            row,=[x for x in rows if x['q']==q and x['field']==name]
            x=42+434*j
            t(x,y+46,name,21,True)
            if 'row' not in row:
                draw.rectangle((x,y+83,x+407,y+278),'#efeee7')
                t(x+204,y+175,'No matching centre',18,False,SOFT,'mm')
                continue
            t(x+407,y+46,f"{row['height_m']:.0f} m    ·    {row['slope_deg']:.1f}°",18,False,SOFT,'ra')
            for u,tile in enumerate(plate(g[name],(row['row'],row['col']))):
                x0=x+211*u
                image.paste(tile,(x0,y+83))
                draw.polygon([(x0+94,y+77),(x0+102,y+77),(x0+98,y+82)],INK)
                draw.polygon([(x0-6,y+177),(x0-6,y+185),(x0-1,y+181)],INK)
            t(x,y+289,f"Plane RMS   {row['rms_m']:.2f} m",18,True)
            if j>=2:
                n=row['candidates']
                t(x+407,y+289,f"{n} match"+('es' if n!=1 else ''),17,False,SOFT,'ra')
            elif j==1 and not row['ramp_eligible']:
                t(x+407,y+289,'Outside 4–12°',17,False,SOFT,'ra')
    t(42,812,'Relief     /     Slope',19,True)
    for i,(color,k) in enumerate(zip(SHADES,CLASSES)):
        x=280+151*i
        draw.rectangle((x,814,x+26,832),color)
        t(x+39,811,k,18)
    x=1616
    draw.line((x,820,x+80,820),INK,4)
    t(x+40,839,'1.2 km',15,True,anchor='ma')
    t(42,857,'Each square spans 2.94 km. North is up. Northwest light, true relief. Arrows mark centre row and column. Colours classify every positive height.',18,False,SOFT)
    t(42,889,'No centres matched in Doubtful or Clinton. Positive heights can include lakes. RMS measures the departure from a plane in the central 300 m square.',18,False,SOFT)
    t(42,930,'Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.',14,False,SOFT)
    t(42,952,'The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.',14,False,SOFT)
    image.quantize(240,dither=Image.Dither.NONE).save(path,optimize=True)


def main(summary,fabric,out):
    records=[]
    out.mkdir(parents=True,exist_ok=True)
    for seed in s.SEEDS:
        grids=load(seed,summary,fabric)
        rows=list(choose(seed,grids))
        records.extend(rows)
        render(seed,grids,rows,out/f'{seed}.png')
    c.write(out/'sites.csv',records)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('summaries',type=Path)
    cli.add_argument('fabric',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    main(args.summaries,args.fabric,args.out)
