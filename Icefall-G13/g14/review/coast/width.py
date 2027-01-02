"""How wide the bits that stick out of the shore, and the gaps between them, are: area taken off (or filled in) by a disc of each size, per km of shore.
If width follows the spacing of the points, the shape comes from the points and not from the rock.  width.py OUT what..."""
import sys,json,numpy as np,feat,where
from scipy import ndimage as ndi
R=[1.5,2.5,3.5,5,7,10,14,20,28,40]
def spectrum(z):
    sea=feat.sea_of(z);land=~sea;lab,k,n=feat.pieces(land,1);main=lab==k[n.argmax()];c=(slice(60,-60),)*2;e=ndi.distance_transform_edt(main);f=ndi.distance_transform_edt(~main)
    near=np.argwhere((e<=90)&(f<=90));lo=np.maximum(near.min(0)-5,0);hi=near.max(0)+6;w=tuple(slice(a,b) for a,b in zip(lo,hi))                       # work near the shore only
    inside=np.zeros(z.shape,bool);inside[c]=True;M,E,F,I=main[w],e[w],f[w],inside[w];S_=sea[w];o=dict(km=sum(feat.walk(q,200.) for q in feat.shoreline(z[c],sea[c]) if len(q)>3 and np.ptp(q,0).max()>=200)/1e3,out=[],gap=[],rocks=[])
    for r in R:
        core=E>r;kept=ndi.distance_transform_edt(~core)<=r if core.any() else core;o['out'].append(float((M&~kept&I).sum()))                                 # r is half the width
        free=F>r;shut=ndi.distance_transform_edt(~free)<=r;o['gap'].append(float((~M&S_&~shut&I).sum()))
    l,q,a=feat.pieces(land[c]&~main[c],4);o['rocks']=(2*np.sqrt(a/np.pi)).round(1).tolist();return o
if __name__=='__main__':
    out={}
    for a in sys.argv[2:]:
        q=a[4:].split(':');z=feat.surveyed(int(q[0]),float(q[1]) if len(q)>1 else 0) if a[:4]=='real' else feat.formed(str(where.WORK/f'runs/{a}/square.npz'));out[a]=spectrum(z)
    json.dump(out,open(sys.argv[1],'w'))
