"""Trace the water account at each represented debit and credit, in exact units."""
import argparse
import ctypes as ct
import hashlib
import json
import math
from pathlib import Path
import resource
import subprocess
import numpy as np
from terrain import HERE,DEFAULT,SEEDS,digest,emit,ptr
from water import Water
from windows import read
from release import initial,TIMES
from interval_review import review

DECLARE = """
static vector<double> transfers;
extern "C" int event_count(){return int(transfers.size()/7);}
extern "C" int take_events(int n,double*target){
    if(int(transfers.size())!=7*n)return -1;
    std::copy(transfers.begin(),transfers.end(),target);
    transfers.clear();
    return 0;
}
"""
BEFORE = """
            double prior_left=u.v, prior_right=open?out[0]:v.v;
"""
AFTER = """
            for(double val:{double(i),double(open?-1-a:j),tr.x,prior_left,prior_right,
                            u.v,open?out[0]:v.v})transfers.push_back(val);
"""


def instrument(work):
    original = (HERE/'storage.cpp').read_text()
    a,b = 'out[0]+=tr.x;', 'row[9]+=drag;\n            }'
    if any(original.count(k)!=1 for k in ('struct Solver {',a,b)):
        raise ArithmeticError('unmatched observation location')
    src = original.replace('struct Solver {',DECLARE+'struct Solver {')
    src = src.replace(a,BEFORE+a).replace(b,b+AFTER)
    key = hashlib.sha256(src.encode()).hexdigest()[:16]
    lib = work/f'events-{key}.so'
    if not lib.exists():
        path = lib.with_suffix('.cpp')
        path.write_text(src)
        subprocess.run(['g++','-std=c++17','-O3','-fno-fast-math','-ffp-contract=off',
                        '-fPIC','-shared','-o',lib,path],check=True)
    w = Water(work)
    w.lib = ct.CDLL(str(lib.resolve()))
    w.lib.storage_error.restype = ct.c_char_p
    return w


def units(x):
    # The denominator from a finite binary64 ratio is a power of two.
    numerator,denominator = float(x).as_integer_ratio()
    return numerator << (1075-denominator.bit_length())


def volume(n):
    return n/(1<<1074)


def trace(before,after,edges,events):
    if not (np.isfinite(events).all() and
            np.array_equal(events[:,3]-events[:,2],events[:,5]) and
            np.array_equal(events[:,4]+events[:,2],events[:,6])):
        raise ArithmeticError('mismatched debit or credit')
    n = len(before)
    stores = np.r_[before,np.zeros(len(edges))]
    exact = [units(x) for x in stores]
    missed = [0,0,0]
    largest = [0.,0.]
    errors = [0,0]
    worst = [0,0]
    total = [0,0]
    adverse = 0
    min_stock = 0
    for row in events:
        i,j = map(int,row[:2])
        x,u,v,l,r = row[2:]
        if j<0:
            j=n-1-j
        if not (0<=i<n and 0<=j<len(stores) and i!=j and x>0. and
                stores[i]==u and stores[j]==v):
            raise ArithmeticError('unobserved update')
        quantity = units(x)
        debit = units(l)-units(u)+quantity
        credit = units(r)-units(v)-quantity
        stores[i],stores[j] = l,r
        exact[i]-=quantity
        exact[j]+=quantity
        if exact[i]<0:
            adverse+=1
            min_stock=min(min_stock,exact[i])
        for h,a in enumerate((debit,credit)):
            errors[h]+=a
            total[h]+=abs(a)
            worst[h]=max(worst[h],abs(a))
        if l==u:
            missed[0]+=1
            largest[0]=max(largest[0],x)
        if r==v:
            missed[1]+=1
            largest[1]=max(largest[1],x)
        if l==u and r==v:
            missed[2]+=1
    np.testing.assert_array_equal(stores,np.r_[after,edges])
    residual = sum(units(x) for x in before)-sum(units(x) for x in stores)
    if residual+sum(errors)!=0:
        raise ArithmeticError('unassigned exact amount')
    return dict(events=len(events),debit_credit_net=list(map(volume,errors)),
                debit_credit_abs_sum=list(map(volume,total)),debit_credit_max=list(map(volume,worst)),
                unchanged_counts=missed,unchanged_largest=largest,exact_residual=volume(residual),
                unexplained_units=residual+sum(errors),shadow_negative_updates=adverse,
                shadow_minimum_m3=volume(min_stock))


def replay(w,tagged,work,seed,base,r):
    failed = [item['at'] for item in r['observations'] if not item['closed']]
    if not failed:
        return None
    k = r['source_division'].bit_length()-1
    s = r['division'].bit_length()-1
    label = r['label']
    parent = read(work,seed,label,60,k)
    m = read(work,seed,label,60,s)
    start,_ = initial(w,parent,m,s-k,base)
    off = np.zeros_like(m.fan)
    records = []
    t = 0.
    for stop,obs in zip(TIMES,r['observations']):
        if stop>max(failed):
            break
        if stop!=obs['at']:
            raise ArithmeticError('unmatched time')
        pair = [a.interval(m,start,off,r['dt'],stop-t) for a in (w,tagged)]
        t = stop
        for field in ('state','edge','external','metrics'):
            np.testing.assert_array_equal(*[getattr(v,field) for v in pair])
        a = pair[0]
        n = tagged.lib.event_count()
        table = np.empty((n,7))
        tagged.call('take_events',n,ptr(table))
        if n!=a.metrics[5]:
            raise ArithmeticError('unrecorded event')
        measured = review(m,start,a)
        np.testing.assert_array_equal(measured['residual'],obs['interval_balance'])
        np.testing.assert_array_equal(measured['max_cell_ratio'],obs['cell_relative'])
        np.testing.assert_equal(measured['max_contact_gap_m'],obs['gap'])
        values = trace(start[:,0],a.state[:,0],a.edge[:,0]*(m.conn[:,1]<0),table)
        if not obs['closed']:
            earlier = obs['diagnostic']['compensated'][0]['residual']
            if abs(earlier-values['exact_residual'])>math.ulp(earlier):
                raise ArithmeticError('compensated sum mismatch')
        records.append(dict(at=t,original_failure=not obs['closed'],**values))
        start = a.state.copy()
        start[:,3:5] = 0.
    return dict(label=label,division=r['division'],dt=r['dt'],intervals=records)


def run(work,seed):
    source = work/f'{seed}-release.json'
    release = json.loads(source.read_text())
    file = work/f'{seed}-inlet.json'
    if release['source']!=digest(file) or release['code']!=digest(HERE/'release.py'):
        raise ArithmeticError('inputs changed')
    index = {(r['label'],r['division']):r for r in json.loads(file.read_text())['records']}
    runs = release.get('records',[])
    for name,mark in release.get('blocks',{}).items():
        if digest(work/name)!=mark:
            raise ArithmeticError('input block')
        runs.extend(json.loads((work/name).read_text()))
    data = dict(seed=seed,code=digest(Path(__file__)),source=digest(source),
                solver=digest(HERE/'storage.cpp'),protocol=digest(HERE/'EVENTS.md'),records=[])
    w,tagged = Water(work),instrument(work)
    for r in runs:
        item = replay(w,tagged,work,seed,index[(r['label'],r['source_division'])],r)
        if item:
            data['records'].append(item)
    emit(work/f'{seed}-events.json',data)
    print(seed,len(data['records']),'cases, peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,default=DEFAULT)
    args=p.parse_args()
    for seed in SEEDS:
        run(args.work,seed)
