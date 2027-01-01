"""After all independent scores lock, disclose the key and apply the score thresholds."""
import argparse,csv,json,hashlib
from pathlib import Path
from statistics import median,mean

def read(path):
    with path.open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    vals={}
    for item in rows:
        key=item['id'].strip()
        if key in vals: raise ValueError(f'Duplicate {key} in {path}')
        n,q=int(item['naturalness']),int(item['quality'])
        obs=item['observations'].strip()
        if not (1<=n<=5 and 1<=q<=5 and obs): raise ValueError(f'Invalid rating {key}')
        vals[key]={'naturalness':n,'quality':q,'observations':obs}
    return vals
def summarize(key,ratings):
    result={}
    for scale in ['R','V','L']:
        groups={}
        for kind in ['control','model']:
            tags=[tag for tag,v in key.items() if tag.startswith(scale) and v['kind']==kind]
            scores=[r[tag] for r in ratings for tag in tags]
            groups[kind]={'tags':tags,'views':len(tags),'ratings':len(scores),
                'naturalness_median':median(x['naturalness'] for x in scores),
                'quality_median':median(x['quality'] for x in scores),
                'naturalness_mean':mean(x['naturalness'] for x in scores),
                'quality_mean':mean(x['quality'] for x in scores)}
        diff=groups['model']['naturalness_mean']-groups['control']['naturalness_mean']
        fails=[axis for axis in ['naturalness_median','quality_median'] if groups['model'][axis]<4]
        if diff<-.5: fails+=['naturalness_mean_gap']
        result[scale]={**groups,'naturalness_mean_gap':diff,'failed_metrics':fails,
                       'numerical_screen':'FAIL' if fails else 'PASS'}
    return result
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--key',type=Path,required=True)
    parser.add_argument('--reviews',type=Path,nargs='+',required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    ratings=[read(path) for path in args.reviews]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.reviews}
    if len(set(hashes.values()))<3 or len(hashes)!=len(ratings): raise ValueError('Need at least three distinct named independent reviews')
    key=json.loads(args.key.read_text())
    if not all(set(r)==set(key) for r in ratings): raise ValueError('Each id must be scored by each reviewer')
    summary=summarize(key,ratings)
    out={'sha256':hashes,'summary':summary,'G07':'FAIL' if any(s['failed_metrics'] for s in summary.values()) else 'UNVERIFIED',
         'limits':'Numerical screen only. Audit repeated defects, location independence and dissent separately. Ground-level close inspection unresolved.',
         'samples':{tag:{**info,'ratings':{p.name:r[tag] for p,r in zip(args.reviews,ratings)}} for tag,info in key.items()}}
    args.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
