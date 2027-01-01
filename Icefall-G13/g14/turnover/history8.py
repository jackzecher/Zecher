"""T8 first-stage integration on the C2+C7 build, one process per history."""
from pathlib import Path
import sys,json,ctypes as ct
import numpy as np
from trace import history,layer_history,BUILD,REF,ROOT,LINEAR
from drift8 import advance
from krylov import GMRES


def history8(work,seed,n,steps,policy='moving',draw=0):
    assert seed in (281115,321492) and draw in (0,1)
    work.mkdir(parents=True,exist_ok=False)
    default = history.setup
    gm = GMRES(LINEAR)

    def attach(build,ref,d):
        libnp,form,path = default(build,ref,d)
        original = form.Island.advance

        def update(s,dt):
            assert dt==25000. and s.t<=-2725000. and s.pitch==120.
            M,f = s.mesh,s.f
            op = form.lib
            wave,plume,spread = op.coast13,op.mouths13,op.spread_pc
            trace = {}

            def coast(*args):
                local = sys._getframe(1).f_locals
                assert local['s'] is s and not trace
                x = {k:local[k] for k in ('mode','ocean','H','Q','rec','run','sea','qc','Ks','K')}
                x.update(expo=s.expo,river=local['load'].copy())
                stock = getattr(s,'boundary_stock',np.zeros(M.N))
                op.mouths13 = plume
                result = advance(form,M,x,f['bed'],f['sed'],f['notch'],f['wear'],
                                 stock,s.t,n,'dated',policy,gm,wave)
                s.boundary_stock,info,s.expo,o,e = result
                s.esea = x['sea']
                local['oc2'][:] = o
                local['ex2'][:] = e
                trace['info'] = info
                op.mouths13 = deposit
                return info['wave_m3']

            def deposit(*args):
                local = sys._getframe(1).f_locals
                assert local['s'] is s and len(trace)==1
                local['mb'][:] = trace['info']['book']
                trace['recorded'] = True

            def completed(*args):
                # Transport ran inside coast. Report its worst residual and
                # total iterations without another 25 kyr of sediment flux.
                assert trace['recorded'] and len(trace)==2
                rows = trace['info']['spreads']
                peak = max(rows,key=lambda r:r['residual_m'])
                iters = sum(r['iterations'] for r in rows)
                ptr = ct.cast(args[-1],ct.POINTER(ct.c_double))
                np.ctypeslib.as_array(ptr,shape=(8,))[:] = [
                    peak['active'],2*peak['edges'],-1,peak['residual_m'],1.e-8,-1,-1,iters]
                trace['done'] = True
                return iters

            op.coast13,op.spread_pc = coast,completed
            try:
                ledger = original(s,dt)
            finally:
                op.coast13,op.mouths13,op.spread_pc = wave,plume,spread
            assert trace['done']
            info = trace['info']
            final = info['final']
            assert info['book']==ledger[-8:]
            assert final['bad'][1]/max(1.e-9,final['flow'])==ledger[20]
            assert abs(ledger[6])<1.e-8 and ledger[13]==info['wave_m3']
            info.update(seed=seed,step=s.step)
            with (work/'motion.jsonl').open('a') as file:
                print(json.dumps(info,allow_nan=False,separators=(',',':')),file=file)
            return ledger

        form.Island.advance = update
        return libnp,form,path

    history.setup = attach
    try:
        layer_history.run(BUILD,REF,LINEAR,ROOT,work/'history',draw,steps,seed)
    finally:
        history.setup = default


if __name__=='__main__':
    args = sys.argv
    history8(Path(args[1]),*map(int,args[2:5]),args[5],int(args[6]))
