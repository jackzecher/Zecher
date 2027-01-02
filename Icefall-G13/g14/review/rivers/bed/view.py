"""view.py NPZ PNG: the reach before and after, low water on top."""
import sys,numpy as np
from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
from PIL import Image
z=np.load(sys.argv[1]);p=z['p'];g=z['line'];u=g[-1]-g[0];a=np.arctan2(u[1],u[0]);c,s=np.cos(-a),np.sin(-a);M=np.array([[c,-s],[s,c]]);q=(p-g[0])@M.T;lo,hi=q.min(0),q.max(0);C=1.;X,Y=np.meshgrid(np.arange(lo[0],hi[0],C),np.arange(lo[1],hi[1],C))
def show(h,water=None):
    H=LinearNDInterpolator(q,h)(X,Y);ok=np.isfinite(H);F=np.where(ok,H,np.nanmedian(H));gy,gx=np.gradient(F,C);n=1/np.sqrt(1+(gx*3)**2+(gy*3)**2);sh=np.clip((n*(1+.6*(gx*3)+.6*(-gy*3)))/1.3,0,1);im=np.stack([60+185*sh,60+180*sh,55+165*sh],-1)
    if water is not None:
        W=LinearNDInterpolator(q,water)(X,Y);W=np.where(np.isfinite(W),W,0);k=W>.03;b=np.clip(W/1.2,0,1)[...,None];im=np.where(k[...,None],np.array([150,200,235])*(1-b)+np.array([20,70,140])*b,im)
    im[~ok]=255;return im.astype('u1')
rows=[show(z['z0']),show(z['z']),show(z['z'],z['low'])];im=np.vstack([np.vstack([r,np.full((8,r.shape[1],3),255,'u1')]) for r in rows]);im=Image.fromarray(im[::-1] if False else im);im=im.resize((im.width*2,im.height*2));im.save(sys.argv[2]);print(im.size)
