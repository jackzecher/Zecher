"""The 52 river and waterfall entries of the checklist: what is counted for each, on real ground and on ours, and what follows from it.  items.py FOLDER [SPACING [RULES]]

Falls, steps and river shapes depend on how steep the streams are, and our squares are not as steep as the real ones. So they are counted against what real streams of the same steepness have (equal.py): 1 is the real rate.
Where falls stand (beside each other, in a cliff, set back, above a shelf) is a share of the falls."""
import json,sys,numpy as np,equal
from pathlib import Path
P=Path(sys.argv[1]);M=int(sys.argv[2]) if len(sys.argv)>2 else 2;R=json.load(open(P/'real.json'))['squares'];O=json.load(open(P/'ours.json'));CELL=equal.CELL
NEW=dict(rules=sys.argv[3] if len(sys.argv)>3 else 'wgfsrdlhbkctm',rock='cracks,layers,mass',years=int(sys.argv[4]) if len(sys.argv)>4 else 22000);K=('steep','mountain','lowland');SM=('steep','mountain');ML=('mountain','lowland');ALL={m:equal.table(R,m) for m in {20,M}}
g=lambda v:'0' if abs(v)<5e-4 else ('%.2g'%v if abs(v)<10 else '%.0f'%v)
widen=lambda q:q['width2_river']/q['width2_stream'] if q.get('width2_river') and q.get('width2_stream') else None
share=lambda k:(lambda q:q[k]*q['stream_km']['small']/q['falls_n'] if q['falls_n']>=5 else None)
I=[(41,'Hundreds of tiny drainage channels','cut channels per km²','cut_channels_per_km2',K),(42,'Tree-like branching','streams of one order per stream of the next','branching',K),(43,'Small streams merging into rivers (and 74, tributary junctions)','junctions per km²','junctions_per_km2',K),
(44,'Rivers following valley lows','share of stream with ground 2 m higher on both sides','in_valley',K),(48,'Rivers passing through lakes','lakes on streams per km²','lakes_on_streams',K),(50,'Narrow streams opening into broad lowland rivers','width of the river floor over that of the streams',widen,ML),
(51,'Meandering rivers','km of river winding 1.5 times or more, beside equally steep real rivers','=wind15',ML),(53,'River islands (and 52, braided reaches; 71, channels that split and rejoin)','river islands, beside equally steep real rivers','=isle',ML),(54,'Abandoned channels (and 72, quiet backwaters)','side channels, beside equally steep real rivers','=side',ML),
(55,'Floodplains','ground less than 0.7 m above the river, beside equally steep real rivers','=flood',ML),(59,'Narrow constrictions','per km of stream','narrows',SM),(60,'Deep calm stretches','km of river gentler than 0.2%, beside equally steep real rivers','=calm',ML),(63,'Rapids','share of stream between 3 and 10%','rapid_stream',K),(64,'Small cascades','share of stream between 10 and 30%','cascade_stream',K),
(65,'Large waterfalls','falls of 5 m or more, beside equally steep real streams','=falls5',SM),(68,'Winding channels','length over straight length, beside equally steep real rivers','=wind',ML),(69,'Steep outside banks','share of bends with the outer bank steeper by half or more','bank_out_steeper',ML),(70,'Gradually sloping inside banks','share of bends with an inner bank under 10°','bank_in_gentle',ML),
(77,'Tall uninterrupted free falls','falls of 30 m or more, beside equally steep real streams','=falls30',SM),(78,'Wide falls spanning a river','drops of 3 m or more per km of river','falls3_river',SM),(80,'Parallel falls separated by rock','share of falls with another 20 to 100 m beside',share('falls_beside'),SM),
(81,'Falls from hanging valleys','share of side streams that drop over a step into the main valley','hanging',SM),(82,'Falls entering lakes','share of falls with still water at the foot',share('falls_at_lake'),SM),(85,'Intermediate shelf impacts','share of falls with a shelf and another fall',share('falls_with_shelf'),SM),
(86,'Irregular stepped cascades','steps of 0.5 m or more, beside equally steep real streams','=steps',SM),(88,'Recessed cliff faces','share of falls set back 10 m or more in their cliff',share('falls_set_back'),SM),(91,'Seasonal falls that disappear','falls of 5 m or more on lines of 0.5 to 5 ha, beside equally steep real land','=tiny',SM),
(92,'Cliff extending far beyond the water','share of falls with cliff on both sides',share('falls_in_cliff'),SM)]
extra={43:1,53:2,54:1}                                # rows that stand for more than one entry of the list
def value(q,k,m):
    if callable(k):return k(q)
    if k[0]!='=':return q.get(k)
    if 'falls_by_slope' not in q:return None
    a,e,_=equal.ratio(q,ALL[m],k[1:]);return a if e>=equal.KINDS[k[1:]][4] else None
def real(kind,k):
    if not callable(k) and k[0]=='=':return list(ALL[M][k[1:]][1])
    return [v for v in (value(q,k,M) for q in R if q['kind']==kind and q['cell_m']==CELL[M]) if v is not None and v==v]
def ours(kind,k,m=M,base=None,**w):return [v for v in (value(r['counts'],k,base or m) for r in O.values() if r['kind']==kind and r['spacing_m']==m and all(r[a]==b for a,b in w.items())) if v is not None and v==v]
def verdict(o,v):
    if not o or len(v)<3:return None
    m=np.mean(o);lo,hi=np.percentile(v,[10,90]);some=np.mean(np.array(v)>1e-9)
    if m<=1e-9:return 'rare' if some<=.5 else 'none'          # rare: none in ours, and none in at least half of the real squares
    return 'natural' if lo<=m<=hi else ('too few' if m<lo else 'too many')
W=dict(steep='S',mountain='M',lowland='L');sl=lambda d,kinds:' / '.join(d.get(k,'–') if k in kinds else '·' for k in K)
MISS=[('45, 57, 58, 62, 75, 90','need flowing water or sediment that lidar does not show. Ours could be counted, real ones not'),('46, 56, 76, 83','ice sources, river mouths, falls into the sea: not in these squares'),('61, 73','gravel bars: the bed now has them in bends, but lidar shows the water above them, so there is no fair count'),('47, 49, 66, 67, 84, 87, 89','springs, dry beds, plunge pools, boulders, space behind falls: no rule makes them')]
print(f'| | Item | Counted as | Old rules, 20 m | New rules, {M} m | Real at {M} m: average (8 in 10 squares) | |\n|---|---|---|---:|---:|---:|---|');T={};T0={}
for n,name,how,k,kinds in I:
    a,b,r,w,w0={},{},{},{},{}
    for kind in kinds:
        o=ours(kind,k,20,base=M,rules='old',rock='today',years=22000);c=ours(kind,k,M,**NEW);v=real(kind,k)
        if o:a[kind]=g(np.mean(o))
        if c:b[kind]=g(np.mean(c))
        if len(v)>=3:r[kind]=('1' if not callable(k) and k[0]=='=' else g(np.mean(v)))+' (%s–%s)'%tuple(g(x) for x in np.percentile(v,[10,90]))
        x=verdict(c,v)
        if x:w[kind]=x
        x=verdict(o,v)
        if x:w0[kind]=x
    if not callable(k) and k[0]=='=':r={kinds[0]:r[kinds[0]]} if r else r
    T[n]=w;T0[n]=w0;SAY=dict(natural='natural',rare='none, as in most real squares',none='none');s=[x for x in('natural','too few','too many','none','rare') if x in w.values()]
    if not w:txt='not counted'
    elif len(s)==1:txt=('**natural**' if s==['natural'] else SAY.get(s[0],s[0]))+(' (only '+W[list(w)[0]]+' could be counted)' if len(w)<len(kinds) else '')
    else:txt=', '.join(SAY.get(x,x)+' in '+' and '.join(W[q] for q in w if w[q]==x) for x in s)
    print('| '+' | '.join([str(n),name,how,sl(a,kinds),sl(b,kinds),r[kinds[0]] if not callable(k) and k[0]=='=' and r else sl(r,kinds),txt])+' |')
for n,why in MISS:print(f'| {n} | {why} | | | | | not counted |')
c=lambda q:sum(1+extra.get(n,0) for n in q)
def groups(T):
    has=lambda n,*x:any(y in x for y in T[n].values())
    G=[('natural wherever it was counted',[n for n,w in T.items() if w and set(w.values())=={'natural'}]),('natural in some valleys',[n for n,w in T.items() if has(n,'natural') and set(w.values())!={'natural'}])]
    done={n for _,q in G for n in q};G.append(('none here, as in most real squares',[n for n,w in T.items() if w and n not in done and set(w.values())=={'rare'}]));done|=set(G[-1][1])
    G.append(('not yet',[n for n,w in T.items() if w and n not in done]));return G
print()
for name,q in((f'new rules at {M} m',T),('old rules at 20 m',T0)):
    G=groups(q);print(name+': '+' | '.join(f'{k}: {c(v)} items {v}' for k,v in G),'| not counted: %d'%(52-sum(c(v) for _,v in G)))
