"""Restartable T6 and T8 histories. Capture actual boundary stock and ice."""
import json,sys
from pathlib import Path
import numpy as np
from trace import history
from restart import restore
from record import lines
from archive import digest


def save(s,folder):
    fields = {'field_'+k:v for k,v in s.f.items()}
    fields.update({'attr_'+k:v for k,v in vars(s).items()
                   if isinstance(v,(np.ndarray,int,float))})
    fields.update({'tensor_'+str(n):v for n,v in enumerate(s.T)})
    fields.update({'last_'+k:v for k,v in s.last.items()})
    assert 'attr_boundary_stock' in fields
    f = folder/f'after{s.step}.npz'
    temp = f.with_suffix('.part')
    with temp.open('xb') as file:
        np.savez_compressed(file,**fields)
    assert not f.exists()
    temp.rename(f)


def load(s,source):
    prior = restore(np,s,source)
    assert prior.t==-11.e6+25000.*prior.step and prior.seed==s.seed
    with np.load(source,allow_pickle=False) as data:
        prior.last = {k[5:]:data[k] for k in data.files if k.startswith('last_')}
    assert prior.last and prior.f['bed'].shape==(s.mesh.N,)
    assert prior.boundary_stock.min()>=0.
    s.__dict__.update(vars(prior))


def compute(dest,seed,tag,n,stop,startfile=None):
    first = 0
    if startfile is not None:
        with np.load(startfile,allow_pickle=False) as a:
            first = int(a['attr_step'])
            assert int(a['attr_seed'])==seed
    assert 0<=first<stop<=332
    runner = history.run

    def instrument(*args):
        default = history.setup

        def attach(*config):
            np_,form,path = default(*config)
            advance = form.Island.advance
            def wrapped(s,dt):
                if startfile is not None and s.step==0:
                    load(s,startfile)
                assert first<=s.step<stop
                result = advance(s,dt)
                if s.step%80==0 or s.step==stop<332:
                    save(s,dest)
                return result
            form.Island.advance = wrapped
            return np_,form,path
        history.setup = attach
        try:
            runner(*args)
        finally:
            history.setup = default

    history.run = instrument
    try:
        if tag=='bar':
            from bench6 import history as run6
            import os
            run6(dest,seed,Path(os.environ['BAR_BUILD']),1.1,n,'dated',0,stop-first)
        elif tag in ('moving','defer'):
            from history8 import history8
            history8(dest,seed,n,stop-first,tag)
        else:
            raise ValueError(tag)
    finally:
        history.run = runner
    (dest/'segment.json').write_text(json.dumps(dict(first=first,stop=stop,seed=seed,tag=tag,n=n)))


if __name__=='__main__':
    dest,seed,tag,n,stop,*rest = sys.argv[1:]
    compute(Path(dest),int(seed),tag,int(n),int(stop),*map(Path,rest))
