"""Validate measurement support, ledgers and links to previous compact evidence."""
from argparse import ArgumentParser
import csv
from itertools import pairwise,product
import json
from math import isclose,isfinite
from pathlib import Path

from early import (ROOT,HERE,FABRIC,SEEDS,FACTORS,LEVELS,CONTROLS,RAMPS,
                   verify_clock,check,window,jumps)
from forcing import sea

SHELF=ROOT/'g14/lowrelief/shelf/evidence'
BANDS=('near','upper')
HIGH=(-130000,-124750,-119500)
CLOCKS=('snapshot','update')
VARIANTS=('eight','four','bridge','noice')


def read(root,name):
    with (root/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def index(out,name,fields,expected):
    rows=read(out,name)
    data={}
    for r in rows:
        key=tuple(r[k] for k in fields.split())
        check(key not in data,name+' duplicate')
        data[key]=r
        for k,v in r.items():
            if k in ('kind','subset','band','variant','period','method') or (
                k=='split' and v=='limit') or (
                k in ('missed_y','false_y') and v=='' and
                r.get('method') in ('linear','older','younger','bridge')):
                continue
            check(isfinite(float(v)),name+' finite '+k)
    check(set(data)=={tuple(map(str,k)) for k in expected},name+' grid')
    return data


def eq(x,y,eps=2e-7):
    check(isclose(float(x),float(y),rel_tol=4e-10,abs_tol=eps),f'{x} != {y}')


def total(rows,k):
    return sum(float(r[k]) for r in rows)


def clocks(out,clock):
    trials=[(1,z,0) for z in LEVELS]+[(1,z,r) for z,r in RAMPS]
    trials.extend((s,z,0) for s,z in product(range(2,7),CONTROLS))
    stats=index(out,'summary','stage z_mid mm_per_y split',
                [(*q,n) for q,n in product(trials,FACTORS)])
    windows=index(out,'windows','t0 t1',[(a,b) for s,a,b in clock if s==1])
    for s,a,b in clock[:332]:
        row=windows[str(a),str(b)]
        for k,v in window(a,b,0.,0.).items():
            eq(row[k],v)
    events=read(out,'events')
    spans={s:0. for s in range(1,7)}
    last=-11000000.
    for r in events:
        s=int(r['stage'])
        a,b=map(float,(r['start'],r['end']))
        check(last<=a<b and sea((a+b)*.5)>0,'events')
        last=b
        spans[s]+=b-a
    for r in stats.values():
        s,n=int(r['stage']),int(r['split'])
        intervals=[(a,b) for stage,a,b in clock if stage==s]
        a,b=intervals[0][0],intervals[-1][1]
        eq(r['n'],len(intervals))
        eq(r['dt'],b-a)
        eq(r['t0'],a)
        eq(r['t1'],b)
        eq(float(r['sample_y'])+float(r['missed_y']),float(r['years'])+float(r['false_y']))
        check(0<=float(r['years'])<=b-a and 0<=float(r['sample_y'])<=b-a,'clock duration')
        check(float(r['unsplit'])<.1 and float(r['unsplit_head'])<.0001,'forcing brackets')
        if r['z_mid']=='0' and r['mm_per_y']=='0':
            eq(spans[s],r['years'],.005)
            if s==1:
                for k,name in (('years','years'),('head','head'),('sample_y','y'+str(n)),
                               ('sample_h','h'+str(n)),('missed_y','miss'+str(n)),('false_y','false'+str(n))):
                    eq(r[k],total(windows.values(),name))
    expected=jumps(clock)
    rows=index(out,'jumps','t z',[(r['t'],r['z']) for r in expected])
    for r in expected:
        for key,val in r.items():
            eq(rows[str(r['t']),str(r['z'])][key],val)


def recent(out,clock):
    prior={(r['seed'],int(r['year'])):r for r in read(SHELF,'timeline') if r['arm']=='G13'}
    times=sorted({t for s,t in prior})
    check(len(times)==47,'dates')
    sites=list(product(map(str,SEEDS),BANDS))
    dates=index(out,'dates','seed band t',product(map(str,SEEDS),BANDS,times))
    late=index(out,'late','seed band t0 t1',
               [(*q,*p) for q,p in product(sites,pairwise(times))])
    left=index(out,'withheld','seed band t',product(map(str,SEEDS),BANDS,times[1:-1]))
    held=[key+str(n) for key,n in product(CLOCKS,FACTORS)]
    methods=['linear','older','younger']+held
    combos=list(product(('high','archive'),methods))+[('high','bridge')]
    roll=index(out,'compare','seed band period method',[(*q,*c) for q,c in product(sites,combos)])
    for s,b in sites:
        for i,t in enumerate(times):
            d=dates[s,b,str(t)]
            eq(d['bed'],prior[s,t][b+'_bed_m'])
            eq(d['ocean'],prior[s,t][b+'_sea'])
            eq(d['level'],sea(t))
            check(0<=float(d['ocean'])<=float(d['afloat'])<=float(d['above'])<=1,'sample masks')
            if 0<i<len(times)-1:
                a,c=times[i-1],times[i+1]
                r=left[s,b,str(t)]
                eq(r['t0'],a)
                eq(r['t1'],c)
                eq(r['sea'],sea(t))
                eq(r['chord'],sea(a)+(sea(c)-sea(a))*(t-a)/(c-a))
                eq(r['open'],d['ocean'])
                eq(r['below'],d['above'])
                eq(r['bed'],d['bed'])
                eq(float(r['open'])+float(r['extra']),float(r['pred_open'])+float(r['miss']))
                check(abs(float(r['prediction'])-float(r['bed']))<float(r['mae'])+1e-7,'mean absolute error')
        for a,c in pairwise(times):
            r=late[s,b,str(a),str(c)]
            eq(r['updates'],sum(1 for _,l,u in clock if l>=a and u<=c))
            check(0<=float(r['years'])<=c-a,'late duration')
        for period,method in combos:
            r=roll[s,b,period,method]
            low,high=(times[0],0) if period=='archive' else (HIGH[0],HIGH[-1])
            eq(r['t0'],low)
            eq(r['t1'],high)
            selected=[late[s,b,str(a),str(c)] for a,c in pairwise(times) if low<=a and c<=high]
            base=roll[s,b,period,'linear']
            eq(float(r['any_area'])+float(r['lost_area']),float(base['any_area'])+float(r['added_area']))
            check(0<=float(r['years'])<=(high-low)*float(r['any_area'])+1e-6,'ever and average')
            if method=='linear':
                for key in ('years','head'):
                    eq(r[key],total(selected,key))
            if method in ('older','younger'):
                eq(r['years'],total(selected,method+'_years'))
            if method in held:
                eq(r['years'],total(selected,method+'_y'))
                eq(r['head'],total(selected,method+'_h'))
                eq(float(base['years'])+float(r['false_y']),float(r['years'])+float(r['missed_y']))
    return roll


def connect(out,roll):
    keys=list(product(map(str,SEEDS),VARIANTS,BANDS))
    rows=index(out,'connection','seed variant band',keys)
    def intervals(v):
        return pairwise([-130000,-128000]+([] if v=='bridge' else [-124750])+[-122000,-119500])
    pieces=index(out,'pieces','seed variant band t0 t1',
                 [(*key,*p) for key in keys for p in intervals(key[1])])
    for (s,v,b),row in rows.items():
        sub=[pieces[s,v,b,str(a),str(c)] for a,c in intervals(v)]
        for k in ('y','h','free','free_h','local','lower','upper'):
            eq(row[k],total(sub,k))
        check(0<=float(row['y'])<=float(row['local'])<=float(row['free'])<=10500,'connected subset')
        check(0<=float(row['h'])<=float(row['free_h']) and
              0<=float(row['open_area'])<=float(row['free_area'])<=1,'head and area')
        check(all(float(g['lower'])<=float(g['y'])<=float(g['upper']) for g in sub),'bounds')
        if v!='noice':
            r=roll[s,b,'high','bridge' if v=='bridge' else 'linear']
            for one,two in [('years','free'),('head','free_h'),('any_area','free_area')]:
                eq(r[one],row[two])
        if v=='eight':
            check(float(rows[s,'four',b]['y'])<=float(row['y'])<=float(rows[s,'noice',b]['y']),'routes')
    trace=read(out,'trace')
    check(len(trace)==128,'trace count')
    for seed in SEEDS:
        group=[r for r in trace if int(r['seed'])==seed]
        check(len(group)==64 and all(float(a['year'])<float(b['year']) for a,b in pairwise(group)),'trace dates')
        for r in group:
            eq(sea(float(r['year'])),r['sea_m'],.0001)
            check(0<=float(r['open_area'])<=float(r['any_local'])<=1,'trace masks')


def frozen(out,clock):
    dates=[(a,b,n) for _,a,b in clock[330:333] for n in FACTORS]
    dates.append((-2725000,-2700000,'limit'))
    keys=list(product(SEEDS,('local','rim'),('frame','nonmarine')))
    rows=index(out,'frozen','seed kind subset t0 t1 split',[(*q,*p) for q,p in product(keys,dates)])
    for r in rows.values():
        s=r['seed']
        expected=json.loads((FABRIC/f'G13-{s}.json').read_bytes())['stages'][0]
        eq(r['area_km2'],expected['nonmarine_km2'] if r['subset']=='nonmarine' else 38.4**2)
        eq(float(r['active_km2'])+float(r['false_km2']),float(r['held_km2'])+float(r['lost_km2']))
        check(0<=float(r['full_km2'])<=float(r['active_km2'])<=float(r['any_km2'])<=float(r['area_km2']),'area')
        if r['t1']=='-2700000' and r['split']=='1' and r['kind']=='rim':
            eq(r['held_km2'],0. if r['subset']=='nonmarine' else 38.4**2-expected['nonmarine_km2'])


def validate(out):
    clock=verify_clock()
    clocks(out,clock)
    connect(out,recent(out,clock))
    frozen(out,clock)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path,nargs='?',default=HERE/'evidence')
    validate(p.parse_args().out)
    print('E2 measurement supports and accounting checked. No new simulation or acceptance decision.')
