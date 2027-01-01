"""C2 cross-solver comparisons and graph sensitivity at fixed opening states."""
from pathlib import Path
import numpy as np
import json
from finite import solve
from krylov import GMRES


def main(inputs,linear,output):
    gm=GMRES(linear)
    data={}
    for step in (9,50,73):
        baseline={}
        for draw in range(4):
            with np.load(inputs/f'a{draw}-{step}.npz') as f:
                c=dict(f)
            if not draw:opening=c
            else:c={**opening,**c}
            states={}
            for mode,alg in [('original','direct'),('original','gmres'),('full','gmres')]:
                gm.iterations.clear()
                try:
                    z,s,r=solve(c,footprint=mode,linear=None if alg=='direct' else gm)
                    r.update(peak_to_history_m=float(abs(z-c['result']).max()))
                    if alg=='gmres':r.update(iterations=sum(gm.iterations))
                    if draw==0:baseline[mode,alg]=z
                    if (mode,alg) in baseline:
                        dif=abs(z-baseline[mode,alg])
                        r.update(peak_m=float(dif.max()),node=int(dif.argmax()))
                    if (mode,'direct') in states:
                        r['vs_direct_m']=float(abs(z-states[mode,'direct']).max())
                    if ('original','gmres') in states:
                        dz=z-states['original','gmres']
                        r.update(vs_original_m=float(abs(dz).max()),redistributed_m3=float(.5*np.dot(abs(dz),c['area'])))
                    states[mode,alg]=z
                except ArithmeticError as e:
                    r=dict(failure=repr(e))
                data[f'{step}-{draw}-{mode}-{alg}']=r
                output.write_text(json.dumps(data,indent=1,allow_nan=False)+'\n')
                print(step,draw,mode,alg,r.get('peak_m'),r.get('vs_direct_m'),r.get('vs_original_m'),r.get('failure',''),flush=True)


if __name__=='__main__':
    import sys
    main(*map(Path,sys.argv[1:]))
