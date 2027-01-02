"""Where an island's land lies and how steep it is, by height, for several histories at the same date: what one changed rule or spacing did to the lowland and the mountains.  hyps.py STATE.npz [...]"""
import sys,numpy as np
for f in sys.argv[1:]:
    a=np.load(f);oc=a['l_ocean']==1;b=a['f_bed'].astype(float);sea=0.;T=a['tri'];xy=a['xy'];A=a['area'].astype(float)
    p=xy[T];z=b[T];e1,e2=p[:,1]-p[:,0],p[:,2]-p[:,0];d=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];g1,g2=z[:,1]-z[:,0],z[:,2]-z[:,0];gx=(g1*e2[:,1]-g2*e1[:,1])/d;gy=(g2*e1[:,0]-g1*e2[:,0])/d;s=np.degrees(np.arctan(np.hypot(gx,gy)));ar=np.abs(d)/2;dry=~oc[T].any(1);h=z.mean(1)
    print(f.split('/')[-2]+'/'+f.split('/')[-1],'land %.1f km2, top %.0f m, middle slope %.1f deg, over 45 deg %.0f ha, over 50 deg %.0f ha'%(A[~oc].sum()/1e6,b.max(),np.median(s[dry]),ar[dry&(s>45)].sum()/1e4,ar[dry&(s>50)].sum()/1e4))
    for lo,hi in((0,30),(30,100),(100,200),(200,400),(400,800),(800,3000)):
        k=dry&(h>=lo)&(h<hi)
        if k.any():o=np.argsort(s[k]);c=np.cumsum(ar[k][o]);print('   %4d to %4d m: %5.1f km2, middle slope %4.1f'%(lo,hi,ar[k].sum()/1e6,s[k][o][np.searchsorted(c,c[-1]/2)]))
