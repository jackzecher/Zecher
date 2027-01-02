"""Repeat the original annual controls and the tighter convergence calculation."""
from pathlib import Path
import argparse, json, sys
from audit import SEEDS, HOME, write
sys.path.insert(0,str(HOME/'g14/supply'))
import route

def run(work,seed,extended):
    out=work/('supply' if extended else 'limited')
    if any(out.glob(str(seed)+'*')):raise FileExistsError('retain prior trials')
    out.mkdir(exist_ok=True,parents=True)
    original=route.equilibrium
    record=[]
    def checked(net,factor):
        limit,tolerance=(30000,1.e-10) if extended else (5000,1.e-9)
        item=dict(seed=seed,number=len(record)+1,factor=factor,max_steps=limit,tolerance=tolerance)
        record.append(item)
        try:
            d,r,info=original(net,factor,tolerance=tolerance,max_steps=limit)
            item.update(info)
            if info['iterations']>=limit and extended:raise ArithmeticError('iteration ceiling')
            return d,r,info
        except ArithmeticError as error:
            item['failed']=str(error)
            raise
        finally:
            write(out/f'{seed}-trial{len(record)}.json',item)
            print('TRIAL',item,flush=True)
    route.equilibrium=checked
    try:
        route.process(work/'primary',seed,out)
    finally:
        route.equilibrium=original

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('--extended',action='store_true')
    run(**vars(p.parse_args()))
