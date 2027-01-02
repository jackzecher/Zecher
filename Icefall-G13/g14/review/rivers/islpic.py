"""Our island before and after beside real ones, all at the same scale.  islpic.py OUT.jpg BEFORE.npz AFTER.npz
The real ones are the first four of the random list that have mountains over 600 m and 120 to 200 km2 of land. Nobody picked them by eye."""
import sys,os,json,glob,numpy as np
from PIL import Image,ImageDraw,ImageFont
S=os.environ['COAST_WORK']+'/riv/whole/'
def load(f):
    a=np.load(f);z=a['z'].astype('f4')*(.1 if a['z'].dtype.kind=='i' else 1);p=('land','lake','sea') if 'land' in a.files else tuple('lks');return z,*[a[k] for k in p]
def shade(z,land,lake,sea,n=620):
    z=np.where(sea,0,z);gy,gx=np.gradient(z,30.);s=np.clip((-.6*gx+.6*gy+.75)/np.sqrt(1+gx*gx+gy*gy)/1.15,0,1);rgb=np.stack([s*235+10,s*230+12,s*215+10],-1);rgb[sea]=(173,203,224);rgb[lake&land]=(70,130,190);p=np.argwhere(land);c=(p.min(0)+p.max(0))//2;o=np.full((n,n,3),(173,203,224),float);a0,b0=c-n//2
    for i in range(n):
        y=a0+i
        if 0<=y<z.shape[0]:x0,x1=max(0,b0),min(z.shape[1],b0+n);o[i,x0-b0:x1-b0]=rgb[y,x0:x1]
    return o.astype('u1')
if __name__=='__main__':
    P=[(shade(*load(sys.argv[2])),'Ours today, 20 m'),(shade(*load(sys.argv[3])),'Ours, 5 m with the new rules')];I=json.load(open(S+'/../../../isl/frame1.json'));I=[q for q in I if 80<=q['area']<=318];I=[I[i] for i in np.random.default_rng(20270102).permutation(len(I))]
    for q in I:
        f=S+f"g/{q['id']}.npz"
        if len(P)==6:break
        if not 120<=q['area']<=200 or not os.path.exists(f):continue
        z,l,k,s=load(f)
        if z[l].max()<600:continue
        P.append((shade(z,l,k,s),'Real, %.1f°%s %.1f°%s'%(abs(q['lat']),'N' if q['lat']>0 else 'S',abs(q['lon']),'E' if q['lon']>0 else 'W')))
    n=P[0][0].shape[0];t=40;F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24);o=Image.new('RGB',(3*n+20,2*(n+t)+10),'white');d=ImageDraw.Draw(o)
    for i,(p,w) in enumerate(P):x,y=(i%3)*(n+10),(i//3)*(n+t+10);o.paste(Image.fromarray(p),(x,y+t));d.text((x+4,y+6),w,fill=(30,30,30),font=F)
    x,y=n-190,n+t-28;d.line((x,y,x+5000/30,y),fill=(20,20,20),width=4);d.text((x+48,y-32),'5 km',fill=(20,20,20),font=F);o.save(sys.argv[1],quality=88);print(o.size,[w for _,w in P])
