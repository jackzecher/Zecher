"""Check the paired event and the exact first moment of its interior correction."""
from argparse import ArgumentParser
from pathlib import Path
import review


def run():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    packet=review.data('spot.json')
    review.signatures(review.HERE,packet['sources'])
    review.signatures(review.ROOT,packet['outputs'])
    assert review.digest(review.ROOT/'manifest.json')==packet['manifest']
    original=review.data('controls.json')
    assert packet['original']==original['build']
    for name in ('wet.hpp','state.hpp','flux.hpp'):
        assert packet['generated'][name]==original['generated'][name]
    records={t['key']:t for t in review.data('manifest.json')['records']}
    peaks=sorted(review.read('steps-*.csv.gz'),key=lambda a:-a['peak_Measured'])
    states=review.read('spot.csv.gz')
    limits=review.read('limit.csv.gz')
    assert len(states)==len(limits)==14
    for sample,peak in zip(packet['records'],peaks[:2],strict=True):
        key=sample['key']
        assert key==peak['key']
        assert sample['snapshot']==records[key]['snapshot'] and sample['work']==records[key]['work']
        assert sample['triangle']==peak['peak_TriangleIndex']==50 and sample['full']==[0]
        q=[v for v in states if v['key']==key]
        assert [r['relative'] for r in q]==list(range(-3,4))
        assert max(abs(t[k]) for t in q for k in ['check_area','check_volume','check_work'])<1.e-11
        t=q[3]
        assert sample['at']==t['at']==peak['peak_At'] and t['step']==sample['step']
        assert t['domain']==peak['peak_Measured']
        review.close(t['local'],t['largest'])
        review.close(t['potential']-q[2]['potential'],t['local']+t['linear'])
        assert q[2]['f0']<t['f0']==t['f1']==t['f2']==t['f4']==1.
        rows=[r for r in limits if r['key']==key]
        assert [v['gap'] for v in rows]==[.01,1.e-4,1.e-6,1.e-8,1.e-10,1.e-12,0.]
        for v in rows:
            review.close(v['volume'],t['storage'])
            review.close(v['width_fraction'],1.)
            review.close(v['work']+v['difference'],t['potential'])
            assert max(abs(v[k]) for k in ['error_area','error_volume','error_work'])<1.e-11
        review.close(rows[-1]['difference'],0.)
        jump=rows[-2]['difference']
        z0,z1,z2=[w[2] for w in sample['xyz']]
        u=t['f5']
        edge=z2+u*(z1-z2)
        centre=(z2+z0+edge+z1)/4.
        water=sample['area']*(1.-u)*t['h2']/6.
        first=water*(centre-edge)/4.
        assert 0.<jump-first<3.e-6 and .061<first<.06101
        print(key,'jump',jump,'bed contribution',first,'equivalent head',jump/t['storage'])


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=review.ROOT)
    review.ROOT=p.parse_args().evidence
    run()
