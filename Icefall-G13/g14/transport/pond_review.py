"""Reconstruct the compact pond budgets and verify cut witnesses with standard Python."""
from itertools import product
from math import fsum,sqrt,isclose
from random import Random
from statistics import median
from check import HERE,E,PATCH,MAT,read,require,close,sha
from review import rows,unique,grouped
from pond_capacity import COEFF,controls,maxflow,profile


def known_answers():
    controls()
    rng=Random(193556)
    # Independent lower and upper rectangles for an affine pair's
    # common wet interval and integral. Separate within-bin extrema
    # also cover bins straddling the intersection of the two beds.
    divisions=256
    for _ in range(200):
        left,right,x,y,H,P,Q=(rng.random() for _ in range(7))
        a=(left,right,0.,P)
        b=(x,y,0.,Q)
        width,cap=profile(1.,H,a,b,True)
        lo=hi=wlo=whi=0.
        for k in range(divisions):
            up,dn=k/divisions,(k+1)/divisions
            L=[left+t*(right-left) for t in (up,dn)]
            R=[x+t*(y-x) for t in (up,dn)]
            low=max(min(L),min(R))
            high=max(max(L),max(R))
            if high<min(P,Q):
                lo+=COEFF*max(H-high,0.)**1.5
                wlo+=1.
            if low<min(P,Q):
                hi+=COEFF*max(H-low,0.)**1.5
                whi+=1.
        require(wlo<=width*divisions<=whi and lo-1.e-10<=cap*divisions<=hi+1.e-10,'affine bound')
    for _ in range(240):
        n=rng.randrange(1,8)
        arcs=[]
        for k in range(rng.randrange(1,60)):
            i=rng.randrange(n+1)
            j=rng.randrange(n+1)
            if j==n:
                j+=1
            if i!=j:
                arcs.append((k,i,j,rng.random()*2.**rng.randrange(-10,10),0.))
        result=maxflow(n,arcs)[0]
        expected=float('inf')
        for selection in product((False,True),repeat=n):
            use=selection+(True,False)
            expected=min(expected,fsum(v for _,i,j,v,_ in arcs if use[i] and not use[j]))
        require(isclose(result,expected,abs_tol=1.e-14,rel_tol=1.e-12),'enumerated cut')
    print('200 independent section bounds and 240 exhaustive flow comparisons')


def sources(series):
    report=read('pond.json')
    for name,digest in report['sources'].items():
        require(sha((HERE/name).read_bytes())==digest,name)
    require(report['crossings']==sha((E/'crossings.csv.gz').read_bytes()),'crossings')
    require(report['build']==read('fall.json')['observer'],'observed build')
    targets={(r['seed'],r['label'],r['radius'],r['upstream']):r for r in rows('crossings.csv.gz')
             if r['observed'] and r['origin']=='pond'}
    windows={(r['seed'],r['label'],r['radius'],r['upstream']):r['raw'] for r in report['windows']}
    require(len(targets)==len(windows)==7 and targets.keys()==windows.keys(),'pond coverage')
    sections=unique(rows('pond-inlet.csv'))
    require(set(sections)==set(series),'section coverage')
    recorded=set()
    for tag,raw in windows.items():
        seed,label,radius,donor=tag
        ref=targets[tag]
        require(raw['vertex']==ref['vertex'] and raw['sill']==raw['axis_elevation'],'sill')
        require(raw['members']>0 and raw['bottom_volume']>=0. and raw['surface']>0.,'pool')
        for i,day in enumerate((54,268)):
            q=ref['day'+str(day)]
            require(q==raw['daily_q'][i] and q>0.,'gauge')
            for step in ((50,25) if day==268 and radius==60 else (50,)):
                key=f'{seed}-{label}-r{radius}-day{day}-d2-{step}-pond'
                recorded.add(key)
                v,s=series[key],sections[key]
                require(v['status']=='integrated' and v['rate']==q and v['aperture']==donor,key)
                b,A=raw['dual'],raw['surface']
                y=(q/(1.6*b))**(2./3.)
                require(v['low']<=y<=v['high'] and v['dual']==b and v['surface']==A,key)
                close(v['cap']+raw['origin_z'],y+raw['sill'],y+raw['sill'])
                close(v['excess'],y,y)
                close(s['sill_capacity'],COEFF*b*y**1.5,q)
                require(s['sill_capacity']>q,'rating exceeds critical bound')
                D=120.*q
                x=v['admitted']
                close(D,v['funded'],D)
                close(D,x+v['withheld'],D)
                require(0.<=x<=D*(1.+1.e-11) and v['head_peak']<=v['cap']+1.e-11,key)
                final=A*y+D-x
                close(v['pond_excess_left'],final,A*y+D)
                close(v['pond_full_left'],final+raw['bottom_volume'],final+raw['bottom_volume'])
                # Same work evaluated as volume times mean potential head.
                mean=v['cap']+(D+v['withheld'])/(2.*A)
                close(v['work_bound'],mean*x,mean*x)
                close(v['unused_work']+v['ArriveWork'],mean*x,mean*x)
                require(v['unused_work']>=-1.e-10,key)
                for start,finish,volume in [(y,s['free_depth'],s['free_release']),
                                            (y+D/A,s['grant_end'],s['grant_release'])]:
                    close(1./sqrt(finish),1./sqrt(start)+96.*b/A,1./sqrt(finish))
                    close(volume,(start-finish)*A,start*A)
                for j,L in enumerate(raw['leg_lengths']):
                    close(s['length'+str(j)],L,L)
                    h=y-s['rise'+str(j)]
                    expected=.4*COEFF*L*(y**2.5-max(h,0.)**2.5)/(y-h)
                    close(s['capacity'+str(j)],expected,expected)
    require(recorded==set(series),'trials')
    print(len(windows),'labelled windows and',len(set(t[3] for t in windows)),'pond gauges')


def budgets(series):
    ledger=grouped(rows('pond-balances.csv.gz'))
    terrain=grouped(rows('pond-terrain.csv.gz'))
    require(set(series)==set(ledger)==set(terrain),'budgets')
    floors=read('conditioned-controls.json')['floor']
    for key,v in series.items():
        a=ledger[key]
        grant=v['funded']
        prior=0.
        store=dict.fromkeys(MAT,0.)
        pickup=deposit=total=0.
        for b,h,t in zip(a,terrain[key],(1,10,30,120,180),strict=True):
            require(b['start']==prior and b['end']==h['at']==t,key)
            close(b['Issued'],v['rate']*(t-prior) if t<=120 else 0.,grant)
            prior=t
            total+=b['Admitted']
            close(total,h['total_in'],grant)
            close(total+h['withheld'],v['rate']*min(t,120),grant)
            require(b['ArriveWork']<=v['cap']*b['Admitted']+1.e-10,key)
            require(b['LiftCost']<=v['efficiency']*b['DragWork']+1.e-12,key)
            close(b['Admitted'],b['source_total'],grant)
            require(0.<=b['source_water']<=b['source_total']+1.e-13,key)
            for field in MAT:
                previous=store[field]
                added=b['input_'+field]
                sent=b['output_'+field]
                if field=='water':
                    close(added,b['Admitted'],grant)
                    bed=0.
                else:
                    require(added==0.,key)
                    up=b['pickup_'+field]
                    down=b['deposit_'+field]
                    pickup+=up
                    deposit+=down
                    bed=b['bed_'+field]
                    close(down-up,bed,down+up)
                store[field]=b['store_'+field]
                close(added+previous-sent-bed,store[field],grant if field=='water' else pickup+deposit)
                for width in (5,10,20):
                    def f(name):
                        return h[f'{width}_{name}_{field}']
                    delta=f('across')+f('arrival')-f('back')-f('leave')-f('change')
                    if field!='water':
                        delta-=f('ground')
                    close(delta,f('error'),f('scale'))
            close(deposit-pickup,b['net'],deposit+pickup)
            close(b['net'],b['aggradation']-b['incision'],deposit+pickup)
            require(b['min_cover']>=0.,key)
            close(b['omitted'],b['losses']-b['balance'],b['energy_scale'])
            for name in ('material','hydraulic'):
                limit=.001*b['energy_scale']+floors[name+'_error']
                require(abs(b[name+'_error'])<=limit and not b[name+'_failed'],key)
            for j,field in enumerate(PATCH):
                limit=.001*b['patch_scale_'+field]+floors['patch_error'][j]
                require(abs(b['patch_error_'+field])<=limit and not b['patch_failed_'+field],key)
        close(total,v['admitted'],grant)
        for field in MAT:
            close(sum(b['output_'+field] for b in a),v['out_'+field],grant)
            close(store[field],v['store_'+field],grant)
        for name in ('cell_fails','patch_fails','energy_fails','lateral_fails'):
            require(v[name]==0.,key)
        require(v['MaximumC']<=.01,key)
        close(sum(b['ArriveWork'] for b in a),v['ArriveWork'],v['work_bound'])
        close(sum(b['pair_total']+b['block_total'] for b in a),v['internal'],v['internal'])
        close(sum(b['pair_water']+b['block_water'] for b in a),v['internal_dry'],v['internal'])
    print(sum(map(len,ledger.values())),'intervals and',len(ledger),'pond trajectories')


def geometry(series):
    stations=grouped(rows('pond-stations.csv.gz'))
    profiles=grouped(rows('pond-sections.csv.gz'))
    direct=grouped(rows('pond-contact.csv.gz'))
    paths=unique(rows('pond-paths.csv'))
    faces=grouped(rows('pond-faces.csv.gz'))
    require(series.keys()==stations.keys()==profiles.keys()==direct.keys()==paths.keys()==faces.keys(),
            'geometry coverage')
    for key,r in series.items():
        require(len(profiles[key])==12 and len(stations[key])==6 and len(direct[key])==10,key)
        for j,t in enumerate(stations[key]):
            pair=profiles[key][2*j:2*j+2]
            require([w['side'] for w in pair]==[-1.,1.],key)
            require(all(t[k]==w[k] for w in pair for k in ('at','station','wet')),key)
            require(t['complete']==min(w['complete'] for w in pair),key)
            if t['complete']:
                require(t['old_gap']==max(w['old_gap'] for w in pair),key)
                for k in ('nominal','relative','actual'):
                    if k=='actual' and not t['wet']:
                        continue
                    for end in ('_low','_high'):
                        require(t[k+end]==max(w[k+end] for w in pair),key)
                    require(t[k+'_low']<=t[k+'_high']+1.e-12,key)
            else:
                require(t['old_gap']=='',key)
        for t in direct[key]:
            if t['at']==120. and t['threshold']==0.:
                for field in ('source','largest','groups','remote','reaches'):
                    close(t[field],r[field],1.)
                close(t['stored'],paths[key]['stored'],t['stored'])
                require(t['remote']==paths[key]['observed_remote'],key)
        require(len(faces[key])==paths[key]['other'],key)
        remote=[u for u in faces[key] if u['remote']]
        require(sum(u['observed'] for u in remote)==r['remote'],key)
        require(min(u['volume'] for u in remote)==paths[key]['remote_minimum'],key)
        require(min(u['energy'] for u in remote)==paths[key]['remote_energy_minimum'],key)
    for row in rows('pond-steps.csv'):
        r,s=(series[row[k]] for k in ('key','repeat'))
        require(r['funded']==s['funded'] and s['dt']*2.==r['dt'],row['key'])
        for field in ('incision','aggradation','cut_depth','gap_120'):
            close(row[field],abs(r[field]-s[field]),r[field]+s[field])
    nested=grouped(rows('pond-perimeter.csv.gz'))
    require(len(nested)==8 and all(len(s)==5 for s in nested.values()),'nested coverage')
    for key,history in nested.items():
        for row in history:
            for k in MAT:
                delta=row['incoming_'+k]-row['outgoing_'+k]-row['stored_'+k]
                if k!='water':
                    delta-=row['ground_'+k]
                close(delta,row['residual_'+k],row['throughput_'+k])
    print(sum(map(len,stations.values())),'station checks,',
          sum(1-v['complete'] for r in stations.values() for v in r),'incomplete')


def cuts(series,ordinary=False):
    data=rows('pond-ordinary.csv' if ordinary else 'pond-capacity.csv')
    witness=rows('pond-ordinary-cuts.csv.gz' if ordinary else 'pond-cuts.csv.gz')
    mask=lambda r:(r['key'],r['wet'],r['remote'])
    active=[r for r in data if not ordinary or r['status']=='integrated']
    checked={mask(r):r for r in active}
    require(len(active)==len(checked),'repeated bound')
    if ordinary:
        trials=[r for seed in (281115,321492) for r in rows(f'conditioned-{seed}.csv')
                if r['variant']=='primary' and r['scenario']!='pool']
        expected={r['key']:r['status'] for r in trials}
        require(expected=={r['key']:r['status'] for r in data},'ordinary matrix coverage')
        keys={k for k,v in expected.items() if v=='integrated'}
    else:
        keys=set(series)
    require(set(checked)==set(product(keys,(0.,1.),(0.,1.))),'cut coverage')
    by_cut={x:[] for x in checked}
    for w in witness:
        require(w['width']>=0. and w['capacity']>=0. and w['head']!=w['tail'],'witness')
        by_cut[mask(w)].append(w)
    for where,r in checked.items():
        k,wet,remote=where
        edges=by_cut[where]
        require(len(edges)==r['cut_count']==len(set(w['edge'] for w in edges)),k)
        close(sum(u['width'] for u in edges),r['cut_length'],r['cut_length'])
        close(fsum(u['capacity'] for u in edges),r['bound'],r['bound'])
        close(r['flow'],r['bound'],r['bound'])
        ceiling=min(r['entry'],r['exit'],checked[k,0.,remote]['bound'],checked[k,wet,0.]['bound'])
        require(0.<=r['bound']<=ceiling+1.e-11,k)
        if not ordinary:
            t=series[k]
            close(t['admitted'],r['at_source']*120.,t['funded'])
            reach=t['remote'] if remote else t['reaches']
            if wet and r['bound']>0.:
                require(reach>0.,k)
    mobile=[r for (k,w,e),r in checked.items() if w and e]
    print(len(checked),'bounds,',len(witness),'crossings,',
          sum(t['bound']>0. for t in mobile),'positive remote wet bounds')
    return {t['key']:t for t in mobile}


def trace(series,caps):
    info=read('pond-trace.json')
    support=grouped(rows('pond-witness.csv.gz'))
    for name,d in info['sources'].items():
        require(sha((HERE/name).read_bytes())==d,name)
    require(len(info['cases'])==len(series),'trace count')
    for key,case in zip(series,info['cases'],strict=True):
        current=series[key]
        require(case['key']==key and case['status']=='integrated',key)
        require(case['original']==case['replay']==current['snapshot'],key)
        require(sha((E/case['table']).read_bytes())==case['sha256'],key)
        events=rows(case['table'])
        require([e['second'] for e in events]==list(range(1,121)),key)
        cap=caps[key]
        close(events[-1]['bound'],cap['bound'],cap['bound'])
        close(events[-1]['fixed_bound'],cap['bound'],cap['bound'])
        close(events[-1]['fixed_net'],events[-1]['net'],current['rate'])
        held=all_water=0.
        for t in events:
            require(t['key']==key and 0.<=t['bound']<=t['fixed_bound']+1.e-10,key)
            require(t['connected']==int(t['bound']>0.),key)
            close(t['fixed_change'],t['fixed_store']-held,current['rate'])
            close(t['admitted']-t['fixed_close']-t['fixed_change'],t['fixed_net'],current['rate'])
            close(t['admitted']-t['exported'],t['stored']-all_water,current['rate'])
            held,all_water=t['fixed_store'],t['stored']
            for name in ('error','residual','fixed_residual'):
                close(t[name],0.,current['rate'])
        recent=events[30:]
        close(fsum(e['admitted'] for e in events),current['admitted'],current['funded'])
        close(fsum(e['remote'] for e in recent)/90.,cap['exited'],current['rate'])
        close(fsum(e['admitted'] for e in recent)/90.,cap['at_source_late'],current['rate'])
        net=fsum(e['fixed_net'] for e in recent)
        close(fsum(r['water_net'] for r in support[key]),net,current['funded'])
        close(fsum(r['capacity'] for r in support[key]),cap['bound'],cap['bound'])
        require(len(support[key])==cap['cut_count'],key)
        for r in support[key]:
            require(0.<=r['width']<=r['length']+1.e-12 and
                    r['capacity']<=r['unrestricted']+1.e-10,key)
        measured=fsum(e['admitted']-e['fixed_close'] for e in recent)-held+events[29]['fixed_store']
        close(net,measured,current['funded'])
        if current['dt']==.05 and not (current['label']=='lowSlope' and current['seed']==281115):
            print(key,'connected',sum(e['connected'] for e in recent),
                  'median bound',format(median(e['bound'] for e in recent),'.6g'),
                  'mean fixed transfer',format(net/90.,'.6g'))
    print(len(info['cases']),'identical snapshot digests and',120*len(info['cases']),'time samples')


def main():
    observations=unique(rows('pond.csv'))
    known_answers()
    sources(observations)
    budgets(observations)
    geometry(observations)
    caps=cuts(observations)
    cuts(observations,True)
    trace(observations,caps)
    for file in E.glob('pond*'):
        require(file.stat().st_size<150000,file.name)



def substeps():
    info=read('pond-events.json')
    series=read('pond-trace.json')
    for name,d in info['sources'].items():
        require(sha((HERE/name).read_bytes())==d,name)
    intervals=grouped(rows('pond-event-intervals.csv.gz'))
    faces=grouped(rows('pond-event-faces.csv.gz'))
    for case,old in zip(info['cases'],series['cases'],strict=True):
        key=old['key']
        require(case['key']==key and case['status']=='integrated',key)
        require(case['original']==case['replay']==old['original'],key)
        require(sha((E/case['table']).read_bytes())==case['sha256'],key)
        events=rows(case['table'])
        stream=rows(old['table'])
        for e,t in zip(events,stream,strict=True):
            require(e['second']==t['second'] and e['key']==key,key)
            close(e['water']-e['back_water'],t['fixed_net'],max(1.,e['water'],e['back_water']))
            for prefix in ('','back_'):
                def field(s):
                    return e[prefix+s]
                total=field('water')
                close(total,sum(field(k) for k in ('pair','block','inlet','exit')),total)
                require(0.<=field('high')<=field('dry_water')+1.e-11 and
                        field('dry_water')<=total+1.e-11,key)
                require(0.<=field('both')<=min(field('before'),field('after'))+1.e-11,key)
                close(field('dry_water'),sum(field('dry_'+k) for k in ('pair','block','inlet')),total)
                for p in ('','dry_'):
                    error=field(p+'pair')+field(p+'block')-field(p+'advective')-field(p+'jump')
                    require(abs(error)<=field('defect')+1.e-12*(1.+total),key)
        start=0
        for record,end in zip(intervals[key],(1,10,30,120),strict=True):
            require(record['end']==end,key)
            for name,value in record.items():
                if name in ('end','key'):
                    continue
                close(fsum(t[name] for t in events[start:end]),value,max(1.,abs(value)))
                if end==120:
                    close(fsum(t[name] for t in faces[key]),value,max(1.,abs(value)))
            start=end
    print(len(info['cases']),'substep replays,',sum(map(len,faces.values())),'fixed-cut faces')


def local_pond_volume(z,h,area):
    heights=sorted((h-v for v in z),reverse=True)
    a,b,c=heights
    if a<=0.:
        return 0.,0.
    if c>=0.:
        return area,area*(a+b+c)/3.
    if b<=0.:
        part=area*a*a/((a-b)*(a-c))
        return part,part*a/3.
    # Subtract the signed contribution of the dry corner.
    dry=area*c*c/((c-a)*(c-b))
    return area-dry,(area*(a+b+c)-dry*c)/3.


def source_geometry():
    report=read('pond-source.json')
    require(report['protocol']==sha((HERE/'POND_SOURCE.md').read_bytes()),'source protocol')
    require(report['source']==sha((HERE/'pond_source.py').read_bytes()),'source calculation')
    for file,d in report['files'].items():
        require(sha((E/file).read_bytes())==d,file)
    tri=grouped(rows('pond-triangles.csv.gz'),'upstream')
    links=grouped(rows('pond-links.csv.gz'),'upstream')
    routes=grouped(rows('pond-routes.csv.gz'),'upstream')
    source=rows('pond-source.csv')
    require(len(source)==6,'source coverage')
    for r in source:
        j=r['upstream']
        require(r['net_input_low']<=r['net_input_high'],'input bounds')
        require(len(tri[j])==r['faces'] and len(links[j])==r['alternatives'],'ring')
        route=routes[j]
        if route:
            require(r['route_sill']==max(v['bed'] for v in route),'route sill')
            require(route[-1]['marine'] and route[-1]['distance']==r['route_length'],'marine')
            require(not any(v['vertex']==r['receiver'] for v in route),'receiver excluded')
        for tag in ('initial','end','grant'):
            h=r[tag+'_level']
            wet=volume=0.
            for v in tri[j]:
                data=[v['z'+str(k)] for k in range(3)]
                d,q=local_pond_volume(data,h,v['area'])
                wet+=d
                volume+=q
            close(wet,r[tag+'_wet'],max(wet,1.))
            close(volume,r[tag+'_volume'],max(volume,1.))
            count=sum(max(v['origin'],v['elevation'])<h for v in links[j])
            require(count==r[tag+'_links'],'perimeter contact')
            require(int(bool(route) and r['route_sill']<h)==r[tag+'_bypass'],'bypass')
    print('6 reservoir states, independent triangular volume checks')


if __name__=='__main__':
    main()
    substeps()
    source_geometry()
