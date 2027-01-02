"""Reproduce the first bracket failure and test a symmetric orientation solve."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]/'runs/g14-transport'
FILES=('solver.cpp','geometry.hpp','stores.hpp','exchange.hpp','supply.hpp','block.hpp')
CODE=('model.py','controls.py','patches.py','field.py','PLAN.md','CLOCK.md')
ORIGINAL='34247280ea94f1376bd7d69c164d4b371f8e90996c88b6789a9e2484a209b9d0'
TRACE="""
    if(!(zero.r<=0.)){
        char msg[290];
        std::snprintf(msg,sizeof(msg),
            "orientation i=%d j=%d Vd=%.12Le Va=%.12Le "
            "Ad=%.8g Aa=%.8g ud=%g ua=%g half=%.8g r=%.8Le",
            face.i,face.j,d[V],a[V],zero.d.A,zero.a.A,zero.ud,zero.ur,zero.half,zero.r);
        throw std::runtime_error(msg);
    }
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def variant(debug):
    src={k:(HERE/k).read_bytes() for k in FILES}
    def signature():
        return sha(''.join(sha(src[k]) for k in FILES).encode())
    if signature()!=ORIGINAL:
        raise ValueError('different reference build')
    code=src['exchange.hpp'].decode()
    if debug:
        at='    auto t=root(reverse?backward:forward,zero,book);'
        text=TRACE
    else:
        at='        if(!denom){'
        text=''.join('        '+line+'\n' for line in
                     (HERE/'orientation.inc').read_text().splitlines())
        # No flux into a side with water on the face can originate at
        # a side having zero transmitting area. Avoid the singular order.
        code=code.replace('bool reverse=!l.m;','bool reverse=!l.m||(!L.A&&R.A>0.);')
    if code.count(at)!=1:
        raise ValueError('unexpected solver layout')
    src['exchange.hpp']=code.replace(at,text+at).encode()
    return src,signature()


def prepare(work,debug):
    src,build=variant(debug)
    base=work/('trace' if debug else 'conditioned')
    code=base/'g14/transport'
    code.mkdir(parents=True,exist_ok=True)
    valley=code.parent/'valley'
    if not valley.exists():
        valley.symlink_to((HERE.parent/'valley').resolve(),target_is_directory=True)
    if valley.resolve()!=(HERE.parent/'valley').resolve():
        raise ValueError('different external observations')
    for k in CODE:
        src[k]=(HERE/k).read_bytes()
    if not debug:
        record=(HERE/'CONDITION.md').read_bytes()
        if build.encode() not in record:
            raise ValueError('unregistered orientation')
        src['CLOCK.md']+=b'\n'+record
    for name,data in src.items():
        path=code/name
        if path.exists() and path.read_bytes()!=data:
            raise ValueError('different implementation already prepared')
        path.write_bytes(data)
    for seed in [281115,321492]:
        name=f'{seed}-inputs.json'
        shutil.copyfile(work/name,base/name)
        for case in json.loads((work/name).read_text())['cases']:
            file=f"{seed}-{case['label']}-{case['radius']}.npz"
            shutil.copyfile(work/file,base/file)
            if sha((base/file).read_bytes())!=case['mesh']:
                raise ValueError('changed inputs')
    return code,base


def launch(code,base,script,*args):
    subprocess.run([sys.executable,'-B','-u',code/script,'--work',base,*args],check=True)


def diagnose(work):
    code,base=prepare(work,True)
    # Trace the first failing case and the same upstream source on the other day.
    script='''
from controls import *
from field import inputs,designs,integrate
work=Path(__import__('sys').argv[1])
data=inputs(work)
specs=designs(data)
controls=json.loads((work.parent/'controls.json').read_text())
model=Model(work)
report=dict(build=BUILD,tests=[])
m=grid(1,1,width=1.,breadth=1.)
for amount in ['0','1e-300','1e-340','1e-430']:
    start=model.at_rest(m,1.)
    start[0,0]=REAL(amount)
    try:
        r=model.interval(m,start,.025,.025,rough=0.,efficiency=0.)
        data1=dict(volume=r.state[:,0],initial=amount,status='integrated')
    except ArithmeticError as err:
        data1=dict(status=str(err),initial=amount)
    report['tests'].append(data1)
for index in (2,18):
    row=specs[index]
    item=data[row['seed'],row['label'],row['radius']]
    try:
        integrate(model,work,item,row,controls['floor'])
        result='integrated'
    except ArithmeticError as error:
        result=str(error)
    report['tests'].append(dict(key=row['key'],status=result))
emit(work/'diagnostic.json',report)
print(native(report),flush=True)
'''
    subprocess.run([sys.executable,'-B','-u','-c',script,base.resolve()],cwd=code,check=True)


def controls(work):
    code,base=prepare(work,False)
    launch(code,base,'controls.py')
    probe='''
from controls import *
work=Path(__import__('sys').argv[1])
model=Model(work)
m=grid(1,1,width=1.,breadth=1.)
results=[]
for direction in [0,1]:
    for amount in ['0','1e-300','1e-340','1e-430']:
        start=model.at_rest(m,1.)
        start[direction,0]=REAL(amount)
        r=model.interval(m,start,.025,.025,rough=0.,efficiency=0.)
        check,counters=certified(m,r,True)
        results.append(dict(initial=amount,tiny_cell=direction,volume=r.state[:,0],
                            check=check,counters=counters))
emit(work/'small.json',dict(build=BUILD,tests=results))
'''
    subprocess.run([sys.executable,'-B','-u','-c',probe,base.resolve()],cwd=code,check=True)


def run(work,resume):
    code,base=prepare(work,False)
    if not (base/'small.json').exists():
        raise ValueError('run the controls first')
    launch(code,base,'field.py',*(['--resume'] if resume else []))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['digest','diagnose','controls','field'])
    parser.add_argument('--work',type=Path,default=WORK)
    parser.add_argument('--resume',action='store_true')
    opt=parser.parse_args()
    if opt.action=='digest':
        print(variant(False)[1])
    elif opt.action=='diagnose':
        diagnose(opt.work)
    elif opt.action=='controls':
        controls(opt.work)
    else:
        run(opt.work,opt.resume)
