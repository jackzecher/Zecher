"""What each group of rules is worth: river and waterfall items that come out natural as the rules are added one after another, points 5 m apart, three valleys.  worth.py FOLDER"""
import sys,io,json,contextlib,numpy as np
F=sys.argv[1];M=int(sys.argv[2]) if len(sys.argv)>2 else 5;src=open(__file__.replace('worth.py','items.py')).read().split("print(f'| | Item |")[0]
FULL='cracks,layers,mass';STEPS=[('20 m, old rules',20,'old','today'),('first set, without g t m r',2,'wfsdlhbkc',FULL),('+ g t m',2,'wgfsdlhbkctm',FULL),('+ r: the final set',2,'wgfsrdlhbkctm',FULL)] if M==2 else [('20 m, old rules',20,'old','today'),('5 m, old rules',5,'old','today'),('+ w f s d',5,'wfsd','today'),('+ l',5,'wfsdl','today'),('+ h',5,'wfsdlh','today'),('+ b k',5,'wfsdlhbk','today'),('+ finer rock',5,'wfsdlhbk','cracks,layers,mass'),('+ c',5,'wfsdlhbkc','cracks,layers,mass'),('+ g',5,'wgfsdlhbkc','cracks,layers,mass'),('+ t m',5,'wgfsdlhbkctm','cracks,layers,mass'),('+ r: the final set',5,'wgfsrdlhbkctm','cracks,layers,mass')]
sys.argv=['items.py',F,str(M)];ns={'__name__':'items'};exec(src,ns);before=None
print('| Rules | Natural, of all places an item could be counted | New against the line above | Lost |\n|---|---:|---|---|')
for name,m,rules,rock,draw in [(n+(f', draw {d}' if len(D)>1 else ''),m,r,k,d) for n,m,r,k in STEPS for D in [sorted({x['draw'] for x in ns['O'].values() if x['rules']==r and x['rock']==k and x['spacing_m']==m and x['years']==22000 and x['kind']=='mountain'})] for d in D]:
    T={}
    for n,_,_,k,kinds in ns['I']:
        for kind in kinds:
            v=ns['verdict'](ns['ours'](kind,k,m,base=M,rules=rules,rock=rock,years=22000,draw=draw),ns['real'](kind,k))
            if v:T[n,kind[0].upper()]=v
    good={q for q,v in T.items() if v=='natural'};s=lambda q:', '.join(f'{n} {k}' for n,k in sorted(q)) or '–'
    print(f'| {name} | {len(good)} of {len(T)} | '+('' if before is None else s({q for q in good-before}))+' | '+('' if before is None else s({q for q in before-good}))+' |');before=good
