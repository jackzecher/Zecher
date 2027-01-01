"""Recheck the published hashes, numerical balances and observed failures."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from math import isclose,isfinite,hypot,sqrt
from pathlib import Path
import csv
import gzip
import hashlib
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE/'evidence'
JOIN=HERE.parent/'join'
OLD=HERE.parent/'transport/evidence'
TIMES=[1.,10.,30.,120.,180.]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def signatures(base,records):
    for name,ref in records.items():
        assert digest(base/name)==ref,name


def data(name):
    return json.loads((ROOT/name).read_text())


def read(pattern):
    out=[]
    for path in sorted(ROOT.glob(pattern)):
        with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open('rt')) as f:
            for row in csv.DictReader(f):
                for k,v in row.items():
                    try:
                        x=float(v)
                    except (TypeError,ValueError):
                        continue
                    assert isfinite(x),(path.name,k)
                    row[k]=x
                out.append(row)
    assert out,pattern
    return out


def close(x,y):
    assert isclose(x,y,abs_tol=2.e-10,rel_tol=2.e-12),(x,y)


def provenance():
    if not __debug__:
        raise RuntimeError('Use Python without -O to run the assertions')
    matrix=data('matrix.json')
    manifest=data('manifest.json')
    report=data('survey.json')
    first=data('controls.json')
    geometry=data('geometric.json')
    files=('state.hpp','wet.hpp','flux.hpp','step.cpp')
    hashes=''.join(first['generated'][k] for k in files)
    assert hashlib.sha256(hashes.encode()).hexdigest()==matrix['build']==geometry['build']==first['build']
    assert matrix['cases']==json.loads((JOIN/'evidence/matrix.json').read_text())['cases']
    assert matrix['times']==TIMES
    assert manifest['matrix']==digest(ROOT/'matrix.json')
    assert report['manifest']==digest(ROOT/'manifest.json')
    assert report['old']==digest(JOIN/'evidence/summary.csv.gz')
    signatures(OLD,report['historical'])
    signatures(JOIN,report['prior'])
    signatures(JOIN,matrix['origin'])
    signatures(JOIN,matrix['base'])
    signatures(ROOT,matrix['controls'])
    signatures(ROOT,report['reports'])
    for d in [matrix,report,first,geometry]:
        signatures(HERE,d['sources'])
    assert matrix['floor']==first['floor'] and matrix['base']==first['base']
    assert len(matrix['cases'])==len(manifest['records'])==74
    plans={p['key']:p for p in matrix['cases']}
    outcomes={p['key']:p for p in manifest['records']}
    assert len(plans)==len(outcomes)==74 and list(plans)==list(outcomes)
    assert sum(not d['registered'] for d in plans.values())==4
    assert sum(d['role']=='pond' for d in plans.values())==42
    assert {d['upstream'] for d in plans.values() if d['role']=='pond'}=={93178,193556,594006}
    assert Counter(d['day'] for d in plans.values())=={54:37,268:37}
    for key,p in plans.items():
        v=outcomes[key]
        assert (v['status']=='missing')==(not p['registered'])
        if v['status']=='integrated':
            assert all(len(v[s])==64 for s in ['snapshot','work','observer'])
        elif v['status']=='unresolved':
            if v['completed_steps']>0:
                assert v['minimum_dt']>0. and 0.<v['last']['At']<=180.
        else:
            assert v['status'] in ('budget','missing','audit failed') and v['reason']
    tables={}
    for key,n in report['counts'].items():
        tables[key]=read(key+'*.csv.gz') if n else []
        assert len(tables[key])==n
    return plans,outcomes,tables


def controls():
    info=data('controls.json')
    closed={r['key']:r for r in read('closed.csv')}
    assert len(closed)==9 and all(t['status']=='integrated' for t in closed.values())
    assert all(t['change']==0. for t in closed.values() if t['rest'])
    assert closed['wall']['physical_impulse_max']==info['all_still_impulse']>.75
    assert closed['spill']['PassStep']>1.
    assert all(v['CrossStep']==v['ClosedBefore']==v['ClosedAfter']==v['Broken']==0. for v in closed.values())
    for k,v in info['floor'].items():
        trials=[r for r in closed.values() if (r['rest'] or not k.startswith('physical'))
                and (k!='physical_impulse' or r['key'] not in ('wall','drowned'))]
        assert max(t[k+'_max'] for t in trials)==v
    assert info['translation']==0.
    assert max(d[k] for d in info['rotations'] for k in ('depth','velocity','section','flux'))<1.e-12
    analytic=read('triangles.csv')
    assert len(analytic)==200
    assert all(abs(t[s])<1.e-13 for t in analytic for s in ('wet_error','volume_error','depth_error'))
    pieces=read('pieces.csv.gz')
    geometry=data('geometric.json')
    assert geometry['tests']==len(pieces)==300
    assert min(t['min_corner'] for t in pieces)>=0.
    for k,v in geometry['maxima'].items():
        assert max(abs(r[k]) for r in pieces)==v<=1.e-10
    sheets=read('sheet.csv.gz')
    assert len(sheets)==216 and all(v['status']=='integrated' and v['steps']==1. for v in sheets)
    assert min(v['wet'] for v in sheets)>1.-1.e-13
    assert max(v[k] for k in ('axial','transverse','abs_dh') for v in sheets)<1.e-9
    gate=read('gate.csv.gz')
    assert len(gate)==8
    for t in gate:
        close(t['first'],min(t['rate'],t['capacity']))
        close(t['Offered'],t['Withheld']+t['Admitted'])
        close(t['Admitted'],t['FinalV']+t['Exported'])
        assert t['early']==t['ClosedAfter']==t['Broken']==0.
        if t['key']=='blocked':
            assert t['Admitted']==0.
        else:
            assert t['physical_failed']>0.
    full=read('shore-gate.csv.gz')
    first=read('shore-first.csv.gz')
    assert len(full)==len(first)==320
    for a,b in zip(full,first,strict=True):
        assert b['steps']==1. and b['crossings']==b['water']==b['blocked']==0.
        assert a['drawdown']==b['drawdown']==0.
        assert a['extra']<1.e-18 and b['extra']<1.e-18
        if a['steps']==1.:
            assert all(a[k]==b[k] for k in a)
        if b['subdivisions']==1. and b['epsilon']>0. and b['lake']==0.:
            # A dry receiving triangle touches the inlet only at a corner.
            rise=(1.+b['epsilon'])-1.
            length=sqrt(6.*9.80665*rise)*b['accepted']
            diagonal=length/sqrt(2.)
            fraction=length*diagonal/(2.*diagonal+length+length*diagonal)
            assert isclose(b['wet'],.5*(length+diagonal),rel_tol=1.e-12)
            assert isclose(.5*b['residual'],fraction*b['supplied'],rel_tol=1.e-12)
        if b['subdivisions']==1. and b['epsilon']==1.e-12 and b['lake']==.01:
            assert b['wet']<.010001 and b['work']<1.e-18
    assert sum(v['individual']>0 for v in first)==128
    assert len(read('shore-static.csv'))==15
    dam=read('dam.csv.gz')
    assert len(dam)==8
    for dt in (.05,.025):
        runs=[r for r in dam if r['dt']==dt]
        for t in runs:
            assert t['status']=='integrated' and t['physical_failed']>0.
            close(t['score'],t['depth']+t['flux'])
            assert t['vertex_failed']==t['impulse_failed']==t['ClosedBefore']==t['ClosedAfter']==0.
        assert all(v['score']>u['score'] for v,u in zip(runs,runs[1:]))


def intervals(plans,outcomes,tables):
    periods=tables['book']
    trials=defaultdict(list)
    for v in periods:
        trials[v['key']].append(v)
    aggregates={(v['key'],v['at']):v for v in tables['native']}
    assert len(aggregates)==len(periods)==5*len(trials)
    assert set(trials)=={k for k,r in outcomes.items() if 'snapshot' in r}
    for k,q in trials.items():
        assert [t['at'] for t in q]==TIMES
        time=carry=stored=0.
        for t in q:
            close(t['InitialV'],stored)
            grant=max(0.,min(t['at'],120.)-time)*plans[k]['rate']
            close(t['Offered'],grant)
            close(t['Withheld'],carry+grant-t['Admitted'])
            close(t['FinalV'],stored+t['Admitted']-t['Exported'])
            close(t['terminal_incoming'],t['Admitted'])
            close(t['terminal_out'],t['Exported'])
            close(t['FinalP']+t['FinalK']-t['InitialP']-t['InitialK']-t['EntryWork']+t['ExitWork'],
                  t['EnergyDefect'])
            close(t['EnergyDefect'],t['geometric_energy'])
            assert t['PositiveDefect']>=max(0.,t['EnergyDefect'])-1.e-10
            assert t['MaxFraction']<=plans[k]['fraction']+1.e-13
            assert t['StorageResidual']<=2.e-12
            assert min(t['min_volume'],t['min_depth'])>=0.
            for name in ['supply','storage','integral','global_water','global_x','global_y']:
                close(t[name],0.)
            a=aggregates[k,t['at']]
            close(a['volume'],t['FinalV'])
            close(a['wet'],t['FinalWet'])
            if t['at']==120.:
                assert 0.<=a['volume_mm']<=a['volume']+1.e-10
                assert 0.<=a['area_mm']<=a['wet']+1.e-10
            close(a['signed'],t['integral'])
            assert abs(a['sum_abs'])<=t['physical_sum']+1.e-10
            assert abs(t['physical_sum']-t['static_residual'])<=t['absolute_motion']+1.e-10
            assert t['out_excess']<=.5*t['physical_sum']+1.e-10
            assert t['store_excess']<=.5*t['physical_sum']+1.e-10
            time=t['at']
            carry=t['Withheld']
            stored=t['FinalV']
        if outcomes[k]['status']=='integrated':
            for metric in ['Steps','Admitted','Exported','PositiveDefect','physical_failed']:
                close(sum(t[metric] for t in q),outcomes[k][metric])
    for d in tables['pairs']:
        close(d['admitted'],d['stored']+d['exported'])
        for name in ('volume_tv','exit_tv'):
            assert d[name]=='' or 0.<=d[name]<=1.+1.e-12
        assert d['first'] in trials and d['second'] in trials
    return trials


def extremes(trials,tables):
    records=tables['extremes']
    assert len(records)==20*len(trials)
    phases={(t['key'],t['at']):t for q in trials.values() for t in q}
    for v in records:
        t=phases[v['key'],v['at']]
        close(v['got'],sum(v['admit'+str(k)] for k in range(3)))
        close(v['sent'],sum(v['leave'+str(k)] for k in range(3)))
        close(v['residual'],v['got']-v['sent']+v['prior']-v['now'])
        for axis in 'xy':
            net=sum(v['m'+axis+str(k)] for k in range(3))
            close(v['p'+axis],net+v['slope_'+axis]+v['drag_'+axis]-v['delta_'+axis])
        key=v['test']
        if key.startswith('physical'):
            assert v['triangle']==t[key+'_id']
            close(t[key+'_max'],abs(v['residual']) if key=='physical' else hypot(v['px'],v['py']))
        else:
            assert v['triangle']==t[key+'_index']
            q=v['sent'] if key=='out' else v['now']
            close(t[key+'_deficit'],max(q-v['prior']-v['got'],0.))


def contact(trials,tables):
    routes=defaultdict(list)
    for v in tables['cuts']:
        routes[v['key'],v['kind']].append(v)
    contacts=tables['thresholds']
    assert len(contacts)==10*len(trials)
    traces={(v['key'],v['threshold']):v for v in contacts if v['at']==120.}
    summaries=tables['summary']
    assert {v['key'] for v in summaries}==set(trials)
    for v in summaries:
        k=v['key']
        assert v['Admitted']<=120.*v['free']+1.e-10
        assert 0.<=v['actual_bound']<=v['critical_bound']+1.e-12
        assert v['links_remote_mm']==traces[k,.001]['remote']
        assert v['links_remote']==traces[k,0.]['remote']
        assert v['links_remote_mm']<=v['links_remote']
        assert v['links_remote'] or v['critical_bound']==0.
        for metric in ['critical','actual']:
            edges=routes[k,metric]
            assert len(edges)==v[metric+'_cut_count']
            close(sum(e['capacity'] for e in edges),v[metric+'_bound'])
            close(v[metric+'_flow'],v[metric+'_bound'])
        close(v['late_remote'],trials[k][3]['remote_out']/90.)
        close(v['late_in'],trials[k][3]['Admitted']/90.)
    crossings=defaultdict(list)
    for t in tables['segments']:
        crossings[t['key'],t['at']].append(t)
    for v in tables['fixed']:
        ids=crossings[v['key'],v['at']]
        assert len(ids)==v['cut']==31 and v['inside']==114
        close(sum(t['through'] for t in ids),v['discharge'])
        close((v['inlet']-v['out']-v['change'])/v['duration'],v['need'])
        close(v['need']-v['discharge'],v['discrepancy'])
        for k in ['now','critical','actual','width','area']:
            close(sum(t[k] for t in ids),v[k])
    stations=tables['stations']
    assert len(stations)==20*len(trials)
    for v in stations:
        assert v['mm']<=v['wet']
        if v['wet']:
            close(v['stage'],v['z']+v['depth'])
            close(v['unit_q'],v['depth']*v['along'])
        if v['complete']==1 and v['wet']:
            close(v['gap'],v['stage']-v['bank'])
            close(v['passage'],v['stage']-v['crest'])
            assert v['exposed']>=v['over_crest']


def work(trials,tables,outcomes):
    active={k:q for k,q in trials.items() if outcomes[k]['status']=='integrated'}
    interval={(t['key'],t['at']):t for q in active.values() for t in q}
    assert len(tables['steps'])==len(interval)
    assert len(tables['arrivals'])==2*len(active)
    for v in tables['steps']:
        t=interval[v['key'],v['at']]
        close(v['count'],t['Steps'])
        close(v['Measured'],t['EnergyDefect'])
        close(v['positive_Measured'],t['PositiveDefect'])
        assert 0.<=v['rises']<=v['count']
        assert v['max_residual']<=v['abs_residual']
        for p in ['','positive_','peak_']:
            increase=sum(v[p+k] for k in ['GeometryNew','GeometryRest','VelocityCost','InverseWork'])
            losses=sum(v[p+k] for k in ['InputLost','BedDrag','HeadJump','WaterMix','Diffusion'])
            close(v[p+'Measured'],increase-losses+v[p+'Closure'])
    for t in tables['arrivals']:
        assert t['key'] in active
        if t['reach']:
            close(t['distance'],t['speed']*t['time'])
            assert t['early']==int(t['distance']>t['envelope'])
            assert t['envelope']>=t['source_bound']*t['time']-1.e-10
            assert t['time']>0. and t['log_depth']!=''


def recession():
    if not (ROOT/'recession.json').exists():
        return
    record=data('recession.json')
    signatures(HERE,record['sources'])
    assert record['build']==data('controls.json')['build']
    assert record['table']==digest(ROOT/'recession.csv.gz')
    history=defaultdict(list)
    for v in read('recession.csv.gz'):
        history[v['dx'],v['dt']].append(v)
    assert set(history)=={(dx,dt) for dx in (.5,.25,.125) for dt in (.05,.025)}
    for (dx,dt),rows in history.items():
        if rows[0]['status']=='unresolved':
            assert len(rows)==1 and rows[0]['reason']
            continue
        assert len(record['hashes'][f'{dx}-{dt}'])==64
        assert [v['at'] for v in rows]==[0.,.5,1.]
        energy=rows[0]['work']
        for t in rows:
            close(t['wet_volume'],t['volume'])
            close(t['volume'],rows[0]['volume'])
            close(t['work']-energy,t['energy_change'])
            energy=t['work']
            assert 0.<=t['mm_area']<=t['area']+1.e-12
            assert 0.<=t['mm_wet_volume']<=t['wet_volume']+1.e-12
            assert t['tail']<=t['mm_tail'] and t['nose']>=t['mm_nose']
            assert t['min_volume']>=0. and t['min_depth']>=0.
            for tag in ['','mm_']:
                assert 0.<=t[tag+'wake_area']<=t[tag+'area']+1.e-12
                assert 0.<=t[tag+'wake_water']<=t[tag+'wet_volume']+1.e-12
                close(t[tag+'left']+t[tag+'right'],sqrt(5.)*t['at'])


def run():
    plans,outcomes,tables=provenance()
    controls()
    trials=intervals(plans,outcomes,tables)
    extremes(trials,tables)
    contact(trials,tables)
    work(trials,tables,outcomes)
    recession()
    print('Validated registered records',dict(Counter(v['status'] for v in outcomes.values())))
    print('Observed numerical failures')
    for key in ['vertex_failed','impulse_failed','ClosedBefore','ClosedAfter','Broken',
                'physical_failed','physical_impulse_failed','out_short','store_short']:
        print(key,int(sum(t[key] for t in tables['book'])))
    print('Early arrival',int(sum(t['early'] for t in tables['arrivals'] if t['reach'])))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--evidence',type=Path,default=ROOT)
    cli.add_argument('--controls',action='store_true')
    args=cli.parse_args()
    ROOT=args.evidence
    if args.controls:
        if not __debug__:
            raise RuntimeError('Enable assertions')
        first=data('controls.json')
        signatures(HERE,first['sources'])
        signatures(HERE,data('geometric.json')['sources'])
        signatures(JOIN,first['base'])
        controls()
        print('Verified control measurements')
    else:
        run()
