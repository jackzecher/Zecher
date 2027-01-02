"""The strip of ground beside the main river of a formed valley, on points 2 m apart, worked by the engine's own flood (50 times the mean flow) with the engine's own stones.
corridor.py RUN OUT [hours of flood] [spacing] [reach half width]"""
import sys,os,json,time,numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from geo import *
FAC=float(os.environ.get("FAC",10));S=os.environ['COAST_WORK']+'/riv/';YEAR=3.156e7
def load(run,sp,half=None,seed=1):
    f=S+f'runs/{run}/square.npz';z=np.load(f);xy,b,rec,Q,bed,sed,ln=z['xy'],z['box'],z['rec'],z['Q']/YEAR,z['f_bed'],z['f_sed'],z['len'];inb=(xy[:,0]>b[0])&(xy[:,0]<b[2])&(xy[:,1]>b[1])&(xy[:,1]<b[3])
    i=np.flatnonzero(inb)[Q[inb].argmax()];up=np.full(len(xy),-1)         # the river from its last point in the square, always up the larger branch
    o=np.argsort(Q);r=rec[o];k=(r>=0);up[r[k]]=o[k];path=[i]
    while up[path[-1]]>=0 and inb[up[path[-1]]] and Q[up[path[-1]]]>.25*Q[i]:path.append(up[path[-1]])
    path=np.array(path);dd=np.r_[0,np.cumsum(np.hypot(*np.diff(xy[path],axis=0).T))];lo_,hi_=[float(q) for q in os.environ.get('REACH','0,1e9').split(',')];path=path[(dd>=lo_)&(dd<hi_)];i=path[0];line=xy[path];          # REACH: metres up from the edge of the square
    wf=28.3*np.sqrt(Q[i]);half=half or max(30.,1.6*wf);g=np.random.default_rng([7,seed]);lo,hi=line.min(0)-half-10,line.max(0)+half+10;n=((hi-lo)/sp).astype(int)+1
    p=np.indices((n[1],n[0])).reshape(2,-1).T[:,::-1]+.5+g.uniform(-.3,.3,(n[0]*n[1],2));p=lo+p*sp;dist,near=cKDTree(line).query(p);k=dist<half;p,near=p[k],near[k];T=LinearNDInterpolator(xy,np.c_[bed,sed,z['stone'] if 'stone' in z.files else np.full(len(xy),np.nan)]);q=T(p);k=np.isfinite(q[:,0]);p,near,q=p[k],near[k],q[k];k=q[:,0]<bed[path][near]+12;p,near,q=p[k],near[k],q[k]
    side=[(j,Q[j]) for j in np.flatnonzero((rec>=0)&(Q>.03*Q[i])) if rec[j] in set(path) and j not in set(path)]
    return dict(p=p,z=q[:,0].copy(),s=np.maximum(q[:,1],0).copy(),stone=q[:,2],near=near,line=line,Q=Q[path],bed=bed[path],path=path,side=[(xy[j],x,rec[j]) for j,x in side],wf=wf,sea=z['ocean'][path])
def setup(c,sp):
    g=build(c['p'],4.5*sp);N=len(c['p']);line,Q=c['line'],c['Q'];src=np.zeros(N);edge=np.zeros(N,'u1');t=cKDTree(c['p'])
    def pour(at,q,wide):
        k=np.array(t.query_ball_point(at,max(wide/2,2*sp)),int);k=k[c['z'][k]<np.sort(c['z'][k])[max(0,len(k)//5)]+.6];src[k]+=q/len(k);return k
    top=pour(line[-1],50*Q[-1],14*np.sqrt(Q[-1]))
    for at,q,r in c['side']:
        j=np.flatnonzero(c['path']==r)[0];pour(line[j],50*q,14*np.sqrt(q))
    miss=50*Q[0]-src.sum();src*=50*Q[0]/src.sum()                         # the rest seeps in along the way
    u=line[0]-line[min(6,len(line)-1)];u/=np.hypot(*u);x=(c['p']-line[0])@u;near0=np.hypot(*(c['p']-line[0]).T)<60;k=near0&(x>-1.2*sp);keepout=near0&(x>sp*.5)
    edge[k]=1;s0=max((c['bed'][min(20,len(line)-1)]-c['bed'][0])/max(np.hypot(*np.diff(line[:21],axis=0).T).sum(),1),5e-4);fix=np.zeros(N,'u1');fix[edge>0]=1;fix[top]=1
    return g,src,edge,np.full(N,s0),fix
if __name__=='__main__':
    run_,out=sys.argv[1],sys.argv[2];hours=float(sys.argv[3]) if len(sys.argv)>3 else 10;sp=float(sys.argv[4]) if len(sys.argv)>4 else 2.
    c=load(run_,sp);g,src,edge,so,fix=setup(c,sp);N=len(c['z']);L=np.hypot(*np.diff(c['line'],axis=0).T).sum();d50=float(np.nanmedian(c['stone'][np.hypot(*(c['p']-c['line'][c['near']]).T)<10])) if np.isfinite(c['stone']).any() else .05
    print('river %.2f m3/s, %.0f m long, falls %.1f m, flood %.0f m3/s, bed width by the engine %.0f m, stones %.3f m, points %d, loose depth under it %.1f m'%(c['Q'][0],L,c['bed'][-1]-c['bed'][0],src.sum(),c['wf'],d50,N,np.median(c['s'])),flush=True)
    z,s=c['z'].copy(),c['s'].copy();h=np.zeros(N);hu,hv=np.zeros(N),np.zeros(N);t0=time.time();k,t,b=run(g,z,s,h,hu,hv,src,edge,so,fix,2400.,n=.043);print('flood fills the valley in %d steps, %.0f s: wet %.0f m wide, deepest %.1f m, out %.0f of %.0f m3/s'%(k,time.time()-t0,(g['A']*(h>.1)).sum()/L,h.max(),b[1]/t,src.sum()),flush=True);V0=(z*g['A']).sum();z0=z.copy();shots=[z.copy()];H=[h.copy()]
    for a in range(int(np.ceil(hours))):
        k,t,b=run(g,z,s,h,hu,hv,src,edge,so,fix,3600.,n=.043,d50=d50,factor=FAC,spiral=7.,every=2);shots.append(z.copy());H.append(h.copy());dz=z-shots[-2];print('  %3d h (%.0f h of flood): %d steps, %.0f s, moved %.0f m3, brought in %.0f, taken out %.0f'%(a+1,10*(a+1),k,time.time()-t0,.5*(np.abs(dz)*g['A']).sum(),b[2],b[3]),flush=True)
    # low water on the new bed
    low=src/50*1.;hl=np.where(h>.5,.2,0.);ul,vl=np.zeros(N),np.zeros(N);k,t,b=run(g,z.copy(),s.copy(),hl,ul,vl,low,edge,so,fix,5400.,n=.043);print('mean flow on the new bed: wet %.0f m wide'%((g['A']*(hl>.05)).sum()/L),flush=True)
    np.savez_compressed(out,p=c['p'],z0=z0,z=z,s=s,h=h,low=hl,ul=ul,vl=vl,hu=hu,hv=hv,shots=np.array(shots,'f4'),H=np.array(H,'f4'),line=c['line'],src=src,A=g['A'],d50=d50,Q=c['Q'],wf=c['wf'])
