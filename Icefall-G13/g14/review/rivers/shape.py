"""How rough is the ground, scale by scale, on slopes of 15 to 45 degrees? Root-mean-square height left after taking out a plane, in windows of 10, 20, 40, 80 and 160 m. Ours and real squares."""
import sys,os,numpy as np
from scipy import ndimage as ndi
S=os.environ['COAST_WORK']+'/';sys.path.insert(0,S+'code');sys.path.insert(0,S+'riv/code')
import riverfeat as R,json
W=[5,10,20,40,80]
def rough(z):
    if z.shape[0]>1500:n=z.shape[0]//2;z=z.reshape(n,2,n,2).mean((1,3))          # the squares come as 1 m cells, the windows below count 2 m cells
    n=z.shape[0];gy,gx=np.gradient(ndi.uniform_filter(z,25),2.);s=np.degrees(np.arctan(np.hypot(gx,gy)));ins=np.zeros_like(s,bool);ins[45:-45,45:-45]=True;out=[]
    for w in W:
        x=np.arange(w)-(w-1)/2;k=lambda f:ndi.uniform_filter(f,w);yy,xx=np.mgrid[:n,:n].astype(float);m=k(z);mx=k(z*xx)-m*k(xx);my=k(z*yy)-m*k(yy);v=(w*w-1)/12.;q=k(z*z)-m*m-(mx*mx+my*my)/v;q=np.sqrt(np.maximum(q,0));c=ins&(s>=15)&(s<45);c[:,:]&=True;out.append(np.median(q[c][::7]))
    return out
if __name__=='__main__':
    D=json.load(open(S+'riv/real/rivers.json'))
    for kind in('steep','mountain'):
        a=np.array([rough(R.real(i)[0].astype(float)) for i in range(len(D)) if D[i]['kind']==kind]);print(('real '+kind).ljust(22)+'  '.join('%2d m %.2f (%.2f-%.2f)'%(w*2,np.median(a[:,j]),a[:,j].min(),a[:,j].max()) for j,w in enumerate(W)))
    for r in sys.argv[1:]:print(r.ljust(22)+'  '.join('%2d m %.2f'%(w*2,x) for w,x in zip(W,rough(R.ours(S+f'riv/runs/{r}.npz')[0].astype(float)))))
