"""Formation-only entry point for the six frozen evaluations in PILOT.md.

Use the same Island class, plan, recorder and stage surveys as contact.run.
Keep the development entry point and the reserved regression IDs untouched.
"""
from pathlib import Path
import argparse,os,json,sys,time,shutil,tempfile,subprocess,platform
from audit import write,digest
import grow,contact,trial,coastal
from grow import np,scipy

HERE=Path(__file__).resolve().parent
LOCK=HERE/'p1/lock.json'
IDS=(67522974,987628098,479094126,443250569,926909753,339434402)
STEPS=(332,482,682,762,813,865)

def roster():
    ids=tuple(map(int,np.random.Generator(np.random.PCG64([20270102,5,1])).integers(1000000,1000000000,6)))
    if ids!=IDS or len(set(ids))!=6 or set(ids)&set(grow.SEEDS):raise ValueError('roster')
    return ids

def check(w):
    roster()
    if digest(LOCK)!='323732a294970409ed843a9729d444bd96f7c5b1a8a47f73adcae35d598d719a':
        raise ValueError('protocol lock')
    info=json.loads(LOCK.read_text())
    a=info['world']
    for folder,files in [(w,a['sources']),(w,info['receipts']),(HERE,info['identity'])]:
        for name,v in files.items():
            if digest(folder/name)!=v:raise ValueError('changed input '+name)
    if digest(Path(grow.__file__))!=a['driver']:raise ValueError('formation driver')
    contact.identify(w)
    for name,v in dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
                       compiler=subprocess.getoutput('g++ --version').splitlines()[0]).items():
        if a[name]!=v:raise ValueError('environment changed '+name)
    for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','NUMBA_NUM_THREADS'):
        if os.environ.get(name)!='1':raise ValueError(name)
    return a

def prepare(w,dest):
    check(w)
    dest.mkdir(parents=True,exist_ok=False)
    for k in ('build','c7'):
        shutil.copytree(w/k,dest/k)
    for k in ('contact.json','receipt.json','treatment.json'):
        shutil.copyfile(w/k,dest/k)
    check(dest)
    write(dest/'draws.json',dict(seeds=roster(),protocol=digest(LOCK),driver=digest(Path(__file__))))

def run(w,seed):
    w=w.resolve()
    ref=check(w)
    record=json.loads((w/'draws.json').read_text())
    if (tuple(record['seeds'])!=roster() or record['protocol']!=digest(LOCK) or
        record['driver']!=digest(Path(__file__)) or seed not in roster()):raise ValueError('draw lock')
    out=w/'primary'/str(seed)
    out.mkdir(parents=True,exist_ok=False)
    write(out/'start.json',dict(ref,seed=seed,platform=platform.platform(),draw=record))
    coastal.Observer.mobile=True
    coastal.Observer.mode='hydraulic'
    trial.Recorder=coastal.Observer
    cls,plan=grow.engine(w)
    if json.loads(json.dumps(plan))!=ref['plan']:raise ValueError('stages')
    island=cls(seed,out)
    trial.attach(island)
    if island.level!=1:raise ValueError('climate')
    for n,target in enumerate(STEPS,1):
        start=time.monotonic()
        island.run(plan[n-1])
        with tempfile.TemporaryDirectory(dir=out,prefix='survey-') as folder:
            # All original closing surveys are necessary. Only the output
            # destination changes, keeping intermediate arrays transient.
            island.out=Path(folder)
            try:
                meta=island.checkpoint(n)
                if meta['step']!=target:raise ValueError('step sequence')
                if n==6:
                    for key in ('stage6.npz','littoral.csv'):
                        os.link(island.out/key,out/key)
                meta.update(stage=n,elapsed_s=time.monotonic()-start)
                write(out/f'stage{n}.json',meta)
            finally:
                island.out=out
        print('DRAW',seed,n,meta['step'],meta['bed_sha256'],round(meta['elapsed_s'],3),flush=True)
    final=out/'stage6.npz'
    if meta['files'][final.name]!=digest(final) or meta['time']!=0. or meta['pitch']!=20.:
        raise ValueError('final state')
    log=out/'steps.jsonl'
    if [json.loads(row)['step'] for row in log.read_text().splitlines()]!=list(range(1,866)):
        raise ValueError('trace')
    write(out/'finished.json',dict(seed=seed,start=digest(out/'start.json'),trace=digest(log),
        state=digest(final),stages={i:digest(out/f'stage{i}.json') for i in range(1,7)}))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    a=p.add_subparsers(dest='cmd',required=True)
    for name in ('prepare','run','check'):
        q=a.add_parser(name)
        q.add_argument('w',type=Path)
        if name=='run':q.add_argument('seed',type=int,choices=IDS)
        if name=='prepare':q.add_argument('dest',type=Path)
    args=vars(p.parse_args())
    {'prepare':prepare,'run':run,'check':check}[args.pop('cmd')](**args)
    print('verified',roster(),flush=True)
