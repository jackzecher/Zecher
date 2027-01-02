"""The report's tables from evidence/coast/real.json and ours.json.  table.py FOLDER [RUN... for the time table]"""
import sys,json,numpy as np
from pathlib import Path
CELL={20:18.46,10:9.23,5:4.615,2:1.846,1:0.};f=lambda x:'0' if abs(x)<5e-4 else '%.2f'%x if x<.995 else '%.1f'%x if x<99.5 else '%.0f'%x
E=Path(sys.argv[1]);C=json.load(open(E/'real.json'))['coasts'];O=json.load(open(E/'ours.json'))
def real(m,k):return np.array([r[k] for r in C if abs(r['cell']-CELL[m])<.01 and r[k] is not None],float)
def pick(m,rock,fix=('none',)):return [o for o in O.values() if o['spacing_m']==m and o['rock']==rock and o['rules']=='adapted' and o['step']==1 and o['fix'] in fix]
def kept():
    L=[('islets','Islets at least 1 m high'),('inlets_20m','Inlets under 20 m wide'),('points_20m','Points under 20 m wide'),('inlets_40m','Inlets under 40 m wide'),('gullies_10','Gullies through the 10 m contour'),('pools','Hollows at tide level'),('cliff_5_in_10','Shore rising 5 m within 10 m'),('rough2_30','2 m roughness, slopes of 30 to 40 degrees'),('rough10_30','10 m roughness, same slopes')]
    print('| Share left | 2 m | 5 m | 10 m | 20 m |\n|---|---:|---:|---:|---:|')
    for k,n in L:b=real(1,k).mean();print(f'| {n} |',' | '.join('%.0f%%'%(100*real(m,k).mean()/b) for m in(2,5,10,20)),'|')
def beside():
    M=[('islets','Islets per km',1),('stacks','Stacks per km',1),('points_20m','Points under 20 m wide, per km',1),('inlets_20m','Inlets under 20 m wide, per km',1),('gullies_10','Gullies through the 10 m contour, per km',0),('pools','Hollows at tide level, per km',0),('rough2_30','2 m roughness, slopes of 30 to 40 degrees, m',0),('rough10_30','10 m roughness, same slopes, m',0),('cliff_10_in_20','Share of shore rising 10 m within 20 m',0)]
    n={r:[len(pick(m,r,ALL if r=='finer' else ('none',))) for m in(20,10,5,2)] for r in('today','finer')};print('Runs at 20, 10, 5 and 2 m: today\'s rock',n['today'],'| finer rock',n['finer'],'\n');print('| | | 20 m | 10 m | 5 m | 2 m |\n|---|---|---:|---:|---:|---:|')
    for k,t,split in M:
        print(f'| **{t}** | Real |',' | '.join(f(real(m,k).mean()) for m in(20,10,5,2)),'|')
        for r,l in(('today','Ours, today\'s rock'),('finer','Ours, finer rock')):
            c=[]
            for m in(20,10,5,2):
                q=pick(m,r,ALL if r=='finer' else ('none',))
                if not q:c.append('same' if m==20 else '');continue
                if split:z=np.array([o['split']['settled'][k] for o in q]).mean(0);c.append(f'{f(z[0])} + {f(z[1])}')
                else:c.append(f(np.mean([o['shore'][k] for o in q if o['shore'][k] is not None])))
            print(f'| | {l} |',' | '.join(c),'|')
def cost(N):
    print('| Processor seconds |',' | '.join(f"{O[n]['spacing_m']} m"+(', faster solver' if O[n]['solver']=='grouped' else '') for n in N),'|\n|---|'+'---:|'*len(N));row=lambda t,g:print(f'| {t} |',' | '.join(g(O[n]) for n in N),'|')
    row('Points',lambda o:f"{o['points']/1e6:.2f} million")
    for g in O[N[0]]['seconds']:row(g[0].upper()+g[1:],lambda o:'%.0f'%o['seconds'][g])
    row('**Total**',lambda o:'**%.0f**'%o['cpu_s']);row('Peak memory, GB',lambda o:'%.1f'%(o['peak_mib']/1024));row('Passes of the sand solver, near the end',lambda o:'%.0f'%o['passes'][-1]);row('Small steps of creep, most in one step',lambda o:'%.0f'%o['creep_steps'])
    b=pick(20,'today');t0=np.mean([o['cpu_s'] for o in b]);n0=b[0]['points'];print()
    for n in N:
        o=O[n]
        if o['spacing_m']<20:c=(o['cpu_s']-t0)/(o['points']-n0);full=.6e6*((20/o['spacing_m'])**2-1);print('%-6s %2d m, %s solver: %.2f ms per added point | this spacing everywhere: %.1f million points, %.1f h'%(n,o['spacing_m'],o['solver'],1e3*c,(n0+full)/1e6,(t0+c*full)/3600),'| 18 million points: %.1f h'%((t0+c*18e6)/3600) if o['spacing_m']==2 else '')
def large():
    K=(('land_km2','Land, km²'),('rock_mean_m','Mean height of rock, land and sea floor, m'),('sand_Mm3','Loose material, million m³'),('stream_8','Streams over 8 L/s, km per km²'),('bare_rock','Bare rock, share of land'),('falls60_3m','Falls of 3 m or more, steeper than 60 degrees'),('falls60_sea','of them straight into the sea'));print('| Lowest to highest run | 20 m | 10 m | 5 m | 2 m |\n|---|---:|---:|---:|---:|');g=lambda x:'%.0f'%x if x==round(x) else '%.2f'%x if x<10 else '%.1f'%x
    for k,t in K:print(f'| {t} |',' | '.join((lambda y:f'{g(min(y))} to {g(max(y))}')([o['ground'][k] for o in pick(m,'today')]) for m in(20,10,5,2)),'|')
def fix():
    G=[(20,'today'),(5,'today'),(5,'finer'),(2,'finer')];W=('lagoon first, then open water',);rg=lambda v,g:g(min(v)) if g(min(v))==g(max(v)) else f'{g(min(v))} to {g(max(v))}';n=lambda x:f'{x:,.0f}'
    print('| Without the fix → with it |',' | '.join(f"{m} m, {r} rock".replace('today rock',"today's rock") for m,r in G),'|\n|---|'+'---:|'*len(G))
    def row(t,g,h):print(f'| {t} |',' | '.join(rg([g(o) for o in pick(m,r)],h)+' → '+rg([g(o) for o in pick(m,r,W)],h) for m,r in G),'|')
    print('| Runs |',' | '.join(f'{len(pick(m,r))} → {len(pick(m,r,W))}' for m,r in G),'|')
    row('Loads over 50,000 m³ left on one point in the square',lambda o:len(o['heaps']['square']),n);row('Largest fresh heap there, m³',lambda o:round((o['heaps']['fresh'] or [[0]])[0][0],-2),n);row('Largest load left on one point on the island, m³',lambda o:float('%.2g'%o['heaps']['largest']['m3']),n)
    for k,t in(('inlets_20m','Inlets under 20 m wide, per km'),('islets','Islets of rock, per km'),('stacks','Stacks of rock, per km')):row(t,lambda o:(sum if k=='inlets_20m' else lambda z:z[0])(o['split']['settled'][k]),f)
    for k,t in(('gullies_10','Gullies through the 10 m contour, per km'),('pools','Hollows at tide level, per km')):row(t,lambda o:o['shore'][k],f)
ALL=('none','to open water','lagoon first, then open water')
def answer():
    G=[('Today, 20 m',pick(20,'today')),('2 m, rock as today',pick(2,'today')),('5 m, finer rock',pick(5,'finer',ALL)),('2 m, finer rock',pick(2,'finer',ALL))];rg=lambda v:f(min(v)) if f(min(v))==f(max(v)) else f'{f(min(v))} to {f(max(v))}';K=[('islets','Islets, ours of rock only',lambda o:o['split']['settled']['islets'][0]),('stacks','Stacks, ours of rock only',lambda o:o['split']['settled']['stacks'][0]),('gullies_10','Gullies through the 10 m contour',lambda o:o['shore']['gullies_10']),('inlets_20m','Narrow inlets',lambda o:sum(o['split']['settled']['inlets_20m'])),('rough2_30','2 m roughness of steep slopes, m',lambda o:o['shore']['rough2_30'])]
    print('| Per km of shore, lowest to highest run |',' | '.join(t for t,_ in G),'| Real coasts at 2 m, average (8 in 10) |\n|---|'+'---:|'*5);print('| Runs |',' | '.join(str(len(q)) for _,q in G),'| 20 coasts |')
    for k,t,g in K:z=real(2,k);print(f'| {t} |',' | '.join(rg([g(o) for o in q]) for _,q in G),f'| {f(z.mean())} ({f(np.quantile(z,.1))} to {f(np.quantile(z,.9))}) |')
    I=lambda q:[(r['height_m'],2*np.sqrt(r['m2']/np.pi)) for o in q for r in o['rock_islets'] if 60<=r['x']<1860 and 60<=r['y']<1860];W=json.load(open(E/'real_islets.json'))['1.846'];W=[(r[4],2*np.sqrt(r[3]/np.pi)) for r in W]
    for t,g in(('Height of islets, middle value, m',lambda z:f(np.median([h for h,w in z]))),('Their height over their width',lambda z:f(np.median([h/w for h,w in z])))):print(f'| {t} |',' | '.join(g(I(q)) if I(q) else 'none' for _,q in G),f'| {g(W)} |')
    for m in(5,2):
        q=pick(m,'finer',ALL);km=sum(o['shore']['coast_km'] for o in q);print(f'\n{m} m, finer rock: {len(q)} runs, {km:.1f} km of shore, rock islets per run',[len([r for r in o['rock_islets'] if 60<=r['x']<1860 and 60<=r['y']<1860]) for o in q],'of them stacks',[len([r for r in o['rock_islets'] if r['stack'] and 60<=r['x']<1860 and 60<=r['y']<1860]) for o in q],'rock drawings',[o['rock_draw'] for o in q],'average %.2f islets, %.2f stacks, %.2f gullies, %.2f inlets per km'%tuple(np.mean([g(o) for o in q]) for _,_,g in K[:4]))
if __name__=='__main__':
    print('#ANSWER');answer();print('#KEPT');kept();print('#BESIDE');beside();print('#COST');cost(sys.argv[2:] or ['m01-0','m02-0','m04-0','m10-0','m10-2']);print('#LARGE');large();print('#FIX');fix();print('#END')
