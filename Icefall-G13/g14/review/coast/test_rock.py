"""Finer rock: nothing changes at 20 m; long zones stay where they are; how much weaker the ground is on average."""
import sys,time,types,numpy as np
import where;S=str(where.WORK)+'/';sys.path[:0]=[S+'X/build/engine'];import world,form,finerock
geo=world.Geology(281115);z=np.load(S+'runs/m04-0/square.npz');xy,m=z['xy'],z['m'];h=(z['f_bed']-z['f_sed']);cum=z['f_cum'];form.FINE=dict(m=4,box=z['box'],draw=0)
def k(mm,what):
    g=geo0.at(xy);isl=types.SimpleNamespace(geo=geo0,mesh=types.SimpleNamespace(N=len(xy),m=mm,xy=xy));t=time.time()
    if what:finerock.install(isl,what);print(what,isl.zones,'%.0f s'%(time.time()-t))
    K,c,_=geo0.rock(g,h,cum);K2,_,_=geo0.rock(g,h,cum);assert np.array_equal(K,K2);print('  rock call %.1f s'%(time.time()-t));return K,g['corr'],g['rms']
import copy
geo0=copy.copy(geo);K0,c0,r0=k(m,None);print('same as the run saved:',np.abs(K0/z['K']-1).max());R={}
for what in('cracks','cracks,layers'):
    geo0=copy.copy(geo);R[what]=k(m,what)
geo0=copy.copy(geo);a=k(np.ones_like(m),'cracks,layers');print('at 20 m spacing unchanged:',np.array_equal(a[0],K0))
i=(m==4);print('points at 5 m',i.sum())
for w,(K,c,r) in R.items():print('%-14s'%w,'mean K %.3f -> %.3f'%(K0[i].mean(),K[i].mean()),'| 5,50,95%%: %s -> %s'%(np.percentile(K0[i],[5,50,95]).round(2),np.percentile(K[i],[5,50,95]).round(2)),'| mean crack %.3f -> %.3f'%(c0[i].mean(),c[i].mean()),'| share over 1: %.3f -> %.3f'%((c0[i]>1).mean(),(c[i]>1).mean()))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
f,ax=plt.subplots(1,3,figsize=(21,7));
for a_,K,n in zip(ax,(K0,R['cracks'][0],R['cracks,layers'][0]),('now','finer cracks','finer cracks and layers')):
    a_.scatter(xy[:,0],xy[:,1],c=np.log(K),s=.35,cmap='viridis',vmin=-1,vmax=1.6,lw=0);a_.set_title(n);a_.set_aspect('equal');a_.invert_yaxis()
plt.tight_layout();plt.savefig(S+'rock.png',dpi=60)
