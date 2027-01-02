"""Verify the passive-delivery results against three separate earlier records."""
import sys
import numpy as np
from pathlib import Path
from record import lines,read,SEEDS
from pulses5 import frozen
from outlets10 import DATES,GRID


def verify(rows,seed):
    base = Path(__file__).resolve().parent
    t1 = read(base/'evidence',f't{seed}_0')['rows']
    t5 = read(base/'clock',f'T5{seed}')
    t9 = read(base/'chronicles',f'middle{seed}')
    assert [r['step'] for r in rows]==list(DATES)
    net,packet = 0.,0.
    for r in rows:
        k = r['step']
        assert r['seed']==seed and (r['ice']>0)==(k==332)
        x, = [a for a in t5 if a['step']==k and a['clock']=='dated' and a['turns']==1]
        y, = [a for a in t9 if a['step']==k and a['clock']=='dated']
        z = t1[k-1]
        assert z['step']==k and z['sea']==r['end']
        assert (r['heights'][-1]==r['end'])==(k!=332)
        total = np.array(r['total'])
        assert r['unassigned_m3']==0. and total.min()>0.
        np.testing.assert_allclose(total,[x['water_in_m3'],x['input_m3']],rtol=1.e-11)
        assert np.max(r['error']/total)<1.e-10
        for name in ('t1','t9'):
            t = r[name]
            assert t['all']['flow']==z['flow']==y['final']['flow']
            assert t['all']['links']==z['links']
            assert t['bad']['flow']<=t['flat']['flow']<=t['all']['flow']
            for g in t.values():
                assert 0.<=g['mean']<=g['some']+1.e-5
                assert np.isclose(g['some']+g['dry'],g['flow'],rtol=1.e-12)
        for kind,field,ref in (('t1','flat',z['processes']['spread_pc']['bad'][0]),
                               ('t1','bad',z['processes']['spread_pc']['bad'][1]),
                               ('t9','bad',y['final']['bad'])):
            a = r[kind][field]
            assert [a['links'],a['flow']]==ref
        for key in ('extended','deep'):
            a = r[key]
            assert 'failure' not in a and a['inversions']==0
            assert np.all(a['direct']<=total)
            net = max(net,float(np.max(np.abs(a['residual'])/total)))
            assert [(s['scheme'],s['n']) for s in a['samples']]==[
                    (scheme,n) for scheme in ('right','mid') for n in GRID]
            for s in a['samples']:
                assert min(s['error'])>=0 and max(s['error'])<=1.+1.e-10
                net = max(net,float(np.max(np.abs(s['net'])/total)))
                if s['n'] in (1,8):
                    packet = max(packet,max(s['independent']))
        np.testing.assert_allclose(r['terminal_error'],r['extended']['samples'][0]['error'],
                                   rtol=1.e-10)
    assert max(net,packet)<1.e-10
    print(seed,'flood checks',sum(r['flood_checks'] for r in rows),
          'relative mass residual',net,'packet distance',packet)


def summary(rows):
    masses = np.array([a['total'] for a in rows])
    def pooled(shares):
        return np.round(100.*np.sum(masses*shares,axis=0)/masses.sum(axis=0),6)
    print('km³',masses.sum(axis=0)/1.e9,'direct',
          pooled([a['extended']['direct'] for a in rows]/masses),
          'network',pooled([a['paths'] for a in rows]))
    for kind in ('t1','t9'):
        for group in ('all','flat','bad'):
            vals = [r[kind][group] for r in rows]
            print(kind,group,'flow, touched %, time %',
                  sum(a['flow'] for a in vals),
                  *[round(100.*sum(a[q] for a in vals)/sum(a['flow'] for a in vals),5)
                    for q in ('some','mean')])
    for idx in range(2*len(GRID)):
        s = [r['extended']['samples'][idx] for r in rows]
        print(s[0]['scheme'],s[0]['n'],pooled([t['error'] for t in s]))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('require assertions')
    path = Path(sys.argv[1])
    path.mkdir(exist_ok=True,parents=True)
    for seed in SEEDS:
        name = f'gate{seed}'
        if len(sys.argv)==3:
            records = lines(Path(sys.argv[2])/(name+'.log'))
            verify(records,seed)
            frozen(path,name,records)
        records = read(path,name)
        verify(records,seed)
        summary(records[:-1])
        print('2.7 Ma')
        summary(records[-1:])
