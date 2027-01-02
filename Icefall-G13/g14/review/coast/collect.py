"""Gather every run and every real coast into two small files, from which table.py and chart.py work.  collect.py OUTFOLDER"""
import sys,json,glob,os
from pathlib import Path
import where
W=where.WORK;out=Path(sys.argv[1]);SP={1:20,2:10,4:5,10:2};R=[]
short=lambda x:{k:short(v) for k,v in x.items()} if isinstance(x,dict) else [short(v) for v in x] if isinstance(x,list) else float('%.4g'%x) if isinstance(x,float) else x
for f in glob.glob(str(W/'real/feat-*.json')):R+=json.load(open(f))
C=json.load(open(W/'real/coasts.json'));real=dict(survey='Southland LiDAR 1 m DEM (2020-2024), Toitu Te Whenua Land Information New Zealand, producer Aerial Surveys, licensor Environment Southland, CC BY 4.0',corners_epsg2193=[[c['x0'],c['y1']] for c in C],coasts=sorted(R,key=lambda r:(r['cell'],r['coast'])))
G={'sand spreading':['c:spread_pc'],'sand drift':['c:drift','p:hop','p:lower'],'soil creep':['c:creep','c:creep_mix'],'landslides':['c:slides','c:repose','c:slips','c:slips_mix'],'rivers':['c:route','c:fluvial13','c:accum','c:lateral','c:lateral_mix','c:g14_maxgrade','c:g14_grid','c:g14_adjacent','c:shed','c:mouths13','c:chutes'],'beach line':['c:shoreface','c:shoreface_mix','c:shoreface_fast'],'mesh, once':['p:mesh','p:transfer']};ours={}
for d in sorted(glob.glob(str(W/'runs/*'))):
    if not all(os.path.exists(f'{d}/{x}.json') for x in('report','settled','own','heaps','rocks')):continue
    n=os.path.basename(d);r=json.load(open(d+'/report.json'));s=json.load(open(d+'/settled.json'));L=[json.loads(x)['orphan'] for x in open(d+'/steps.jsonl')]
    if 'all' not in s:continue
    t={g:sum(r['parts'].get(k,{'cpu':0})['cpu'] for k in v) for g,v in G.items()};t['everything else']=r['cpu_s']-sum(t.values())
    ours[n]=dict(spacing_m=SP[max(r['m'],1)],draw=r['draw'],rock='finer' if r.get('rock') else 'today',rock_draw=r.get('rockdraw',0),step=r['dt'],settle_every_step=n.startswith('h04s'),fix={'o':'to open water','g':'lagoon first, then open water','k':'lagoon first, then open water'}.get(n[0],'none'),rules='unchanged' if r.get('naive') else 'adapted',solver='grouped' if r.get('fast') else 'engine',points=r['nodes'],steps=r['steps'],cpu_s=r['cpu_s'],wall_s=r['wall_s'],peak_mib=r['peak_mib'],seconds=t,passes=[h[4] for h in r['history']][::8],creep_steps=max(h[3] for h in r['history']),rock_islets=[dict(x=q[0],y=q[1],m2=q[2],height_m=q[3],rock_m=q[4],stack=q[5]) for q in json.load(open(d+'/rocks.json'))],heaps=json.load(open(d+'/heaps.json')),blocked_m3=sum(x.get('blocked_m3',0) for x in L),delivered_m3=sum(x.get('input_m3',0) for x in L),shore=s['all'],split={k:s[k] for k in('ended','settled','no_roots')},ground=json.load(open(d+'/own.json')))
out.mkdir(exist_ok=True);(out/'real.json').write_text(json.dumps(short(real),separators=(',',':'))+'\n');(out/'ours.json').write_text(json.dumps(short(ours),indent=1)+'\n');print(len(real['coasts']),'counts of real coasts |',len(ours),'runs:',*ours)
