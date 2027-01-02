"""Two more items on squares of 5 m ground: debris aprons below cliffs, and free-standing spires. From heights alone, the same way on real lidar squares and on ours.
ground.py count FILE.npz OUT.json        one square of ours
ground.py real N CELL OUT.json           one real river square, as points CELL metres apart would hold it
ground.py test                           shapes with a known answer"""
import sys,os,json,numpy as np
from scipy import ndimage as ndi
W=os.environ['COAST_WORK'];sys.path[:0]=[W+'/riv/code',W+'/code']
C=2.;EIGHT=np.ones((3,3),bool)
def measure(h,sea=None):
    """h: heights every metre. A cliff is steeper than 50 degrees and at least 15 m high. Below its foot an apron is ground that falls 25 to 40 degrees over the next 26 m in one plane (to 0.8 m).
    A spire stands 8 m or more above the ground 14 m away all round."""
    n=h.shape[0]//2;z=h[:2*n,:2*n].reshape(n,2,n,2).mean((1,3)).astype('f4');s=ndi.uniform_filter(z,3);gy,gx=np.gradient(s,C);t=np.degrees(np.arctan(np.hypot(gx,gy)));dry=np.ones(z.shape,bool) if sea is None else ~(sea[:2*n,:2*n].reshape(n,2,n,2).mean((1,3))>=.5);I=np.zeros(z.shape,bool);I[20:-20,20:-20]=True
    lab,k=ndi.label((t>=50)&dry,EIGHT);o=dict(km2=float((I&dry).sum()*C*C/1e6),cliff_foot_km=0.,apron_km=0.,spires=0,cliffs=0)
    if k:
        i=np.arange(1,k+1);hi=ndi.maximum(z,lab,i)-ndi.minimum(z,lab,i);good=np.r_[False,hi>=15];cl=good[lab];o['cliffs']=int(good.sum())
        # the foot: ground just outside a cliff, no higher than the lowest cliff cell beside it
        near=ndi.binary_dilation(cl,EIGHT,iterations=2)&~ndi.binary_dilation(cl,EIGHT);low=np.where(cl,z,np.inf);b=ndi.minimum_filter(low,5);u=ndi.maximum_filter(np.where(cl,z,-np.inf),9);ft=near&dry&I&(t<45)&(z<=b+.5)&(z<u-1);y,x=np.nonzero(ft);o['cliff_foot_km']=float(len(y)*C*1.1/1e3)
        if len(y):
            g=ndi.gaussian_filter(z,2.5);dy,dx=np.gradient(g,C);q=np.maximum(np.hypot(dy,dx),1e-6);r=np.arange(0,14);Y=y[:,None]-(dy/q)[y,x][:,None]*r;X=x[:,None]-(dx/q)[y,x][:,None]*r;v=ndi.map_coordinates(z,[Y,X],order=1,mode='nearest').astype(float)          # 0 to 26 m straight down
            d=r*C;m=d-d.mean();b_=(v*m).sum(1)/(m*m).sum();res=v-v.mean(1)[:,None]-b_[:,None]*m;e=np.sqrt((res**2).mean(1));a=np.degrees(np.arctan(-b_));o['apron_km']=float(((a>=25)&(a<=40)&(e<=.8)).sum()*C*1.1/1e3)
    top=(z>=ndi.maximum_filter(z,5))&dry&I;y,x=np.nonzero(top)
    if len(y):
        ok=np.ones(len(y),bool)
        for a in range(16):
            s_,c_=np.sin(a*np.pi/8),np.cos(a*np.pi/8);v=np.min([ndi.map_coordinates(z,[y+s_*r,x+c_*r],order=1,mode='nearest') for r in(5,6,7)],0);ok&=z[y,x]-v>=8
        m=np.zeros(z.shape,bool);m[y[ok],x[ok]]=True;o['spires']=int(ndi.label(ndi.binary_dilation(m,EIGHT,iterations=2),EIGHT)[1])
    return o
def test():
    n=600;y,x=np.indices((n,n))*1.;ok=True
    def say(t,c):nonlocal ok;ok&=bool(c);print('pass' if c else 'FAIL',t)
    wall=lambda below:np.where(y<200,60+(200-y)*.3,np.where(y<220,60-(y-200)*3.,below(y-220)))
    r=measure(wall(lambda d:np.maximum(0-d*.7,-60)));say(f"cliff of 60 m over ground falling 35 degrees: apron everywhere {r}",r['cliffs']==1 and r['apron_km']>.9*r['cliff_foot_km']>.4)
    r=measure(wall(lambda d:-d*.05));say(f"cliff over flat ground: none {r}",r['cliff_foot_km']>.4 and r['apron_km']==0)
    r=measure(wall(lambda d:-d*.7+2.5*np.sin(d/2.5)*np.sin(x/3)));say(f"cliff over rough ground of the same slope: few {r}",r['apron_km']<.5*r['cliff_foot_km'])
    z=.1*y+np.where(np.hypot(x-300,y-300)<7,15.,0);r=measure(z);say(f"one spire of 15 m {r}",r['spires']==1);z=.1*y+np.maximum(0,15-np.abs(x-300)*1.2);r=measure(z);say(f"a wall is no spire {r}",r['spires']==0);z=.1*y+np.maximum(0,30-np.hypot(x-300,y-300)*.5);r=measure(z);say(f"a round hill is no spire {r}",r['spires']==0);sys.exit(0 if ok else 1)
if __name__=='__main__':
    if sys.argv[1]=='test':test()
    import island,riverfeat as R
    if sys.argv[1]=='count':h,_,sea=island.one(sys.argv[2]);h=np.where(sea,0.,h);r=measure(h,sea)
    else:h=R.real(int(sys.argv[2]),float(sys.argv[3]))[0];r=measure(h);r['square']=int(sys.argv[2])
    json.dump(r,open(sys.argv[-1],'w'))
