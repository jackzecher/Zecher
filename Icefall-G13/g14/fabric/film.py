"""Side-by-side renders of every archived date. No inserted terrain or interpolated dates."""
import argparse, subprocess, json, sys, os, hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'basin'))
from relief import light
PAPER='#f4f3e9';DARK='#071925';MINT='#73e4c8';MUTED='#a5bdc4';ORANGE='#f4b36d'
D=768; SIZE=(1680,1080)
FONTROOT=Path(os.environ.get('ICE_FONTS','/usr/share/fonts/truetype/artifacts'))
FAMILIES={'mono':'dm-mono/DMMono_400Regular.ttf','title':'space-grotesk/SpaceGrotesk_700Bold.ttf',
          'body':'inter/Inter_400Regular.ttf','bold':'inter/Inter_700Bold.ttf'}
@lru_cache(None)
def font(family,n):
    return ImageFont.truetype(str(FONTROOT/FAMILIES[family]),n)

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ramp(x,stops):
    keys=np.array([s[0] for s in stops]);colors=np.array([s[1] for s in stops])
    return np.stack([np.interp(x,keys,c) for c in colors.T],axis=-1).astype('f4')
SEA=[(-2800,(8,28,47)),(-900,(10,39,60)),(-350,(14,53,77)),(-120,(22,75,100)),(-45,(34,103,122)),(-10,(66,147,150)),(0,(104,181,166))]
LAND=[(0,(193,194,138)),(85,(154,173,109)),(250,(97,140,103)),(490,(91,127,116)),(690,(151,151,120)),(940,(175,147,111)),(1250,(193,178,161)),(1600,(237,224,207)),(2000,(247,243,228))]
def scaled(z,n):
    return np.asarray(Image.fromarray(z.astype('f4')).resize((n,n),Image.Resampling.BILINEAR))
def relief(b,h,s,n=D,az=-1,extent=25600.):
    """Elevation tint plus two scales of hillshade, submarine slope and air perspective."""
    dx=extent/b.shape[0]
    height=b+h
    shore=scaled(b,n)-s
    gradient=.8*light(height,dx,az)+.2*light(gaussian_filter(height,1.1),dx,az)
    sh=scaled(gradient,n)
    onland=shore>=0.
    gl=scaled(h,n)
    land=ramp(shore,LAND)
    ice=1.-np.exp(-gl/4.)
    land=land*(1.-ice[...,None])+np.array([210.,238.,250.],dtype='f4')*ice[...,None]
    sea=ramp(shore,SEA)
    strength=(sh-1.)*(1.10+np.clip(shore/1500.,0.,.12))
    land*=np.maximum(.25,1.+strength[...,None])
    land+=np.maximum(0.,-strength[...,None])*np.array([5.,23.,44.],dtype='f4')
    sea*=np.maximum(.6,1.+.45*(sh[...,None]-1.))
    image=np.where(onland[...,None],land,sea)
    return Image.fromarray(np.uint8(np.clip(image+.5,0.,255.)))
def load(d,seed,expected):
    d=d/str(seed)
    score=json.loads(expected.read_text())
    fname=d/'stage6-hist.npz'
    if score['seed']!=seed or score['stages'][-1]['sha256']!=sha(d/'stage6.npz'):raise ValueError('mismatched run')
    with np.load(fname) as z:
        times=z['t'];sea=z['sea'];b=z['bed'][:,::-1];h=z['ice'][:,::-1]
    assert np.isfinite(b).all() and h.min()>=0 and np.isfinite(h).all()
    assert len(times)==121 and (times[0],times[-1])==(-10500000,0) and (np.diff(times)>0).all()
    assert b.shape==h.shape==(121,320,320) and sea.shape==times.shape
    return dict(time=times,sea=sea,b=b,h=h,sha=sha(fname))
def inspect(a,c,seed):
    np.testing.assert_array_equal(a['time'],c['time'])
    np.testing.assert_array_equal(a['sea'],c['sea'])
    stats=[]
    for t,s,b0,h0,b1,h1 in zip(a['time'],a['sea'],a['b'],a['h'],c['b'],c['h']):
        def m(b,h):
            land=b>=s
            return dict(area=float(land.sum()*.0064),edge=int(land[:,[0,-1]].sum()+land[[0,-1],1:-1].sum()),
                        high=float(b.max()),ice_km3=float(h.sum(dtype='f8')*6.4e-6))
        stats.append(dict(t=int(t),sea=float(s),G13=m(b0,h0),F1=m(b1,h1)))
    return dict(seed=seed,reference=a['sha'],variant=c['sha'],dx=80,window_m=25600,stats=stats)
def age(t):
    return ('Present' if t==0 else f'{-t:,} years ago')
def draw(a,c,seed,k,record):
    f=Image.new('RGB',SIZE,DARK);pen=ImageDraw.Draw(f)
    def txt(x,y,text,size=20,colour=PAPER,name='body',anchor='lm'):
        pen.text((x,y),text,font=font(name,size),fill=colour,anchor=anchor)
    t=a['time'][k];s=a['sea'][k]
    txt(56,31,f'ICEFALL    /    FORMATION STUDY    /    {seed}',19,MINT,'mono')
    txt(54,80,'How fractures shape an island',46,PAPER,'title')
    txt(1624,35,age(t),35,PAPER,'title','rm')
    txt(1624,81,f'{k+1:03d} / 121    •    80 m samples    •    25.6 km per side',20,MUTED,'body','rm')
    for x,z,key,name,col in [(56,a,'G13','Original fracture lengths',ORANGE),(856,c,'F1','Shorter fracture distribution',MINT)]:
        f.paste(relief(z['b'][k],z['h'][k],s),(x,160))
        txt(x,134,key,22,col,'mono');txt(x+66,134,name,22,PAPER,'bold')
        stat=record['stats'][k][key]
        label='Below sea level' if stat['area']==0. else f"{stat['area']:.1f} km²"+(' in frame' if stat['edge'] else ' above sea')
        txt(x+D,135,label,19,MUTED,'body','rm')
        pen.rounded_rectangle((x+20,852,x+220,907),8,fill=DARK)
        pen.line((x+44,881,x+134,881),PAPER,3)
        for u in (44,134):pen.line((x+u,875,x+u,886),PAPER,2)
        txt(x+153,880,'3 km',18,PAPER,'body')
        if stat['edge']:
            pen.rounded_rectangle((x+D-305,862,x+D-12,906),8,fill=DARK)
            txt(x+D-26,885,'Land reaches the frame edge',17,PAPER,'bold','rm')
    txt(56,967,f'Sea level {s:+.0f} m' if abs(s)>.49 else 'Sea level 0 m',23,PAPER,'bold')
    txt(56,1012,'Dates are unevenly spaced',18,MUTED)
    xx=np.linspace(385,1623,len(a['time'])); yy=966.-a['sea']*.55
    pen.line((385,966,1623,966),'#26424e',2)
    line=list(zip(xx,yy))
    pen.line(line,'#456570',3)
    if k:pen.line(line[:k+1],MINT,3)
    pen.line((xx[k],947,xx[k],1045),PAPER,2)
    x=xx[k];y=yy[k];pen.ellipse((x-6,y-6,x+6,y+6),fill=MINT,outline=DARK,width=2)
    return f
def make(old,new,root,out,seed,frames_only):
    out.mkdir(exist_ok=True,parents=True)
    a=load(old,seed,root/f'G13-{seed}/score.json');c=load(new,seed,root/f'F1-{seed}/score.json')
    record=inspect(a,c,seed)
    (out/f'{seed}-dates.json').write_text(json.dumps(record,indent=1,allow_nan=False)+'\n')
    def frame(k):
        f=draw(a,c,seed,k,record)
        if k in (0,5,31,68,102,120):
            f.save(out/f'{seed}-{k:03d}.jpg',quality=93)
            print('render',seed,k,flush=True)
        return f
    from details import present
    plates=list(present(old,new,root,out,seed,a['b'][-1],c['b'][-1]))
    if frames_only:
        for k in [0,5,31,68,102,120]:frame(k)
        return
    movie=out/f'Icefall-Deep-Time-{seed}.mp4'
    # Hold each observed date for 8 frames. No intermediate heights or camera moves.
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1680x1080',
          '-r','3','-i','pipe:0','-an','-filter_threads','1','-vf','fps=24,format=yuv420p',
          '-c:v','libx264','-crf','16','-threads','1','-preset','fast','-movflags','+faststart',str(movie)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for k in range(121):
            f=frame(k).tobytes()
            for j in range(10 if k==120 else 1):p.stdin.write(f)
        for f in plates:
            rgb=f.tobytes()
            for j in range(9):p.stdin.write(rgb)
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError('encoding')
    check=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))['streams']
    if len(check)!=1 or int(check[0]['nb_frames'])!=1472 or check[0]['codec_name']!='h264':raise ValueError('movie')
    print(seed,sha(movie),movie.stat().st_size,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['old','new','root','out']:p.add_argument(name,type=Path)
    p.add_argument('seed',type=int);p.add_argument('--frames-only',action='store_true')
    make(**vars(p.parse_args()))
