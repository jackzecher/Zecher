"""Join the four independent single-call tests to the two versions of the saved histories."""
from pathlib import Path
import argparse
from audit import digest,SEEDS,write
from work_probe import read
import processes
import numpy as np
HERE=Path(__file__).resolve().parent

def history(folder,rows):
    data=[r['sheets'] for r in rows]
    def group(start,end):
        block=data[start-1:end]
        peak=max(range(start-1,end),key=lambda i:data[i]['peak_defect_m'])
        sums={k:sum(t[k] for t in block) for k in block[0] if k not in ('peak_defect_m','max_transitions')}
        return dict(first=start,last=end,sum=sums,peak_defect_step=peak+1,
                    peak_defect_m=data[peak]['peak_defect_m'],
                    max_transitions=max(t['max_transitions'] for t in block),
                    steps_over_1e8th_m=sum(t['defects_over_1e8th_m']>0 for t in block),
                    steps_across=sum(t['across']>0 for t in block))
    stops=[0]+[read(folder/f'stage{n}.json')['step'] for n in range(1,7)]
    return dict(total=group(1,len(data)),stages=[group(a+1,b) for a,b in zip(stops,stops[1:])],
                closing=data[-1])

def run(w,build,s,out):
    folder=w/'primary'/str(s)
    model=read(folder/'start.json')['model']
    if (model,w.name) not in [('I5','contact'),('I6','sheetsa')]:raise ValueError('model')
    r=processes.read(folder)
    stamp=read(build/'probe.json')
    assert stamp['python']==digest(HERE/'work_probe.py') and stamp['pivot']==digest(HERE/'pivot.py')
    assert stamp['binary']==digest(build/'probe.so') and stamp['source']==digest(build/'probe.cpp')
    if model=='I5':
        assert stamp['transform']==digest(HERE/'single_probe.py') and stamp['original']==digest(w/'c7/modified.cpp')
    else:assert stamp['original']==digest(w/'c7/sheets.cpp')
    assert r[0]['step']==1 and len(r)==865
    data=[]
    for n,step in enumerate([333,483,683,763,814],1):
        row=read(build/f'{w.name}{s}-{n}.json')
        assert [row['seed'],row['checkpoint'],row['step'],row['model']]==[s,n,step,model]
        assert row['prior_bed']==read(folder/f'stage{n}.json')['bed_sha256']
        base=row['trials']['original']
        assert base['unchanged']
        assert len(base['changed'])==min(12,row['original_status']+1)
        if model=='I6':assert base['work']==r[step-1]['sheets']
        for name,t in row['trials'].items():
            err=t['work']['peak_defect_m']
            assert np.isclose(t['worst']['equivalent_m'],err,rtol=1.e-9,atol=1.e-9)
            assert t['converged']==(t['changed'][-1]==0)
            if t['material_check']:
                assert t['converged'] and err<=1.e-8 and not t['work']['different_segment']
                assert t['wrong_rock']==t['wrong_loose']==t['wrong_sheet']==0
                assert t['minimum_sed_m']>=0
        data.append(row)
    summary=dict(probe=stamp,observer=digest(Path(__file__)),model=model,seed=s,steps=digest(folder/'steps.jsonl'),
                 final=read(folder/'stage6.json')['files']['stage6.npz'],data=data)
    if model=='I6':summary['recorded']=history(folder,r)
    write(out,summary)
    print(model,s,[(key,sum(row['trials'][key]['material_check'] for row in data)) for key in data[0]['trials']])
    if model=='I6':print(summary['recorded']['total'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('build',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
