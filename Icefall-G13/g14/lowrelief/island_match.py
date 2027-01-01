"""Use the same overlap estimator on the seven preselected island reports."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import zlib

import numpy as np
import compare as c
import islands
import limits
import survey as s


def unpack(bits, d):
    size=(d*d+7)//8
    decoder=zlib.decompressobj()
    raw=decoder.decompress(b64decode(bits,validate=True),size+1)
    s.verify(decoder.eof and not decoder.unused_data and len(raw)==size,'invalid block mask')
    output=int.from_bytes(raw,'little')
    s.verify(0 < output < 1<<(d*d), 'out-of-range block')
    return format(output,'x')


def island(path,name,old):
    report=json.loads(path.read_text())
    s.verify(report['name']==name and report['protocol']=='L1c' and
             report['survey_sha256']==s.digest(Path(s.__file__)) and
             report['reader_sha256']==s.digest(Path(islands.__file__)), f'wrong observer {name}')
    if report.get('error'):
        return report,{}
    expected={k:v for k,v in old.items() if k!='tiles'}
    s.verify(report['original']==expected and set(report['meta']['sha256'])==set(old['tiles']),
             f'original observation differs {name}')
    n=report['meta']['width']
    s.verify(n==int(2000*islands.AREAS[name][2]/60),'window size')
    d=(n+23)//24
    bounds={2:{},4:{}}
    for key,row in report['native'].items():
        m=sum(row['n'])
        s.verify(len(row['n'])==7 and min(row['n'])>=0 and 0<m<=(n-48)**2,'cell count')
        row['blocks']=unpack(row['blocks'],d)
        for bin,stats in row['plane'].items():
            stats[-1]=unpack(stats[-1],d)
            s.verify(bin in ('2','3','4') and 0<stats[0]<=row['n'][int(bin)]
                     and 0<=stats[1]<1e10 and not (int(stats[-1],16)&~int(row['blocks'],16)), 'plane count')
        for b in (2,4):
            limits_at_b=np.asarray(row['bounds'][str(b)])/m
            l,h,g,t=limits_at_b
            s.verify(0<=l<=sum(row['n'][2:5])/m<=h<=1 and 0<=g<=sum(row['n'][:4])/m<=t<=1,
                     'invalid perturbation range')
            bounds[b][key]=limits_at_b
    s.verify(c.total_cells(report,'native')==report['eligible']<=sum(report['full']) and
             sum(r['near_gap'] for r in report['native'].values())==report['near_gap'],'coverage')
    return report,bounds


def main(base,trial,records,old_file,out):
    out.mkdir(exist_ok=True,parents=True)
    raw=old_file.read_bytes().replace(b'\r\n',b'\n').rstrip(b'\n')
    s.verify(sha256(raw).hexdigest()==islands.RAW_SHA,'wrong source')
    old=json.loads(raw)['real']
    coverage=[]
    models={}
    for seed in s.SEEDS:
        for folder,roles in zip((base,trial),c.GROUPS):
            if not folder:
                continue
            if folder==trial and (folder/f'rounding-{seed}.json').exists():
                roles=roles+('rounding',)
            models[(seed,roles[1])]={k:c.read(folder/f'{k}-{seed}.json',k,seed) for k in roles}
    slopes,planes,ranges={},{},{}
    for name in islands.AREAS:
        report,bounds=island(records/(name.replace(' ','')+'.json'),name,old[name])
        if report.get('error'):
            coverage.append(dict(reference=name,error=report['error']))
            continue
        line=dict(reference=name,original_low_km2=old[name]['low_km2'],frame_cells=report['meta']['width']**2,
                  border_occupied=report['border_occupied'],uncovered=report['meta']['uncovered'],
                  near_gap=report['near_gap'],eligible=report['eligible'],context_cells=sum(report['full']))
        line.update(zip(c.BANDS,report['full']))
        coverage.append(line)
        for (seed,treatment),pair in models.items():
            fields={name:report,**pair}
            for minimum in (1,50):
                slopes.setdefault(treatment,[]).extend(c.match(seed,fields,name,'native','parent',minimum))
                planes.setdefault(treatment,[]).extend(c.match(seed,fields,name,'native','plane',minimum))
            ranges.setdefault(treatment,[]).extend(limits.probe(seed,name,fields,'native',bounds))
    c.write(out/'island-coverage.csv',coverage)
    for key,groups in (('slopes',slopes),('plane',planes),('limits',ranges)):
        for name,rows in groups.items():
            c.write(out/f'island-{name}-{key}.csv',rows)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('base',type=Path)
    cli.add_argument('records',type=Path)
    cli.add_argument('original',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--trial',type=Path)
    args=cli.parse_args()
    main(args.base,args.trial,args.records,args.original,args.out)
