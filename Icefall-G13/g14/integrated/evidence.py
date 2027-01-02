"""Collect numbers with their identities, before any prose summary."""
import json,argparse
from pathlib import Path
import numpy as np
from audit import write,SEEDS,digest

def read(f):
    return json.loads(f.read_text())

def packet(w,seed,output):
    output.mkdir(exist_ok=True,parents=True)
    s=str(seed)
    root=w/'primary'/s
    audits=w/'audits'/s
    meta=[read(root/f'stage{k}.json') for k in range(1,7)]
    files=[read(audits/f'audit{k}.json') for k in range(1,7)]
    budgets=[read(audits/'water'/f'water{k}.json') for k in range(1,7)]
    check=read(audits/'screens.json')
    ident=meta[-1]['files']['stage6.npz']
    assert check['file_sha256']==ident
    for m,a,b in zip(meta,files,budgets):
        assert m['bed_sha256']==a['bed_sha256']==b['bed_sha256']
        assert a['stage']==b['stage']==m['stage']
        assert a['local_annual']==b['closing']['balance']
        assert a['ocean_mismatches']==0
    registered=audits/'verified/sites.json'
    sites=read(registered if registered.exists() else audits/'sites.json')
    if registered.exists():
        initial=read(audits/'sites.json')
        for group in ('area','stratified','worst'):assert sites[group]==initial[group]
    assert len(sites['area'])==len(sites['stratified'])==12
    assert max(z['offset_m'] for z in sites['prior'])<=60
    assert sites['bed_sha256']==meta[-1]['bed_sha256']
    for row in files:
        path=row['highest_outlet']
        if path:assert len(path.pop('ids'))==path['vertices']
    raw=read(root/'start.json')
    base=dict(seed=seed,model=raw['model'],sources=raw['sources'],python=raw['python'],numpy=raw['numpy'],
              scipy=raw['scipy'],compiler=raw['compiler'],plan=raw['plan'],driver=raw['driver'],
              stages=meta,surveys=files,water=budgets)
    for k in ('table60','grid20','mixed','screens','macro_passes','stricter_mask','ledgers',
              'clipping','reference_files','dates_above_proposed_solid_limit','remesh_dv_m3','flow'):
        base[k]=check[k]
    if 'outlets' in base['flow']:base['flow'].pop('outlets')
    base['tenfold_rejected']=budgets[-1]['tenfold_rejected']
    assert base['tenfold_rejected']
    if (audits/'cover.json').exists():
        cover=read(audits/'cover.json')
        assert cover['input_sha256']==ident
        base['cover']=cover
    if (w/'supply'/f'{s}.json').exists():
        water=read(w/'supply'/f'{s}.json')
        assert water['input_sha256']==ident
        base['mobile']=water['new']
        base['trial_history']={p.name+'/'+name.name:read(name)
                              for p in (w/'supply',w/'limited')
                              for name in sorted(p.glob(s+'-trial*.json'))}
        # An original 5,000-sweep run may have exited before emitting any JSON.
        log=w/'log'/f'supply{s}.txt'
        if log.exists():
            last=log.read_text().splitlines()[-1]
            if last.startswith('ArithmeticError: Groundwater trial failed'):
                base['original_exit']=last
    if (w/'maps'/s/'map.json').exists():
        view=read(w/'maps'/s/'map.json')
        assert view['sites']==sites and view['id']==ident
        base['map']={k:view[k] for k in ('bed','n','faces','area_main_km2','q_main','outlet',
                                         'annual_outlet','compressed_sha256')}
    write(output/f'{s}.json',base)
    write(output/f'{s}-sites.json',sites)
    print(s,base['macro_passes'],base['model'],digest(output/f'{s}.json'))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('work',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    for seed in SEEDS:packet(a.work,seed,a.output)
