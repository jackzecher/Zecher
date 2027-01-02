"""Steep faces on all land: how far the ground drops within 10, 20 and 40 m, ours and real, on land of the same steepness over 100 m.  faces.py SPACING RUN:KIND ..."""
import sys,os,numpy as np,riverfeat as R
from scipy import ndimage as ndi
CELL={5:4.615,2:1.846,1:0.,20:18.46};LAND=(0,15,25,30,35,40,45,50,90)
def drops(z1):
    n=z1.shape[0]//2;z=z1.reshape(n,2,n,2).mean((1,3)).astype('f4');gy,gx=np.gradient(ndi.uniform_filter(z,50),2.);land=np.degrees(np.arctan(np.hypot(gx,gy)));o=np.zeros((len(LAND)-1,10));m=slice(30,-30)
    gy,gx=np.gradient(ndi.uniform_filter(z,3),2.);tilt=np.degrees(np.arctan(np.hypot(gx,gy)))[m,m]
    D=[]
    for w in(5,10,20):                                            # largest drop along 8 directions over 10, 20, 40 m, centred
        b=np.zeros_like(z)
        for a in range(8):
            t=np.pi*a/8;dy,dx=int(round(w/2*np.sin(t))),int(round(w/2*np.cos(t)));b=np.maximum(b,np.abs(np.roll(z,(dy,dx),(0,1))-np.roll(z,(-dy,-dx),(0,1))))
        D.append(b[m,m])
    k=np.searchsorted(LAND,land[m,m].ravel(),side='right')-1;k=np.clip(k,0,len(LAND)-2);cols=[np.ones(k.shape),tilt.ravel()>=45,tilt.ravel()>=55,tilt.ravel()>=65,D[0].ravel()>=10,D[0].ravel()>=15,D[1].ravel()>=20,D[1].ravel()>=30,D[2].ravel()>=40,D[2].ravel()>=50]
    return np.stack([np.bincount(k,c,len(LAND)-1) for c in cols],1)
NAMES=('area','tilt 45','tilt 55','tilt 65','10 in 10','15 in 10','20 in 20','30 in 20','40 in 40','50 in 40')
if __name__=='__main__':
    M=int(sys.argv[1]);tot=np.zeros((len(LAND)-1,10));each=[]
    for i in range(24):x=drops(R.real(i,CELL[M])[0]);tot+=x;each.append(x)
    rate=tot/np.maximum(tot[:,:1],1);print('percent of land'.ljust(26)+''.join(n.rjust(10) for n in NAMES[1:]))
    for j in range(len(LAND)-1):print(f'real, land {LAND[j]}-{LAND[j+1]} deg'.ljust(26)+''.join(('%.2f'%(100*x)).rjust(10) for x in rate[j,1:]))
    rr=np.array([(x[:,1:].sum(0))/np.maximum((x[:,:1]*rate[:,1:]).sum(0),1e-9) for x in each]);print('single real squares, counted/expected 10%'.ljust(26),' '.join('%.2f'%v for v in np.percentile(rr,10,0)),'| 90%',' '.join('%.2f'%v for v in np.percentile(rr,90,0)))
    for a in sys.argv[2:]:
        x=drops(R.ours(os.environ['COAST_WORK']+'/riv/runs/'+a.split(':')[0]+'/square.npz')[0]);e=(x[:,:1]*rate[:,1:]).sum(0);print(a.ljust(26)+''.join(('%.2f'%(100*v/x[:,0].sum())).rjust(10) for v in x[:,1:].sum(0)));print('  counted / expected'.ljust(26)+''.join(('%.2f'%v).rjust(10) for v in x[:,1:].sum(0)/np.maximum(e,1e-9)))
