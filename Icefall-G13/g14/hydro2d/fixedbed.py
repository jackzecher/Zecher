"""Keep a fourth section component for an immutable pre-stage bed datum.

Only rewrite a G14 offline viewer copy. Everything outside the literal
anchored shader edits, including the data and all height controls, is kept.
"""
import argparse,hashlib
from pathlib import Path

STEPS=[
    ('out vec3 section,out vec3 current','out vec4 section,out vec3 current'),
    ('section=vec3(0.);current=vec3(0.);','section=vec4(0.);current=vec3(0.);'),
    ('m.y+=control.x;', 'float invert=m.y-hydro.y; m.y+=control.x;'),
    ('section=vec3(hydro.xy,hydro.w*(across<0.?-1.:1.));',
     'section=vec4(hydro.xy,hydro.w*(across<0.?-1.:1.),invert);'),
    ('section=vec3(0.);current=vec3(0.);','section=vec4(0.);current=vec3(0.);'),
    ('vec3 h;vec3 v;return channelAt(p,h,v);','vec4 h;vec3 v;return channelAt(p,h,v);'),
    ('float carve(vec3 profile,vec4 rv','float carve(vec4 profile,vec4 rv'),
    ('float bottom=rv.y-profile.y;', 'float bottom=profile.w;'),
    ('vec3 section;vec4 rv=channelAt','vec4 section;vec4 rv=channelAt')]

def fix(raw):
    for i,(a,b) in enumerate(STEPS):
        n=raw.count(a.encode())
        expected=2 if i==1 else 1
        if n!=expected:raise ValueError(('unexpected version',a,n))
        raw=raw.replace(a.encode(),b.encode(),1)
    return raw

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('html',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args()
    if a.out.resolve()==a.html.resolve():raise ValueError('never modify inputs')
    input_=a.html.read_bytes()
    output=fix(input_)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    if a.out.exists():
        if a.out.read_bytes()!=output:raise ValueError('different existing output')
    else:a.out.write_bytes(output)
    print(a.out,hashlib.sha256(input_).hexdigest(),hashlib.sha256(output).hexdigest())
