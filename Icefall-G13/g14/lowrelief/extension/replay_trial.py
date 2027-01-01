"""Restore exact L1d summaries and the model controls before reweighting all observations."""
from argparse import ArgumentParser
from pathlib import Path
import contrast as q
import accounting
import audit
import replay
import records
import survey as s

# Set only from the review publication.
HISTORY='33066de13ab1fc6eedf922b51d23ca40ed60fc23'
MISSING=set()
REPORTED={
    'triple-281115': [865, '59a3c4c3af2fca58'],
    'triple-321492': [865, '6ec8d063a50c9a7d'],
    'triple02-281115': [865, '0640b1d1ff5364de'],
    'triple02-321492': [865, 'f4f933ed2e647655'],
    'triple05-281115': [865, '668f9c32b085ad5e'],
    'triple05-321492': [865, '42fceaf34ed0b72b'],
    'triplehalf-281115': [1730, 'ba5748a2369cb026'],
    'triplehalf-321492': [1730, '0b682b22d47bb135'],
    'tripleround-281115': [865, '9ed64dc0950ed824'],
    'tripleround-321492': [865, '77f9d1ae54613179']
}


def source():
    s.verify(HISTORY and len(HISTORY)==40,'unpublished history')
    known={f'L1d/{arm}-{seed}.json' for seed in s.SEEDS for arm in q.ARMS}
    s.verify(MISSING.issubset(known),'bad absence label')
    return {'trials':{name:(HISTORY,records.REVIEW+name) for name in sorted(known-MISSING)}}


def main(out,figure):
    raw=out/'inputs'
    replay.restore(raw)
    records.unpack(q.HERE,raw,source(),'records.csv')
    import json
    for stem,(count,short) in REPORTED.items():
        result=json.loads((raw/'L1d'/(stem+'.json')).read_bytes())
        info=result['meta']
        s.verify(info['stage_sha256'].startswith(short) and info['step']==count,'reported provenance')
    results=out/'results'
    q.compare(raw,results)
    accounting.main(raw,results)
    replay.check(results,q.HERE,(*q.FILES,'accounting.csv'))
    audit.audit(raw,results)
    print('Numeric comparisons reproduced.')
    if figure:
        import curves
        curves.draw(results,results/'curves.png')
        replay.check(results,q.HERE,['curves.png'])
        print('Chart matched.')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path,help='new output directory')
    cli.add_argument('--figure',action='store_true')
    args=cli.parse_args()
    main(args.out,args.figure)
