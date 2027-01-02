"""Soil creep on saved inputs: the engine's many small steps against the scheme with few evaluations.  bench3.py FOLDER"""
import sys,time,ctypes as ct,numpy as np,where
Q=ct.CDLL(str(where.WORK/'fast3.so'));v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double;f=np.load(sys.argv[1]+'/creep.npz');a=[f[f'a{i}'] for i in range(16)];N=int(a[0]);sub,subf=int(a[11]),int(a[12]);A=a[5]
def go(kind,subf):
    bed,sed=a[14].copy(),a[15].copy();b=np.zeros(8);t=time.process_time();x=[N,*[v(a[i]) for i in range(1,9)],d(float(a[9])),d(float(a[10])),sub,subf,v(a[13]),v(bed),v(sed),1]
    if kind=='small steps':Q.creep_mix_now(*x)
    else:Q.creep_mix_rkl(*x,v(b))
    return bed,sed,time.process_time()-t,b
print(sys.argv[1],'| points',N,'| small steps',subf);E=go('small steps',subf);R=go('few',subf);F=go('small steps',2*subf);m=a[13]>1;grown=(E[1]-a[15]);moved=(abs(E[0]-a[14])*A)[m].sum()/2
print('  small steps %.2f s | few evaluations %.2f s with %d evaluations | %d small steps %.2f s'%(E[2],R[2],R[3][0],2*subf,F[2]))
for n,x in(('few evaluations against small steps',R),('twice as many small steps against small steps',F)):
    D=abs(x[0]-E[0])[m];print('  %-46s worst %.4f m, 99.9%% below %.4f m, %.0f m3 of %.0f moved (%.2f%%) | volume gained or lost %.1f m3'%(n,D.max(),np.percentile(D,99.9),(D*A[m]).sum()/2,moved,50*(D*A[m]).sum()/moved,((x[0]-E[0])*A).sum()))
print('  soil that had to be clipped: %.2f m3 at %d points, deepest %.4f m'%(R[3][1],R[3][3],-R[3][2]))
