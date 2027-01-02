"""Does a waterfall survive the river solver? One straight river, one vertical 30 m step, 22,000 years, the engine's own compiled routine."""
import sys,ctypes as ct,numpy as np
lib=ct.CDLL(sys.argv[1]);d=ct.c_double
def v(a):return a.ctypes.data_as(ct.c_void_p)
def run(dx,steps,Q,K,width,drop=30.,S0=.03,L=3000.,at=1000.,Kt=4e-6):
    N=int(L/dx)+1;x=np.arange(N)*dx;bed=S0*x+np.where(x>=at,drop,0.);bed[0]=0                 # point 0 is the outlet
    rec=np.maximum(np.arange(N)-1,0).astype('i4');ln=np.full(N,dx);od=np.arange(N,dtype='i4');A=np.full(N,dx*width);oc=np.zeros(N,'u1');oc[0]=1;mode=np.zeros(N,'u1');w=bed.copy()
    q=np.full(N,Q*3.156e7);Kr=np.full(N,1e-6*K);Ks=np.full(N,2.4e-5);qc=np.full(N,1.);z=np.zeros(N);sed=np.zeros(N)
    for dt in steps:
        out=np.zeros(N);bk=np.zeros(8);lg=np.zeros(8);h=[np.zeros(N) for _ in range(4)];w=bed.copy()
        lib.fluvial13(N,v(rec),v(ln),v(od),v(A),v(oc),v(mode),v(w),v(q),v(Kr),v(Ks),d(Kt),v(qc),d(.5),d(dt),v(z),v(z),d(1200.),v(bed),v(sed),v(out),v(bk),None,None,None,v(z),*(v(a) for a in h),v(lg))
    return x,bed
def steep(x,z,r=10.):                                                       # most height lost in any 10 m along the river, and how far the middle of the step moved
    g=np.arange(0,x[-1],.5);y=np.interp(g,x,z);n=int(r/.5);k=(y[n:]-y[:-n]);i=k.argmax();return k[i],g[i]+r/2
plan=[500.]*12+[400.]*40
if __name__=='__main__':
    print('height lost in the steepest 10 m of river, out of a 30 m vertical step (and metres the step moved upstream)')
    for Q,K in((.1,1.),(.5,1.),(.5,3.),(2.,1.),(2.,3.),(5.,3.)):
        r=[]
        for name,dx,div in(('20 m, today\'s steps',20.,1),('5 m, today\'s steps',5.,1),('2 m, today\'s steps',2.,1),('2 m, steps/10',2.,10),('2 m, steps/100',2.,100),('0.5 m, steps/400',.5,400)):
            x,z=run(dx,[t/div for t in plan for _ in range(div)],Q,K,18.5);s,p=steep(x,z);r.append('%s %.1f (%.0f)'%(name,s,p-1000))
        print('Q %.1f m3/s, rock weakness %.0f:'%(Q,K),' | '.join(r),flush=True)
