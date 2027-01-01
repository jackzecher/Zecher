"""Experiment, not a proposal for production yet: only ground where water stood at routing gets lake mobility. See DRY_SLOPES.md.
Run:  python real_lakes.py BUILD NEW_BUILD      NEW_BUILD is an untouched copy of BUILD, which may already hold coast_split.py or soil_follow.py. Ground under ice keeps the old rule, and so do the dunes.
"""
import hashlib, json, sys
from pathlib import Path

ROUTE = "v(ocean),v(w),v(rec),v(ln),v(od)); assert n==N"
LAKE = "lake=(mode==2)|(ocean==0)&(w-f['bed']>.08);"


def main(build, new):
    a, b = Path(build) / 'engine/form.py', Path(new) / 'engine/form.py'; t = a.read_text(); assert t == b.read_text(), 'NEW_BUILD must be an untouched copy'; assert t.count(ROUTE) == 1 and t.count(LAKE) == 1
    b.write_text(t.replace(ROUTE, ROUTE + "; bed_routed=f['bed'].copy()").replace(LAKE, "lake=(ocean==0)&((w-bed_routed-H>.05)|(H>5)&(w-f['bed']>.08));")); print(json.dumps(dict(form_sha256=hashlib.sha256(b.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main(*sys.argv[1:])
