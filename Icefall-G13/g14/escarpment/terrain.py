"""Independent 60 m terrain challenge, following the published validation masks."""
import json
import resource
import sys
import numpy as np

from census import ROOT, SEEDS, options
sys.path.insert(0,str(ROOT/"validation"))
from measure import B, Field, avg, digest

DX = 60.
NOTICE = ("Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus "
          "Defence and Space GmbH 2014-2018 provided under COPERNICUS by the "
          "European Union and ESA. All rights reserved. The organisations in charge "
          "of the Copernicus programme by law or by delegation do not incur any "
          "liability for any use of the Copernicus WorldDEM-30.")
BINS = [("headwater",0.,.25),("small",.25,2.),("middle",2.,10.),
        ("large",10.,np.inf)]


def project(source,seed):
    with np.load(source/str(seed)/"stage6.npz",allow_pickle=False) as state:
        xy,tri,z = state["xy"],state["tri"],state["f_bed"]
        wet = (state["l_mode"]==2)&(state["l_ocean"]==0)
        head = np.where(wet,state["l_w"],z)
    for east,north in [(0.,0.),(30.,0.),(0.,30.),(30.,30.)]:
        field = Field(xy-[east,north],tri)
        total = avg(np.where(field(wet)>.5,field(head),field(z)))
        if not east and not north:
            with np.load(ROOT/f"evidence/validation/{seed}-grid.npz",allow_pickle=False) as stored:
                if np.max(abs(total-stored["z"]))>1.e-8:
                    raise ArithmeticError("cannot reproduce central projection")
        del field
        yield f"{seed}-{int(east)}-{int(north)}", total


def observe(raw):
    z = np.maximum(raw.astype(float),0.)
    if z.shape!=(384,384) or not np.isfinite(z).all():
        raise ValueError("invalid 60 m raster")
    keep = B.ndi.binary_erosion(z>60.,structure=B.FULL8)
    keep[:16]=keep[-16:]=keep[:,:16]=keep[:,-16:]=False
    r,area,grade = B.d8(z,DX)
    b1 = grade[keep & (area>=.25) & (area<=2.) & (grade>0.)]
    keep,r,a,s = keep.ravel(),r.ravel(),area.ravel(),grade.ravel()
    ids = np.flatnonzero((r>=0)&(s>0.))
    # Highest-area incoming edge. Resolve ties by lowest raster index.
    ranked = ids[np.lexsort((ids,-a[ids]))]
    dest,indices = np.unique(r[ranked],return_index=True)
    donor = np.full(len(r),-1,np.int64)
    donor[dest] = ranked[indices]
    w = z.shape[1]
    valid = keep & (r>=0) & (s>0.) & keep[r]
    length = DX*np.hypot((np.arange(len(r))//w)-(r//w),(np.arange(len(r))%w)-(r%w))
    result = dict(b1_n=len(b1),b1_median=float(np.median(b1)) if len(b1) else None,
                  bins={})
    quantiles = lambda x:np.round(np.percentile(x,[50,90,99]),6).tolist() if len(x) else []
    for label,lo,hi in BINS:
        k = np.flatnonzero(valid & (a>=lo) & (a<hi))
        j = k[(donor[k]>=0) & keep[donor[k]]]
        def group(t,mask):
            ls = length[t]
            flux = ls*a[t]
            return dict(n=len(t),km=round(float(ls.sum()/1.e3),5),
                        by_length=round(float(ls[mask].sum()/ls.sum()),7) if len(t) else None,
                        by_area_length=round(float(flux[mask].sum()/flux.sum()),7) if len(t) else None)
        result["bins"][label] = dict(
            outgoing=quantiles(s[k]),steep=group(k,s[k]>=.5),very_steep=group(k,s[k]>=1.),
            increase=quantiles(s[j]-s[donor[j]]),
            increases_by_half=group(j,s[j]-s[donor[j]]>=.5))
    return result


def main():
    args = options()
    if args.supply:
        raise ValueError("no discharge field enters this diagnostic")
    path = B.ROOT / "controls.npz"
    sha = digest(path)
    if sha!="2dffed26df4d07c43f81b528ef81203134f5ed0ebd52c9c561d1f9437d2056cf":
        raise ValueError("unexpected B1 archive")
    result = dict(notice=NOTICE,input_sha256=sha,controls={},islands={})
    with np.load(path,allow_pickle=False) as f:
        for key in ["Milford","Doubtful","Clinton","Haast"]:
            result["controls"][key] = observe(f[key])
    for seed in SEEDS if args.seed is None else [args.seed]:
        for k,z in project(args.source,seed):
            result["islands"][k] = observe(z)
            print(k,result["islands"][k]["bins"]["small"],flush=True)
    result["peak_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    (args.out/"terrain.json").write_text(json.dumps(result,allow_nan=False,indent=2)+"\n")


if __name__=="__main__":
    main()
