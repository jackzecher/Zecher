"""Cross-check R1 artifacts. Optionally collect compact evidence in a new folder."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

SRC = Path(__file__).resolve().parent


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def load(src):
    return json.loads(src.read_text())


def budget(data):
    assert data['min_stock_m']>=-1.e-9
    assert data['relative']<1.e-10
    assert data['rock_interface_error_m']<1.e-8


def check_peak(record):
    assert record['peak']['VmHWM']*1024<900000000


def original(folder,inv):
    base,t,hist,water,terrain = [load(folder/(name+'.json')) for name in
        ('replay','terminal','timeline','water','terrain')]
    assert base['equal'] and t['entire_ledger'] and t['identity']
    assert all(not row['unequal'] for row in base['advances'])
    assert len(base['advances'])==52
    assert len(base['comparison'])==25 and all(
        row['equal'] and row['unequal']==0 for row in base['comparison'].values())
    assert len(inv['stages'])==6 and inv['stages'][-1]['sha256']==base['stage6_sha256']
    assert inv['stages'][-2]['sha256']==base['stage5_sha256']
    assert inv['stages'][-1]['bands']==t['spread']['after']
    assert hist['records_sha256']==digest(folder/'depth.json')
    assert water['incoming']['bands']==t['spread']['before']
    assert water['reference']['bands']==t['spread']['after']
    assert terrain['hills']['soil'].items()<=water['reference']['bands']['hills'].items()
    for field,key in (('terminal.py','script'),('water.py','source_sha256')):
        assert digest(SRC/field)==(t if key=='script' else water)[key]
    assert base['trace']['spread']['input_sha256']==digest(folder/'spread.npz')
    for field,key in base['source_sha256'].items():
        assert digest(SRC/field)==key
    for name in ('replay','terminal','water'):
        check_peak(load(folder/(name+'.json')))
    for name in ('creep','repose','spread'):
        assert t[name]['terminal_bytes_equal']
        budget(t[name]['transport'])
        if name!='spread':
            assert t[name]['details']['observer_same']
            assert t[name]['details']['worst_balance_m']<1.e-8
    assert water['observer']['terminal_bytes_equal']
    assert water['observer']['max_column_error_m']<1.e-8
    for key in ('reference','dry','ice','both'):
        record = water[key]
        budget(record['budget'])
        assert record['metrics'][3]<record['metrics'][4]
        if key in ('ice','both'):
            assert record['covered_motion_m3']==0.
    for key,count in base['counts'].items():
        k = water['base'][key]
        assert k['n']==count==hist['groups'][key]['samples']
        assert sum(k['incoming'].values())==count
        for q in ('active','loss','sent','mobile','capped','thick_to_thin'):
            assert sum(k[q]['incoming'].values())==k[q]['n']
        for q in ('thin','thick','zero'):
            counts = base['trace']['last'][key][q]
            assert sum(counts['by_stage'].values())==water['reference']['groups'][key][q]


def corrected(folder):
    t,fresh = load(folder/'trial.json'),load(folder/'fresh.json')
    for record in (t,fresh):
        check_peak(record)
    assert len(t['ledger'])==52 and all(len(x)==46 for x in t['ledger'])
    assert t['ledger'][-1][0]==0.
    assert max(abs(x[6]) for x in t['ledger'])==fresh['peak_solid_relative']
    assert t['routing_sha256']==digest(folder/'routing.npz')
    assert t['trace']['spread']['input_sha256']==digest(folder/'shadow.npz')
    assert fresh['source_sha256']==digest(SRC/'follow_check.py')
    for name,d in t['source_sha256'].items():
        assert d==digest(SRC/name)
    assert fresh['direct_check']['verified_final_bytes']
    for k in ('corrected','reintroduced'):
        budget(fresh[k]['budget'])
        assert fresh[k]['stats'][3]<fresh[k]['stats'][4]
    assert fresh['corrected']['covered_motion_m3']==0.
    assert fresh['terrain']['hills']['soil'].items()<=fresh['corrected']['bands']['hills'].items()


def main(work,dest,baseline):
    files = {'stages.json':work/'stages.json'}
    inventory = load(files['stages.json'])
    for seed in ('281115','321492'):
        original(work/seed,inventory[seed])
        for name in ('replay.json','timeline.json','terminal.json','terminal.png','water.json','terrain.json'):
            files[seed+'-'+name] = work/seed/name
        if not baseline:
            folder = work/'paired'/seed
            corrected(folder)
            for name in ('trial.json','fresh.json','comparison.png'):
                files[seed+'-'+name] = folder/name
    print('verified',len(files),'files',sum(v.stat().st_size for v in files.values()),'bytes')
    assert all(v.stat().st_size<185000 for v in files.values())
    if dest is not None:
        if dest.exists():
            raise FileExistsError(dest)
        dest.mkdir()
        for name,file in files.items():
            shutil.copyfile(file,dest/name)
            assert digest(file)==digest(dest/name)
        manifest = ''.join(f'{digest(files[name])}  {name}\n' for name in sorted(files))
        (dest/'SHA256SUMS').write_text(manifest)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('--dest',type=Path)
    p.add_argument('--baseline',action='store_true')
    main(**vars(p.parse_args()))

