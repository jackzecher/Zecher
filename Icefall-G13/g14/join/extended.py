"""Preserve both control histories and use a consistent extended range in the replay."""
from pathlib import Path
import argparse
import re
import resource
import model
from model import HERE,EVIDENCE,WORK,FILES,grid,initial,emit,table,signature,read
import controls
import numpy as np


def fresh(source,tag,replacement):
    if source.count(tag)!=1:
        raise ValueError('expected one occurrence of '+tag)
    return source.replace(tag,replacement)


def code(name):
    original=(HERE/name).read_text()
    # Use the existing ledger type R for all arithmetic, except for
    # binary64 input at the calling boundary. Retain explicit long double.
    text=re.sub(r'(?<!long )\bdouble\b','R',original)
    text=re.sub(r'(?<![.\w])(\d*\.\d*(?:[eE][+-]?\d+)?)(?![\w.])',
                lambda m:m[0]+'L' if any(c.isdigit() for c in m[0]) else m[0],text)
    if name=='flux.hpp':
        text=fresh(text,'par.fraction*a.v/a.out','(a.v/a.out)*par.fraction')
        text=fresh(text,'impulse+=v.u*send+e.n*f+wall;',
                   'impulse+=v.u*send+e.n*f;')
        text=fresh(text,'q=0.L;impulse={};','q=0.L;impulse=e.n*x.pressure;')
    if name=='step.cpp':
        text=fresh(text,'extern "C" int run(','extern "C" int precise(')
        text+='\n'+(HERE/'bridge.inc').read_text()
    return text


class Extended(model.Model):
    def __init__(self,work=WORK):
        folder=work/'extended'
        folder.mkdir(parents=True,exist_ok=True)
        for name in FILES:
            data=code(name)
            (folder/name).write_text(data)
        try:
            model.HERE=folder
            super().__init__(work)
        finally:
            model.HERE=HERE


def run(evidence):
    app=Extended()
    info=read(EVIDENCE/'controls.json')
    for name,digest in info['sources'].items():
        if signature(HERE/name)!=digest:
            raise ValueError('different initial tests')
    report=dict(build=app.build,original=info['build'],sources={k:signature(HERE/k) for k in
                ('extended.py','EXTENDED.md','bridge.inc')})
    closed=controls.still(app)
    print([(r['key'],r['status'],r.get('reason','')) for r in closed],flush=True)
    table(evidence/'closed.csv',closed)
    finished=[r for r in closed if r['status']=='integrated']
    still=[r for r in finished if r['rest']]
    smooth=[r for r in still if r['key'] not in ('wall','drowned')]
    modes={'vertex':finished,'impulse':finished,'physical':still,'physical_impulse':smooth}
    floor={name:max(v[name+'_max'] for v in tests) for name,tests in modes.items()}
    report['all_still_impulse']=max(v['physical_impulse_max'] for v in still)
    report.update(floor=floor,rotations=controls.rotate(app))
    flat=grid(8,4,8.,4.)
    r=app.run(flat,[.01],initial(flat,.25,1.),n=0.)
    inner=(flat.x[:,0]>0.)&(flat.x[:,0]<8.)&(flat.x[:,1]>0.)&(flat.x[:,1]<4.)
    report['translation']=abs(r.node[0,inner,:3]-np.array([.25,1.,0.])).max()
    emit(evidence/'controls.json',report)
    print(floor,flush=True)
    table(evidence/'triangles.csv',controls.triangles(app))
    for name,f in [('gate',controls.gates),('dam',controls.dam),('sheet',controls.sheet)]:
        table(evidence/(name+'.csv.gz'),f(app,floor))
        print(name,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=EVIDENCE/'extended')
    run(p.parse_args().evidence)
