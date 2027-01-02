"""How fast does the ground wear down?  wear.py STATE...   mean over land by height, from the engine's own running totals:
uplift added since an earlier state minus the change of height of the same place = loss of ground (rock and loose cover), in mm a year"""
import sys,os,numpy as np
from scipy.spatial import cKDTree
def load(f):
    a=np.load(f,allow_pickle=True);return {k:a[k] for k in('xy','area','t','f_bed','f_sed','f_cum','l_ocean','l_w') if k in a.files}
def pair(a,b):
    """Loss between states a (earlier) and b (later) at the points of the later one, a's fields read by the three nearest points."""
    d,i=cKDTree(a['xy']).query(b['xy'],k=3);w=1/np.maximum(d,1.)**2;w/=w.sum(1,keepdims=True);q=lambda k:(a[k][i]*w).sum(1)
    dt=float(b['t']-a['t']);up=(b['f_cum']-q('f_cum'));dz=b['f_bed']-q('f_bed');return up/dt*1e3,(up-dz)/dt*1e3,dt
if __name__=='__main__':
    F=[load(f) for f in sys.argv[1:]]
    for a,b in zip(F,F[1:]):
        up,e,dt=pair(a,b);land=b['l_ocean']==0;z=b['f_bed'];A=b['area'];print(f"from {a['t']/1e3:.0f} to {b['t']/1e3:.0f} thousand years")
        for lo,hi in((0,30),(30,100),(100,200),(200,400),(400,800),(800,3000),(0,3000),(200,3000)):
            k=land&(z>=lo)&(z<hi);W=A[k].sum()
            if W<1e5:continue
            o=np.argsort(e[k]);c=np.cumsum(A[k][o])/W;m=lambda p:e[k][o][min(np.searchsorted(c,p),k.sum()-1)];print(f'  {lo:5d} to {hi:5d} m {W/1e6:7.1f} km2  uplift {np.average(up[k],weights=A[k]):6.3f}  loss {np.average(e[k],weights=A[k]):6.3f}  middle {m(.5):6.3f}  (1 in 10 {m(.1):6.3f}, 9 in 10 {m(.9):6.3f}) mm a year')
