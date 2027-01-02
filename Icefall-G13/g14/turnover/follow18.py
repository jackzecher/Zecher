"""Continue the T11 physical operators on their same 120 m grid to 2.600 Ma.
Require ice separation for every attack. No drift or dune epoch is in range.
"""
import sys
import numpy as np
from drift8 import Grade,projection
from turns import cycle,end_budget
from capture import KEYS
from chronology import Chronology,view
from fringe import Separated


class Follow(Chronology):
    def step(self,s,n,reference,old):
        """Return a ledger with the untouched native warning and T1 route scores."""
        assert n in (8,16) and s.pitch==120.
        assert -2700000.-25000./n<=s.t<=-2600000.-25000./n
        form,M,f = self.form,s.mesh,s.f
        op = form.lib
        functions = op.fluvial13,op.coast13,op.mouths13,op.spread_pc
        _,wave,plume,_ = functions
        dt = 25000./n
        last = {}

        def fluvial(nodes,*args):
            loc = sys._getframe(1).f_locals
            assert loc['s'] is s and nodes==M.N and not last
            code = self.flux(nodes,*args)
            account = view(args[KEYS.index('book')],8)
            assert 0<=code<12 and account[5]==0.
            last.update(column=account.tolist(),after_channels=reference.count(reference.flag(f['bed'])))
            return code

        def coast(*args):
            loc = sys._getframe(1).f_locals
            assert loc['s'] is s and len(last)==2
            x = {k:loc[k] for k in ('mode','ocean','H','Q','rec','run','sea','qc','Ks','K')}
            x.update(expo=s.expo,river=loc['load'].copy())
            op.mouths13 = plume
            initial = reference.flag(f['bed'])
            ice = np.flatnonzero(x['H']>0.)
            attack = Separated(M,ice,wave) if len(ice) else wave
            mb,w,r,e,o,ex = cycle(form,M,x,f['bed'],f['sed'],f['notch'],f['wear'],old,
                                   s.t,1,'dated','water',attack,dt)
            if len(ice):
                assert attack.calls==1
            op.mouths13 = deposit
            s.expo,s.esea = e,x['sea']
            x['expo'] = e
            loc['oc2'][:] = o
            loc['ex2'][:] = ex
            last.update(x=x,book=mb.tolist(),stock=w,marine=r,after_land=reference.count(initial))
            return r['wave_m3']

        def deposit(*args):
            loc = sys._getframe(1).f_locals
            assert loc['s'] is s and 'recorded' not in last
            loc['mb'][:] = last['book']
            last['recorded'] = True

        def spread(*args):
            assert last.pop('recorded') and args[8].value==dt
            x = last['x']
            b,t,p = projection(reference,x['sea'],form,M,x,f['bed'],f['sed'],s.expo,n,self.linear)
            f['bed'][:],f['sed'][:] = b,t
            it = p['iterations']
            view(args[-1],8)[:] = [p['active'],2*p['edges'],-1,p['residual_m'],1.e-8,-1,-1,it]
            last['spread'] = p
            return it

        op.fluvial13,op.coast13,op.spread_pc = fluvial,coast,spread
        try:
            ledger = s.advance(dt)
        finally:
            op.fluvial13,op.coast13,op.mouths13,op.spread_pc = functions
        x = last.pop('x')
        r = last['marine']
        w = end_budget(form,M,x,f['bed'],last.pop('stock'),r,dt)
        assert ledger[-8:]==last['book'] and abs(ledger[6])<1.e-8
        assert ledger[13]==r['wave_m3']
        assert abs(ledger[25]-r['water_in_m3'])<max(1.e-5,1.e-10*ledger[25])
        assert abs(ledger[31])<max(1.e-5,1.e-10*(ledger[23]+ledger[28]))
        grade = Grade(x)
        current = grade.count(grade.flag(f['bed']))
        assert current[1]/max(grade.flow,1.e-9)==ledger[20]
        last.update(current=current,flow=grade.flow,ledger=ledger[:32])
        return w,last
