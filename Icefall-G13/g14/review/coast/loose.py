"""Which of the counted shore features of a run stand in rock, and which only in loose ground?  loose.py RUN...   (writes loose.json beside each run)
Islet or stack: rock if its rock alone would still reach 1 m (stack: 5 m) above the sea. Narrow point: rock if at least half of it has rock above sea level. Narrow inlet: rock if at least half of the ground along it does."""
import sys,json,numpy as np,feat,where
from scipy import ndimage as ndi
from feat import RIM,pieces,grow,shrink,sea_of
def split(z,r):
    sea=sea_of(z);land=~sea;c=(slice(RIM,-RIM),)*2;km=sum(feat.walk(q,200.) for q in feat.shoreline(z[c],sea[c]) if len(q)>3 and np.ptp(q,0).max()>=200)/1e3;o=dict(km=km)
    lab,k,n=pieces(land,1);big=k[n.argmax()];main=lab==big;q=[(a,b) for a,b in zip(k,n) if 4<=b<=5000 and a!=big];ids=[a for a,_ in q];I=[]
    if ids:
        top=ndi.maximum(z,lab,ids);rock=ndi.maximum(r,lab,ids);cen=ndi.center_of_mass(lab>0,lab,ids)
        I=[(b,t,s) for (_,b),t,s,(y,x) in zip(q,top,rock,cen) if RIM<=y<z.shape[0]-RIM and RIM<=x<z.shape[1]-RIM]
    o['islets']=[sum(t>=1 and s>=1 for b,t,s in I)/km,sum(t>=1 and s<1 for b,t,s in I)/km];high=[(b,t,s) for b,t,s in I if t>=5 and t>=np.sqrt(b/np.pi)];o['stacks']=[sum(s>=5 for *_,s in high)/km,sum(s<5 for *_,s in high)/km]
    for d in(10,20):
        for name,bits in(('inlets',shrink(grow(main,d),d)&sea),('points',main&~grow(shrink(main,d),d))):
            l,k,a=pieces(bits[c],int(d*d));n=[0,0]
            for i,w in zip(k,ndi.find_objects(l)[:] if False else [ndi.find_objects(l)[j-1] for j in k]):
                w=tuple(slice(max(s.start-2,0),s.stop+2) for s in w);m=l[w]==i;t=ndi.binary_dilation(m,iterations=2)&main[c][w] if name=='inlets' else m;n[0 if (r[c][w][t]>0).mean()>=.5 else 1]+=1
            o[f'{name}_{2*d}m']=[n[0]/km,n[1]/km]
    e=ndi.binary_dilation(sea)&main;o['shore_rock']=float((r[c][e[c]]>0).mean());o['shore_loose_m']=float(np.median((z-r)[c][e[c]]));return o
if __name__=='__main__':
    K=('islets','stacks','inlets_20m','points_20m','inlets_40m','points_40m');print('%-8s'%'run',*['%15s'%k for k in K],'  shore in rock   loose cover');print('%-8s'%'',*['%15s'%'rock + loose' for k in K])
    for n in sys.argv[1:]:
        p=where.WORK/f'runs/{n}/square.npz';z=feat.formed(str(p));r=feat.formed(str(p),lambda q:q['f_bed']-np.maximum(q['f_sed'],0));o=split(z,r);json.dump(o,open(p.parent/'loose.json','w'));print('%-8s'%n,*['%7.2f +%6.2f'%tuple(o[k]) for k in K],'%10.0f%% %12.2f m'%(100*o['shore_rock'],o['shore_loose_m']),flush=True)
