"""One table for the whole feature list: how often each item forms on our island beside real ground.  scoreboard.py NAME [NAME ...]      NAME: a folder of riv/isl, first the old island
Three yardsticks. Rivers, falls and slopes: 36 real valley squares (lidar), class by class of steepness, so a steeper island is only held against equally steep real ground. Shore: real rocky shore squares (lidar), per km.
Mountains, valleys, lakes and outline: real once glaciated islands of half to double our size (satellite heights), per land area.
The verdict allows for chance: real squares and our own squares are drawn again 400 times. 'As in nature' means within half as much again, or not to be told apart from it."""
import json,glob,os,sys,numpy as np
S=os.environ['COAST_WORK']+'/riv/';W0=os.environ['COAST_WORK']
import island as I,wholetab as wt
SC={k:i for i,k in enumerate(I.STREAMS)};LC={k:i for i,k in enumerate(I.LAND)}
REAL=[json.load(open(S+f'isl/real-4.615-{i}.json')) for i in range(36)]
def load(n):
    o=[]
    for f in sorted(glob.glob(S+f'isl/{n}/*.json')):
        q=json.load(open(f));g_=S+f'isl/ground/{n}-{os.path.basename(f)}'
        if os.path.exists(g_):q['ground']=json.load(open(g_))
        o.append(q)
    return o
COAST=[q for p in(0,1) for q in json.load(open(W0+f'/real/feat-4.615-{p}.json'))]
g=lambda v:'–' if v is None or v!=v else '0' if abs(v)<5e-4 else '%.2g'%v if abs(v)<10 else '%.0f'%v
R=np.random.default_rng(1)
def byclass(tab,amount,count,cols):
    """Counted over expected at equal steepness. tab: streams, land or rivers; amount and count are columns (count may be a pair: first minus second)."""
    def get(q):
        T=np.array(q[tab],float);a=T[:,cols[amount]];c=T[:,cols[count]] if isinstance(count,str) else T[:,cols[count[0]]]-T[:,cols[count[1]]];return np.c_[a,c]
    def f(O):
        R=np.random.default_rng(7)                       # the same draws for every island and item
        A=np.array([get(q) for q in REAL]);B=np.array([get(q) for q in O])
        def one(a,b):
            r=a.sum(0);b=b.sum(0);e=(b[:,0]*np.where(r[:,0]>0,r[:,1]/np.maximum(r[:,0],1e-12),0)).sum();return b[:,1].sum(),e
        c,e=one(A,B);bs=[one(A[R.integers(0,len(A),len(A))],B[R.integers(0,len(B),len(B))]) for _ in range(1500)];x=np.array([(u+1e-9)/max(v,1e-9) for u,v in bs]);return dict(have=c,want=e,ratio=c/e if e>0 else None,lo=np.percentile(x,5),hi=np.percentile(x,95))
    return f
def taller(h):
    """Falls of h metres or more: what equally steep real streams have of 30 m or more, times the share of those that reach h."""
    g=None;n=lambda Q,u:sum(v[2]>=u for q in Q for v in q['falls'])
    def f(O):
        r=st('km','falls30')(O);k=n(REAL,h);w=r['want']*k/max(n(REAL,30),1);c=n(O,h);s=np.exp(1.64*np.sqrt(1/max(c,1)+1/max(k,1)));return dict(have=c,want=w,ratio=c/w if w>0 else None,lo=max(c,.0)/w/s if w>0 else 0,hi=max(c,1)/w*s if w>0 else 0)
    return f
RC=dict(km=0,windkm=1,wind15=2,calm=3,isle=4,side=5,terr=6,flood=7)
def share(num,den,least=0):
    """A share, pooled over squares: ours over real."""
    def f(O):
        R=np.random.default_rng(7)                       # the same draws for every island and item
        t=lambda Q:np.array([[num(q),den(q)] for q in Q],float)
        A,B=t(REAL),t(O);p=lambda X:X[:,0].sum()/max(X[:,1].sum(),1e-9);r,o=p(A),p(B);bs=[p(B[R.integers(0,len(B),len(B))])/max(p(A[R.integers(0,len(A),len(A))]),1e-9) for _ in range(1500)];return dict(have=B[:,0].sum(),want=r*B[:,1].sum(),ratio=o/r if r>0 else None,lo=np.percentile(bs,5),hi=np.percentile(bs,95),ours=o,real=r)
    return f
fl=lambda c:(lambda q:sum(v[c] for v in q['falls']));nf=lambda q:len(q['falls'])
def shore(k):
    """Per km of shore, or a share of the shore. Only squares of ours that meet the rule for the real ones: at least 1 km of shore, 30 % of it rising 10 m within 45 m."""
    def f(O):
        R=np.random.default_rng(7)                       # the same draws for every island and item
        o=[q['shore'] for q in O if q.get('shore') and q['shore'].get('coast_km',0)>=1 and q['shore']['cliff_10_in_45']>=.3];o=[q for q in o if q.get(k) is not None]
        if not o:return None
        t=lambda Q:np.array([[q[k]*q['coast_km'],q['coast_km']] for q in Q],float);A,B=t([q for q in COAST if q.get(k) is not None]),t(o);p=lambda X:X[:,0].sum()/X[:,1].sum();r,x=p(A),p(B);bs=[p(B[R.integers(0,len(B),len(B))])/max(p(A[R.integers(0,len(A),len(A))]),1e-9) for _ in range(1500)];return dict(have=B[:,0].sum(),want=r*B[:,1].sum(),ratio=x/r if r>0 else None,lo=np.percentile(bs,5),hi=np.percentile(bs,95),ours=x,real=r)
    return f
def whole(k,alone=False):
    def f(O):
        w=O[0].get('whole') if O else None
        if not w or w.get(k) is None:return None
        v=wt.values(RA if alone else RI,k);o=w[k]*(1 if k in wt.SAME else wt.per/w['land_km2']);lo,hi=np.percentile(v,[10,90]);return dict(have=o,want=float(np.median(v)),band=(lo,hi),ratio=o/np.mean(v) if np.mean(v)>0 else None,any=float(np.mean(v>0)))
    return f
def ground(num,den):
    """Counts of ground.py on the same squares: a share or a rate, pooled over squares."""
    def f(O):
        A=[json.load(open(S+f'isl/ground/real-{i}.json')) for i in range(36) if os.path.exists(S+f'isl/ground/real-{i}.json')];B=[q['ground'] for q in O if q.get('ground')]
        if len(A)<36 or len(B)<len(O) or not B:return None
        R=np.random.default_rng(7);t=lambda Q:np.array([[q[num],q[den]] for q in Q],float);A,B=t(A),t(B);p=lambda X:X[:,0].sum()/max(X[:,1].sum(),1e-9);r,o=p(A),p(B);bs=[p(B[R.integers(0,len(B),len(B))])/max(p(A[R.integers(0,len(A),len(A))]),1e-9) for _ in range(1500)];return dict(have=B[:,0].sum(),want=r*B[:,1].sum(),ratio=o/r if r>0 else None,lo=np.percentile(bs,5),hi=np.percentile(bs,95),ours=o,real=r)
    return f
GENTLE={}
def gentle(k,what='real'):
    """Share or number on our island beside the 8 in 10 real ones: once glaciated ones with mountains over 600 m, or lone ones for the outline."""
    def f(D):
        q=D[0].get('gentle') if D else None
        if not GENTLE:
            p=S+'whole/gentle-real.jsonl'
            for l in(open(p) if os.path.exists(p) else ()):r=json.loads(l);GENTLE[r['id']]=r
        pop=[GENTLE[str(r['id'])][k] for r in(RI if what=='real' else RA) if str(r['id']) in GENTLE]
        if q is None or len(pop)<10:return None
        return dict(have=q[k],band=tuple(np.percentile(pop,[10,90])),any=float(np.mean(np.array(pop)>0)))
    return f
def lone():
    """Real islands like ours in setting: at most 5 % of the 3 km around them is other land, mountains over 400 m, not built by volcanoes."""
    from volcanic import volcanic
    N=json.load(open(S+'whole/near.json'));seen=set();o=[]
    for r in wt.real('real',400)+wt.real('alone',400):
        i=str(r['id'])
        if i not in seen and N.get(i,1)<.05 and not volcanic(r['lat'],r['lon']):seen.add(i);o.append(r)
    return o
def branching(O):
    f=lambda Q:(lambda N:N[:-1].sum()/N[1:].sum())(np.sum([(list(q['orders'])+[0]*5)[:5] for q in Q],0)[:4].astype(float));o,r=f(O),f(REAL);return dict(have=o,want=r,ratio=o/r,lo=o/r,hi=o/r,ours=o,real=r)
def widen(O):
    f=lambda Q:(lambda X:np.exp(X[1,1]/X[1,0]-X[0,1]/X[0,0]))(np.sum([q['width2_log'] for q in Q],0).astype(float));o,r=f(O),f(REAL);return dict(have=o,want=r,ratio=o/r,lo=o/r,hi=o/r,ours=o,real=r)
st=lambda a,c:byclass('streams',a,c,SC);la=lambda a,c:byclass('land',a,c,LC);ri=lambda a,c:byclass('rivers',a,c,RC);B=lambda i:(lambda q:q['bends'][i])
ITEMS=[('Rivers and streams',[((41,),'Hundreds of tiny drainage channels','cut channels',la('km2','cut_n')),((41,),'… their length','km of cut channel',la('km2','cut_km')),((42,),'Tree-like branching','streams of one order per stream of the next',branching),((43,74),'Small streams merging, tributary junctions','junctions',la('km2','junctions')),((44,),'Rivers following valley lows','sections with higher ground on both sides',st('sections','in_valley')),
 ((48,),'Rivers passing through lakes','lakes on streams, per km of stream',share(lambda q:q['lakes_on_streams'],lambda q:q['km_stream'])),((50,),'Narrow streams opening into broad rivers','river floor width over stream floor width',widen),((51,),'Meandering rivers','km winding 1.5 times or more',ri('km','wind15')),((53,52,71),'River islands, braided reaches, channels that split and rejoin','islands',ri('km','isle')),((54,72),'Abandoned channels, quiet backwaters','side channels',ri('km','side')),((55,),'Floodplains','ground under 0.7 m above the river',ri('km','flood')),
 ((59,),'Narrow constrictions','narrows',st('km_streams','narrows')),((60,),'Deep calm stretches','km gentler than 0.2%',ri('km','calm')),((63,),'Rapids','km between 3 and 10%',st('km_streams','rapid')),((64,),'Small cascades','km between 10 and 30%',st('km_streams','cascade')),((68,),'Winding channels','length over straight length',ri('km','windkm')),((69,),'Steep outside banks','share of bends',share(B(1),B(0))),((70,),'Gradually sloping inside banks','share of bends',share(B(2),B(0))),(("A06",),'Unremarkable river runs','share of river length between 0.2 and 3% that does not wind',share(lambda q:sum(v[0]-v[2] for v in q['rivers'][1:5]),lambda q:sum(v[0] for v in q['rivers']))),(("A09",),'River terraces','benches 2 to 20 m above the river',ri('km','terr'))]),
('Waterfalls',[((65,),'Waterfalls of 5 to 10 m','falls',st('km',('falls5','falls10'))),((65,),'Waterfalls of 10 to 30 m','falls',st('km',('falls10','falls30'))),((65,77),'Large waterfalls, tall free falls: 30 m or more','falls',st('km','falls30')),((79,),'Thin falls dropping hundreds of meters','falls of 100 m or more',taller(100)),((78,),'Wide falls spanning a river','drops of 3 m or more on rivers',st('km_river','drops3_river')),((80,),'Parallel falls separated by rock','share of falls',share(fl(4),nf)),((81,),'Falls from hanging valleys','share of side streams',share(lambda q:q['sides'][1],lambda q:q['sides'][0])),
 ((82,),'Falls entering lakes','share of falls',share(fl(3),nf)),((85,),'Intermediate shelf impacts','share of falls',share(fl(7),nf)),((86,),'Irregular stepped cascades','steps of 0.5 m or more',st('km_steps','steps')),((88,),'Recessed cliff faces','share of falls',share(fl(6),nf)),((91,),'Seasonal falls','falls of 5 m or more on lines of 0.5 to 5 ha',la('km2','tiny')),((92,),'Cliff extending far beyond the water','share of falls',share(fl(5),nf)),((31,),'Gorges','sections with walls 20 m up within 40 m',st('sections','gorge20'))]),
('Shore',[((125,),'Sheer sea cliffs','shore with 10 m within 20 m',shore('cliff_10_in_20')),((125,),'… tall ones','shore with 20 m within 20 m',shore('cliff_20_in_20')),((127,),'Headlands','points 40 to 80 m wide, per km',shore('points_80m')),((128,),'Rocky coves','inlets 40 to 80 m wide, per km',shore('inlets_80m')),((132,),'Sea stacks','per km',shore('stacks')),((135,),'Offshore rocks','islets under half a hectare, per km',shore('islets')),((129,136),'Beaches and wave-cut platforms','low flat ground at the sea, m2 per m',shore('flat_rim')),((137,),'Tidal pools','hollows between the tide marks, per km',shore('pools')),((127,128),'Narrow inlets','under 20 m wide, per km',shore('inlets_20m'))]),
('Mountains and valleys',[((2,),'Dominant range','share of the high ground in one piece',whole('main_range_share')),((12,),'Large areas without significant rivers','share of the land over 1.5 km from rivers draining 5 km2',whole('far_from_rivers')),((35,),'Interlocking spurs','share of 600 m views down a valley that a spur closes',whole('closed_views')),((26,'A13'),'Debris below cliffs, talus','share of cliff feet with an even apron of 25 to 40 degrees',ground('apron_km','cliff_foot_km')),((22,),'Isolated pinnacles','spires 8 m or higher, per km2',ground('spires','km2')),((4,),'Prominent peaks at different heights','peaks with 150 m prominence',whole('peaks_150')),((3,),'Mountain groups separated by valleys','separate mountains',whole('mountains_apart')),((16,),'Passes and saddles','passes between such peaks',whole('passes')),((13,),'Jagged peaks','peaks with steep sides all round',whole('jagged_peaks')),((14,),'Long continuous ridgelines','ridges of 2 km or more',whole('ridges_2km')),((15,),'Knife-edge ridges','km dropping 120 m in 120 m on both sides',whole('knife_ridge_km')),((17,),'Broad mountain shoulders','ha of gentle high ground',whole('shoulder_ha')),((18,37),'Bowl-shaped depressions, amphitheaters','bowls open to one side',whole('bowls')),((19,),'Steep escarpments','ha over 50 degrees',whole('steep50_ha')),((20,),'Massive cliff faces','faces of 200 m or more',whole('faces_200m')),((38,),'Rock walls hundreds of meters high','faces of 300 m or more',whole('faces_300m')),((23,),'Sloping plateaus with abrupt margins','plateaus',whole('plateaus')),((29,150),'U-shaped valleys, empty glacial valleys','share of sections',whole('u_share')),((30,),'V-shaped valleys','share of sections',whole('v_share')),((32,),'Hanging tributary valleys','side valleys with a drop',whole('hanging')),((33,),'Tributary valleys joining larger ones','joins',whole('valley_joins')),((34,),'Floors narrowing and widening','spread of floor width',whole('floor_spread')),((36,),'Flat-bottomed basins among mountains','basins',whole('flat_basins')),((6,),'Regional terrain contrasts','spread of steepness between 2 km blocks',whole('slope_contrast'))]),
('Low and gentle ground',[((5,),'Broad lowlands','gentle patches of 4 km2 or more',gentle('broad_lowlands')),((167,),'Gentle low ground','share of the land below 200 m and under 8 degrees',gentle('gentle_share')),((167,),'... beside cliffs','share of it within 180 m of ground over 45 degrees',gentle('gentle_by_cliff')),(('A05',),'Rolling foothills','share of the land between 8 and 25 degrees',gentle('rolling_share')),(('A07',),'Ordinary open shore','share of the shore outside bays, headlands and cliffs',gentle('open_shore','lone'))]),
('Lakes',[((93,),'Alpine tarns','lakes of 1 to 20 ha above 200 m',whole('tarns')),((95,),'Mountain basin lakes','lakes of 1 ha or more',whole('lakes_1ha')),((94,),'Long narrow glacial lakes','1 km or longer, four times as long as wide',whole('long_lakes')),((96,),'Connected lake chains','three or more in a row',whole('lake_chains')),((97,),'Lakes enclosed by sheer cliffs','lakes',whole('lakes_in_cliffs')),((99,),'Islands within lakes','lakes with islands',whole('lakes_with_islands')),((101,),'Multiple tributaries','lakes with two or more streams in',whole('lakes_2_inflows')),((139,),'Coastal lagoons','low lakes behind the shore',whole('lagoons'))]),
('Outline',[((56,141),'Estuaries','river mouths in narrow inlets',whole('estuaries',True)),((56,168),'Deltas','river mouths on low points of land',whole('deltas',True)),(('A08',),'Simple river mouths','share of river mouths',whole('simple_mouths',True)),((1,),'Irregular outline','km of shore',whole('shore_km',True)),((8,135),'Offshore islands','1 to 100 ha within 3 km',whole('islets',True)),((9,),'Deep inlets and sheltered bays','bays 240 to 600 m wide',whole('bays',True)),((9,128),'… small ones','coves under 240 m wide',whole('coves',True)),((127,),'Headlands','240 to 600 m wide',whole('headlands',True)),((126,),'Fjords','inlets three times as long as wide between mountains',whole('fjords',True)),((7,),'Ranges reaching the ocean','stretches of shore with 300 m within 1 km',whole('range_to_sea',True)),((10,),'Distinct drainage basins','basins of 5 km2 or more',whole('basins_5km2',True)),((140,),'River mouths','basins of 1 km2 or more',whole('basins_1km2',True))])]
def verdict(r):
    if r is None:return None
    if 'band' in r:
        lo,hi=r['band'];o=r['have'];return ('absent, as on most' if r['any']<.5 else 'absent, though most have some') if o==0 and lo==0 else 'as in nature' if lo<=o<=hi else 'too few' if o<lo else 'too many'
    if r['ratio'] is None:return None
    if r['want']<1.5 and r['have']<=1:return 'too rare to tell'
    if 1/1.5<=r['ratio']<=1.5 or (r['lo']<=1<=r['hi'] and r['want']>=1.5):return 'as in nature'
    return 'none' if r['have']==0 else 'too few' if r['ratio']<1 else 'too many'
if __name__=='__main__':
    RI=wt.real('real',600);RA=lone();N=sys.argv[1:];D={n:load(n) for n in N};out={}
    for n in N:
        f=S+f'whole/{n}.json'
        if D[n] and os.path.exists(f):D[n][0]['whole']=json.load(open(f))
        h=S+f'whole/{n}-gentle.json'
        if D[n] and os.path.exists(h):D[n][0]['gentle']=json.load(open(h))
        print(n,len(D[n]),'squares,',round(sum(q['km2_land'] for q in D[n]),1),'km2 of land inside the rims')
    print('real:',len(REAL),'valley squares,',len(COAST),'shore squares,',len(RI),'once glaciated islands with mountains over 600 m;',len(RA),'islands of old rock with mountains over 400 m that stand alone in open sea (for the outline)')
    for t,L in ITEMS:
        print(f'\n**{t}**\n\n| No. | Item | Counted | '+' | '.join(f'{n}: counted ÷ expected | ' for n in N)+' |\n|---|---|---|'+'---:|---|'*len(N))
        for ids,name,how,f in L:
            c=[]
            for n in N:
                r=f(D[n]) if D[n] else None;v=verdict(r);out.setdefault(n,[]).append((ids,name,v,None if r is None else {k:(list(map(float,x)) if isinstance(x,tuple) else float(x)) for k,x in r.items() if x is not None}))
                c.append('– | not counted' if r is None or v is None else (f"{g(r['have'])} (real {g(r['band'][0])} to {g(r['band'][1])})" if 'band' in r else f"{g(r['ratio'])} ({g(r['have'])} of {g(r['want'])})" if 'ours' not in r else f"{g(r['ratio'])} ({g(r['ours'])}, real {g(r['real'])})")+' | '+v)
            print('| '+', '.join(map(str,ids))+f' | {name} | {how} | '+' | '.join(c)+' |')
    json.dump(out,open(S+'isl/scoreboard.json','w'),indent=1)
    for n in N:
        by={};
        for ids,name,v,r in out[n]:
            for i in ids:by.setdefault(i,set()).add(v)
        K=lambda i:(isinstance(i,str),i);c=lambda x:sorted((i for i,v in by.items() if v-{None}=={x}),key=K);rest=sorted((i for i,v in by.items() if len(v-{None})>1),key=K);print('\n'+n,'| list entries counted',len([1 for v in by.values() if v-{None}]));[print('   %-32s %3d %s'%(x,len(c(x)),c(x))) for x in('as in nature','absent, as on most','too rare to tell','absent, though most have some','none','too few','too many')];print('   %-32s %3d %s'%('mixed',len(rest),rest))
