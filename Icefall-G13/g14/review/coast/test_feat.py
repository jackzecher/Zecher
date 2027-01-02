"""The feature counter on a made-up coast where every answer is known."""
import numpy as np,feat
n=1920;y,x=np.mgrid[:n,:n]+.5
def coast():
    d=960-y;z=np.where(d>0,2.5+.02*d,.05*d).astype('f4');cl=(x<960)&(d>0);z[cl]=12+.02*d[cl];return z          # straight shore; left half a 12 m wall, right half a low edge
z=coast();o=feat.measure(z);R=[('coast km',o['coast_km'],1.8,.02),('crooked 3 m',o['shore_3m'],1,.01),('crooked 40 m',o['shore_40m'],1,.01),('10 m rise within 20 m',o['cliff_10_in_20'],.5,.02),('5 m in 10 m',o['cliff_5_in_10'],.5,.02),('20 m in 20 m',o['cliff_20_in_20'],0,0)]
R+=[(k,o[k],0,0) for k in('islets','stacks','inlets_20m','inlets_80m','points_20m','points_80m','gullies_10','pools')]
def dot(z,cx,cy,r,h):z[(x-cx)**2+(y-cy)**2<r*r]=h
for cx in(300,500,1400):dot(z,cx,1030,5,10)            # three stacks
for cx in(700,1600):dot(z,cx,1060,6,1.5)              # two low rocks
dot(z,1200,1100,6,.5)                                   # a rock too low to count
for cx in(250,1500):z[(abs(x-cx)<6)&(y>900)&(y<=960)]=-1.  # two inlets, 12 m wide and 60 m deep
z[(abs(x-1100)<7)&(y>=960)&(y<1020)]=4.                # one point, 14 m wide and 60 m long
for cx in(600,800,900):z[(abs(x-cx)<5)&(y>890)&(y<=960)]=3.   # three gullies through the wall, 10 m wide
for cx in(1250,1350,1650,1750):dot(z,cx,950,4,.8)      # four hollows by the shore
o=feat.measure(z);c=o['coast_km'];R+=[('islets',o['islets']*c,5,.01),('stacks',o['stacks']*c,3,.01),('inlets under 20 m',o['inlets_20m']*c,2,.01),('points under 20 m',o['points_20m']*c,1,.01),('gullies, the flooded cut is an inlet',o['gullies_10']*c,3,.01),('pools',o['pools']*c,4,.01)]
bad=0
for k,a,b,e in R:
    ok=abs(a-b)<=e+1e-9;bad+=not ok;print('%-38s found %8.3f  true %8.3f  %s'%(k,a,b,'ok' if ok else 'WRONG'))
print('wrong:',bad)
# the same ground held at coarser points: nothing lost at 1 m, the average height kept, and a small rock worn down the way area averages must
z=coast();dot(z,500,1100,5,10);a=feat.coarse(z,1.);print('held at 1 m: largest change %.1e m'%abs(a-z).max());lost=abs(a-z).max()>1e-3
for c in(1.846,4.615,9.23,18.46):
    b=feat.coarse(z,c);w=b[1060:1141,460:541];k=z[1060:1141,460:541]-np.float32(.05*(960-(np.arange(1060,1141)+.5)))[:,None];v=(w-np.float32(.05*(960-(np.arange(1060,1141)+.5)))[:,None]).sum();d=abs(b[200:-200,200:-200].mean()-z[200:-200,200:-200].mean());print('held at %5.2f m: average height off by %.4f m, rock volume %.0f of %.0f m3, its top %.1f of 10 m'%(c,d,v,k.sum(),w.max()));lost|=d>.01 or abs(v/k.sum()-1)>.02
print('coarser points:','WRONG' if lost else 'ok')
