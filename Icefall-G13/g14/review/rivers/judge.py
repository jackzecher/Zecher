"""One run with several valleys beside another build's runs, item by item.  judge.py EVIDENCE RUN KINDS SPACING RULES ROCK
RUN: a folder with square00.npz ... and rf0.json ... (from riverfeat.py). KINDS: what the squares are, in their order, e.g. steep,mountain,lowland. RULES and ROCK name the runs in EVIDENCE/ours.json it is held beside"""
import sys,json
from pathlib import Path
F,RUN,KINDS,M,RULES,ROCK=sys.argv[1:7];M=int(M);RUN=Path(RUN);src=open(Path(__file__).with_name('items.py')).read().split("print(f'| | Item |")[0];me=sys.argv;sys.argv=['items.py',F,str(M)];ns={'__name__':'items'};exec(src,ns);sys.argv=me
for i,k in enumerate(KINDS.split(',')):
    q=json.load(open(RUN/f'rf{i}.json'));ns['O'][f'{RUN.name}/{k}']=dict(kind=k,spacing_m=M,draw=0,rules='this',rock='this',years=22000,counts=q[0] if isinstance(q,list) else q)
g=lambda v:' to '.join('%.3g'%x for x in sorted({min(v),max(v)})) if v else '–';N=dict(places=0,natural_in_both=0,only_this=0,only_the_others=0)
print('| No. | Item | Valley | This run | The others | Real, 8 in 10 | This run | The others |\n|---|---|---|---:|---:|---:|---|---|')
for n,name,_,k,kinds in ns['I']:
    for kind in kinds:
        a=ns['ours'](kind,k,M,base=M,rules='this',rock='this',years=22000);b=ns['ours'](kind,k,M,base=M,rules=RULES,rock=ROCK,years=22000,draw=0);r=ns['real'](kind,k);va,vb=ns['verdict'](a,r),ns['verdict'](b,r)
        if not(va or vb):continue
        N['places']+=1;N['natural_in_both']+=va=='natural' and vb=='natural';N['only_this']+=va=='natural' and vb!='natural';N['only_the_others']+=vb=='natural' and va!='natural';lo,hi=ns['np'].percentile(r,[10,90]) if len(r)>2 else (0,0)
        print(f"| {n} | {name} | {kind} | {g(a)} | {g(b)} | {lo:.3g} to {hi:.3g} | {va or '–'} | {vb or '–'} |")
print(N)
