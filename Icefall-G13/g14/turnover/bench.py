"""T4 matched gravity-only and moving-mouth responses with equal input volumes."""
from pathlib import Path
import json,sys
import numpy as np
from mouth import cases,origins
from delivery import deliver
from isolate import closing,compare
from wetbed import summary
from trace import LINEAR
from krylov import GMRES


def trial(work,seed,dates,parts=(1,2,4,8,16),rules=('gravity','water')):
    for form,M,x,step in cases(work,seed,dates):
        base = origins(M,x)
        peak = base['peak']
        gm = GMRES(LINEAR)
        before = x['z_coast13']
        control,_,control_info = closing(form,M,x,'full',1,False,gm)
        prior = {}
        for division in parts:
            for mode in rules:
                b,s = before.copy(),x['s_coast13'].copy()
                book,storage,changes = deliver(form,M,x,b,s,mode,division)
                probe = dict(seed=seed,step=step,rule=mode,parts=division,
                             original=base['isolated_m3'],book=book.tolist(),
                             original_peak_deposit_m=float((x['z_mouths13']-before).max()),
                             peak_deposit_m=float((b-before).max()),
                             displaced=compare(M,b,x['z_mouths13']),
                             peak_node=int(np.argmax(b-before)),
                             net=changes['solid_error_m3'],storage_m3=float(storage.sum()),
                             pre_spread=summary(np,form,M,x,b))
                records = changes['records']
                for key in records[0]:
                    if key=='water_error_m3':
                        probe['max_water_error_m3'] = max(abs(c[key]) for c in records)
                    elif key not in ('max_rise_m','active','end_storage_m3','initial_m3'):
                        probe[key] = sum(c[key] for c in records)
                target = dict(x,z_mouths13=b,s_mouths13=s)
                bed,soil,out = closing(form,M,target,'full',1,False,gm)
                probe.update(final=out['final'],vs_refresh=compare(M,bed,control),
                             vs_original=compare(M,bed,x['z_spread_pc']),
                             max_rise_m=float((bed-before).max()),
                             refresh_end=control_info['final'],
                             closing_solve=out['solves'][0])
                if mode in prior:
                    probe['previous'] = compare(M,bed,prior[mode])
                if mode=='water':
                    probe['vs_gravity'] = compare(M,bed,prior['gravity'])
                prior[mode] = bed
                if peak:
                    i = peak['id']
                    probe['at_peak'] = dict(id=i,T1=float(x['z_spread_pc'][i]),T2=float(control[i]),
                                            immediate=float(b[i]),final=float(bed[i]))
                print(json.dumps(probe,allow_nan=False,separators=(',',':')),flush=True)


if __name__=='__main__':
    rules = ('gravity','water')
    if sys.argv[-1]=='--carry':
        rules = ('carry',)
        sys.argv.pop()
    trial(Path(sys.argv[1]),int(sys.argv[2]),list(map(int,sys.argv[3:])),rules=rules)
