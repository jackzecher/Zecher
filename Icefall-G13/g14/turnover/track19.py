"""Passive process trace of the largest recurrent exposed link on each seed."""
import sys,json
import numpy as np
from pathlib import Path
from account13 import Account,NAMES
from midpoint19 import Coupled,Chronology,history,BUILD,REF,Grade,restore,read,HERE,SEEDS,MODES
from pulses5 import frozen


def run(work,tmp,seed):
    assert seed in SEEDS
    _,form,_ = history.setup(BUILD,REF,0)
    tmp.mkdir(exist_ok=False,parents=True)
    master = form.Island(seed,tmp,log=False)
    master.pitch = 120.
    master.start(120.,-11.e6)
    folder = work/f't{seed}_0'
    with np.load(folder/'stages150.npz') as f:
        ref = Grade(f)
    cohort = read(HERE/'sampling',f'links{seed}')
    a,b,q,expected = cohort['links'][0]
    assert a<b and np.sum((ref.i==a)&(ref.j==b)&(ref.q==q))==1
    selection, = [c for c in read(HERE/'sampling',f'middle{seed}') if c['k']==150]
    results = []
    for j,n in enumerate((8,16)):
        ctrl, = [r for r in read(HERE/'chronicles',MODES[n]+str(seed))
                 if r['step']==150 and r['clock']=='dated']
        for mode,row in enumerate((ctrl,selection['rows'][j])):
            s = restore(np,master,folder/'pre150.npz')
            model = Coupled(form) if mode else Chronology(form)
            model.phase,model.samples = .5,[]
            acc = Account(s,[dict(id=a),dict(id=b)])
            stock = np.zeros(s.mesh.N)
            route = []
            for r in row['records']:
                stock,step = acc.step(model,n,ref,stock)
                assert step=={k:v for k,v in r.items() if k!='rain_change'}
                x = s.last
                route.append([int(x['rec'][a]),float(x['sea']),int(x['ocean'][a]),int(x['ocean'][b])])
            assert acc.log[-1]['bed']==row['sha256']
            assert s.f['bed'][b]-s.f['bed'][a]==expected[2*j+mode]
            assert len(acc.log)==n
            results.append(dict(turns=n,phase=mode,initial=acc.b0[[a,b]].tolist(),steps=acc.log,route=route))
    return dict(seed=seed,edge=[a,b],records=results)


def audit(data):
    seed = data['seed']
    a,b = data['edge']
    links = read(HERE/'sampling',f'links{seed}')
    assert [a,b]==links['links'][0][:2]
    states = links['states']
    assert len(data['records'])==4
    for i,r in enumerate(data['records']):
        n = r['turns']
        assert n==8*(1+i//2) and r['phase']==i%2
        assert len(r['steps'])==len(r['route'])==n
        assert r['steps'][-1]['bed']==states[i][0]
        x,y = r['initial']
        transitions = []
        for u,(step,route) in enumerate(zip(r['steps'],r['route']),1):
            assert max(step['error_m'],step['rock_error_m'])<1.e-8
            for name,(v,w) in zip(NAMES,step['sites'],strict=True):
                if v<w-.08 and not x<y-.08:
                    transitions.append((u,name,round(y-x,4),round(w-v,4),route[0]==b,route[2:]))
                x,y = v,w
        assert x<y-.08 and transitions
        assert y-x==links['links'][0][3][i]
        print(seed,n,i%2,'initial',round(r['initial'][1]-r['initial'][0],4),
              'first, last, final',transitions[0],transitions[-1],round(y-x,4),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    path,*args = sys.argv[1:]
    dest = Path(path)
    if args:
        seed = int(args[2])
        data = run(Path(args[0]),Path(args[1]),seed)
        audit(data)
        frozen(dest,f'edge{seed}',data)
        assert read(dest,f'edge{seed}')==data
    else:
        for seed in SEEDS:
            audit(read(dest,f'edge{seed}'))
