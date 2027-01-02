"""How steep faces come and go during a run.  facetime.py SPACING RUN ..."""
import sys,os,numpy as np,faces as F,riverfeat as R,tempfile
sys.path.insert(0,os.environ['COAST_WORK']+'/code');import feat
M=int(sys.argv[1]);tot=sum(F.drops(R.real(i,F.CELL[M])[0]) for i in range(24));rate=tot/np.maximum(tot[:,:1],1)
print('counted / expected at equal steepness'.ljust(40)+''.join(n.rjust(10) for n in F.NAMES[1:]))
for r in sys.argv[2:]:
    p=os.environ['COAST_WORK']+'/riv/runs/'+r+'/square.npz';z=dict(np.load(p));T=z['times']
    want=[-60e3,-45e3,-30e3,-22e3,-10e3,-4e3];J=[int(np.abs(T-w).argmin()) for w in want if np.abs(T-w).min()<1]
    for j in J+[99]:
        q=dict(z)
        if j<99:
            if f'h{j}_bed' not in z:continue
            q['f_bed']=z[f'h{j}_bed'].astype(float);q['f_sed']=z[f'h{j}_sed'].astype(float)
        with tempfile.NamedTemporaryFile(suffix='.npz',dir=os.environ['COAST_WORK']+'/riv/t10') as f:
            np.savez(f.name,**{k:v for k,v in q.items() if not(k[0]=='h' and k[1:2].isdigit())});x=F.drops(feat.formed(f.name))
        e=(x[:,:1]*rate[:,1:]).sum(0);print((r+' at %d years ago'%(-T[j] if j<99 else 0)).ljust(40)+''.join(('%.2f'%v).rjust(10) for v in x[:,1:].sum(0)/np.maximum(e,1e-9)))
