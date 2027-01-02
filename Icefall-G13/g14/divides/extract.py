"""Recover the R1 endpoint from the verified final transfer, one subprocess per seed."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'regolith'))
from terminal import surface
from follow_check import paired
import json,numpy as np

def extract(release,cover,work,dest,seed):
    m=surface(release,cover,work,seed)
    z,s,*_,report=paired(release,work,m)
    check=json.loads((HERE.parent/'regolith/evidence'/f'{seed}-fresh.json').read_text())
    assert report['flow']==check['flow'] and report['direct_check']['verified_final_bytes']
    with np.load(work/'paired'/str(seed)/'routing.npz') as f:
        np.savez(dest/f'{seed}.npz',bed=z,sed=s,marine=f['ocean'],rec=f['rec'],Q=f['Q'])
    print(seed,report['flow']['shifted_250m_km2'],flush=True)
if __name__=='__main__':extract(*map(Path,sys.argv[1:-1]),int(sys.argv[-1]))
