"""Compare coupled wave clocks on identical incoming states."""
import sys,json,time
from pathlib import Path
import numpy as np
from turns import cycle,exposure,end_budget
from delivery import deliver
from mouth import cases
from isolate import closing,compare
from trace import LINEAR
from krylov import GMRES
from wetbed import summary


def protocols(maximum):
    if maximum<0:
        # Additional independent refinement from the same initial state.
        for n in ((64,128) if maximum>=-128 else (256,512)):
            if n<=-maximum:
                yield n,'dated','water'
        return
    yield 1,'inherited','water'
    for n in (1,2,4,8,16,32,64):
        if n>maximum:
            break
        yield n,'dated','water'
        if n>1:
            yield n,'fixed','water'
        if n==8:
            yield n,'dated','carry'


def initial(work,seed,step):
    with np.load(work/f't{seed}_0/pre{step}.npz') as f:
        return dict(notch=f['field_notch'],wear=f['field_wear'],time=float(f['attr_t']),
                    old_level=float(f['attr_esea']))


def bench(work,seed,dates,maximum):
    gm = GMRES(LINEAR)
    for form,M,x,step in cases(work,seed,dates):
        base = initial(work,seed,step)
        check = (step-1)%6==0 or abs(x['sea']-base['old_level'])>10.
        if check:
            assert np.array_equal(exposure(form,M,x['z_repose'],x['sea']),x['expo'])
        previous = {}
        for count,clock,rule in protocols(maximum):
            tic = time.perf_counter()
            b,s = x['z_repose'].copy(),x['s_repose'].copy()
            mb,w,info,e,o,ex = cycle(form,M,x,b,s,base['notch'].copy(),base['wear'].copy(),
                                     np.zeros(M.N),base['time'],count,clock,rule)
            if clock=='inherited':
                old,sed = x['z_coast13'].copy(),x['s_coast13'].copy()
                book,stock,_ = deliver(form,M,x,old,sed,'water')
                for new,ref in [(b,old),(s,sed),(book,mb),(w,stock),(o,x['oc2']),(ex,x['ex2'])]:
                    assert np.array_equal(new,ref),float(np.max(np.abs(new-ref)))
            state = dict(x,z_mouths13=b,s_mouths13=s,oc2=o,expo=e,ex2=ex)
            info.update(seed=seed,step=step,fetch_checked=check,book=mb.tolist(),
                        before=summary(np,form,M,x,b),transfer_s=time.perf_counter()-tic)
            bed,soil,out = closing(form,M,state,'full',1,False,gm)
            end_budget(form,M,x,bed,w,info)
            info.update(final=out['final'],solve=out['solves'][0],
                        departure=out['departure'],total_s=time.perf_counter()-tic)
            if count>1 and rule=='water' and clock in previous:
                info['previous'] = compare(M,bed,previous[clock])
            if clock=='fixed' or rule=='carry':
                info['vs_dated'] = compare(M,bed,previous['dated'])
            if clock=='dated' and count==1:
                if 'inherited' in previous:
                    info['vs_inherited'] = compare(M,bed,previous['inherited'])
                previous['fixed'] = bed
            if rule=='water':
                previous[clock] = bed
            print(json.dumps(info,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    bench(Path(sys.argv[1]),int(sys.argv[2]),list(map(int,sys.argv[4:])),int(sys.argv[3]))
