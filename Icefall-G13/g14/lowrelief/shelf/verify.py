"""Read-only accounting, coverage and archive identity checks on the compact L1g packet."""
import csv
import gzip
import itertools
import json
import math
from pathlib import Path
import sys
from check_residuals import audit

HERE = Path(__file__).resolve().parent
FABRIC = HERE.parents[1]/'fabric/evidence'
HIGH = HERE.parent/'relief_class/evidence'
ARMS = ('G13','F1')
SEEDS = (281115,321492)
TABLES = ('timeline','inventory','snapshots','footprints','matched','ponds','tails')


def check(ok, why):
    if not ok:
        raise ValueError(why)


def same(x,y,eps=1e-7):
    check(math.isclose(x,y,abs_tol=eps,rel_tol=3e-9),f'{x} != {y}')


def records(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def numeric(record):
    for k,v in record.items():
        if v and k not in ('arm','grade','footprint','reference','subset'):
            check(math.isfinite(float(v)),k)


def index(records,keys,expected):
    mapped = {tuple(row[k] for k in keys):row for row in records}
    check(len(mapped)==len(records) and mapped.keys()==set(expected),'labels')
    return mapped


def proofcheck(proof, seed, arm, history, score):
    check(proof['seed']==seed and proof['arm']==arm,'archive identity')
    check(proof['archive']==[r['sha256'] for r in score['stages'][-2:]]+
          [history['reference' if arm=='G13' else 'variant']], 'archive digest')
    for tag in ('start','remap','end'):
        a = proof[tag+'_map']
        check(a['area_error']<1e-8 and max(a['integral_error'].values())<1e-9,'quadrature')
    for tag in ('start','end'):
        check(proof[tag+'_registration_m'] <= .001,'registration')
    for k,err in proof['remap_residual_m3'].items():
        same(proof['remapped'][k]-proof['start'][k],err)
        # Bed has a signed volume. Here the net is already large enough for the tolerance.
        check(abs(err)<max(.001,2e-10*abs(proof['start'][k])),'transfer')
    b=proof['budget']
    volume=lambda a: sum(a[k] for k in ('bed','pend','onice'))
    residual=volume(proof['end'])-volume(proof['start'])-b['recorded_remap_m3']-b['uplift_m3']+b['export_m3']
    same(residual,b['bed_pending_ice_residual_m3'],.002)
    same(residual,b['ledger_residual_m3'],.05)
    same(proof['end']['cum']-proof['remapped']['cum']-b['uplift_m3'],b['uptake_error_m3'],.002)
    check(abs(b['uptake_error_m3'])<.05,'interval uplift')
    for k,v in proof['monotonicity'].items():
        check(v['nondecreasing']==(v['min_m'] > -1e-7)==(v['violations']==0),'withheld '+k)
    check(proof['monotonicity']['overbank']['nondecreasing'],'overbank')
    return proof['monotonicity']['wear']['nondecreasing']


def material(record):
    n = int(record['cells'])
    same(n*.0036,float(record['km2']))
    x = {k:float(v) for k,v in record.items() if v and k not in ('grade','arm')}
    for a in 'BSU':
        same(x['initial_'+a]+x['remap_'+a]+x['d'+a],x['final_'+a])
    same(x['net_surface'],x['dB']-x['dU'])
    same(x['net_rock'],x['net_surface']-x['dS'])
    for k in ('initial_S','final_S','dS'):
        same(x[k+'_m3'],x[k]*3600*n,1e-3)
    for k in ('dS','remap_B','remap_S','net_rock','net_surface'):
        p,m = x[k+'_plus_m3'],x[k+'_minus_m3']
        check(p>=0>=m and 0<=x[k+'_gain']<=1,'sign or fraction')
        same(x[k],(p+m)/(3600*n),.0000002)
    check(x['initial_S']>=0 and x['final_S']>=0,'stock')


def temporal(record):
    def x(k): return float(record[k])
    for period in ('cycle','late','stable'):
        def f(k): return x(period+'_'+k)
        check(0<=f('four')<=f('any')<=f('noice')<=1,'ocean thresholds')
        check(f('any')>=max(f(k) for k in ('emerged','at_start','adjacent')),'event implication')
        check(f('all_dry')<=f('all_above')<=1.-f('any')+2e-9,'exposure')
    for k in ('any','emerged','adjacent','pond','ice','four','noice','fixed_zero'):
        check(x('cycle_'+k)>=x('late_'+k)>=x('stable_'+k),'interval inclusion')
    same(x('stable_fixed_zero'),x('stable_any'))
    same(x('cycle_only_high')+x('cycle_omit_high'),x('cycle_any'))
    check(x('cycle_high_fixed') <= x('cycle_high') and x('cycle_only_high')<=x('cycle_high'),'highstand')


def validate(path):
    stages = json.loads((path/'archive.json').read_bytes())
    data = {k:records(path/(k+'.csv')) for k in TABLES}
    inputs = json.loads(gzip.decompress((HERE.parent/'evidence/local.json.gz').read_bytes()))
    check(set(stages)=={f'{a}-{s}' for a in ARMS for s in SEEDS},'metadata keys')
    for table in data.values():
        for row in table:
            numeric(row)
            check(int(row['seed']) in SEEDS and row['arm'] in ARMS,'development pair only')
    bad=[]
    for seed in SEEDS:
        history = json.loads((FABRIC/f'{seed}-dates.json').read_bytes())
        sea = {str(r['t']):r['sea'] for r in history['stats'] if r['t']>=-140000}
        check(len(sea)==47 and sea['-6800']==sea['0']==0.,'dates')
        classes=list(itertools.product('0123',('gentle','other')))
        for arm in ARMS:
            def subset(k):
                return [v for v in data[k] if v['arm']==arm and v['seed']==str(seed)]
            key=f'{arm}-{seed}'
            score=json.loads((FABRIC/(key+'.json')).read_bytes())
            ok=proofcheck(stages[key],seed,arm,history,score)
            if not ok:
                bad.append(key)
            for row in subset('footprints')+subset('inventory')+subset('matched'):
                if int(row['cells']):
                    check(bool(row.get('wear'))==ok,'wear inclusion')
            base=json.loads(inputs[key+'.json'])['native']
            q=index(subset('inventory'),('level','grade'),classes)
            r=index(subset('snapshots'),('level','grade'),classes)
            c=index(subset('footprints'),('level','grade','footprint'),
                    ((*a,b) for a in classes for b in ('observer','integrated','other_arm')))
            water=index(subset('ponds'),('level','grade','year'),
                        ((*a,b) for a in classes for b in ('-22000','0')))
            changes=index(subset('tails'),('level','grade','subset'),
                          ((*a,b) for a in classes for b in ('observer','integrated','both','entered','exited')))
            times=index(subset('timeline'),('year',),[(t,) for t in sea])
            for t,level in sea.items():
                same(level,float(times[t,]['sea_m']))
            for group in classes:
                b,g=group
                hist=[v['n'] for j,v in base.items() if j[0]==b]
                count=sum(sum(x[:4] if g=='gentle' else x[4:]) for x in hist)
                obs=c[group+('observer',)]
                for row in (q[group],r[group],obs):
                    check(int(row['cells'])==count,'frozen L1 footprint')
                material(q[group])
                temporal(r[group])
                audit(group,water,changes,q,r,c)
                for k in ('final_S','initial_S','dS','dU','net_surface'):
                    same(float(obs[k]),float(q[group][k]))
                for k in ('cycle_any','late_any','stable_any','late_zero_start'):
                    same(float(obs[k]),float(r[group][k]))
                for sel in ('other_arm','integrated'):
                    alt=c[group+(sel,)]
                    check(0<=int(alt['common'])<=min(count,int(alt['cells'])),'intersection')
                x=c[group+('other_arm',)]
                opposite=[u for u in data['footprints'] if u['seed']==str(seed) and
                          u['arm']!=arm and u['level']==b and u['grade']==g]
                check(any(u['cells']==x['cells'] and u['footprint']=='observer' for u in opposite),'swap')
                check(any(u['common']==x['common'] and u['footprint']=='other_arm' for u in opposite),'same geography')
            for i,k in (('0','near'),('3','upper')):
                obs=r[i,'gentle']
                for date,label in (('-138750','cycle_at_start'),('-124750','cycle_high'),('-22000','late_at_start'),
                                   ('-6800','stable_at_start'),('0','current_ocean')):
                    same(float(obs[label]),float(times[date,][k+'_sea']))
                same(float(obs['late_zero_start']),float(times['-22000',][k+'_fixed']))
                for date,label in (('-22000','late_hdiff'),('-6800','stable_hdiff')):
                    same(float(obs[label]),float(times['0',][k+'_bed_m'])-float(times[date,][k+'_bed_m']))
            anchors={v['reference']:v for v in records(HIGH/'local-slopes.csv') if
                     v['seed']==str(seed) and v['field']==arm and v['minimum']=='1' and v['mode']=='parent'}
            match=index(subset('matched'),('reference','level'),itertools.product(anchors,'0123'))
            for ref,row in anchors.items():
                group=[match[ref,i] for i in '0123']
                check(len(anchors)==8,'all L1f')
                same(sum(float(u['level_share']) for u in group),1.)
                same(sum(float(u['level_share'])*float(u['gentle'] or 0) for u in group),float(row['gentle']))
                for entry in group:
                    same(float(entry['overlap']),float(row['overlap']))
                    check(bool(int(entry['cells']))==bool(entry['final_S']),'blank support')
    print('Tables and budgets verified. Wave cutting withheld on',', '.join(bad) or 'no histories')


if __name__=='__main__':
    validate(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'evidence')
