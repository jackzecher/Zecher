"""Verify the archived measurements against the frozen window definitions."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent
def read(path):return json.loads(path.read_text())
def digest(name):return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def check():
    values=0;summary=[0,0]
    for seed in [281115,321492]:
        early=read(ROOT.parent/'seasons/evidence'/f'{seed}-refine.json')['windows']
        yr=read(ROOT/'evidence'/f'{seed}-annual.json')
        assert yr['seed']==seed and yr['days']==365 and yr['driver']==digest('annual.py')
        for k in ('dry','week','storm'):
            info=read(ROOT/'evidence'/f'{seed}-{k}.json')
            assert info['days']==[early[k]['left'],early[k]['right']]
            assert info['solver']==digest('implicit.py')==yr['solver']
            assert info['seed']==seed and info['driver']==digest('repeat.py')
            assert info['verified_S1']==info['gauges']*(early[k]['right']-early[k]['left'])
            assert info['1_vs_reverse']['ratio']<=1.e-7 and info['reversal_ok']
            assert info['2_vs_4']['ratio']<info['1_vs_2']['ratio'] and info['shrinks']
            assert all(v['discordant']==0 for v in info['1_vs_reverse']['discordant'].values())
            print(seed,k,early[k]['1vs4']['ratio'],info['1_vs_4']['ratio'],info['1_vs_reverse']['ratio'])
        a=yr['compared']
        assert a['n_values']==365*info['gauges']
        values+=a['n_values']
        for j,v in enumerate(['0.008','0.03']):summary[j]+=a['discordant'][v]['discordant']
    print(values,summary)

if __name__=='__main__':check()

