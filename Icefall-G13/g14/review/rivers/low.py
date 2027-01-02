"""How rough is low ground? Relief and slope of the land by height above the sea, on 30 m cells, real islands and ours.  low.py OUT.json FILES..."""
import sys,json,os,numpy as np
from scipy import ndimage as ndi
BANDS=((0,10),(10,30),(30,60),(60,100),(100,200),(200,400),(400,800))
def low(z,land,lake,sea):
    z=np.where(land,z,0).astype('f4');gy,gx=np.gradient(z,30.);s=np.degrees(np.arctan(np.hypot(gx,gy)));ok=ndi.minimum_filter(land.astype('u1'),5)>0;ok&=~lake;rel=ndi.maximum_filter(z,11)-ndi.minimum_filter(z,11);in3=ndi.minimum_filter(land.astype('u1'),11)>0
    m=ndi.gaussian_filter(np.where(land,z,0),7)/np.maximum(ndi.gaussian_filter(land.astype('f4'),7),1e-3);d=z-m
    far=ndi.distance_transform_edt(land)*30.;o={}
    for a,b in BANDS:
        k=ok&(z>=a)&(z<b);j=k&in3;c=j&(far>1000);o[f'{a}-{b}']=[float(land[(z>=a)&(z<b)&land].size*9e-4),float(np.median(s[k])) if k.sum()>50 else None,float(np.median(rel[j])) if j.sum()>50 else None,float(d[j].std()) if j.sum()>50 else None,float(np.median(rel[c])) if c.sum()>50 else None]
    # ground within 300 m of the shore: how high it stands, and how unevenly along the shore
    k=land&(far<=300)&(far>240);o['at 270 m from the shore']=[float(np.median(z[k])),float(np.percentile(z[k],10)),float(np.percentile(z[k],90))];o['land_km2']=float(land.sum()*9e-4);o['top']=float(z.max());return o
if __name__=='__main__':
    R=[]
    for f in sys.argv[2:]:
        a=np.load(f);r=low(a['z'].astype('f4')*(.1 if a['z'].dtype.kind=='i' else 1),a['land'],a['lake'],a['sea'])if 'land' in a.files else low(*[a[k] for k in 'zlks']);r['name']=os.path.basename(f);r['coast']=str(a['coast']) if 'coast' in a.files else 'ours';R.append(r)
    json.dump(R,open(sys.argv[1],'w'))
    def show(Q,t):
        print(t,len(Q))
        for a,b in BANDS:
            v=[q[f'{a}-{b}'] for q in Q];g=lambda i:[x[i] for x in v if x[i] is not None]
            if not g(1):continue
            f=lambda i:'%5.1f (%4.1f to %5.1f)'%(np.median(g(i)),*np.percentile(g(i),[10,90])) if g(i) else '-';print('  %3d to %3d m: share of land %5.1f%%; slope %s deg; relief in 330 m %s m; bumps %s m; relief far from the sea %s'%(a,b,100*np.median([x[0]/q['land_km2'] for x,q in zip(v,Q)]),f(1),f(2),f(3),f(4)))
        print('  270 m from the shore: middle %.1f, low tenth %.1f, high tenth %.1f'%tuple(np.median([q['at 270 m from the shore'] for q in Q],0)))
    real=[r for r in R if r['coast']!='ours'];ours=[r for r in R if r['coast']=='ours']
    if ours:show(ours,'ours')
    if real:
        show(real,'real islands');show([r for r in real if r['top']>=600],'real islands with mountains over 600 m')
        for c in sorted({r['coast'] for r in real}):show([r for r in real if r['coast']==c],c)
