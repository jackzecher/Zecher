"""Drop the middle observation at each date. Keep the imposed sea as a separate input."""
import numpy as np
from late import inputs,flood,sea,cli,SEEDS,write,check


def omit(time,z,h,weights,seed):
    levels=list(map(sea,time))
    for j in range(1,len(time)-1):
        a,b,c=time[j-1:j+2]
        f=(b-a)/(c-a)
        interp=lambda values: np.asarray(values[j-1],float)*(1.-f)+np.asarray(values[j+1],float)*f
        level=levels[j]
        chord=float(interp(levels))
        land=z[j].astype(float)
        ice=h[j].astype(float)
        alt=interp(z)
        hi=interp(h)
        below=land<level
        central=flood(ice<1.12*(level-land))
        pred=flood(hi<1.12*(level-alt))
        wrong=flood(ice<1.12*(chord-land))
        both=flood(hi<1.12*(chord-alt))
        for band,w in weights.items():
            m=lambda x:float(np.sum(w*x)/w.sum())
            row=dict(seed=seed,band=band,t0=a,t=b,t1=c,sea=level,chord=chord,bed=m(land),
                     prediction=m(alt),mae=m(abs(alt-land)),old_mae=m(abs(z[j-1]-land)),
                     young_mae=m(abs(z[j+1]-land)),below=m(below),pred_below=m(alt<level),
                     open=m(central),pred_open=m(pred),miss=m(central&~pred),extra=m(pred&~central),
                     chord_open=m(wrong),both_open=m(both))
            check(abs(row['open']-row['pred_open']-row['miss']+row['extra'])<1.e-10,'area identity')
            yield row


def run(out,g13,support):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for seed in SEEDS:
        rows.extend(omit(*inputs(seed,g13,support),seed))
    write(out,'withheld',rows)


if __name__=='__main__':
    run(**cli())
