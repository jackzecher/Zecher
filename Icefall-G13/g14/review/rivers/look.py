"""Shaded pictures of squares side by side, with stream lines. look.py OUT item item ...  item = run:kind or real:number"""
import sys,os,json,numpy as np
S=os.environ['COAST_WORK']+'/';sys.path.insert(0,S+'code');sys.path.insert(0,S+'riv/code')
import riverfeat as R
from PIL import Image,ImageDraw
def pic(h,infl,size=900,label=''):
    o,q=R.measure(h,infl,True);z=q['z'];gy,gx=np.gradient(z,2.);n=np.sqrt(1+gx*gx+gy*gy);s=np.clip((.45*gx+.45*gy*1+.77)/n,0,1) if False else np.clip((-.5*gx+.5*gy+.7071)/n,0,1)
    c=np.stack([s*235+10]*3,-1);t=(z-np.percentile(z,1))/max(np.ptp(np.percentile(z,[1,99])),1);c*=np.stack([.86+.14*t,.95-.02*t,.86-.1*t],-1)
    A=q['A'];c[q['still']]=(120,165,205)
    for lo,w in((.05,0),(.64,1),(3.2,2)):
        m=(A>=lo)
        if w:
            from scipy import ndimage as ndi;m=ndi.binary_dilation(m,iterations=w-0 if w>1 else 0) if w>1 else m
        c[m]=(40,95,170)
    im=Image.fromarray(np.clip(c,0,255).astype('u1')).resize((size,size),Image.LANCZOS);d=ImageDraw.Draw(im);d.rectangle([0,0,size,22],fill=(255,255,255));d.text((6,5),label+'   relief %.0f m'%np.ptp(np.percentile(z,[1,99])),fill=(20,20,20));return im
I=[]
for a in sys.argv[2:]:
    r,k=a.split(':')
    if r=='real':h,i=R.real(int(k));D=json.load(open(S+'riv/real/rivers.json'))[int(k)];I.append(pic(h,i,label='real, '+D['kind']))
    else:
        f=S+f'riv/runs/{r}/square{k}.npz'
        if not os.path.exists(f):f=S+f'riv/runs/{r}/square.npz'
        h,i=R.ours(f);h=h[::-1].copy();n=h.shape[0];I.append(pic(h,[(n-y,x,a_) for y,x,a_ in i],label=f'ours, {r} {k}'))
w=sum(i.width for i in I)+10*(len(I)-1);im=Image.new('RGB',(w,I[0].height),(255,255,255));x=0
for i in I:im.paste(i,(x,0));x+=i.width+10
im.save(sys.argv[1]);print(im.size)
