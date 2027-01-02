"""Save actual native fields at the paired T1, T4, T5 and T6 experiments."""
from pathlib import Path
import sys,json
from hashlib import sha256
import numpy as np
from mouth import cases
from bench5 import initial
from bench6 import arm
from turns import cycle
from delivery import deliver
from isolate import closing
from trace import LINEAR,DATES,fresh
from wetbed import summary
from krylov import GMRES


def extract(work,seed,build,out,dates):
    out.mkdir(exist_ok=False,parents=True)
    gm = GMRES(LINEAR)
    for form,M,x,k in cases(work,seed,dates):
        if not (out/'mesh.npz').exists():
            i = np.repeat(np.arange(M.N),np.diff(M.p))
            sel = i<M.nb
            np.savez_compressed(out/'mesh.npz',area=M.area,xy=M.xy,tri=M.tri,
                                u=i[sel],v=M.nb[sel],length=M.L[sel])
        if k!=332:
            assert np.max(x['H'])==0.
        base = initial(work,seed,k)
        array = {op:x[op] for op in ['sea','mode','rec','Q','ocean','run','river','wave',
                  'z_start','z_repose','z_coast13','z_mouths13','z_spread_pc','s_spread_pc']}
        array['H'] = x['H']
        row = dict(step=k,seed=seed,ice_vertices=int(np.count_nonzero(x['H'])))
        for label in ('T1','T2','T4','T5','T6'):
            state = x
            if label=='T4':
                b,s = x['z_coast13'].copy(),x['s_coast13'].copy()
                _,_,_ = deliver(form,M,x,b,s,'water')
                state = dict(x,z_mouths13=b,s_mouths13=s)
            if label in ('T5','T6'):
                b,s = x['z_repose'].copy(),x['s_repose'].copy()
                f = cycle if label=='T5' else arm(build/'bar0.so',1.1)
                mb,w,info,e,o,ex = f(form,M,x,b,s,base['notch'].copy(),base['wear'].copy(),
                                     np.zeros(M.N),base['time'],8,'dated','water')
                state = dict(x,z_mouths13=b,s_mouths13=s,oc2=o,expo=e,ex2=ex)
            if label=='T1':
                bed,soil = x['z_spread_pc'],x['s_spread_pc']
            else:
                bed,soil,_ = closing(form,M,state,'full',1,False,gm)
            array[label] = bed
            array['s_'+label] = soil
            o,w,rec,_,_ = fresh(np,form,M,bed,x['H'],x['sea'])
            array['o_'+label] = o
            array['depth_'+label] = np.maximum(0.,w-bed-x['H'])*(o==0)
            array['rec_'+label] = rec
            row[label] = dict(final=summary(np,form,M,x,bed),sha256=sha256(bed.tobytes()).hexdigest())
            if label in ('T5','T6'):
                row[label]['rock_m3'] = info['rock_m3']
                row[label]['export_m3'] = mb[0]
        np.savez_compressed(out/f'state{k}.npz',**array)
        print(json.dumps(row,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    extract(Path(sys.argv[1]),int(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),
            list(map(int,sys.argv[5:])) or DATES)
