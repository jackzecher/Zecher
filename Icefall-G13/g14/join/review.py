"""Check the committed tables using the Python standard library."""
from collections import Counter,defaultdict
from decimal import Decimal
from math import isclose,isfinite
from pathlib import Path
import csv
import gzip
import hashlib
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE/'evidence'
OLD=HERE.parent/'transport'/'evidence'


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
                    except (ValueError,TypeError):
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
    observer=data('observer.json')
    first=data('controls.json')
    second=data('extended/controls.json')
    source=''.join(digest(HERE/k) for k in ('state.hpp','wet.hpp','flux.hpp','step.cpp'))
    assert first['build']==hashlib.sha256(source.encode()).hexdigest()==second['original']
    assert matrix['build']==second['build']
    assert manifest['matrix']==digest(ROOT/'matrix.json')
    assert observer['manifest']==digest(ROOT/'manifest.json')
    signatures(OLD,observer['inputs'])
    signatures(OLD,matrix['inputs'])
    signatures(ROOT,matrix['controls'])
    for d in [matrix,observer,first,second,data('shore.json'),data('first.json'),data('stops.json')]:
        signatures(HERE,d.get('sources',d.get('source')))
    for d in [data('first.json'),data('stops.json')]:
        assert d['original']==matrix['build']
    assert data('stops.json')['manifest']==observer['manifest']
    assert len(matrix['cases'])==len(manifest['records'])==74
    plans={p['key']:p for p in matrix['cases']}
    outcomes={p['key']:p for p in manifest['records']}
    assert len(plans)==len(outcomes)==74 and list(plans)==list(outcomes)
    assert Counter(p['status'] for p in outcomes.values())=={'missing':4,'integrated':41,'unresolved':29}
    assert sum(not d['registered'] for d in plans.values())==4
    assert sum(d['role']=='pond' for d in plans.values())==42
    assert set(d['upstream'] for d in plans.values() if d['role']=='pond')=={93178,193556,594006}
    assert Counter(d['day'] for d in plans.values())=={54:37,268:37}
    for key,p in plans.items():
        assert (outcomes[key]['status']=='missing')==(not p['registered'])
    return plans,outcomes


def controls():
    assert [v['dx'] for v in read('dam.csv.gz') if v['status']=='failed']==[.0625,.0625]
    dam=read('extended/dam.csv.gz')
    assert len(dam)==8
    for clock in (.05,.025):
        trials=[r for r in dam if r['dt']==clock]
        assert all(r['status']=='integrated' and r['physical_failed']>0 for r in trials)
        assert all(r['impulse_failed']==r['vertex_failed']==r['ClosedAfter']==0 for r in trials)
        assert all(v['score']>u['score'] for v,u in zip(trials,trials[1:]))
        assert trials[-1]['front']<trials[0]['front']<trials[0]['analytic']
    for name in ['','extended/']:
        closed={r['key']:r for r in read(name+'closed.csv')}
        assert len(closed)==9 and all(r['change']==0. for r in closed.values() if r['rest'])
        assert closed['wall']['physical_impulse_max']>.75 and closed['spill']['PassStep']>0.
        assert all(v['CrossStep']==v['ClosedAfter']==v['Broken']==0. for v in closed.values())
        geometry=read(name+'triangles.csv')
        assert len(geometry)==200
        assert all(abs(t[k])<1.e-13 for t in geometry for k in ['wet_error','volume_error','depth_error'])
        sheets=read(name+'sheet.csv.gz')
        assert len(sheets)==216 and all(v['status']=='integrated' for v in sheets)
        assert max(v['axial'] for v in sheets)<1.e-9
        for t in read(name+'gate.csv.gz'):
            close(t['first'],min(t['rate'],t['capacity']))
            close(t['Offered'],t['Withheld']+t['Admitted'])
            close(t['Admitted'],t['FinalV']+t['Exported'])
    full=read('shore-gate.csv.gz')
    first=read('shore-first.csv.gz')
    assert len(first)==len(full)==320 and sum(v['steps']>1. for v in full)==100
    for a,b in zip(full,first,strict=True):
        assert b['steps']==1. and b['water']==0. and b['blocked']==0.
        if a['steps']==1.:
            assert all(a[k]==b[k] for k in a)
        if b['subdivisions']>1.:
            assert b['drawdown']==0.
        elif b['lake']==.01 and b['epsilon']==1.e-12:
            assert b['extra']>1.5e-5 and b['nodal']<0. and b['work']<1.e-18
    assert len(read('shore-static.csv'))==15


def stops(outcomes):
    records={v['key']:v for v in data('stops.json')['prefixes']}
    assert set(records)=={k for k,r in outcomes.items() if r['status']=='unresolved'}
    for k,r in records.items():
        assert r['status']=='matched' and r['reason']==outcomes[k]['reason']
        if r['reason']=='unresolved time step':
            assert Decimal(r['dt'])<Decimal(r['spacing'])
            assert Decimal(r['exterior'])==Decimal(r['out'])
        if r['reason']=='unresolved resistance':
            assert Decimal(r['h'])>0. and Decimal(r['denominator'])==0.
        if r['reason']=='storage iteration limit':
            assert r['iteration']=='100' and Decimal(r['error'])>Decimal('1e-12')
        if r['reason']=='step limit':
            assert r['step']=='100001' and Decimal(r['time'])<1.


def intervals(plans,outcomes):
    periods=read('intervals-*.csv.gz')
    phases=defaultdict(list)
    for v in periods:
        phases[v['key']].append(v)
    aggregates={(v['key'],v['at']):v for v in read('aggregates.csv.gz')}
    assert len(aggregates)==len(periods)==205
    assert set(phases)=={k for k,r in outcomes.items() if r['status']=='integrated'}
    for k,q in phases.items():
        assert [t['at'] for t in q]==[1.,10.,30.,120.,180.]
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
            assert t['vertex_failed']==t['impulse_failed']==t['ClosedAfter']==t['Broken']==0.
            assert min(t['min_volume'],t['min_depth'])>=0.
            for name in ['supply','storage','integral','global_water','global_x','global_y']:
                close(t[name],0.)
            a=aggregates[k,t['at']]
            close(a['volume'],t['FinalV'])
            close(a['wet'],t['FinalWet'])
            assert 0.<=a['vol_mm']<=a['volume']+1.e-10
            assert 0.<=a['area_mm']<=a['wet']+1.e-10
            close(a['signed'],t['integral'])
            assert abs(a['sum_abs'])<=a['child_abs']+1.e-10
            time=t['at']
            carry=t['Withheld']
            stored=t['FinalV']
        assert len(outcomes[k]['snapshot'])==64
        assert sum(t['Steps'] for t in q)==outcomes[k]['steps']
        close(sum(t['Admitted'] for t in q),outcomes[k]['admitted'])
        close(sum(t['Exported'] for t in q),outcomes[k]['exported'])
    assert len(read('comparisons.csv.gz'))==105
    assert sum(v['physical_failed'] for v in periods)==12520
    assert sum(v['physical_impulse_failed'] for v in periods)==12200
    return phases


def support(phases):
    routes=defaultdict(list)
    for v in read('cuts-*.csv.gz'):
        routes[v['key'],v['kind']].append(v)
    contact=read('thresholds.csv.gz')
    assert len(contact)==410
    traces={(v['key'],v['threshold']):v for v in contact if v['at']==120.}
    summaries=read('summary.csv.gz')
    assert {v['key'] for v in summaries}==set(phases)
    for v in summaries:
        k=v['key']
        assert 0.<=v['actual_bound']<=v['critical_bound']+1.e-12
        assert v['links_remote_mm']==traces[k,.001]['remote']
        assert v['links_remote']==traces[k,0.]['remote']
        assert v['links_remote_mm']<=v['links_remote']
        for metric in ['critical','actual']:
            edges=routes[k,metric]
            assert len(edges)==v[metric+'_cut_count']
            close(sum(e['capacity'] for e in edges),v[metric+'_bound'])
            close(v[metric+'_flow'],v[metric+'_bound'])
        close(v['late_remote'],phases[k][3]['remote_out']/90.)
        close(v['late_in'],phases[k][3]['Admitted']/90.)
    crossings=defaultdict(list)
    for t in read('partition-edges.csv.gz'):
        crossings[t['key'],t['at']].append(t)
    for v in read('partition.csv'):
        ids=crossings[v['key'],v['at']]
        assert len(ids)==v['cut']==31 and v['inside']==114
        close(sum(t['through'] for t in ids),v['discharge'])
        close((v['inlet']-v['out']-v['change'])/v['duration'],v['need'])
        close(v['need']-v['discharge'],v['discrepancy'])
        for k in ['now','critical','actual','width','area']:
            close(sum(t[k] for t in ids),v[k])
        if v['at']==120.:
            assert v['wetted']==15 and 3.510<v['discrepancy']<3.511


def landmarks(phases):
    info=data('donors.json')
    signatures(HERE,info['sources'])
    signatures(OLD,info['history'])
    assert info['manifest']==digest(ROOT/'manifest.json')
    records=read('donors.csv.gz')
    assert len(records)==820
    assert set(t['key'] for t in records)==set(phases)
    for v in records:
        assert v['mm']<=v['wet']
        if v['wet']:
            close(v['stage'],v['z']+v['depth'])
            close(v['unit_q'],v['depth']*v['along'])
        if v['complete']==1 and v['wet']:
            close(v['gap'],v['stage']-v['bank'])
            close(v['passage'],v['stage']-v['crest'])
            assert v['exposed']>=v['over_crest']


def work(phases,outcomes):
    info=data('energy.json')
    signatures(HERE,info['sources'])
    assert info['manifest']==digest(ROOT/'manifest.json')
    assert set(t['key'] for t in info['records'])==set(phases)
    for d in info['records']:
        assert d['status']=='matched' and d['snapshot']==outcomes[d['key']]['snapshot']
    events=defaultdict(list)
    for r in read('energy-events-*.csv.gz'):
        assert r['Measured']>0. or r['largest']
        events[r['key'],r['end']].append(r)
    interval={(q['key'],q['at']):q for d in phases.values() for q in d}
    totals=read('energy.csv.gz')
    assert len(totals)==205
    for t in totals:
        k=(t['key'],t['at'])
        ref=interval[k]
        close(t['Measured'],ref['EnergyDefect'])
        close(t['positive'],ref['PositiveDefect'])
        close(t['count'],ref['Steps'])
        close(t['Measured'],t['GeometryNew']+t['GeometryRest']+t['VelocityCost']+t['InverseWork']
              -t['InputLost']-t['BedDrag']-t['HeadJump']-t['WaterMix']-t['Diffusion']+t['Closure'])
        assert t['rises']==sum(r['Measured']>0. for r in events[k])
        assert sum(r['largest'] for r in events[k])==1
        close(sum(max(0.,r['Measured']) for r in events[k]),ref['PositiveDefect'])
        close(t['max_residual'],0.)
    arrivals=read('arrivals.csv.gz')
    assert len(arrivals)==82
    for v in arrivals:
        if v['reach']:
            close(v['speed']*v['time'],v['distance'])
            assert v['envelope']>=v['source_bound']*v['time']-1.e-9
            assert bool(v['early'])==(v['distance']>v['envelope'])


def run():
    plans,outcomes=provenance()
    controls()
    stops(outcomes)
    phases=intervals(plans,outcomes)
    support(phases)
    landmarks(phases)
    work(phases,outcomes)
    print('74 cases, 41 completed, 29 stopped prefixes, 4 absent sources')
    print('205 intervals, controls and cuts checked. Physical continuity fails.')


if __name__=='__main__':
    run()
