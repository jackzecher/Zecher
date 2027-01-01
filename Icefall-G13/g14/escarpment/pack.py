"""Extract every 82.5 degree long hypothesis with both flows >= 30 L/s.

Publish geometry, structural assumptions, hydraulic estimates and provenance.
The public replay needs no engine, compiler, DEM or new island formation.
"""
import json
from census import SEEDS, options
from event import source_sections


def pack(data,out,seed):
    profiles = []
    digest = None
    for q,x,z,h,dip,n,ops,source in source_sections(data,out,seed):
        if min(q["q_in"],q["q_out"])<.03:
            continue
        if digest is None:
            digest = source
        if source!=digest:
            raise ValueError("input archive changed")
        profile = {k:q[k] for k in ["node","donor","xy_m","level","q_in",
                                    "q_out","speed","slope_in","turn"]}
        profile.update(n_rock=n,dip=dip,x=x.tolist(),rock=z.tolist(),cover=h.tolist())
        profiles.append(profile)
    dest = out/f"inputs-{seed}.json"
    dest.write_text(json.dumps(dict(seed=seed,input_sha256=digest,profiles=profiles),
                               separators=(",",":"),allow_nan=False)+"\n")
    print(seed,len(profiles),dest.stat().st_size,flush=True)


if __name__=="__main__":
    args = options()
    if args.supply or args.seed:
        raise ValueError("extract both development terrains on the original supply")
    for seed in SEEDS:
        pack(args.source,args.out,seed)
