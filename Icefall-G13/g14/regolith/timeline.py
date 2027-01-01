"""Reduce native R1 observer output. Distinguish event counts and terminal stocks."""
import argparse
import json
from pathlib import Path
import numpy as np
from audit import sha

SOURCES = ('initial','river','meltout','lateral','chutes','slips','production','creep',
           'slides','repose','coast','mouths','drift','dunes','spread','end')
EPISODES = (-22000,-16000,-10000,-6000,-400,0)


def history(folder):
    ref = json.loads((folder/'replay.json').read_text())
    rows = json.loads((folder/'depth.json').read_text())
    periods = np.array([t for t,op,x in rows])
    ops = np.array([op for t,op,x in rows])
    assert set(ops)==set(SOURCES)
    assert rows[0][:2]==[-22000,'initial'] and rows[-1][:2]==[0,'end']
    years = sorted(set(periods))
    assert len(years)==53 and all(year in years for year in EPISODES)
    assert all([op for t,op,x in rows if t==year]==(
        list(SOURCES[1:]) if year>=-8400 else [op for op in SOURCES[1:] if op!='dunes'])
        for year in years[1:])
    assert all(len(c)==9 for t,op,x in rows for c in x.values())
    book = dict(records_sha256=sha(folder/'depth.json'), n_records=len(rows), terminal_years=years,
                groups={}, stages=list(SOURCES))
    for k,n in ref['counts'].items():
        mat = np.asarray([x[k] for t,op,x in rows])
        delta = np.diff(mat[:,:5],axis=0,prepend=mat[:1,:5])
        if k in ('barer','vegetated','barer_end','vegetated_end'):
            subset = {year:mat[np.flatnonzero(periods==year)[-1]].tolist()[:5] for year in EPISODES}
        else:
            subset = {}
        np.testing.assert_allclose(mat[-1,:5]-mat[0,:5],delta.sum(0),atol=1.e-10)
        result = dict(samples=n,checkpoints=subset,initial=mat[0,:5].tolist(),by_process={},last_step={})
        for name,index in (('thin',2),('thick',3),('zero',4)):
            d = ref['trace']['last'][k][name]
            assert mat[-1,index]==sum(d['by_stage'].values())==sum(d['by_end_year'].values())
        for op in SOURCES[1:]:
            take = ops==op
            change = np.concatenate((delta[take].sum(0),mat[take,5:].sum(0)))
            if change.any():
                result['by_process'][op] = change.tolist()
            row = mat[take][-1]
            if op in ('river','slips','production','creep','slides','repose','dunes','spread','end'):
                result['last_step'][op] = row.tolist()
        book['groups'][k] = result
    book['columns'] = ref['trace']['column_order']
    book['by_process_units'] = (
        'Sum over time of changes in first five entries. Sum of event counts for last four.')
    return book


def main(work,seed):
    folder = work/str(seed)
    data = history(folder)
    (folder/'timeline.json').write_text(json.dumps(data,allow_nan=False,indent=1,default=int)+'\n')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=(281115,321492))
    main(**vars(p.parse_args()))

