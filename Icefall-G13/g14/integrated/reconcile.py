"""Audit stored water on both sides of the final groundwater balance update."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
from audit import write,digest,SEEDS
import year
import crossflow as cf

def summarize(m,g,b,net,stores,x,y,pool,today,day,limit):
    snow,ice,root=stores
    count=len(b.terminal)
    def agg(x):return np.bincount(b.basin,x,minlength=count)
    def pools(x):return np.bincount(b.basin[g.sill],x,minlength=count)
    rain=m.rain[int(today[1])]*today[2]
    liquid=rain+(snow-x.snow)+(ice-x.ice)
    free=m.area*(root+liquid)-y.quick-y.slow
    maxvol=m.fc*m.area
    wet=np.clip(np.divide(free,.7*maxvol,where=maxvol>0.,out=np.zeros_like(maxvol)),0.,1.)
    et=np.maximum(0.,np.minimum(free,year.model.WEIGHT[day%365]*m.pet*m.area*wet))
    soil=agg(m.area*((x.snow-snow)+(x.ice-ice)+(x.plant-root)))
    aquifer=agg(x.water-net.old)
    total=soil+aquifer+pools(pool.change)
    recharge=agg(y.slow)
    returns=agg(y.returns)
    other=agg(et)+pools(pool.evap)+pool.q[b.terminal]
    precip=agg(rain*m.area)
    result={}
    for name,w in [('end',x.water),('assembled',net.assembled)]:
        give,take=cf.flows(m,b,w)
        if name=='assembled':
            back,forward=cf.flows(m,b,w,True)
            result['reverse_m3']=max(float(np.max(abs(back-give))),float(np.max(abs(forward-take))))
        for key,incoming,outgoing,ds in (('aquifer',recharge,returns,aquifer),('whole',precip,other,total)):
            r=cf.status(incoming+take,outgoing+give,ds,limit)
            i=r['worst_excess'][0]
            r['terminal']=int(b.terminal[i])
            r['account']=[float(z[i]) for z in (incoming,take,outgoing,give,ds)]
            result[name+'_'+key]=r
    return result

def replay(root,seed,control,output,third=False):
    if seed not in SEEDS:raise ValueError('seed')
    path=root/'season'/str(seed)
    header=json.loads((path/'start.json').read_text())
    closed=json.loads(control.read_text())
    if closed['source']!=digest(Path(cf.__file__)):raise ValueError('changed control')
    if digest(Path(year.__file__))!=header['code']['year.py']:raise ValueError('changed calendar')
    ledger=(path/'ledger.jsonl').read_bytes().splitlines(keepends=True)
    rows=[json.loads(row) for row in ledger if row.endswith(b'\n')]
    if [r['day'] for r in rows]!=list(range(len(rows))):raise ValueError('ledger date')
    first=730 if third else 0
    end=1095 if third else next(r['day']+1 for r in rows if any(z[-1] for z in r['basin']))
    if len(rows)<end:raise ValueError('incomplete dates')
    if third:
        manifest=json.loads((path/'finished.json').read_text())
        for dt in [730,1095]:
            name=f'day{dt}.npz'
            if digest(path/name)!=manifest['files'][name]:raise ValueError('restart changed')
        if digest(path/'ledger.jsonl')!=manifest['ledger']:raise ValueError('ledger changed')
    m,g,obs,main,outlets=year.inputs(root,seed)
    if m.info['input_sha256']!=header['input'] or digest(path/'network.npz')!=header['network']:
        raise ValueError('terrain')
    forcing=year.weather.weather(5)
    with np.load(path/'network.npz') as net:
        for key,value in [('forcing',forcing),('obs',obs),('main',main),('outlets',outlets),('cap',g.cap)]:
            np.testing.assert_array_equal(net[key],value)
    x=year.model.start(m)
    y=year.model.scratch(m)
    b=year.groups(m)
    wet=g.cap.copy()
    dry=np.zeros_like(wet)
    if third:
        with np.load(path/'day730.npz') as state:
            for k in vars(x):getattr(x,k)[:]=state[k]
            wet[:]=state['wet']
            dry[:]=state['dry']
    net=cf.Observed(m)
    details=[]
    h=hashlib.sha256()
    for d in range(first,end):
        before=tuple(getattr(x,k).copy() for k in ('snow','ice','plant'))
        _,legacy,a,c,error,local=year.day(m,g,x,y,net,b,wet,dry,forcing[d],d)
        row=dict(day=d,original=legacy.tolist(),clipped=[a.change.sum(),a.evap.sum(),a.sea],
                 dry=[c.change.sum(),c.evap.sum(),c.sea],checks=error.tolist(),basin=local.tolist(),
                 pool=max(a.error,c.error),aquifer=net.stats[-1],mobile=wet.sum(),empty_start=dry.sum())
        serial=(json.dumps(row,allow_nan=False,separators=(',',':'))+'\n').encode()
        if serial!=ledger[d]:raise ArithmeticError(('ledger differs on day',d))
        h.update(serial)
        stats=summarize(m,g,b,net,before,x,y,a,forcing[d],d,closed['assembly_floor_m3'])
        details.append(stats)
        if (d+1)%30==0:print(seed,'checked',d+1,flush=True)
    if third:
        with np.load(path/'day1095.npz') as state:
            for k,item in dict(**vars(x),wet=wet,dry=dry).items():np.testing.assert_array_equal(item,state[k])
    out=dict(seed=seed,input=header['input'],control=digest(control),start=first,stop_exclusive=end,
             days=end-first,reproduced_ledger_sha256=h.hexdigest(),restart_match=True if third else None,
             floor_m3=closed['assembly_floor_m3'],reverse_max_m3=max(k['reverse_m3'] for k in details),
             original_raw_flags=np.sum([[int(k[3]) for k in r['basin']] for r in rows[first:end]],axis=0))
    for key in sorted(set(details[0])-{'reverse_m3'}):
        vals=[t[key] for t in details]
        worst=int(np.argmax([r['flagged_largest_m3'] for r in vals]))
        out[key]=dict(raw=sum(r['count'] for r in vals),after_control=sum(r['above_control'] for r in vals),
            largest_m3=max(r['max_abs'] for r in vals),
            max_flagged_throughput_m3=max(r['flagged_largest_throughput'] for r in vals),
            worst_flag_day=first+worst if vals[worst]['count'] else None,
            worst_flags=vals[worst] if vals[worst]['count'] else None,last_day=vals[-1] if not third else None)
    write(output,out)
    print(seed,out['original_raw_flags'],[(key,out[key]['raw'],out[key]['after_control'])
        for key in ['end_aquifer','assembled_aquifer','end_whole','assembled_whole']],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('control',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--third',action='store_true')
    replay(**vars(p.parse_args()))
