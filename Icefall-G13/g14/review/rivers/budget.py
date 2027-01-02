"""Where the ground gained and lost volume in the drawn square, by process and by how much water the point has. M m3 over the run."""
import numpy as np,sys,os
S=os.environ['COAST_WORK']+'/riv/runs/'
for r in sys.argv[1:]:
    w=np.load(S+r+'/who.npz');z=np.load(S+r+'/square.npz');b=z['box'];xy=z['xy'];k=(xy[:,0]>b[0])&(xy[:,0]<b[2])&(xy[:,1]>b[1])&(xy[:,1]<b[3]);A=z['area'];q=z['Q']/3.156e7
    assert len(w['xy'])==len(xy) and np.allclose(w['xy'],xy)
    bins=[(0,1e-4),(1e-4,1e-3),(1e-3,1e-2),(1e-2,.1),(.1,1e9)];lab=['<0.1 L/s','0.1-1','1-10','10-100','>0.1 m3/s']
    print(r.ljust(12)+'share of ground'.ljust(18)+''.join(('%.1f%%'%(100*A[k&(q>=lo)&(q<hi)].sum()/A[k].sum())).rjust(11) for lo,hi in bins)+'      sum   gains  losses');print(' '*30+''.join(x.rjust(11) for x in lab))
    for n in w.files:
        if n=='xy':continue
        v=w[n]*A
        if np.abs(v[k]).sum()/1e6<.02:continue
        print('   '+n.ljust(27)+''.join(('%.2f'%(v[k&(q>=lo)&(q<hi)].sum()/1e6)).rjust(11) for lo,hi in bins)+('%.2f'%(v[k].sum()/1e6)).rjust(9)+('%.2f'%(v[k&(v>0)].sum()/1e6)).rjust(8)+('%.2f'%(v[k&(v<0)].sum()/1e6)).rjust(8))
