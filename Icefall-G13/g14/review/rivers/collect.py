"""Gather every river run and every real square into two small files.  collect.py OUTFOLDER"""
import sys,json,glob,os,numpy as np
from pathlib import Path
W=Path(os.environ['COAST_WORK'])/'riv';sys.path.insert(0,str(W/'code'));import riverfeat as R,shape
out=Path(sys.argv[1]);SP={1:20,2:10,4:5,10:2};KIND={'s':'steep','m':'mountain','l':'lowland'}
short=lambda x:{k:short(v) for k,v in x.items()} if isinstance(x,dict) else [short(v) for v in x] if isinstance(x,list) else float('%.4g'%x) if isinstance(x,float) else x
rough=lambda z:dict(zip(['%d m'%(2*w) for w in shape.W],[float(v) for v in shape.rough(z.astype(float))]))
D=json.load(open(W/'real/rivers.json'));real=[]
for f in sorted(glob.glob(str(W/'real/rf-*.json'))):real+=json.load(open(f))
cache=out/'real_rough.json';H=json.load(open(cache)) if cache.exists() else {}
for i in range(len(D)):
    if str(i) not in H:H[str(i)]=rough(R.real(i)[0])
out.mkdir(parents=True,exist_ok=True);cache.write_text(json.dumps(short(H)))
for q in real:
    q['kind']=D[q['square']]['kind'];q['cell_m']={0.:1,1.846:1.8,4.615:4.6,18.46:18.5}[q.pop('cell')]
    if q['cell_m']==1:q['rough_m']=H[str(q['square'])]
runs={}
for d in sorted(glob.glob(str(W/'runs/*/report.json'))):
    n=d.split('/')[-2];r=json.load(open(d));p=Path(d).parent
    for f in sorted(p.glob('rf-*.json')):
        kind=f.stem[3:];sq=p/('square.npz' if (p/f'square{kind}.npz').exists()==False else f'square{kind}.npz');q=json.load(open(f));q=q[0] if isinstance(q,list) else q;c=p/f'rough-{kind}.json'
        if not c.exists() or c.stat().st_mtime<sq.stat().st_mtime:c.write_text(json.dumps(rough(R.ours(str(sq))[0])))
        runs[n if sq.name=='square.npz' else n+'/'+kind]=dict(kind=kind,spacing_m=SP[max(r['m'],1)],draw=r['draw'],rules=r.get('river') or 'old',rock=r.get('rock') or 'today',rock_draw=r.get('rockdraw',0),years={52:22000,103:60000,183:200000}.get(r['steps'],r['steps']),cpu_s=r['cpu_s'],wall_s=r['wall_s'],points=r['nodes'],counts=q,rough_m=json.loads(c.read_text()))
keys=('square','x0','y1','kind');(out/'real.json').write_text(json.dumps(short(dict(survey='Southland LiDAR 1 m DEM (2020-2024), Toitu Te Whenua Land Information New Zealand, producer Aerial Surveys, licensor Environment Southland, CC BY 4.0',corners_epsg2193=[[c.get('x0'),c.get('y1'),c['kind']] for c in D],squares=sorted(real,key=lambda q:(q['cell_m'],q['square'])))),separators=(',',':'))+'\n')
(out/'ours.json').write_text(json.dumps(short(runs),indent=1)+'\n');print(len(real),'counts of real squares |',len(runs),'runs:',*runs)
