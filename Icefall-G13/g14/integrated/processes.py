"""Consolidate process logs, require complete histories, preserve the largest failures."""
import argparse,json
from pathlib import Path
import numpy as np
from trial import SEEDS,write,digest

def read(folder):
    rows=[json.loads(s) for s in (folder/'steps.jsonl').read_text().splitlines()]
    if not rows:raise ValueError('empty')
    count=rows[-1]['step']
    if [r['step'] for r in rows]!=list(range(rows[0]['step'],count+1)):
        raise ValueError('step gap')
    stage=json.loads((folder/'start.json').read_text())['through']
    meta=json.loads((folder/f'stage{stage}.json').read_text())
    if count!=meta['step']:raise ValueError('partial')
    return rows

def pressure(rows):
    ice=[r['pressure'] for r in rows if 'pressure' in r]
    if not ice:return None
    def sumdict(a):return {k:float(sum(r[k] for r in a)) for k in a[0] if not isinstance(a[0][k],dict)}
    return dict(total=sumdict(ice),**{k:sumdict([r[k] for r in ice])
                                     for k in ('unloaded','hydraulic','pure','air')})

def report(folder):
    rows=read(folder)
    start=json.loads((folder/'start.json').read_text())
    item=dict(seed=int(folder.name),model=start['model'],through=start['through'],start=rows[0]['step'],
              end=rows[-1]['step'],count=len(rows),steps_sha256=digest(folder/'steps.jsonl'))
    item['pressure']=pressure(rows)
    for label in ('allowed_m3','ice_rock_m3','disk_rock_m3','disk_failed_rock_m3',
                  'fresh_m3','failed_work_or_pressure_m3','adverse_pressure_m3'):
        item['unrestricted_'+label]=float(sum(r.get(label,0.) for r in rows))
    for name in ('delivery','net_marine'):
        def rise(r):
            a=r[name]
            return a['rise'] if 'rise' in a else a
        candidates=[i for i,r in enumerate(rows) if name in r]
        idx=max(candidates,key=lambda i:rise(rows[i])['change_m'])
        row=rows[idx]
        follow=rows[idx+1].get('follow') if idx+1<len(rows) else None
        if follow is not None and follow['i']!=rise(row)['i']:follow=None
        item[name]=dict(n=len(candidates),worst=rise(row),date=row['time'],step=row['step'],
            sea=row['sea'],end=row.get('end'),orphan=row.get('orphan'),follow=follow,
            rises_over_500m=sum(rise(rows[i])['change_m']>500. for i in candidates))
    if 'orphan' in rows[0]:
        a=[r['orphan'] for r in rows]
        item['coast']=dict(**{k:float(sum(t.get(k,0) for t in a)) for k in
              ('input_m3','exported_m3','blocked_m3','river_m3','grounded_m3','moved_m3')},
              max_balance_m3=max(abs(t['balance_m3']) for t in a),
              max_stock_error_m3=max(abs(t.get('stock_error_m3',0)) for t in a),
              max_sweeps=max(t.get('sweeps',0) for t in a),
              highest_end_m=max(t['end']['summit_m'] for t in rows))
    item['floor']=min(rows,key=lambda r:r['disk_min_rock_m'])['disk_min_rock_m']
    item['end_floor']=rows[-1]['disk_min_rock_m']
    item['end_cover']=rows[-1]['disk_floor_cover_m']
    for name in ('match.json','pressure.json'):
        if (folder/name).exists():item[name]=json.loads((folder/name).read_text())
    return item

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('folders',type=Path,nargs='+')
    args=p.parse_args()
    result=[]
    for folder in args.folders:
        if int(folder.name) not in SEEDS:raise ValueError('development histories only')
        summary=report(folder)
        result.append(summary)
        print(folder.parent.name,folder.name,summary['count'],summary['net_marine']['worst']['change_m'])
    write(args.out,result)
