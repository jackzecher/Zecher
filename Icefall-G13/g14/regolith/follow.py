"""One integrated water-only control from each original stage 5 archive."""
import replay  # resource ceilings before NumPy and SciPy
from audit import Trace, content, sha, cohort, used, BASE
from pathlib import Path
import argparse
import json
import sys
import time
import numpy as np


def transform(text):
    """Retain identical observed equations. Save shadow coefficients at t=0."""
    import prepare
    sys.path.insert(0,str(BASE/'numerics'))
    import pond_stage
    s = pond_stage.refreshed_source(text)
    # This is the reviewed source. Only the observer additions below are new.
    s = prepare.alter(s)
    one = prepare.one
    old = pond_stage._OLD.strip().split('; mob=',1)[1]
    # The old predicate depends only on earlier w and mode and on current bed.
    condition = pond_stage._OLD.strip().split('; mob=',1)[0]
    before = '        grounded=(ocean==0)&(H>0)'
    shadow = ('        if t1==0:\n'
              '            '+condition+'\n'
              '            prior='+old+'\n')
    s = one(s,before,shadow+before)
    swash, = [x for x in s.splitlines() if x.strip().startswith('nbo=np.zeros(')]
    first,last = swash.split('; mob=',1)
    assert last.endswith(',mob)')
    s = one(s,swash,swash+'\n        if t1==0: prior='+last[:-5]+',prior)')
    hook, = [x for x in s.splitlines() if "s.audit.input('spread'" in x]
    assert hook.endswith(')')
    hook2 = hook[:-1]+',prior=prior,grounded=grounded,ice=H,marine=ocean,old_head=w,head=head)'
    s = one(s,hook,hook2+'\n            if t1==0: del prior\n            del head')
    compile(s,'form.py','exec')
    return s


def prepare_trial(work):
    """Fresh scratch build. Demand the same raw C++ sources as the R1 witness."""
    import prepare
    scratch = work/'paired'
    prepare.generate(scratch,prepare.DEFAULT)
    engine = scratch/'engine'
    src = engine/'form.py'
    for key in ('world.py','land.cpp','project.cpp','spread_pc.hpp','watershed.hpp'):
        assert sha(engine/key)==sha(work/'build/engine'/key),key
    raw = sha(src)
    changed = transform(src.read_text())
    src.write_text(changed)
    record = dict(parent=raw,script=sha(Path(__file__)),code={f.name:sha(f) for f in
        engine.iterdir() if f.suffix in ('.so','.py','.hpp','.cpp')})
    (scratch/'code.json').write_text(json.dumps(record,indent=1)+'\n')


class Shadow(Trace):
    def input(self,op,f,**extras):
        self.memory(op)
        self.record[op] = dict(in_bed=content(f['bed']),in_stock=content(f['sed']))
        if op=='spread':
            file = self.path/'shadow.npz'
            np.savez_compressed(file,bed=f['bed'],sed=f['sed'],**extras)
            self.record[op]['input_sha256'] = sha(file)


def trial(release,succession,work,seed,transfer):
    t0,c0 = time.monotonic(),time.process_time()
    src = release/str(seed)
    baseline = json.loads((work/str(seed)/'replay.json').read_text())
    root = work/'paired'
    bundle = json.loads((root/'code.json').read_text())
    assert bundle['script']==sha(Path(__file__))
    for k,d in bundle['code'].items():
        assert sha(root/'engine'/k)==d
    sys.path.insert(0,str(root.resolve()/'engine'))
    import form
    path = root/str(seed)
    path.mkdir(exist_ok=True)
    if (path/'trial.json').exists():
        raise FileExistsError('completed trial')
    if transfer:
        replay.project(form,seed,src,path)
        return
    ids,groups,book = cohort(release,succession,seed)
    assert baseline['equal'] and baseline['stage5_sha256']==sha(src/'stage5.npz')
    assert all(not row['unequal'] for row in baseline['advances'])
    for k,v in book.items():
        assert baseline[k]==v
    obj,ledger = replay.setup(form,seed,src,path)
    obj.audit = Shadow(path,ids,groups)
    print(seed,'loaded',used(),flush=True)
    for index,row in enumerate(ledger):
        while int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])<1700000:
            time.sleep(30)
        replay.tidy()
        data = np.asarray(obj.advance(row[2]))
        assert np.isfinite(data).all() and np.all(data[:3]==row[:3]) and obj.f['sed'].min()>=0.
        print(seed,index+1,int(obj.t),'relative solid error',float(data[6]),
              'elapsed',round(time.monotonic()-t0,2),used(),flush=True)
        if index==1:
            (path/'transfer.npz').unlink()
    obj.audit.unpack(obj)
    obj.f['wtdepth'] = np.zeros(obj.mesh.N)
    obj.hydro()
    state = path/'routing.npz'
    fields = ('mode','Q','rec','run','ocean','H')
    np.savez_compressed(state,**{key:obj.last[key] for key in fields})
    book.update(seed=seed,stage5_sha256=baseline['stage5_sha256'],build=bundle,
                source_sha256={k:sha(Path(__file__).parent/k) for k in
                    ('follow.py','audit.py','prepare.py','replay.py')},
                routing_sha256=sha(state),trace=obj.audit.save(),
                final_sed=content(obj.f['sed']),final_bed=content(obj.f['bed']),
                wall_s=float(time.monotonic()-t0),cpu_s=float(time.process_time()-c0),
                peak=used(),ledger=np.asarray(obj.led).tolist())
    (path/'trial.json').write_text(json.dumps(book,allow_nan=False,indent=1)+'\n')
    print(seed,'final',book['wall_s'],book['peak'],flush=True)


if __name__=='__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('release',type=Path)
    a.add_argument('succession',type=Path)
    a.add_argument('work',type=Path)
    a.add_argument('seed',type=int,choices=(281115,321492))
    a.add_argument('--prepare',action='store_true')
    a.add_argument('--transfer',action='store_true')
    x = vars(a.parse_args())
    if x.pop('prepare'):
        prepare_trial(x['work'])
    else:
        trial(**x)

