"""Audit the saved experiment. A clean ledger does not accept the model."""
import argparse
from pathlib import Path
import json
import hashlib
import math
import gzip
import io
import tarfile
from stage_till import ROOT,LAB,HERE,HASHES
import evidence
import verify_inventory

if not __debug__:
    raise RuntimeError('Checks require asserts')

SEEDS=(321492,281115)
SAMPLES=((1,500),(2,2500))


def controls():
    names=['units','irregular','contact','pressure','flux-stock','flux-tight']
    for stage,years in SAMPLES:
        names.extend(f'storage-{stage}-{years}-{seed}' for seed in SEEDS)
        names.extend(f'{key}-{stage}-{years}' for key in ('remesh','subgrid'))
    return {k+'.json' for k in names}


def check_controls(data):
    assert set(data)==controls()
    unit=data['units.json']
    assert unit['split']['max_depth_difference_m']<=1.e-12
    assert all(unit['stationary'].values())
    assert unit['branches']['blocked_reverse']==unit['branches']['rotations']==37
    assert unit['branches']['free_gain_m4']>0. and unit['branches']['passive_gain_m4']==0.
    a=data['irregular.json']
    assert [f['pitch'] for f in a]==[160,80,40,20]
    for f in a:
        assert len(f['profiles'])==12
        assert max(abs(r['mass']-1.) for r in f['profiles'])<=1.e-10
        assert f['co_rotation_l1']<=1.e-10
    contacts=data['contact.json']
    assert contacts['stock']['equivalent_lift_m']>80.
    assert contacts['open_route']['ice_landing_m3']>0.
    assert contacts['contact']['ice_landing_m3']==contacts['covered']['ice_landing_m3']==0.
    assert all(contacts[k]['gain_m4']<=0. for k in ('contact','covered','open_route'))
    p=data['pressure.json']
    assert p['zero_reproduces_ice'] and p['central_delta_m']<0.<p['peak_gain_m']
    assert abs(p['slope_velocity_mpy']-p['pressure_velocity_mpy'])<1.e-4
    for label in ('stock','tight'):
        q=data['flux-'+label+'.json']
        rows=q['flat']+q['variable']
        assert len(rows)==40 and sum(x['rejected'] for x in rows)>0
        for item in rows:
            flags=[]
            if abs(item['delta_m3'])/item['initial_storage_m3']>=1.e-5:
                flags.append('mass')
            if max(map(abs,item['flux_discrepancy_m']))>=.001:
                flags.append('first_moment')
            assert flags==item['failures']
        bad=sum(bool(item['failures']) for item in rows)
        assert q['failed_controls']==bad
        if label=='tight':
            assert bad==0
        print('Glacier flux',label,'controls failed',bad,'of',len(rows))
    rejected=0
    for stage,years in SAMPLES:
        supported=data[f'remesh-{stage}-{years}.json']['runs']
        joint=data[f'subgrid-{stage}-{years}.json']['cases']
        assert {v['seed'] for v in supported}=={v['seed'] for v in joint}==set(SEEDS)
        for seed in SEEDS:
            old=data[f'storage-{stage}-{years}-{seed}.json']['seeds'][str(seed)]
            before,watch,model=[old['runs'][k] for k in ('plain','watched','form')]
            assert before['signature']==watch['signature'] and old['unchanged']
            assert model['changed_on_load']==[] and len(model['interface_sha256'])==64
            a=next(c for c in supported if c['seed']==seed)
            b=next(c for c in joint if c['seed']==seed)
            assert model['interface']==b['source'] and a['target_nodes']==b['target_nodes']
            rejected+=int('support_error' in a)
            assert max(b['max_raster_error'],b['max_dual_error'])<=1.e-10
            for key,f in b['fields'].items():
                assert abs(f['destination']-f['initial'])<=1.e-8+1.e-10*f['initial']
                if key in ('onice','inside'):
                    initial=model['saved_volume_m3'][key]
                    assert abs(initial-f['initial'])<=1.e-8+1.e-10*initial
                    assert abs(initial-a['stocks'][key]['initial_m3'])<=1.e-8+1.e-10*initial
                    assert f['unsupported_m3']==0.
    print('Sample-conditioned transfers rejected',rejected,'of',len(SEEDS)*len(SAMPLES))


def check_runs(notes,require_primary=True):
    assert notes['code']==evidence.code()
    for name,digest in HASHES.items():
        assert evidence.sha(ROOT/'engine'/name)==digest
    assert notes['checks']==dict(G02='UNVERIFIED',G03='UNVERIFIED',
        G13_recurrence_diagnostic='FAILED',M04='UNVERIFIED')
    historical=evidence.branches()
    variants=('stock','moving','contact','loaded','free')
    required={(1,281115,clock,model,50.,1.):[1,2]
              for clock in ('native','physical') for model in variants}
    if require_primary:
        for seed in SEEDS:
            for clock in ('native','physical'):
                for model in ('stock','moving'):
                    required[(5,seed,clock,model,50.,1.)]=[1,2,4,8]
            for model in ('contact','loaded','free'):
                required[(5,seed,'native',model,50.,1.)]=[1,2]
            for frame,interval in ((25.,1.),(50.,.25)):
                required[(5,seed,'native','moving',frame,interval)]=[1,2]
    identities=set()
    histories=0
    for name,entry in notes['runs'].items():
        stage,seed=entry['stage'],entry['seed']
        variant,clock=entry['variant'],entry['clock']
        assert seed in SEEDS and stage in (1,5) and clock in ('native','physical')
        identity=stage,seed,clock,variant,json.dumps(entry['config'],sort_keys=True)
        assert identity not in identities
        identities.add(identity)
        runs=entry['runs']
        histories+=len(runs)
        ids=[x['calls'] for x in runs]
        assert ids==sorted(set(ids)) and len(ids)>=2 and sum(ids)==entry['steps']
        assert [x['calls'] for x in entry['comparisons']]==[list(t) for t in zip(ids,ids[1:])]
        for key in ('replay.py','stores.py','contact.hpp','boxes.cpp'):
            assert entry['code'][key]==notes['code'][key]
        assert entry['code']['recurrence.py']==evidence.sha(ROOT/'validation/recurrence.py')
        assert entry['code']['plain.py']==HASHES['form.py']
        cfg=entry['config']
        frame=cfg.get('frame_years',50.)
        interval=cfg.get('transport_years',1.)
        assert (stage,seed,clock,variant,frame,interval) in required,name
        assert ids==required.pop((stage,seed,clock,variant,frame,interval)),name
        if variant=='stock':
            assert not cfg
        else:
            assert cfg==dict(transport_years=interval,frame_years=frame,
                             passive_cover=variant!='free',contact=variant=='contact',ice_mu=.1)
            if stage==5:
                expected_clock=[500.]*len(ids) if clock=='physical' else [400.,500.,800.,1600.][:len(ids)]
                assert [r['ice_clock'] for r in runs]==expected_clock
        if stage==5:
            ref=json.loads((ROOT/'evidence/recurrence'/f'{seed}-500y.json').read_text())
            assert entry['checkpoint']==ref['checkpoint_sha256']
            if clock=='native' and variant=='stock':
                assert [x['hash'] for x in runs]==[historical[seed][n] for n in ids]
        for pair in entry['comparisons']:
            assert all(x>=0 and math.isfinite(x) for x in pair['bed']+pair['Q'])
            assert pair['bed']==sorted(pair['bed']) and pair['Q']==sorted(pair['Q'])
            assert abs(pair['support']['head_change_m'])==pair['bed'][-1]
        m=entry['checks']
        assert max(m['solid'],m['water'])<=.001
        assert len(entry['raw_sha256'])==64
    assert not required,required
    print(len(notes['runs']),'series,',histories,'histories. G02, G03 and M04 remain unverified.')


def write(build,release,pilot):
    """Produce ledgers in the transport scratch directory. No repository writes."""
    root=LAB/build
    if root.absolute()!=root.resolve() or root.parent!=LAB:
        raise ValueError('Use a local development build')
    entries=sorted(set(root.glob('[0-9]*-pilot.json')) | (set() if pilot else set(root.glob('[0-9]*-primary.json'))))
    notes=evidence.write_summary(entries,root/'series.json',release)
    check_runs(notes,not pilot)
    if pilot:
        return
    files=[root/k for k in sorted(controls())]
    data={f.name:json.loads(f.read_text()) for f in files}
    check_controls(data)
    (root/'controls.json').write_text(json.dumps(data,allow_nan=False,separators=(',',':'))+'\n')
    inventory=verify_inventory.select(root)
    verify_inventory.verify(inventory,notes)
    (root/'inventory.json').write_text(json.dumps(inventory,allow_nan=False,separators=(',',':'))+'\n')
    # Deterministic archive of JSON only. No executable, geographic coordinates
    # outside the measured model windows, user identifiers or binary dumps.
    with (root/'measurements.tar.gz').open('wb') as dst:
        with gzip.GzipFile(filename='',mode='wb',fileobj=dst,mtime=0) as comp:
            with tarfile.open(mode='w|',fileobj=comp) as tar:
                for f in sorted(entries):
                    raw=f.read_bytes()
                    info=tarfile.TarInfo(f.name)
                    info.size=len(raw)
                    tar.addfile(info,io.BytesIO(raw))
    replay(notes,root/'measurements.tar.gz')


def replay(notes,archive):
    """Read only known JSON members in memory, without extracting any files."""
    seen=set()
    with tarfile.open(archive,'r:gz') as tar:
        for info in tar:
            assert info.name in notes['runs'] and info.name not in seen
            assert info.isfile() and 0<info.size<=32*1024*1024
            seen.add(info.name)
            raw=tar.extractfile(info).read()
            expected=dict(notes['runs'][info.name])
            assert evidence.digest(raw)==expected.pop('raw_sha256')
            data=json.loads(raw)
            evidence.independent(data)
            assert expected.pop('checkpoint')==data['source_sha256']
            assert expected.pop('code')==data['files']
            assert expected==evidence.flatten(data)
    assert seen==set(notes['runs'])
    print('Raw ledgers reproduce all saved aggregates.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export')
    parser.add_argument('--pilot',action='store_true')
    parser.add_argument('--release',type=Path)
    parser.add_argument('--evidence',type=Path,default=HERE/'evidence')
    parser.add_argument('--raw',type=Path)
    args=parser.parse_args()
    if args.export:
        assert args.release is not None and args.export.replace('-','').isalnum()
        write(args.export,args.release,args.pilot)
    else:
        notes=json.loads((args.evidence/'series.json').read_text())
        check_runs(notes)
        check_controls(json.loads((args.evidence/'controls.json').read_text()))
        verify_inventory.verify(json.loads((args.evidence/'inventory.json').read_text()),notes)
        if args.raw:
            replay(notes,args.raw)
