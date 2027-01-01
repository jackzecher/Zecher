"""Run a complete C2+C7 stage with coupled T5 shore turns and T2 closing."""
from pathlib import Path
import json,sys
from trace import history
from turns import cycle,end_budget
import wetbed


def run(work,seed,draw,rule,turns,clock,steps):
    default = history.setup

    def attach(build,ref,d):
        np,form,path = default(build,ref,d)
        advance = form.Island.advance

        def step(s,dt):
            M = s.mesh
            assert dt==25000. and s.t<=-2725000.
            op = form.lib
            attack,mouths = op.coast13,op.mouths13
            state = {}
            control = clock=='inherited' and rule=='water' and turns==1
            def shore(*args):
                loc = sys._getframe(1).f_locals
                assert loc['s'] is s
                x = {k:loc[k] for k in ('ocean','H','Q','rec','run','sea','qc','Ks','K')}
                x.update(expo=s.expo,river=loc['load'].copy())
                if not control and (s.step%6==0 or not hasattr(s,'last')):
                    from turns import exposure
                    assert np.array_equal(exposure(form,M,s.f['bed'],x['sea']),s.expo)
                stock = getattr(s,'boundary_stock',np.zeros(M.N))
                # Dispatch the native plume within the wave interval. The
                # original second call receives only its accumulated ledger.
                op.mouths13 = mouths
                result = cycle(form,M,x,s.f['bed'],s.f['sed'],s.f['notch'],
                               s.f['wear'],stock,s.t,turns,clock,rule,attack,dt)
                book,s.boundary_stock,info,s.expo,o,e = result
                op.mouths13 = deposit
                if not control:
                    s.esea = x['sea']
                loc['oc2'][:] = o
                loc['ex2'][:] = e
                state.update(x=x,book=book,info=info)
                return info['wave_m3']
            def deposit(*args):
                loc = sys._getframe(1).f_locals
                assert loc['s'] is s and len(state)==3
                loc['mb'][:] = state['book']
                state['recorded'] = True
            op.coast13 = shore
            try:
                output = advance(s,dt)
            finally:
                op.coast13,op.mouths13 = attack,mouths
            assert state['recorded'] and np.array_equal(state['book'],output[-8:])
            info = state['info']
            s.boundary_stock = end_budget(form,M,state['x'],s.f['bed'],s.boundary_stock,info,dt)
            info.update(step=s.step,relative_ledger=float(output[6]))
            with (work/'turns.jsonl').open('a') as f:
                print(json.dumps(info,separators=(',',':'),allow_nan=False),file=f)
            return output
        form.Island.advance = step
        return np,form,path

    history.setup = attach
    try:
        wetbed.integrate(work,seed,draw,steps,'full')
    finally:
        history.setup = default


if __name__=='__main__':
    run(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],int(sys.argv[5]),
        sys.argv[6],int(sys.argv[7]))
