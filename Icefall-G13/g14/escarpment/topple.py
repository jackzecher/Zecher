"""Independent reimplementation of the Lamb & Dietrich (2009) column test.

Purpose: test a competing steep-scarp retention mechanism, on the measured
scale of the observations. This geometry is NOT used to build G13 faces.
DOI 10.1130/B26482.1, equations 1–8 and 11–13. SI, per unit width.
"""
import argparse
import json
from pathlib import Path
import numpy as np

G = 9.80665
WATER = 1000.


def alpha(fr):
    """Brink speed divided by mean upstream speed under planar free overflow."""
    f = np.asarray(fr,float)
    if (f<=0).any():
        raise ValueError("Froude number must be positive")
    return np.where(f>1.,1.+.4/f**2,1.4/f**(2./3.))


def pool(h,fr,H):
    """Stationary planar jet impinging on a horizontal bed, Eq. 13."""
    a = alpha(fr)
    brink2 = fr**2*a**3
    cosine = np.sqrt((2.+brink2)/(2.+brink2+2.*a**(2./3.)*H/h))
    return h*np.sqrt(1.+2.*(1.-cosine)*fr**2)


def balance(h,v,fr,S,H,L,tip,eta,water,rho,cd=1.):
    """Resisting and overturning moments divided by channel breadth, N.

    h and v are flow depth and speed upstream, S bed grade, H and L block
    height and thickness, tip tangent positive down-valley, eta protrusion,
    water wetted depth measured from the pivot, rho saturated density.
    """
    cos = 1./np.hypot(1.,tip)
    ratio = alpha(fr)
    gravity = .5*rho*G*L*H*cos*(L-H*tip)
    buoyancy = .5*WATER*G*L**2*np.clip(water,0.,H)
    shear = WATER*G*h*S*ratio**2*L*H
    drag = .5*WATER*cd*eta*(v*ratio)**2*H
    return gravity-buoyancy,shear+drag


def field(width):
    """Invert the same laws for Box Canyon dimensions. External consistency only."""
    H, rho, Cf, S = 35.,2800.,.005,.009
    fr = np.sqrt(S/Cf)
    lo, hi = .0001,100.
    for _ in range(60):
        h = .5*(lo+hi)
        water = pool(h,fr,H)
        a,b = balance(h,fr*np.sqrt(G*h),fr,S,H,width,S,.1*width,water,rho)
        if a>b:
            lo = h
        else:
            hi = h
    return dict(width_m=width, depth_m=round(h,5), pool_m=round(float(water),5))


def observations(path):
    """Parse numerical rows in Table 1 from a layout-preserving text export."""
    records = {}
    for line in path.read_text().splitlines():
        row = line.replace("−","-").replace("–","-").split()
        if len(row)!=11:
            continue
        try:
            numbers = [float(v) for v in row]
        except ValueError:
            continue
        if not row[0].isdigit() or numbers[-1] not in (1.,2.):
            continue
        i = int(row[0])
        if i in records:
            raise ValueError(f"repeated experiment {i}")
        records[i] = numbers
    if set(records) != set(range(1,72))-{25,52}:
        raise ValueError("expected 69 numerical rows of Table 1, no substitutions")
    return np.asarray([records[k] for k in sorted(records)])


def bounds(h,fr,w,H,failed):
    """Reproduction limits, including rounding of printed Table 1 values.

    If 0 ≤ cos(delta) ≤ 1, Eq. 13 requires h ≤ Hp ≤ h sqrt(1+2 Fr²)
    regardless of plunge height. h and w printed to 0.1 cm, Fr to 0.01.
    Alternatives are interpreted after observing the discrepancy. Using
    the actual pivot as a datum leaks the observed failure mode, so that
    variant cannot independently predict the pivot.
    """
    if (fr<1.01).any():
        raise ValueError("bounds derived for supercritical runs")
    result = {}
    for pivot in [False,True]:
        obs = w+(.5*H*(failed==1) if pivot else 0.)
        lo = obs+.0005 < h-.0005
        for brink in [False,True]:
            # Fr² alpha³ increases for supercritical Fr (2Fr² > 1.6).
            fmax = fr+.005
            energy = fmax**2*(alpha(fmax)**3 if brink else 1.)
            hi = obs-.0005 > (h+.0005)*np.sqrt(1.+2.*energy)
            key = ("pivot" if pivot else "base")+("_brink" if brink else "_upstream")
            result[key] = dict(low=int(lo.sum()),high=int(hi.sum()),n=len(w))
    return result


def reproduce(y):
    """Use every measured onset, including experiments with obstructed overflow."""
    ix,S,tip,h,L,eta,w,q,v,fr,failed = y.T
    h,L,eta,w = h*.01,L*.01,eta*.001,w*.01
    H = .194
    predicted = pool(h,fr,H)
    result = {}
    for name,k in [("all",ix>0),("narrow",L<.09),("widest",L>.09)]:
        diff = (w[k]-predicted[k])/H
        result[name] = dict(n=int(k.sum()),
            pool_median_abs_fraction_H=round(float(np.median(abs(diff))),5),
            pool_rmse_fraction_H=round(float(np.sqrt(np.mean(diff**2))),5),
            over_H=int(np.sum(predicted[k]>H)),
            pool_bounds=bounds(h[k],fr[k],w[k],H,failed[k]))
        for label, water in [("measured_pool",w),("modeled_pool",predicted)]:
            ratios = []
            for height in [H*.5,H]:
                M,D = balance(h,v,fr,S,height,L,tip,eta,water-H+height,2240.)
                ratios.append(M/D)
            top, full = ratios
            # The lower resistance-to-drive ratio predicts the first pivot.
            predicted_mode = np.where(full<top,2,1)
            observed_ratio = np.where(failed==2,full,top)[k]
            result[name][label] = dict(
                measured_top=int(np.sum(k & (failed==1))),
                measured_full=int(np.sum(k & (failed==2))),
                correct_top=int(np.sum(k & (failed==1) & (predicted_mode==1))),
                correct_full=int(np.sum(k & (failed==2) & (predicted_mode==2))),
                missed_ids=ix[k & (predicted_mode!=failed)].astype(int).tolist(),
                fs_at_observed_failure_p10_p50_p90=
                    np.round(np.percentile(observed_ratio,[10,50,90]),4).tolist(),
                still_stable_at_measured_onset=int((observed_ratio>1.).sum()))
    result["box_canyon"] = [field(.5),field(1.)]
    return result


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("table",type=Path)
    args = ap.parse_args()
    print(json.dumps(reproduce(observations(args.table)),indent=2))
