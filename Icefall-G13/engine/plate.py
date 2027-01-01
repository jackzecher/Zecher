import numpy as np,sys
from PIL import Image
def shade(z,dx,az=315.,alt=40.,ve=1.):
    gy,gx=np.gradient(z*ve,dx); a=np.deg2rad(az); l=np.array([np.sin(a)*np.cos(np.deg2rad(alt)),np.cos(a)*np.cos(np.deg2rad(alt)),np.sin(np.deg2rad(alt))])
    # rows run north to south after flip: caller passes row 0 = north
    n=np.sqrt(1+gx**2+gy**2); return np.clip((-gx*l[0]+gy*l[1]+l[2])/n,0,1)
def plate(z,dx,az=315.,water=None,sea=0):
    s=shade(z,dx,az); im=np.repeat((40+215*s**.9)[...,None],3,2); m=z<=sea; d=np.clip(-(z-sea)/150,0,1)
    im[m]=(np.c_[20-10*d[m],62-28*d[m],80-30*d[m]]*(.75+.5*s[m,None]))
    if water is not None: im[water]=[70,130,165]
    return Image.fromarray(np.clip(im,0,255).astype('u1'))
