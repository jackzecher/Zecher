"""Pair t1/t2/t3 or a repeat against t0. Include exact-archive checks when possible."""
import numpy as np
from pathlib import Path
import hashlib,json,argparse

def compare(ref,trial):
    a=json.loads((ref/'audit.json').read_text());b=json.loads((trial/'audit.json').read_text())
    for name in ('seed','steps','source','mesh'):
        if a[name]!=b[name]:raise ValueError((name,ref,trial))
    left=np.load(ref/'bed.npy',mmap_mode='r');right=np.load(trial/'bed.npy',mmap_mode='r')
    if left.shape!=right.shape or left.dtype!=right.dtype or len(left)!=a['steps']+1:raise ValueError('layout')
    result=dict(reference=ref.name,trial=trial.name,seed=a['seed'],steps=a['steps'])
    records=[]
    for k in range(len(left)):
        u=left[k];v=right[k]
        if str(k) in a['epochs']:
            for data,rec in [(u,a),(v,b)]:
                if rec['epochs'][str(k)]['bed']!=hashlib.sha256(data.tobytes()).hexdigest()[:16]:raise ValueError(k)
        diff=abs(u-v)
        if not np.isfinite(diff).all():raise ValueError('nonfinite')
        records.append(dict(step=k,yr=-11000000+25000*k,changed=int(np.count_nonzero(diff)),
             max_m=float(diff.max()),mean_m=float(diff.mean()),rms_m=float(np.sqrt((diff*diff).mean()))))
    result['first']={str(t):next((r['step'] for r in records if r['max_m']>t),None) for t in (0.,1.e-10,.001,1.,10.)}
    result['trace']=records
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path);p.add_argument('cases',nargs='+',type=Path)
    a=p.parse_args()
    print(json.dumps([compare(a.reference,f) for f in a.cases],allow_nan=False,separators=(',',':')))
