"""Score complete locked ratings and retain dissent. No hidden handling of gaps."""
import argparse,csv,hashlib,json
from pathlib import Path
from statistics import mean,median
from itertools import combinations

def load(path):
    with path.open(encoding='utf-8-sig') as stream:rows=list(csv.DictReader(stream))
    out={}
    for row in rows:
        label=row['id'].strip()
        nat=int(row['naturalness']);qual=int(row['quality']);conf=int(row['confidence'])
        call=row['call'].strip().lower()
        obs=row['observations'].strip()
        if (label in out or not 1<=nat<=5 or not 1<=qual<=5 or not 50<=conf<=100 or
            call not in ('real','generated') or not obs):raise ValueError(f'Invalid or repeated rating {path} {label}')
        out[label]=dict(naturalness=nat,quality=qual,confidence=conf,model=call=='generated',observations=obs)
    return out

def score(folder,inputs):
    mark={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    if len(set(mark.values()))<3 or len(mark)!=len(inputs):
        raise ValueError('Require three or more distinct, independently locked reviews')
    readers=[load(p) for p in inputs]
    key=json.loads((folder/'key.json').read_text())
    answers=key['key']
    if not all(set(r)==set(answers) for r in readers):raise ValueError('Wrong or missing labels')
    results={}
    per_reader={}
    for name,r in zip(mark,readers):
        per_reader[name]=dict(correct=sum(r[t]['model']==a['model'] for t,a in answers.items()),of=len(answers))
    for width in [9600,4800,2400]:
        labels=[t for t,a in answers.items() if key['all_requests'][a['pair']]['side_m']==width]
        if not labels:
            results[width]={'status':'UNVERIFIED','observations':0}
            continue
        summary={}
        for group,is_model in [('generated',True),('real',False)]:
            ids=[t for t in labels if answers[t]['model']==is_model]
            ratings=[r[t] for r in readers for t in ids]
            summary[group]=dict(tiles=ids,views=len(ids),ratings=len(ratings),
               naturalness_median=median(v['naturalness'] for v in ratings),
               quality_median=median(v['quality'] for v in ratings),
               naturalness_mean=mean(v['naturalness'] for v in ratings),
               quality_mean=mean(v['quality'] for v in ratings))
        fails=[v for v in ['naturalness_median','quality_median'] if summary['generated'][v]<4]
        difference=summary['generated']['naturalness_mean']-summary['real']['naturalness_mean']
        if difference<-.5:fails.append('naturalness mean gap')
        results[width]=dict(**summary,failed_metrics=fails,mean_delta=difference,
                           status='FAIL' if fails else 'UNVERIFIED')
    return dict(sha256=mark,by_width=results,correct=per_reader,
      G07='FAIL' if any(v['status']=='FAIL' for v in results.values()) else 'UNVERIFIED',
      caveats='Regional diagnostics alone cannot pass G07. Check recurrent defects and independent locations separately. Reach and close are unverified.',
      records={t:{**a,'ratings':{s:r[t] for s,r in zip(mark,readers)}} for t,a in answers.items()})
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('reviews',nargs='+',type=Path)
    a=p.parse_args()
    result=score(a.folder,a.reviews)
    (a.folder/'scores.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['by_width'],indent=2))
