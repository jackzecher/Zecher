"""The report's tables from evidence/coast/real.json and ours.json.  table.py FOLDER [RUN... for the time table]"""
import sys,json,numpy as np
from pathlib import Path
CELL={20:18.46,10:9.23,5:4.615,2:1.846,1:0.};f=lambda x:'0' if abs(x)<5e-4 else '%.2f'%x if x<.995 else '%.1f'%x if x<99.5 else '%.0f'%x
E=Path(sys.argv[1]);C=json.load(open(E/'real.json'))['coasts'];O=json.load(open(E/'ours.json'))
def real(m,k):return np.array([r[k] for r in C if abs(r['cell']-CELL[m])<.01 and r[k] is not None],float)
def pick(m,rock):return [o for o in O.values() if o['spacing_m']==m and o['rock']==rock and o['rules']=='adapted' and o['step']==1 and not o.get('carried')]
def kept():
    L=[('islets','Islets at least 1 m high'),('inlets_20m','Inlets under 20 m wide'),('points_20m','Points under 20 m wide'),('inlets_40m','Inlets under 40 m wide'),('gullies_10','Gullies through the 10 m contour'),('pools','Hollows at tide level'),('cliff_5_in_10','Shore rising 5 m within 10 m'),('rough2_30','2 m roughness, slopes of 30 to 40 degrees'),('rough10_30','10 m roughness, same slopes')]
    print('| Share left | 2 m | 5 m | 10 m | 20 m |\n|---|---:|---:|---:|---:|')
    for k,n in L:b=real(1,k).mean();print(f'| {n} |',' | '.join('%.0f%%'%(100*real(m,k).mean()/b) for m in(2,5,10,20)),'|')
def beside():
    M=[('islets','Islets per km',1),('stacks','Stacks per km',1),('points_20m','Points under 20 m wide, per km',1),('inlets_20m','Inlets under 20 m wide, per km',1),('gullies_10','Gullies through the 10 m contour, per km',0),('pools','Hollows at tide level, per km',0),('rough2_30','2 m roughness, slopes of 30 to 40 degrees, m',0),('rough10_30','10 m roughness, same slopes, m',0),('cliff_10_in_20','Share of shore rising 10 m within 20 m',0)]
    n={r:[len(pick(m,r)) for m in(20,10,5,2)] for r in('today','finer')};print('Runs at 20, 10, 5 and 2 m: today\'s rock',n['today'],'| finer rock',n['finer'],'\n');print('| | | 20 m | 10 m | 5 m | 2 m |\n|---|---|---:|---:|---:|---:|')
    for k,t,split in M:
        print(f'| **{t}** | Real |',' | '.join(f(real(m,k).mean()) for m in(20,10,5,2)),'|')
        for r,l in(('today','Ours, today\'s rock'),('finer','Ours, finer rock')):
            c=[]
            for m in(20,10,5,2):
                q=pick(m,r)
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
if __name__=='__main__':
    print('#KEPT');kept();print('#BESIDE');beside();print('#COST');cost(sys.argv[2:] or ['m01-0','m02-0','m04-0','m10-0','m10-2']);print('#LARGE');large();print('#END')
