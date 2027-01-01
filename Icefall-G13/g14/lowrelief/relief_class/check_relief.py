"""Reproduce the high-relief supplement from aggregate reports, without a network or simulator."""
from argparse import ArgumentParser
from pathlib import Path

import envelope
import footprint
import gridtest
import high as h
import match_high as m
import regroup
import stress

STORED=h.HERE/'evidence'


def run(raw,out,figure=False,fabric=None):
    out.mkdir(exist_ok=True,parents=True)
    published=h.inventory(h.HERE/'hills.json')
    grid=gridtest.inventory(raw/'gridtest.json')
    if fabric:
        gridtest.generate(fabric,raw/'verify')
        m.replay.check(raw/'verify',raw,['gridtest.json'])
        print('Local support grids matched.')
    usable,lines=m.inputs(raw,published)
    m.c.write(out/'coverage.csv',lines)
    footprint.main(out,published,usable,grid)
    m.main(raw,out,usable)
    regroup.main(raw,out,usable)
    stress.main(raw,out,usable)
    if figure:
        from height_chart import chart
        chart(out,out/'height.png')


def main(root,figure=False,fabric=None):
    raw=root/'inputs'
    out=root/'derived'
    m.restore(raw,STORED)
    run(raw,out,figure,fabric)
    check={p.name for p in STORED.glob('*.csv')}-{m.MANIFEST}
    files={p.name for p in out.glob('*.csv')}
    h.s.verify(files==check,'changed table inventory')
    if figure:
        check.add('height.png')
    m.replay.check(out,STORED,check)
    print(len(files),'tables matched.','Figure matched.' if figure else 'Figure not requested.')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path,help='new scratch path')
    cli.add_argument('--fabric',type=Path,help='optional g14-fabric support archive directory')
    cli.add_argument('--figure',action='store_true',help='also check the exact PNG bytes')
    args=cli.parse_args()
    main(args.work,args.figure,args.fabric)
