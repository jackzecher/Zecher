"""L1f. Audit cached reports and match each usable reference to three distinct model groups."""
import json
from pathlib import Path
import re
import sys

import numpy as np

import high as h
import compare as c
import island_match as im
import limits
import observe
import records
import replay
import survey as s

sys.path.insert(0,str(h.HERE.parent/'extension'))
import contrast as q
import replay_trial as extra
import audit as rational

SOURCE='85ce4271afa8f231c98ecc14fd2ad6b506183956'
GROUPS=('local','water','triple')
ROLES=(observe.LAB,records.TRIAL,q.ALL)
MANIFEST='high-records.csv'


def sources():
    return {'grids':{'gridtest.json':('local','gridtest.py')},
            'high_reports':{k:(SOURCE,records.REVIEW+k) for k in
                            ('L1f/'+name+'.json' for name in h.HIGH)}}


def restore(tmp,archive=h.HERE):
    replay.restore(tmp)
    records.unpack(extra.q.HERE,tmp,extra.source(),'records.csv')
    records.unpack(archive,tmp,sources(),MANIFEST)


def sectors(report,n):
    """Decode block maps only after checking window, counts and protocol."""
    width=(n+23)//24
    bounds={2:{},4:{}}
    for key,row in report['native'].items():
        counts=row['n']
        m=sum(counts)
        s.verify(re.fullmatch('[0-3][0-3][0-2]',key) and len(counts)==7 and
                 all(type(v) is int and v>=0 for v in counts) and 0<m<=(n-48)**2,'histogram')
        bits=row['blocks']=im.unpack(row['blocks'],width)
        s.verify(int(bits,16).bit_count()<=m,'block count')
        for band,item in row['plane'].items():
            b=item[-1]=im.unpack(item[-1],width)
            s.verify(band in ('2','3','4') and int(b,16).bit_count()<=item[0]<=counts[int(band)]
                     and 0<=item[1]<1e10 and not (int(b,16)&~int(bits,16)),'plane support')
        for bound in bounds:
            limits_at_b=np.asarray(row['bounds'][str(bound)])/m
            p,r,g,t=limits_at_b
            s.verify(0<=p<=sum(counts[2:5])/m<=r<=1 and
                     0<=g<=sum(counts[:4])/m<=t<=1,'perturbation bound')
            bounds[bound][key]=limits_at_b
    counts=np.sum([r['n'] for r in report['native'].values()],axis=0)
    s.verify(np.all(counts<=report['full']) and sum(counts)==report['eligible']
             and sum(v['near_gap'] for v in report['native'].values())==report['near_gap'],
             'native coverage')
    return bounds


def referee(doc,name,expected):
    s.verify(doc['name']==name and doc['protocol']=='L1f' and
             all(doc[k+'_sha256']==s.digest(Path(module.__file__)) for k,module in
                 (('survey',s),('reader',h.islands),('high',h))),'observer version')
    line=dict(reference=name,error=doc.get('error'))
    if doc.get('error') or doc['original']!=expected:
        line.update(valid=False,reason=doc.get('reason','median mismatch'))
        return line,None
    frame=h.HIGH[name]
    meta=doc['meta']
    n=meta['width']
    seen=set(meta['sha256'])
    s.verify(n==int(2000*frame[2]/60) and meta['epsg']==frame[3] and
             seen==set(h.tiles(frame))-set(doc['absent_tiles']) and
             all(re.fullmatch('[0-9a-f]{64}',x) for x in meta['sha256'].values()),'tile metadata')
    line.update(valid=(doc['near_gap']==0 and doc['border_occupied']==0),
                ntiles=len(seen), absent=len(doc['absent_tiles']), frame=n,
                uncovered=meta['uncovered'], frame_contact=doc['border_occupied'],
                near_gap=doc['near_gap'], low_cells=sum(doc['full']), eligible=doc['eligible'])
    line.update(zip(c.BANDS,doc['full'],strict=True))
    return line,sectors(doc,n)


def inputs(raw,published):
    usable={}
    lines=[]
    provenance={}
    for name in h.HIGH:
        doc=json.loads((raw/'L1f'/(name+'.json')).read_bytes())
        line,bounds=referee(doc,name,published['real'][name])
        lines.append(line)
        if line['valid']:
            for tile,digest in doc['meta']['sha256'].items():
                s.verify(provenance.setdefault(tile,digest)==digest,'unstable source tile')
            usable[name]=(doc,bounds)
    return usable,lines


def arms(raw,seed):
    histories,_=q.schedules(raw,seed)
    s.verify(tuple(histories)==q.ALL,'incomplete group')
    for name,field in histories.items():
        if name in q.ARMS:
            count,short=extra.REPORTED[f'{name}-{seed}']
            meta=field['meta']
            s.verify(meta['stage_sha256'].startswith(short) and meta['step']==count,'role provenance')
    lab={k:c.read(raw/f'{k}-{seed}.json',k,seed) for k in observe.LAB}
    return dict(local=lab,water={k:histories[k] for k in records.TRIAL},triple=histories)


def estimate(seed,fields,ref,plane,minimum):
    case='plane' if plane else 'parent'
    rows=list(c.match(seed,fields,ref,'native',case,minimum))
    tables={k:t['native'] for k,t in fields.items()}
    if rows[0]['overlap']>0:
        for row,(key,expected) in zip(rows,rational.expect(tables,ref,seed,plane,minimum),strict=True):
            s.verify(key==(seed,ref,minimum,row['field']),'input order')
            for label,v in expected.items():
                rational.compare(row[label],v)
    else:
        keys,_=rational.weights({k:rational.independent(t,plane) for k,t in tables.items()},minimum)
        s.verify(not keys and all('gentle' not in row and 'mean_rms_m' not in row for row in rows),
                 'unreported support')
    return rows


def main(raw,out,refs):
    models={seed:arms(raw,seed) for seed in s.SEEDS}
    for group,roles in zip(GROUPS,ROLES,strict=True):
        slopes=[]
        plane=[]
        ranges=[]
        for seed in s.SEEDS:
            group_arms=models[seed][group]
            s.verify(tuple(group_arms)==roles,'role mix')
            for name,(table,bounds) in refs.items():
                fields={name:table,**group_arms}
                for k in (1,50):
                    slopes.extend(estimate(seed,fields,name,False,k))
                    plane.extend(estimate(seed,fields,name,True,k))
                ranges.extend(limits.probe(seed,name,fields,'native',bounds))
        for tag,rows in (('slopes',slopes),('plane',plane),('limits',ranges)):
            c.write(out/(group+'-'+tag+'.csv'),rows)
