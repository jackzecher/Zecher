"""Whole-history tests side by side at the same dates: land by height and steepness, beside real islands at the end.  hyptab.py hist/h0 hist/h1 [...]"""
import sys,os,json,numpy as np
def row(f):
    a=np.load(f);oc=a['l_ocean']==1;b=a['f_bed'].astype(float);T=a['tri'];xy=a['xy'];A=a['area'].astype(float);p=xy[T];z=b[T];e1,e2=p[:,1]-p[:,0],p[:,2]-p[:,0];d=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];g1,g2=z[:,1]-z[:,0],z[:,2]-z[:,0];gx=(g1*e2[:,1]-g2*e1[:,1])/d;gy=(g2*e1[:,0]-g1*e2[:,0])/d
    s=np.degrees(np.arctan(np.hypot(gx,gy)));ar=np.abs(d)/2;dry=~oc[T].any(1);h=z.mean(1);o=[A[~oc].sum()/1e6,b.max()]
    def mid(k):
        if ar[k].sum()<2e5:return np.nan
        q=np.argsort(s[k]);c=np.cumsum(ar[k][q]);return s[k][q][np.searchsorted(c,c[-1]/2)]
    return o+[mid(dry)]+[mid(dry&(h>=l)&(h<u)) for l,u in((0,30),(30,100),(100,200),(200,400),(400,800))]+[ar[dry&(s>45)].sum()/1e4]
if __name__=='__main__':
    print('| Stage | Run | Land, km² | Top, m | Middle slope, ° | 0 to 30 m | 30 to 100 | 100 to 200 | 200 to 400 | 400 to 800 | Over 45°, ha |\n|---|---|'+'---:|'*9)
    for n in range(1,7):
        for r in sys.argv[1:]:
            f=next((x for x in(f'{r}/small{n}.npz',f'{r}/stage{n}.npz') if os.path.exists(x)),None)
            if f:v=row(f);print(f'| {n} | {os.path.basename(r)} | '+' | '.join('–' if np.isnan(x) else '%.0f'%x if x>=100 else '%.1f'%x for x in v)+' |')
