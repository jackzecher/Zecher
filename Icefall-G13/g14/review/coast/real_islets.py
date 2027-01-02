"""Height and area of every islet on the twenty real coasts, counted by the same rule as ours in rocks.py: 4 to 5,000 m2, at least 1 m high, not the mainland.  real_islets.py OUT.json"""
import sys,json,numpy as np,feat
from scipy import ndimage as ndi
from concurrent.futures import ProcessPoolExecutor
def one(a):
    i,cell=a;Z=feat.surveyed(i,cell);land=~feat.sea_of(Z);lab,k,m=feat.pieces(land,1);big=k[m.argmax()];w=ndi.find_objects(lab);o=[]
    for j,b in zip(k,m):
        if j==big or not 4<=b<=5000:continue
        s=w[j-1];t=lab[s]==j;y,x=np.argwhere(t).mean(0)+[s[0].start,s[1].start];top=float(Z[s][t].max())
        if top>=1 and 60<=x<1860 and 60<=y<1860:o.append((i,round(float(x)),round(float(y)),int(b),round(top,1)))
    return cell,o
if __name__=='__main__':
    R={}
    with ProcessPoolExecutor(4) as p:
        for c,o in p.map(one,[(i,c) for c in(0.,1.846) for i in range(20)]):R.setdefault(c,[]).extend(o)
    for c,o in R.items():
        h=np.array([q[4] for q in o]);w=2*np.sqrt(np.array([q[3] for q in o])/np.pi);print('held at',c or 1,'m:',len(o),'islets | height median %.1f, 90%% %.1f, highest %.1f m | 5 m or taller: %d | height over width median %.2f, highest %.2f'%(np.median(h),np.quantile(h,.9),h.max(),(h>=5).sum(),np.median(h/w),(h/w).max()))
    json.dump({str(c):o for c,o in R.items()},open(sys.argv[1],'w'))
