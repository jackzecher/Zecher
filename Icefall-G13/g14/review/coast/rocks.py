"""Every rock islet and stack of a run after its loose ground has settled: place, area, height.  rocks.py RUN...  (writes rocks.json in each run's folder)"""
import sys,json,numpy as np,feat,settle,where
from scipy import ndimage as ndi
from feat import pieces,sea_of
def rocks(n):
    z=np.load(where.WORK/f'runs/{n}/square.npz');z={k:z[k] for k in('xy','tri','area','m','box','f_bed','f_sed')};bed,sed,_=settle.settled(z,settle.ROOT);P=settle.painter(z);Z=P(bed);R=P(bed-np.maximum(sed,0));land=~sea_of(Z);lab,k,m=pieces(land,1);big=k[m.argmax()];o=[]
    for i,w in zip(k,[ndi.find_objects(lab)[j-1] for j in k]):
        b=int(m[list(k).index(i)])
        if i==big or not 4<=b<=5000:continue
        t=lab[w]==i;top=float(Z[w][t].max());rt=float(R[w][t].max());y,x=np.argwhere(t).mean(0)+[w[0].start,w[1].start]
        if top>=1 and rt>=1:o.append((round(float(x)),round(float(y)),b,round(top,1),round(rt,1),bool(top>=5 and top>=np.sqrt(b/np.pi))))
    return Z,o
if __name__=='__main__':
    for n in sys.argv[1:]:
        L=rocks(n)[1];(where.WORK/f'runs/{n}/rocks.json').write_text(json.dumps(L))
        for x,y,b,t,r,s in L:print(n,'x %4d y %4d, %4d m2, %.1f m tall, rock to %.1f m'%(x,y,b,t,r),'STACK' if s else '','' if 60<=x<1860 and 60<=y<1860 else '(in the rim, not counted)')
