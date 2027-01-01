"""Original tests with moving, disconnected wet fragments."""
from argparse import ArgumentParser
from pathlib import Path
import resource
from build import *
import controls
import shore


def report(name,records,evidence):
    table(evidence/name,records)
    failures=[t for t in records if t.get('status','integrated')!='integrated']
    print(name,len(records),len(failures),'failures',failures[:1],'peak KiB',
          resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


def run(evidence,work):
    trial=Front(work)
    origin={k:signature(BASE/k) for k in ('state.hpp','step.cpp','flux.hpp','energy.inc','energy.py',
             'extended.py','bridge.inc','model.py','measure.py','controls.py','shore.py')}
    info=dict(build=trial.build,generated=trial.sources,base=origin,
              sources={k:signature(HERE/k) for k in ('build.py','plane.hpp','support.hpp','suite.py','PLAN.md')})
    closed=controls.still(trial)
    report('closed.csv',closed,evidence)
    finished=[v for v in closed if v['status']=='integrated']
    stationary=[v for v in finished if v['rest']]
    without_wall=[v for v in stationary if v['key'] not in ('wall','drowned')]
    modes=dict(vertex=finished,impulse=finished,physical=stationary,physical_impulse=without_wall)
    floor={k:max(v[k+'_max'] for v in tests) for k,tests in modes.items()}
    info.update(floor=floor,all_still_impulse=max(v['physical_impulse_max'] for v in stationary),
                rotations=controls.rotate(trial))
    flat=grid(8,4,8.,4.)
    r=trial.run(flat,[.01],initial(flat,.25,1.),n=0.)
    inner=(flat.x[:,0]>0.)&(flat.x[:,0]<8.)&(flat.x[:,1]>0.)&(flat.x[:,1]<4.)
    info.update(translation=abs(r.node[0,inner,:3]-np.array([.25,1.,0.])).max())
    emit(evidence/'controls.json',info)
    print(info['floor'],flush=True)
    report('triangles.csv',controls.triangles(trial),evidence)
    report('gate.csv.gz',controls.gates(trial,floor),evidence)
    report('shore-static.csv',shore.one(trial),evidence)
    full=shore.reservoir(trial,floor)
    report('shore-gate.csv.gz',full,evidence)
    first=Front(work,True)
    single=shore.reservoir(first,floor)
    idx=0
    for a,b in zip(full,single,strict=True):
        if b['status']!='integrated':
            continue
        if a.get('Steps',a.get('steps'))==1.:
            for k,v in a.items():
                if k!='status':
                    np.testing.assert_equal(float(v),float(b[k]))
        b.update(accepted=first.clock[idx])
        idx+=1
    report('shore-first.csv.gz',single,evidence)
    info.update(first=first.build)
    emit(evidence/'controls.json',info)
    report('sheet.csv.gz',controls.sheet(trial,floor),evidence)
    report('dam.csv.gz',controls.dam(trial,floor),evidence)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    p.add_argument('--work',type=Path,default=WORK)
    args=p.parse_args()
    run(args.evidence,args.work)
