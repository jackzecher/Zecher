"""zoom.py OUT SIZE item ...   item: RUN:KIND:x:y or real:N:x:y   (metres from the corner). Shaded ground at 1 m, no colours."""
import sys,os,numpy as np
from PIL import Image
S=os.environ['COAST_WORK']+'/';sys.path.insert(0,S+'riv/code');sys.path.insert(0,S+'code')
import riverfeat as R
out,size=sys.argv[1],int(sys.argv[2]);P=[]
for a in sys.argv[3:]:
    r,k,x,y=a.split(':');h=(R.real(int(k)) if r=='real' else R.ours(S+f'riv/runs/{r}/square{"" if not os.path.exists(S+f"riv/runs/{r}/square{k}.npz") else k}.npz'))[0].astype(float);x,y=int(x),int(y);z=h[y:y+size,x:x+size];gy,gx=np.gradient(z);f=1.;n=1/np.sqrt(1+(gx*f)**2+(gy*f)**2);s=sum(w*np.clip((n*(np.sin(e)+np.cos(e)*(np.cos(t)*gx*f*-1+np.sin(t)*gy*f*-1))),0,1) for w,t,e in((.55,np.radians(225),np.radians(40)),(.25,np.radians(315),np.radians(45)),(.2,np.radians(90),np.radians(60))));im=np.clip(40+215*s/.95,0,255).astype('u1');P.append(np.pad(np.array(Image.fromarray(im).resize((900,900),Image.LANCZOS)),((0,0),(0,10)),constant_values=255))
Image.fromarray(np.hstack(P)).save(out);print(out)
