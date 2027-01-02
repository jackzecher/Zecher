"""The waves cut last in a step, and loose ground settles first thing in the next one. This lets the loose ground of a finished square settle once, by the engine's own rule, and counts the shore before and after.  settle.py RUN...
Writes settled.json: every measure of feat.py on the settled ground, and the split into rock and loose ground (loose.py) as the run ended, settled, and settled without the hold of roots. Plant cover is not saved, so roots are taken as full."""
import sys,json,ctypes as ct,numpy as np,feat,loose,where
lib=ct.CDLL(str(where.WORK/'X/build/engine/land.so'));lib.repose.restype=ct.c_double;v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double;ROOT=.22
def links(z):
    T=z['tri'];n=len(z['xy']);e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);e=np.unique(np.sort(e,1).astype('i8')@np.array([n,1]));a,b=e//n,e%n;i=np.r_[a,b];j=np.r_[b,a];o=np.lexsort((j,i));i,j=i[o],j[o]
    return np.r_[0,np.cumsum(np.bincount(i,minlength=n))].astype('i4'),j.astype('i4'),np.hypot(*(z['xy'][i]-z['xy'][j]).T)
def settled(z,root,links_=None):
    p,nb,L=links_ or links(z);bed=z['f_bed'].copy();sed=z['f_sed'].copy();A=z['area'].astype('f8').copy();m=lib.repose(len(bed),v(p),v(nb),v(L),v(A),d(0.),d(.68),d(.12),60*int(z['m'].max()),v(bed),v(sed),v(np.full(len(bed),root)))
    assert abs((bed*A).sum()-(z['f_bed']*A).sum())<1e-6*abs(z['f_bed']*A).sum();return bed,sed,m
def painter(z):b=z['box'];xy=z['xy'];return lambda f:feat.paint(xy[:,0]-b[0],xy[:,1]-b[1],z['tri'],f,int(b[2]-b[0]))
if __name__=='__main__':
    for n in sys.argv[1:]:
        p=where.WORK/f'runs/{n}/square.npz';z=np.load(p);z={k:z[k] for k in('xy','tri','area','m','box','f_bed','f_sed')};paint=painter(z);q=links(z);out={}
        for name,root in(('ended',None),('settled',ROOT),('no_roots',0.)):
            bed,sed,m=(z['f_bed'],z['f_sed'],0.) if root is None else settled(z,root,q);Z=paint(bed);out[name]=dict(loose.split(Z,paint(bed-np.maximum(sed,0))),moved_m3=m)
            if name=='settled':out['all']=feat.measure(Z)
        json.dump(out,open(p.parent/'settled.json','w'));print(n,*['%s %s'%(k,' / '.join('%.1f+%.1f'%tuple(out[w][k]) for w in('ended','settled','no_roots'))) for k in('islets','stacks','inlets_20m','points_20m')],flush=True)
