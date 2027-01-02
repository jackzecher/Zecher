"""What the river islands of real squares are: shaded ground with height above the river.  islands.py OUT SQUARE[:y:x] ..."""
import sys,numpy as np,riverfeat as R
from scipy import ndimage as ndi
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
C=2.;W=200
T=sys.argv[2:];f,ax=plt.subplots(2,(len(T)+1)//2,figsize=(4.6*((len(T)+1)//2),9.4),dpi=100,squeeze=False)
for a,t in zip(ax.ravel(),T):
    q=t.split(':')
    h,inf=(R.real(int(q[0])) if q[0].isdigit() else R.ours(f'../runs/{q[0]}/square.npz'));o,d=R.measure(h,inf,True);z,A,still,line=d['z'],d['A'],d['still'],d['line'];n=len(z)
    D,(iy,ix)=ndi.distance_transform_edt(~line,return_indices=True);rel=z-z[iy,ix];I=np.zeros((n,n),bool);I[30:-30,30:-30]=True;near=(D*C<=150)&I&~still;low=(rel<.7)&near
    lab,k,c=R.pieces(ndi.binary_fill_holes(low|line)&~(low|line)&near,12,12500);isl=np.isin(lab,k)
    if len(q)==3:y,x=int(q[1]),int(q[2])
    elif len(k):g=ndi.uniform_filter(isl.astype(float),W);y,x=np.unravel_index(g.argmax(),g.shape)
    else:y,x=np.argwhere(line)[line.sum()//2]
    y=int(np.clip(y,W//2,n-W//2));x=int(np.clip(x,W//2,n-W//2));s=(slice(y-W//2,y+W//2),slice(x-W//2,x+W//2));gy,gx=np.gradient(z,C);sh=np.clip((.6+(-gx*-.6-gy*-.6)*1.5)/np.sqrt(1+gx**2+gy**2),0,1)
    im=np.dstack([sh]*3)[s]*.5+.5*plt.cm.viridis(np.clip(rel[s]/4,0,1))[...,:3]
    im[line[s]]=[.1,.3,.9];a.imshow(im,extent=(0,W*C,W*C,0));a.contour(np.arange(W)*C+1,np.arange(W)*C+1,isl[s],[.5],colors='#f47230',linewidths=1.2);a.set_title('%s  %d islands, %.1f km'%(t,len(k),o['stream_km']['river']),fontsize=9)
f.tight_layout();f.savefig(sys.argv[1]);print(sys.argv[1])
