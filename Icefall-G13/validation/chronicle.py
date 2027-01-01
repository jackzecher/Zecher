"""Animate saved bed, pond and ice grids at their actual observation dates.
No frame interpolation or vertical exaggeration. Uniform playback by snapshot.
"""
from pathlib import Path
import os,sys,subprocess,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import scipy.ndimage as nd
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'viewer'))
from paleohydro import spill
SEEDS=[281115,321492]
W=1536;Y=996;side=704
ink='#f2f4ec';muted='#aec7c5';highlight='#90e5cd';land='#eccb87'
@lru_cache(None)
def font(n,b):
    base=Path('/usr/share/fonts/truetype')
    src=base/'artifacts'/'lato'/('Lato_700Bold.ttf' if b else 'Lato_400Regular.ttf')
    if not src.is_file():src=base/'dejavu'/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')
    return ImageFont.truetype(str(src),n)
def label(d,x,y,text,n=20,color=ink,b=False,anc='lm'):
    d.text((x,y),str(text),font=font(n,b),fill=color,anchor=anc)
def paint(b,h,p,sl):
    # North is up. Stored depth field can contain marine and intra-basin water.
    bed=b-sl
    ic=(h>=5)&((bed+h)>0)
    wat=(bed<=0)|((p>.55)&~ic)
    solid=bed+np.where(ic,h,0.)
    depth=np.maximum(-bed,p)
    pad=np.maximum(0,solid)
    dy,dx=np.gradient(pad,80.)
    # Solar elevation 38 degrees, northwest.
    def light(y,x):
        return np.clip(.42+1.03*(.61566+.5572*(x-y))/np.sqrt(1.+x*x+y*y),.26,1.38)
    l=light(dy,dx)
    # Elevation colors are fixed across every epoch on both islands.
    pts=[0,60,270,610,940,1480,2300]
    knots=np.array([[202,205,140],[160,184,120],[87,143,110],[93,116,99],[146,137,114],[212,201,173],[247,246,230]])
    color=np.stack([np.interp(solid,pts,k) for k in knots.T],-1)
    color[ic]=[214,236,243]
    shade=l[...,None]
    color*=shade
    deep=np.array([13,41,56]);coast=np.array([47,118,131])
    blue=deep+(coast-deep)*np.exp(-np.maximum(0,depth[...,None])/60)
    color[wat&~ic]=blue[wat&~ic]
    color=np.clip(color,0,255).astype('u1')
    return Image.fromarray(color[::-1]).resize((side,side),Image.Resampling.LANCZOS)
def years(x):
    if not x:return 'Present day'
    if abs(x)>=1e6:return f'{-x/1.e6:g} million years ago'
    return f'{-int(x):,} years ago'
def frame(h,i):
    i=i%len(h[0]['t'])
    t=h[0]['t'];when=t[i];sea=h[0]['sea'];sl=sea[i]
    image=Image.new('RGB',(W,Y),'#081f29')
    d=ImageDraw.Draw(image)
    label(d,46,40,'ICEFALL    /    G13',20,highlight,True)
    label(d,46,83,'Two islands through time',40,ink,True)
    label(d,W-46,45,years(when),35,ink,True,'rm')
    label(d,W-46,86,'Sea level  '+(('0' if abs(sl)<.5 else f'{sl:+.0f}').replace('-','−'))+' m    ·    relative to today',21,muted,False,'rm')
    for n,rec in enumerate(h):
        x=46+n*(W-side-92);y=123
        b,r,p=rec['bed'][i],rec['ice'][i],rec['pond'][i]
        p=spill(b,r,sl)
        area=float(((b>sl)&(p<=.55)).sum())*.0064
        tile=paint(b,r,p,sl)
        image.paste(tile,(x,y))
        d.rectangle((x,y,x+side-1,y+side-1),outline='#375660')
        d.rounded_rectangle((x+16,y+14,x+146,y+58),radius=6,fill='#0c2532')
        label(d,x+81,y+35,f'{SEEDS[n]}',23,ink,True,'mm')
        d.rounded_rectangle((x+side-263,y+14,x+side-15,y+58),radius=6,fill='#0c2532')
        label(d,x+side-139,y+35,f'{area:.1f} km² in frame',19,ink,True,'mm')
        d.rounded_rectangle((x+14,y+side-66,x+171,y+side-14),radius=5,fill='#0c2532')
        d.line((x+23,y+side-25,x+23+side*5/25.6,y+side-25),fill=ink,width=4)
        label(d,x+23,y+side-46,'5 km',17)
    # Horizontal spacing follows observation index. Sampling accelerates near present.
    count=len(t)
    xx=np.linspace(260,W-46,count); yy=890-42*(sea-np.mean(sea))/(np.ptp(sea)+.01)
    label(d,46,879,'SEA LEVEL',18,muted,True)
    label(d,46,906,f'Record {i+1} of {count}',18,muted)
    zero=890+42*float(np.mean(sea))/(np.ptp(sea)+.01)
    d.line((xx[0],zero,xx[-1],zero),fill='#304b52',width=1)
    curve=list(zip(xx,yy))
    d.line(curve,fill='#476874',width=3)
    if i:d.line(curve[:i+1],fill=highlight,width=3)
    sx,sy=xx[i],yy[i]
    d.line((sx,853,sx,922),fill=land,width=2)
    d.ellipse((sx-6,sy-6,sx+6,sy+6),fill=land)
    label(d,46,958,'Saved terrain at 80 m spacing. Time between records varies.',20,muted)
    for x,c,name in [(908,'#317587','Water'),(1036,'#9bad78','Lowlands'),(1208,'#cfba95','Highlands'),(1398,'#dfedf6','Ice')]:
        d.rectangle((x,949,x+17,966),fill=c)
        label(d,x+25,958,name,19,ink)
    return image
def main():
    stage=int(os.environ.get('STAGE','6'))
    h=[]
    for seed in SEEDS:
        with np.load(ROOT/'release'/str(seed)/f'stage{stage}-hist.npz') as data:
            h.append(dict(data))
    assert np.array_equal(h[0]['t'],h[1]['t']) and np.allclose(h[0]['sea'],h[1]['sea'])
    if len(sys.argv)>2:
        frame(h,int(sys.argv[2])).save(sys.argv[1]);return
    assert stage==6 and h[0]['t'][-1]==0
    t=h[0]['t']
    # Encode repeated stills without resampling the simulated time axis.
    args=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{Y}','-r','4','-i','-','-vf','fps=24,format=yuv420p','-an','-vcodec','libx264','-threads','2','-preset','veryfast','-crf','16','-movflags','+faststart',sys.argv[1]]
    pr=subprocess.Popen(args,stdin=subprocess.PIPE)
    for i,time in enumerate(t):
        pic=frame(h,i)
        if i in (0,len(t)-1,int(np.argmax(h[0]['ice'].sum((1,2))))):
            pic.save(ROOT/'evidence'/'screens'/f'time{time}.jpg',quality=94)
        raw=pic.tobytes()
        for _ in range(12 if time==0 else 4 if i==0 else 1):pr.stdin.write(raw)
    pr.stdin.close()
    if pr.wait()!=0:raise RuntimeError('ffmpeg')
    print(len(t),'snapshots',int(t[0]),int(t[-1]),flush=True)
if __name__=='__main__':main()
