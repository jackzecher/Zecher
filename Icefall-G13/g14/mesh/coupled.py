"""Combine the unchanged curved route on native faces with a new section survey.

The two experiments remain separable. A changed geometric profile cannot inherit
the original water table as its equilibrium. Native measurements precede the
hydraulic solution. No status, failure or evaluation fields are read.
"""
import sys, argparse,struct,json,gzip,hashlib
import numpy as np
from pathlib import Path
import pack
from pack import survey
import grid

def split(hd,body):
    fields={}
    start=0
    for f in hd['fields']:
        name=f['name']
        n=int(np.prod(f['shape']))*dict(d16=2,d8=1,f4=4)[f['enc']]
        if name in fields:raise ValueError('repeated field')
        fields[name]=(f,body[start:start+n])
        start+=n
    if start!=len(body):raise ValueError('packing mismatch')
    return fields

def prepare(html,seed,out):
    out.mkdir(exist_ok=True,parents=True)
    hd,body,_=survey.load(html,seed,out/'original')
    if hd.get('surface_trial')!='curve':raise ValueError('curved native trial required')
    fields=split(hd,body)
    tail=['rise','area','ctlOffset','ctlRise','ctlArea']
    for name in tail:
        if name not in fields:raise ValueError(name)
    # Reorder, with no changes to the actual survey input values. Grid checks
    # all non-water fields as a single exact byte string before accepting.
    order=[k for k in fields if k not in tail]+[k for k in fields if k in tail]
    hd['fields']=[fields[k][0] for k in order]
    h=json.dumps(hd).encode()
    h+=b' '*((-len(h))%4)
    dest=out/'prepared'/f'{seed}.bin'
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(gzip.compress(struct.pack('<I',len(h))+h+b''.join(fields[k][1] for k in order),compresslevel=3,mtime=0))
    check,data,_=survey.unpack(dest)
    if fields!=split(check,data):raise ValueError('reorder changed fields')
    pack.viewer([dest],out/'input.html')

def solve(args):
    d=args.work
    args.html=d/'input.html'
    args.source_factor=args.factor
    args.source_panels=args.panels
    args.junction='receiver'
    grid.solve(args.seed,args,d)
    pack.viewer([d/f'{args.seed}.bin'],d/'solution.html')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('step',choices=('prepare','solve'))
    cli.add_argument('seed',type=int)
    cli.add_argument('work',type=Path)
    cli.add_argument('--native',type=Path)
    cli.add_argument('--factor',type=int,default=5)
    cli.add_argument('--panels',type=int,default=24)
    a=cli.parse_args()
    if a.step=='prepare':
        if not a.native:cli.error('provide --native')
        prepare(a.native,a.seed,a.work)
    else:solve(a)
