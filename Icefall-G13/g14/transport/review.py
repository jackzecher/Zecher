"""Check the independent observers and reproduce counts from compact tables."""
from collections import Counter,defaultdict
from decimal import Decimal
from statistics import median
import math
from check import E,read,table,close,require


def cast(row):
    def decode(x):
        try:
            return float(x)
        except (ValueError,TypeError):
            return x
    return {k:decode(v) for k,v in row.items()}


def rows(name):
    return [cast(r) for r in table(name)]


def grouped(data,key='key'):
    result=defaultdict(list)
    for row in data:
        result[row[key]].append(row)
    return result


def unique(data,key='key'):
    result={r[key]:r for r in data}
    require(len(data)==len(result),'repeated identifier')
    return result


def verify_sources(daily):
    measured=rows('source-shares.csv')
    arcs=rows('crossings.csv.gz')
    def site(r):
        return (r['seed'],r['label'],r['radius'])
    by_day={(site(r),int(r['day'])):r for r in measured}
    require(len(measured)==len(by_day)==48,'source coverage')
    for (source,day),r in by_day.items():
        group=[v for v in arcs if site(v)==source]
        require(len(group)==r['links'],'incoming links')
        matched=[v for v in group if v['observed']]
        require(len(matched)==r['measured'],'incoming gauges')
        total=sum(v[f'day{day}'] for v in matched)
        close(total,r['measured_total'],total)
        close(total+r['remainder'],r['central'],r['central'])
        for name in ('ice','pond','exposed','other'):
            close(sum(v[f'day{day}'] for v in matched if v['origin']==name),r[name],total)
        selected=[v for v in matched if v['chosen']]
        if r['selected']=='':
            require(not selected,'missing source')
        else:
            require(len(selected)==1 and selected[0]['origin']=='exposed','selected source')
            close(r['selected'],selected[0][f'day{day}'],total)
    entry=unique(rows('entry.csv'))
    require(entry.keys()==daily.keys(),'direct entry coverage')
    for key,r in daily.items():
        d=by_day[(site(r),int(r['scenario'][3:]))]
        close(d['selected'],r['rate'],r['rate'])
        q=entry[key]
        close(q['admitted']+q['remainder'],r['funded'],r['funded'])
        close(q['admitted'],r['admitted'],r['funded'])
        require(q['minimum']<=q['mean_min']+1.e-9 and q['mean_min']<=q['mean_max']+1.e-9,
                'admission displacement bounds')
        v=[q['beyond_'+str(k)] for k in (1,5,10,20)]
        require(v==sorted(v,reverse=True) and min(v)>=0. and max(v)<=1.+1.e-10,'radial bounds')
    print(len(arcs),'crossings with repeated windows,',sum(r['minimum']>0. for r in entry.values()),
          'trials missing the intended vertex')


def verify_stations(complete):
    stations=grouped(rows('stations.csv.gz'))
    require(stations.keys()==complete.keys(),'station coverage')
    for key,records in stations.items():
        require(len(records)==6 and all(r['complete'] for r in records),'incomplete bank survey')
        require(len(set((r['at'],r['station']) for r in records))==6,'repeated station')
        for r in records:
            require((r['wet']>0.)==(r['actual_low']!=''),'axis depth')
            for kind in ('nominal','relative'):
                require(r[kind+'_low']<=r[kind+'_high']+1.e-12,'reversed interval')
    for scenario in ('day54','day268','pool'):
        selected=[s for key,r in complete.items() if r['scenario']==scenario
                  and (scenario=='pool' or r['variant']=='primary') for s in stations[key] if s['at']==120.]
        missing=[s for s in selected if s['old_gap']>.05]
        print(scenario,len(selected),'stations,',len(missing),'low banks,',
              sum(s['nominal_low']>.05 for s in selected),'nominal,',
              sum(s['relative_low']>.05 for s in selected),'relative,',
              sum(s['wet']>0 for s in selected),'with contact,',
              sum(s['wet']>0 for s in missing),'low with contact')


def verify_paths(complete,daily):
    contacts=grouped(rows('connectivity.csv.gz'))
    require(contacts.keys()==complete.keys(),'connectivity coverage')
    index={}
    for key,rows_here in contacts.items():
        require(len(rows_here)==len(set((r['at'],r['threshold']) for r in rows_here))==10,
                'connectivity times')
        for r in rows_here:
            if r['at']==120. and r['threshold']==0.:
                index[key]=r
            require(0<=r['groups']<=r['cells'],'components')
            if r['stored']:
                require(0.<=r['largest']<=1.+1.e-12,'water share')
    paths=unique(rows('paths.csv'))
    faces=grouped([v for p in sorted(E.glob('path-faces-*.csv.gz')) for v in rows(p.name)])
    require(paths.keys()==faces.keys()==daily.keys(),'path coverage')
    for key,r in paths.items():
        observed=index[key]
        sub=faces[key]
        close(r['stored'],observed['stored'],r['stored'])
        close(r['admitted'],daily[key]['admitted'],r['admitted'])
        close(sum(v['out'] for v in sub),r['out'],r['out'])
        close(min(v['volume'] for v in sub),r['minimum'],r['stored'])
        close(min(v['energy'] for v in sub),r['energy_minimum'],r['energy_budget'])
        require(len(sub)==r['other'] and sum(v['remote'] for v in sub)==r['remote'],'face coverage')
        require(sum(v['observed'] for v in sub)==observed['reaches']==r['observed']
                and observed['remote']==r['observed_remote'],'different connected exits')
        counts=Counter()
        amount=Counter()
        for v in sub:
            tests={k:v[name]-r[k]>1.e-10+1.e-11*abs(r[k]) for name,k in
                   [('volume','stored'),('volume','admitted'),('energy','energy_budget')]}
            tests['energy']=tests.pop('energy_budget')
            tests['either']=tests['energy'] or tests['stored']
            tests['disconnected']=not v['observed']
            require(tests['admitted']==bool(v['past_dose']),'dose comparison')
            require(not tests['either'] or tests['disconnected'],'exclusion of observed path')
            for name,x in tests.items():
                counts[name]+=int(x)
                amount[name]+=x*v['out']
        for name,n in counts.items():
            require(n==r[name+'_excluded'],'path sum')
            close(amount[name],r[name+'_out'],r['out'])
    for scenario in ('day54','day268'):
        subset=[paths[k] for k,v in daily.items() if v['variant']=='primary' and v['scenario']==scenario]
        print(scenario,len(subset),'cases,',sum(r['observed_remote']>0 for r in subset),
              'with nonadjacent contact')
        for kind in ('stored','admitted','energy','either'):
            print(' ',kind,sum(r[kind+'_excluded_remote']==r['remote'] for r in subset),
                  'exclude every nonadjacent face, median excluded export fraction',
                  round(median(r[kind+'_out']/r['out'] for r in subset if r['out']),5))


def verify_trace(daily):
    trial=read('fall.json')
    complete=unique([r for r in trial['records'] if r['status']=='integrated'])
    trace=grouped(rows('fall.csv.gz'))
    archived={r['key']:r.get('snapshots') for r in read('conditioned-manifest.json')['cases']}
    eligible={k for k,r in daily.items() if r['variant'] in ('native','primary','refined','clock')}
    require(eligible==complete.keys()==trace.keys(),'instrumented coverage')
    for key,v in complete.items():
        require(v['observed']==v['expected']==archived[key],'different archive')
        records=trace[key]
        require(len(records)==5,'trace length')
        close(sum(r['source_total'] for r in records),daily[key]['admitted'],daily[key]['admitted'])
        peak=max(r['speed2'] for r in records)
        close(math.sqrt(peak),daily[key]['MaximumSpeed'],math.sqrt(peak))
        for r in records:
            for name in ('pair','block','source'):
                q=r[name+'_water']
                require(0.<=q<=r[name+'_total']+1.e-13,'dry receipt')
                require(0.<=r[name+'_height5']<=q+1.e-13 and 0.<=r[name+'_fast']<=q+1.e-13,
                        'transfer bounds')
            close(r['gravity']-r['pair_potential']-r['block_potential'],r['gravity_margin'],r['gravity'])
            close(r['slack']-r['source_potential'],r['slack_margin'],r['slack'])
    worst=max((r for group in trace.values() for r in group),key=lambda r:r['speed2'])
    mass=Decimal('19.6133')*Decimal(str(worst['at_ke']))/Decimal(str(worst['speed2']))
    print(len(trace),'instrumented trials, largest speed',math.sqrt(worst['speed2']),
          'm/s, water-equivalent moving mass',format(mass,'.6g'),'m³')
    for scenario in ('day54','day268'):
        quantities=[]
        for key,r in daily.items():
            if r['variant']!='primary' or r['scenario']!=scenario:
                continue
            def internal(k):
                return sum(x['pair_'+k]+x['block_'+k] for x in trace[key])
            quantities.append(internal('water')/internal('total'))
        print(scenario,'dry-receipt fraction, min / median / max',
              *(round(x,6) for x in (min(quantities),median(quantities),max(quantities))))


def verify_nested(daily):
    records=grouped(rows('perimeter.csv'))
    faces=grouped(rows('perimeter-faces.csv.gz'))
    require(records.keys()==faces.keys() and len(records)==14,'paired inner perimeters')
    for key,history in records.items():
        require(key in daily and len(history)==5,'nested history')
        g=faces[key]
        for t in history:
            for k in ('water','sand','granules'):
                net=t['incoming_'+k]-t['outgoing_'+k]
                stock=t['stored_'+k]+t.get('ground_'+k,0.)
                close(net-stock,t['residual_'+k],t['throughput_'+k])
        t=history[-1]
        require(t['at']==180. and len(g)==t['edges'],'perimeter coverage')
        for k in ('water','sand','granules'):
            for prefix,tag in [('',None),('legs_','source_leg'),('touch_','touches'),('external_','shared')]:
                section=[r for r in g if not tag or r[tag]]
                q=sum(max(0.,r['in_'+k]-r['out_'+k]) for r in section)
                close(q,t['positive_'+prefix+k],q)
    print(len(records)//2,'nested pairs,',sum(map(len,faces.values())),'subedge records')


def verify_sheet():
    controls=rows('sheet.csv.gz')
    cases={(r['dx'],r['depth'],r['perturbed'],r.get('ratio'),r.get('roughness')) for r in controls}
    require(len(controls)==len(cases)==216,'inclined current coverage')
    for r in controls:
        require(r['status']=='integrated','inclined current failure')
        close(r['dt'],r['ratio']*r['dx'],r['dt'])
        scale=r['slope']*r['dx']/r['depth']
        if not r['perturbed']:
            require((scale<3.)==bool(r['path']),'uniform layer connection')
            require((scale<=1.5)==(abs(r['wet']-1.)<1.e-12),'uniform layer coverage')
        close(r['acceleration']-r['target'],r['relative_error']*9.80665*r['slope'],1.)
    print(len(controls),'inclined current steps,',int(sum(r['flags'] for r in controls)),
          'balance flags')


def main():
    trials=unique([r for seed in [281115,321492] for r in rows(f'conditioned-{seed}.csv')
                   if r['status']=='integrated'])
    daily={k:v for k,v in trials.items() if v['scenario']!='pool'}
    require(len(trials)==135 and len(daily)==91,'trajectory coverage')
    for name in ('floors.csv.gz','verification.csv'):
        require(grouped(rows(name)).keys()==trials.keys(),'replay audit coverage')
    verify_sources(daily)
    verify_stations(trials)
    verify_paths(trials,daily)
    verify_trace(daily)
    verify_nested(daily)
    verify_sheet()
    pairs=[r for r in rows('uncertainty.csv') if r['complete']=='True']
    for field in ('exit_TV','bed_L1','incision','aggradation'):
        print(field,sum(r[field+'_mobile']>r[field+'_range'] for r in pairs),'of',len(pairs),
              'effects above observed spread')


if __name__=='__main__':
    main()
