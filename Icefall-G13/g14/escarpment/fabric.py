"""Reconstruct G13 lineaments before erosion. Check the interpretation of 1.88.

The published relation in Ceccato et al. 2022, Fig. 6a, is cumulative.
Retain finite cutoffs, count, centers, random variates, strike and curvature.
Compare both hypotheses on the same realization. No full formation runs.
"""
import gc
import json

import resource
from types import SimpleNamespace
import numpy as np
from census import options,SEEDS
from engine.world import Geology,W


N = 1280
DX = W/N
L0,L1 = 250.,12000.
COUNT = 4200
ALPHA = 1.88
TRIALS = ("engine","cumulative")


def length(u,alpha=ALPHA):
    """Inverse of a finite, decreasing cumulative law. u is the CDF."""
    if not alpha>0. or np.any((u<0.)|(u>1.)):
        raise ValueError("invalid lineament probability")
    return (L0**(-alpha)+u*(L1**(-alpha)-L0**(-alpha)))**(-1./alpha)


def survival(x,alpha=ALPHA):
    v = np.clip(x,L0,L1)
    return (v**(-alpha)-L1**(-alpha))/(L0**(-alpha)-L1**(-alpha))


def reference(seed):
    # fine() reads only strike, numeric band and stream [seed,8]. Its input
    # band affects units, never corr, so omit that large unrelated tectonic
    # precomputation and isolate the exact original function.
    holder = SimpleNamespace(strike=np.random.default_rng([seed,7]).uniform(0.,np.pi),
                             band=np.zeros((N//2,N//2)))
    Geology.fine(holder,np.random.default_rng([seed,8]))
    return holder.corr


def recover(seed):
    rng = np.random.default_rng([seed,8])
    strike = np.random.default_rng([seed,7]).uniform(0.,np.pi)
    # Geology.fine draws four contact, five mass and five friction grids.
    for _ in range(14):
        rng.standard_normal((N,N))
    ka,kb = np.meshgrid(*[np.fft.fftfreq(N,DX)]*2)
    u,v = np.cos(strike)*ka+np.sin(strike)*kb,-np.sin(strike)*ka+np.cos(strike)*kb
    del ka,kb
    def cluster(L):
        a = np.fft.fft2(rng.standard_normal((N,N)))
        f = np.fft.ifft2(a*np.exp(-2*(np.pi*L)**2*(u**2+v**2))).real
        return f/f.std()
    den = np.exp(.7*cluster(2500)+.5*cluster(1000)+.5*cluster(400))
    cdf = np.cumsum(den.ravel())
    cdf /= cdf[-1]
    rank = rng.random(COUNT)
    k = np.searchsorted(cdf,rng.random(COUNT))
    y = (k//N+rng.random(COUNT))*DX
    x = (k%N+rng.random(COUNT))*DX
    angle = strike+np.array([.9,-.65,.05])[rng.choice(3,COUNT,p=[.4,.35,.25])]
    angle += rng.normal(0.,.16,COUNT)
    bend = rng.normal(0.,.10,COUNT)
    return {key:np.column_stack([x,y,length(rank,alpha),angle,bend]) for key,alpha in
            zip(TRIALS,[ALPHA-1.,ALPHA])}


def raster(lines):
    """Replay the scalar zone-of-damage field for comparison with G13."""
    mask = np.zeros((N,N))
    for x,y,L,a,b in lines:
        c,s = np.cos(a),np.sin(a)
        w = .01*L
        wd = max(w,24.)
        extra = 3.*wd+abs(b)*L/4.
        ex,ey = abs(c)*L/2.+extra,abs(s)*L/2.+extra
        bottom,top = max(0,int((y-ey)/DX)),min(N,int((y+ey)/DX)+2)
        left,right = max(0,int((x-ex)/DX)),min(N,int((x+ex)/DX)+2)
        if bottom>=top or left>=right:
            continue
        Y = (np.arange(bottom,top)+.5)[:,None]*DX-y
        X = (np.arange(left,right)+.5)[None,:]*DX-x
        p = X*c+Y*s
        offset = -X*s+Y*c-b*(p*p/L-L/8.)
        weight = min(1.,1.15*w/wd)*np.exp(-(offset/wd)**2)
        weight *= np.clip(1.-(2.*p/L)**2,0.,1.)**.7
        np.maximum(mask[bottom:top,left:right],weight,out=mask[bottom:top,left:right])
    return 1.5*mask


def box_count(lines):
    """Box occupancy of full latent traces clipped to the simulation square.

    Sample every ≤5 m of arc and report the direct sampled occupancy at
    60–3840 m. Coverage and data masks differ from field mapping.
    """
    z = np.zeros((N*2,N*2),np.uint8)
    arc = 0.
    for x,y,L,a,b in lines:
        c,s = np.cos(a),np.sin(a)
        n = int(np.ceil(L*np.hypot(1.,b)/5.))
        t = np.linspace(-.5*L,.5*L,n+1)
        o = b*(t*t/L-L/8.)
        X,Y = x+c*t-s*o,y+s*t+c*o
        use = (X>=0.)&(Y>=0.)&(X<W)&(Y<W)
        z[(Y[use]/(DX*.5)).astype(int),(X[use]/(DX*.5)).astype(int)] = 1
        arc += np.hypot(np.diff(X),np.diff(Y))[use[:-1]&use[1:]].sum()
    sides = [60,120,240,480,960,1920,3840]
    counts = []
    for side in sides:
        k = int(W/side)
        counts.append(int(z.reshape(k,len(z)//k,k,len(z)//k).max(axis=(1,3)).sum()))
    local = -np.diff(np.log2(counts))
    return dict(sampled_m=sides,boxes=counts,adjacent_exponents=local.tolist(),
                fitted_dimension=float(-np.polyfit(np.log2(sides),np.log2(counts),1)[0]),
                clipped_arc_km_per_km2=arc*1000./(W*W))


def run(seed,out):
    field = reference(seed)
    gc.collect()
    populations = recover(seed)
    report = {}
    for key,alpha in zip(TRIALS,[ALPHA-1.,ALPHA]):
        lines = populations[key]
        f = raster(lines)
        error = float(np.max(np.abs(f-field)))
        if key=="engine" and error>1.e-10:
            raise ArithmeticError(f"failed to replay fracture field, max deviation {error}")
        L = lines[:,2]
        cuts = np.array([500.,1000.,2000.,5000.,10000.])
        report[key] = dict(n=COUNT,alpha=alpha,excess_over_m=cuts.tolist(),
            observed_excess=[int((L>c).sum()) for c in cuts],
            expected_excess=(COUNT*survival(cuts,alpha)).tolist(),
            average_chord_m=float(L.mean()),length_km=float(L.sum()/1000.),
            mean_corr=float(f.mean()),corr_over_half_share=float(np.mean(f>.5)),
            max_deviation_from_engine=error,**box_count(lines))
    np.savez(out/f"fabric-{seed}.npz",**populations)
    report["peak_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (out/f"fabric-{seed}.json").write_text(json.dumps(report,allow_nan=False,indent=2)+"\n")
    print(seed,report["engine"]["max_deviation_from_engine"],report["peak_mib"],flush=True)


if __name__=="__main__":
    a = options()
    if a.supply:
        raise ValueError("lineaments predate drainage")
    for seed in SEEDS if a.seed is None else [a.seed]:
        run(seed,a.out)
