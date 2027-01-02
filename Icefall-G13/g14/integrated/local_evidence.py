"""Replay comparison and complete-history accounting for the I7 operator."""
from pathlib import Path
from collections import Counter
import argparse,json
from audit import digest,write,SEEDS
from work_probe import read
from local_history import verify

HERE=Path(__file__).resolve().parent

def captures(b,out):
    proof=read(b/'probe.json')
    assert digest(b/'probe.so')==proof['binary'] and digest(HERE/'local_law.py')==proof['local_law']
    rows=[]
    for seed in SEEDS:
        reference=HERE/'interfaces'/f'i6-{seed}.json'
        old=read(reference)
        assert proof['pivot_source']==old['probe']['source']
        assert proof['pivot_binary']==old['probe']['binary']
        for n in range(1,6):
            current=read(b/f'sheetsa{seed}-{n}.json')
            original=old['data'][n-1]
            assert current['seed']==seed and current['checkpoint']==n
            assert set(original)==set(current)
            for key in current:
                if key!='trials':assert current[key]==original[key],key
            for name in ['original','free12','free96']:
                assert current['trials'][name]==original['trials'][name],name
            a=original['trials']['pivot']
            z=current['trials']['pivot']
            keys=['material_check','bed_sha','export_m3','mass_error_m3','clip_m3','minimum_sed_m']
            row=dict(seed=seed,step=current['step'],reference=digest(reference),input=current['inputs'],
                previous_passes=len(a['changed']),passes=len(z['changed']),computed=z,
                agreement={name:z[name]==a[name] for name in keys})
            rows.append(row)
            print(seed,current['step'],row['previous_passes'],row['passes'],z['material_check'],all(row['agreement'].values()))
    write(out,dict(build=proof,observer=digest(Path(__file__)),rows=rows))

def history(w,s,out):
    verify(w)
    p=w/'primary'/str(s)
    start=read(p/'start.json')
    assert start['model']=='I7' and start['seed']==s and start['through']==6 and start['restart'] is None
    steps=[json.loads(x) for x in (p/'steps.jsonl').read_text().splitlines()]
    assert [x['step'] for x in steps]==list(range(1,866))
    def group(block):
        checks=[r['work_check'] for r in block]
        raw=[r['sheets'] for r in block]
        assert all(c['crossing']==m['across'] and c['over']==m['defects_over_1e8th_m']
                   for c,m in zip(checks,raw,strict=True))
        totals={k:sum(c[k] for c in checks) for k in
                ('positive','rock','crossing','wrong','over','after_ten','over_original_budget')}
        volumes={k:sum(m[k] for m in raw) for k in ('rock_m3','across_m3','past_first_m3',
                   'unresolved_basal_m3','absolute_defect_m3','different_segment')}
        worst=max(block,key=lambda r:r['work_check']['peak_m'])
        return dict(first=block[0]['step'],last=block[-1]['step'],totals=totals,volumes=volumes,
                histogram=dict(sorted(Counter(c['passes'] for c in checks).items())),
                affected_dates=sum(c['wrong']>0 or c['over']>0 for c in checks),
                worst_step=worst['step'],worst=worst['work_check'])
    bands=[]
    i=0
    for n in range(1,7):
        q=read(p/f'stage{n}.json')
        j=q['step']
        assert q['time']==steps[j-1]['time']
        bands.append(group(steps[i:j]));i=j
    assert i==865 and q['time']==0
    result=dict(seed=s,model='I7',driver=digest(HERE/'local_history.py'),observer=digest(Path(__file__)),
             build=digest(w/'local.json'),steps=digest(p/'steps.jsonl'),final=q['files']['stage6.npz'],
             total=group(steps),stages=bands)
    write(out,result)
    print('Complete',s,result['total'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='action',required=True)
    c=sub.add_parser('captures')
    c.add_argument('b',type=Path)
    c.add_argument('out',type=Path)
    h=sub.add_parser('history')
    h.add_argument('w',type=Path)
    h.add_argument('s',type=int,choices=SEEDS)
    h.add_argument('out',type=Path)
    a=vars(p.parse_args())
    {'captures':captures,'history':history}[a.pop('action')](**a)
