"""Reduce signed interval records and compare alternate clocks on native support."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import argparse
import csv
import gzip
import io
import json
import shutil
import numpy as np
from controls import native,emit
from field import inputs,designs
from model import S,F,B,C
from patches import DEFAULT,HERE,VALLEY,SEEDS,SELECTED,mesh,tags,digest

EVIDENCE=HERE/'evidence'
MATERIAL=['water','sand','granules']
CELL=MATERIAL+['ground_sand','ground_granules','mom_x','mom_y']
PATCH=CELL[:5]+['total_sand','total_granules']+CELL[5:]


def read(path):
    return json.loads(path.read_text())


def table(path,rows,rounding=True):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=fields,lineterminator='\n')
    writer.writeheader()
    for row in rows:
        obj=native(row)
        if rounding:
            obj={k:format(v,'.10g') if isinstance(v,float) else v for k,v in obj.items()}
        writer.writerow(obj)
    raw=buf.getvalue().encode()
    if path.suffix=='.gz':
        raw=gzip.compress(raw,compresslevel=9,mtime=0)
    path.write_bytes(raw)


def attach(row,key,names,values):
    if values is None:
        values=[None]*len(names)
    if len(names)!=len(values):
        raise ArithmeticError('wrong field count for '+key)
    row.update({key+'_'+name:x for name,x in zip(names,values)})
    return row


def compact(case):
    result=dict(key=case['key'],status=case['status'],why=case.get('reason'))
    for k in ('seed','label','scenario','radius','division','dt','variant','efficiency'):
        result[k]=case[k]
    if case['status']!='integrated':
        return result
    obs=case['observations']
    final=obs[-1]
    location=final['spatial']
    budget=[o['hydraulics'] for o in obs]
    check=[o['check'] for o in obs]
    def total(k):return sum(b[k] for b in budget)
    def worst(k):return max(b[k] for b in budget)
    def overall(k):return np.asarray([e[k] for e in check]).sum(0)
    for k in ('triangles','aperture','rate','funded','cap','axis_elevation','initial_water','archive_solid'):
        result[k]=case.get(k)
    grant=case['funded']
    result.update(admitted=final['total_in'],withheld=final['withheld'],
                  head_mean=total('ArriveWork')/final['total_in'] if final['total_in'] else None,
                  head_peak=worst('EntryPeak') if final['total_in'] else None)
    for name in ('entry_xy','exit_xy'):
        point=location[name] if name in location else None
        attach(result,name[:-3],['x','y'],point)
        if point is not None and name=='entry_xy':
            result['offset']=np.linalg.norm(point)
    for name in ('edge','planes'):
        attach(result,name,['min','max'],location.get(name))
    attach(result,'beyond',['min','max'],[x[0]/grant for x in location['exit_beyond']]
           if 'exit_beyond' in location else None)
    attach(result,'out',MATERIAL,final['total_out'])
    attach(result,'store',MATERIAL,final['check']['store'])
    for name in ('pickup','deposit','bed'):
        attach(result,name,MATERIAL[1:],overall(name))
    for k in ('margins','same_aperture'):
        attach(result,k,MATERIAL,location[k])
    for name in ('across','back','arrival','leave'):
        attach(result,name+'10',MATERIAL,location['lateral'][1][name])
    for name in ('first','peak_exit','mean_arrival','mean_departure'):
        result[name]=final[name]
    attach(result,'travel',['01','10','50'],final['passage'])
    for o in obs:
        suffix=str(int(o['at'])) if o is not final else 'end'
        result['out_share_'+suffix]=o['total_out'][0]/grant
        result['gap_'+suffix]=o['morphology']['gap']
        result['wet_'+suffix]=o['wet_area']
    for k in ('incision','aggradation','net','cut_depth','fill_depth','centimetre_area','step'):
        result[k]=final['morphology'][k]
    for k in ('MaximumC','MaximumSpeed','MaxLocalRatio','Residual','ResidualDry','TinyWater',
              'MaxPower','PeakIncrease','CeilingDefeat','InletResidual'):
        result[k]=worst(k)
    for k in ('Unresolved','InletUnresolved','Stalled','InletWithheld','Exchanges','BlockFaces',
              'BlockRetry','Defect','Backflow','WetAreaTime','WaterThick','VolumeTime',
              'ArriveWork','LeaveWork','DragWork','LiftCost','MoveS','Rise','Drop'):
        result[k]=total(k)
    for k in ('balance','omitted','losses'):
        result[k]=overall(k)
    result['min_balance']=min(e['balance'] for e in check)
    result['cell_fails']=overall('cells_failed').sum()
    result['patch_fails']=overall('patch_failed').sum()
    result['lateral_fails']=overall('lateral_failed').sum()
    result['energy_fails']=overall('hydraulic_failed')+overall('material_failed')
    return result


def interval(case,obs):
    row=dict(key=case['key'],start=obs['from_s'],end=obs['at'])
    check=obs['check']
    for name in ('input','output','store'):
        attach(row,name,MATERIAL,check[name])
    for name in ('pickup','deposit','bed'):
        attach(row,name,MATERIAL[1:],check[name])
    for name in ('patch_error','patch_scale','patch_failed'):
        attach(row,name,PATCH,check[name])
    for name in ('cell_error','cell_scale','cell_ratio','cells_failed'):
        attach(row,name,CELL,check[name])
    for name in ('supply_error','hydraulic_error','material_error','balance','losses',
                 'energy_scale','omitted','actual_work','hydraulic_failed','material_failed'):
        row[name]=check[name]
    return row


def spatial(case,obs):
    row=dict(key=case['key'],at=obs['at'])
    for k in ('total_in','withheld','first','mean_arrival','mean_departure','peak_exit',
              'wet_area','max_speed','max_depth'):
        row[k]=obs[k]
    row.update(obs['morphology'])
    spatial=obs['spatial']
    attach(row,'out',MATERIAL,obs['total_out'])
    for name in ('margins','same_aperture'):
        attach(row,name,MATERIAL,spatial[name])
    for name in ('entry_xy','exit_xy'):
        attach(row,name,['x','y'],spatial.get(name))
    for name in ('edge','planes'):
        attach(row,name,['min','max'],spatial.get(name))
    for name in ('exit_beyond','stored_beyond'):
        if name in spatial:
            for j,side in enumerate(('low','high')):
                attach(row,name+'_'+side,MATERIAL,spatial[name][j])
    for cv in spatial['lateral']:
        for name in ('across','back','arrival','leave','change','error','scale','ground'):
            attach(row,str(int(cv['width']))+'_'+name,
                   MATERIAL[1:] if name=='ground' else MATERIAL,cv[name])
    attach(row,'lateral_failed',MATERIAL,obs['check']['lateral_failed'])
    return row


def records(work):
    matrix=read(work/'matrix.json')
    manifest=read(work/'manifest.json')
    if manifest['matrix']!=digest(work/'matrix.json'):
        raise ValueError('changed matrix')
    stable=inputs(work)
    if matrix['cases']!=designs(stable):
        raise ValueError('different cases')
    rows=[]
    for spec,status in zip(matrix['cases'],manifest['cases'],strict=True):
        if spec['key']!=status['key']:
            raise ValueError('unexpected order')
        if 'report' not in status:
            rows.append(dict(spec,status=status['status']))
            continue
        path=work/(spec['key']+'.json')
        if digest(path)!=status['report']:
            raise ValueError('changed report')
        row=read(path)
        if row['status']=='integrated':
            if row['build']!=matrix['build'] or row['snapshots']!=digest(path.with_suffix('.npz')):
                raise ValueError('changed trajectory')
        rows.append(row)
    return rows


def collect(work,tag,evidence):
    rows=records(work)
    summary=[compact(row) for row in rows]
    for seed in SEEDS:
        table(evidence/f'{tag}-{seed}.csv',[r for r in summary if r['seed']==seed])
    shutil.copyfile(work/'manifest.json',evidence/(tag+'-manifest.json'))
    shutil.copyfile(work/'matrix.json',evidence/(tag+'-matrix.json'))
    pairs=[(row,time) for row in rows for time in row.get('observations',[])]
    books={'balances':([interval(*pair) for pair in pairs],180),
           'work':([dict(key=r['key'],start=o['from_s'],end=o['at'],
                         **o['hydraulics']) for r,o in pairs],200),
           'terrain':([spatial(*pair) for pair in pairs],125)}
    for kind,(book,size) in books.items():
        for j,start in enumerate(range(0,len(book),size),1):
            table(evidence/f'{tag}-{kind}-{j:02}.csv.gz',book[start:start+size],False)
    print(tag,Counter(r['status'] for r in rows),flush=True)
    return summary,rows


def parent_maps(work,item,row):
    seed,d=row['seed'],row['division']
    m=mesh(work,seed,item,d)
    base=mesh(work,seed,item,1)
    xy=m.x[m.conn[m.boundary,2:],:2]
    parent=base.x[base.conn[base.boundary,2:],:2]
    match=np.stack([tags(m.x,m.conn[m.boundary,2:],[e]) for e in parent],1)
    if not (match.sum(1)==1).all() or not (match.sum(0)==d).all():
        raise ValueError('unmatched native face')
    with np.load(work/(row['key']+'.npz'),allow_pickle=False) as f:
        surface=f['state_4']
        changes=surface[:,S.B0:].sum(1)
        by_native=changes.reshape(-1,d*d).sum(1)
        fixed=f['state_3'][:,S.V].reshape(-1,d*d).sum(1)
        endpoint=sum(f[f'face_{j}'][m.boundary,F.SendV] for j in range(5))
        exit_volumes=match.T@endpoint
    grant=row['funded']
    terminal=np.r_[exit_volumes,row['store_water'],row['withheld']]/grant
    np.testing.assert_allclose(terminal.sum(),1.,rtol=1.e-11,atol=1.e-11)
    np.testing.assert_allclose(by_native.sum(),row['net'],rtol=1.e-11,atol=1.e-11)
    return dict(end=terminal,ground=by_native,at120=fixed/grant)


def compare(a,b,cache):
    A,B=cache[a['key']],cache[b['key']]
    if a['funded']!=b['funded'] or a['radius']!=b['radius']:
        raise ValueError('incompatible controls')
    x=[a['exit_x'],a['exit_y']]
    y=[b['exit_x'],b['exit_y']]
    centroid=None if None in x+y else np.linalg.norm(np.subtract(x,y))
    return dict(exit_TV=abs(A['end']-B['end']).sum()*.5,
                water120_L1=abs(A['at120']-B['at120']).sum(),
                bed_L1=abs(A['ground']-B['ground']).sum(),
                exit_displacement=centroid,
                **{k:abs(b[k]-a[k]) for k in ('incision','aggradation','out_sand','out_granules',
                                             'out_share_120','out_share_end','gap_120','cut_depth')})


def uncertainty(work,summary,evidence):
    stable=inputs(work)
    cache={}
    pairs=[]
    bounds=[]
    ok=[r for r in summary if r['status']=='integrated' and r['radius']==60]
    for r in ok:
        if r['scenario']=='day54':
            continue
        item=stable[r['seed'],r['label'],r['radius']]
        cache[r['key']]=parent_maps(work,item,r)
    pools={(i,k) for (i,k,d),item in stable.items() if d==60 and item['pool']}
    sets=[(i,k,'pool') for i,k in sorted(pools)]
    sets.extend((i,k,'day268') for i in SEEDS for k in SELECTED)
    for seed,label,kind in sets:
        all_rows=[r for r in summary if (r['seed'],r['label'],r['scenario'])==(seed,label,kind)]
        subset=[r for r in all_rows if r['key'] in cache]
        if kind=='pool':
            fine=max(r['division'] for r in all_rows)
            chosen=lambda r:r['division']==fine and r['dt']==.025
            numeric=lambda r:r['variant']=='mobile'
            reference=lambda r:chosen(r) and numeric(r)
            fixed=lambda r:chosen(r) and r['variant']=='fixed'
        else:
            numeric=lambda r:r['variant'] in ('primary','native','refined','clock','reverse')
            reference=lambda r:r['variant']=='primary'
            fixed=lambda r:r['variant']=='fixed'
        acceptable=list(filter(numeric,subset))
        required=list(filter(numeric,all_rows))
        A=next(filter(reference,subset),None)
        Z=next(filter(fixed,subset),None)
        row=dict(seed=seed,label=label,scenario=kind,numerical=len(acceptable),planned=len(required),
                 complete=bool(len(required)==len(acceptable) and A and Z))
        spread=[compare(a,b,cache) for a,b in combinations(acceptable,2)]
        if A and Z and spread:
            signal=compare(A,Z,cache)
            for key,value in signal.items():
                if value is None or any(x[key] is None for x in spread):
                    continue
                envelope=max(x[key] for x in spread)
                row[key+'_mobile']=value
                row[key+'_range']=envelope
        bounds.append(row)
        if A:
            for r in subset:
                if r is not A:
                    pairs.append(dict(reference=A['key'],other=r['key'],**compare(A,r,cache)))
        if kind=='pool':
            for a in acceptable:
                b=next((r for r in subset if r['division']==a['division'] and
                        r['dt']==a['dt'] and r['variant']=='fixed'),None)
                if b and a is not A:
                    pairs.append(dict(reference=a['key'],other=b['key'],**compare(a,b,cache)))
    table(evidence/'changes.csv',pairs)
    table(evidence/'uncertainty.csv',bounds)


def earlier(summary,evidence):
    rows=[]
    for seed in SEEDS:
        old=read(VALLEY/'evidence'/f'{seed}-release.json')
        for r in old['records']:
            data=dict(seed=seed,label=r['label'],division=r['division'],dt=r['dt'],
                      method='storage',first=r['first_exit'])
            for o in r['observations']:
                suffix=str(int(o['at']))
                data['gap_'+suffix]=o['gap']
                data['out_'+suffix]=o['exported'][0]
            attach(data,'distance',['low','high'],r['edge'])
            rows.append(data)
    for item in summary:
        if item['scenario']=='pool' and item['status']=='integrated':
            data=dict(seed=item['seed'],label=item['label'],division=item['division'],dt=item['dt'],
                      method=item['variant'],first=item['first'])
            for t in (1,10,30,120,360):
                suffix='end' if t==360 else str(t)
                data['gap_'+str(t)]=item['gap_'+suffix]
                data['out_'+str(t)]=item['out_share_'+suffix]
            attach(data,'distance',['low','high'],[item['edge_min'],item['edge_max']])
            rows.append(data)
    table(evidence/'pools.csv',rows)


def reconcile(base,old,new,evidence):
    pairs=[]
    for a,b in zip(old,new,strict=True):
        if a['key']!=b['key']:
            raise ValueError('different matrix')
        row=dict(key=a['key'],original=a['status'],conditioned=b['status'])
        if a['status']==b['status']=='integrated':
            for key in ('admitted','withheld','out_water','out_sand','out_granules','incision',
                        'aggradation','cut_depth','fill_depth','gap_120','out_share_120',
                        'out_share_end','MaximumC','MaximumSpeed','balance','exit_x','exit_y'):
                if a.get(key) is not None and b.get(key) is not None:
                    row[key]=b[key]-a[key]
        pairs.append(row)
    table(evidence/'replay.csv',pairs)
    ref=read(base/'controls.json')['floor']
    corrected=base/'conditioned'
    tests=[]
    for row in records(corrected):
        if row['status']!='integrated':
            continue
        with np.load(corrected/(row['key']+'.npz'),allow_pickle=False) as f:
            for j,o in enumerate(row['observations']):
                check=o['check']
                cell=abs(f[f'cell_error_{j}'])>.001*f[f'cell_scale_{j}']+np.array(ref['cell_error'])
                patch=abs(np.array(check['patch_error']))>.001*np.array(check['patch_scale'])+ref['patch_error']
                test=dict(key=row['key'],at=o['at'],cell_original=int(cell.sum()),
                          cell_new=sum(check['cells_failed']),patch_original=int(patch.sum()),
                          patch_new=sum(check['patch_failed']))
                for key in ('hydraulic','material'):
                    test[key+'_original']=int(abs(check[key+'_error'])>
                                               .001*check['energy_scale']+ref[key+'_error'])
                    test[key+'_new']=check[key+'_failed']
                test['lateral_original']=sum(int((abs(np.asarray(z['error']))>
                    .001*np.asarray(z['scale'])+np.array(ref['patch_error'])[[0,5,6]]).sum())
                    for z in o['spatial']['lateral'])
                test['lateral_new']=sum(check['lateral_failed'])
                tests.append(test)
    table(evidence/'floors.csv.gz',tests)


def report(work,evidence):
    evidence.mkdir(exist_ok=True,parents=True)
    for name in ('281115-inputs.json','321492-inputs.json','controls.json'):
        shutil.copyfile(work/name,evidence/name)
    original,old=collect(work,'reference',evidence)
    later=work/'conditioned'
    if (later/'manifest.json').exists():
        updated,new=collect(later,'conditioned',evidence)
        reconcile(work,original,updated,evidence)
        for src,dst in [('trace/diagnostic.json','diagnostic.json'),
                        ('conditioned/controls.json','conditioned-controls.json'),
                        ('conditioned/small.json','small.json')]:
            shutil.copyfile(work/src,evidence/dst)
        uncertainty(later,updated,evidence)
        earlier(updated,evidence)
    else:
        uncertainty(work,original,evidence)
        earlier(original,evidence)
    for path in sorted(evidence.iterdir()):
        size=path.stat().st_size
        print(path.name,size)
        if size>=150_000:
            raise ValueError('split evidence file '+path.name)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=DEFAULT)
    parser.add_argument('--evidence',type=Path,default=EVIDENCE)
    args=parser.parse_args()
    report(args.work,args.evidence)
