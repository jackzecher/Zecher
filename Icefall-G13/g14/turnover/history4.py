"""T4 integration. C2+C7 with T2 wet support, changing only boundary delivery."""
from pathlib import Path
import json, sys
from trace import history, fresh
import wetbed
from delivery import deliver, convey


def run(work,seed,draw,rule,parts,steps):
    base = history.setup

    def setup(build,ref,d):
        np,form,path = base(build,ref,d)
        advance = form.Island.advance
        def step(s,dt):
            M = s.mesh
            op = form.lib
            attack,mouths = op.coast13,op.mouths13
            water0 = getattr(s,'boundary_stock',np.zeros(M.N))
            assert dt==25000. and len(water0)==M.N
            data = {}
            def coast(*args):
                frame = sys._getframe(1).f_locals
                assert frame['s'] is s
                data['river'] = frame['load'].copy()
                wave = attack(*args)
                data['wave'] = frame['load']-data['river']
                assert abs(wave-data['wave'].sum())<1.e-4
                return wave
            def deposit(*args):
                frame = sys._getframe(1).f_locals
                assert frame['s'] is s
                data.update({k:frame[k] for k in ('H','ocean','oc2','ex2','Q','w','rec',
                                                  'run','sea','qc','Ks')})
                data['total'] = frame['load']
                bed,sed = s.f['bed'],s.f['sed']
                initial = bed.copy()
                old = data['ocean']!=0
                blocked_river = data['river'][~old].sum()
                assert blocked_river==0.
                op.mouths13 = mouths
                book,s.boundary_stock,stats = deliver(form,M,data,bed,sed,rule,parts,water0)
                frame['mb'][:] = book
                k = int(np.argmax(bed-initial))
                stats.update(peak_id=k,peak_m=float(bed[k]),initial_m=float(initial[k]),
                             river_m3=float(data['river'][k]),wave_m3=float(data['wave'][k]),
                             sea=float(data['sea']),entry_m3=float(water0.sum()))
                data['stats'] = stats
            op.coast13,op.mouths13 = coast,deposit
            try:
                output = advance(s,dt)
            finally:
                op.coast13,op.mouths13 = attack,mouths
            stats = data['stats']
            # Recheck accommodation after spreading. Retain the new stock for
            # the next step, even though the active shoreline may move.
            stock = s.boundary_stock
            release = 0.
            if stock.any():
                bed = s.f['bed']
                route = fresh(np,form,M,bed,data['H'],data['sea']+.5)
                stock,_,_,passed,_ = convey(M,data,bed,route,np.zeros(M.N),stock,dt,s.par)
                release = float(passed.sum())
                s.boundary_stock = stock
            if rule!='gravity':
                supply = sum(c['supplied_m3'] for c in stats['records'])
                outlet = release+sum(c['passed_water_m3']+c['displaced_m3'] for c in stats['records'])
                err = stats['entry_m3']+supply-outlet-float(stock.sum())
                assert abs(err)<max(1.e-5,1.e-11*(supply+stats['entry_m3']))
                stats.update(water_in_m3=supply,water_out_m3=outlet,water_error_m3=err)
            stats.update(step=s.step,closing_m=float(s.f['bed'][stats['peak_id']]),
                         stored_m3=float(stock.sum()),post_release_m3=release,
                         relative_ledger=float(output[6]))
            with (work/'delivery.jsonl').open('a') as f:
                print(json.dumps(stats,separators=(',',':'),allow_nan=False),file=f)
            return output
        form.Island.advance = step
        return np,form,path
    history.setup = setup
    try:
        wetbed.integrate(work,seed,draw,steps,'full')
    finally:
        history.setup = base


if __name__=='__main__':
    run(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],
        int(sys.argv[5]),int(sys.argv[6]))
