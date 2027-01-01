"""Verify local and archived observations, then regenerate the published lowland tables offline."""
from argparse import ArgumentParser
from pathlib import Path

import compare as c
import island_match as im
import limits
import observe
import records as r
import survey as s


def models(raw,seed,cohort):
    seen=set()
    for group in cohort:
        for arm,folder,steps in group:
            path=raw/folder/f'{arm}-{seed}.json'
            d=c.read(path,arm,seed)
            meta=d['meta']
            s.verify(meta['observer_sha256']==s.digest(observe.ROOT/'validation/measure.py'),
                     f'wrong projected surface reader {path}')
            s.verify(meta['step']==steps and len(meta['stage_sha256'])==64, f'wrong stage {path}')
            s.verify(d['surface_sha256'] not in seen,f'repeated surface {path}')
            seen.add(d['surface_sha256'])


def check(target,expected,tag):
    differences=[name for name in tag if (expected/name).read_bytes()!=(target/name).read_bytes()]
    s.verify(not differences,'differences '+', '.join(sorted(differences)))


def restore(raw):
    r.unpack(r.LAB,raw,r.sources(),'records.csv')
    observe.validate(raw)
    for seed in s.SEEDS:
        models(raw,seed,[[(k,'',865) for k in observe.LAB],[(k,'L1',865) for k in r.TRIAL]])


def main(out,pictures=False,fabric=None):
    raw=out/'inputs'
    restore(raw)
    target=out/'tables'
    c.main(raw,target,raw/'L1')
    limits.main(raw,target,raw/'L1')
    im.main(raw,raw/'L1',raw/'L1c',raw/'real-islands.json',target)
    files={p.name for p in target.glob('*.csv')}
    expected={p.name for p in r.LAB.glob('*.csv')}-{'records.csv','sites.csv'}
    s.verify(files==expected,'file list changed')
    check(target,r.LAB,files)
    print('All',len(files),'numerical tables matched the archive.')
    if pictures:
        import chart
        chart.chart(target,target/'distance.png')
        check(target,r.LAB,['distance.png'])
        print('Comparison chart matched.')
    if fabric:
        import views
        views.main(raw,fabric,target)
        check(target,r.LAB,['sites.csv',*(f'{k}.png' for k in s.SEEDS)])
        print('Sites, slope maps and relief images matched.')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path,help='new scratch directory')
    cli.add_argument('--chart',action='store_true')
    cli.add_argument('--fabric',type=Path,help='optional support.npz directory root')
    args=cli.parse_args()
    main(args.out,args.chart,args.fabric)
