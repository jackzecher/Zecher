"""Readable comparison of the current and archived development runs."""
from pathlib import Path
import json,csv,argparse
ROOT=Path(__file__).resolve().parents[1]
def load(folder,seed,kind):
    path=folder/f'{seed}-{kind}.json'
    return json.loads(path.read_text()) if path.is_file() else {}

def display(v):
    if isinstance(v,str):return v
    if isinstance(v,int):return str(v)
    if isinstance(v,float):return f'{v:.4f}' if abs(v)>=.001 else f'{v:.3g}'
    return 'UNVERIFIED'
def produce(out,seeds):
    table=[]
    for seed in seeds:
        old=load(out/'g12',seed,'audit');new=load(out,seed,'audit')
        of=load(out/'g12',seed,'fine');nf=load(out,seed,'fine')
        def append(k,a,b):
            table.append((seed,k,a,b))
        for section in ('table60','grid20'):
            keys=old.get(section,{}) or new.get(section,{})
            for k in keys:
                append(f'{section} {k}',old.get(section,{}).get(k),new.get(section,{}).get(k))
        for k in old.get('screens',{}) or new.get('screens',{}):
            a=old.get('screens',{}).get(k,{});b=new.get('screens',{}).get(k,{})
            append(f'B1 {k}',a.get('value'),b.get('value'))
            append('Ratio to control median',a.get('ratio'),b.get('ratio'))
            append('Screen',a.get('verdict'),b.get('verdict'))
        append('Five macro screens passed',old.get('macro_passes'),new.get('macro_passes'))
        for typ in ('gentle','steep'):
            k='largest_km2' if typ=='gentle' else 'largest_cells'
            append(f'Mixed {typ} {k}',old.get('mixed',{}).get(typ,{}).get(k),new.get('mixed',{}).get(typ,{}).get(k))
            append('Screen',old.get('mixed',{}).get(typ+'_screen'),new.get('mixed',{}).get(typ+'_screen'))
        for label in ('rank','random'):
            for scale in ('p75_2m','p75_10m'):
                a=of.get('result',{}).get(label,{}).get(scale,{})
                b=nf.get('result',{}).get(label,{}).get(scale,{})
                append(f'R2 {label} {scale} ratio',a.get('ratio'),b.get('ratio'))
                append('Screen',a.get('verdict'),b.get('verdict'))
        for cut in (60,400):
            k=f'above_{cut}m'
            pa=old.get('macro',{}).get('profiles',{}).get(k,{})
            pb=new.get('macro',{}).get('profiles',{}).get(k,{})
            append(f'Profiles above {cut} m',pa.get('sections_n'),pb.get('sections_n'))
            for field in ('left','right','mean_of_sides'):
                append('Median 720 m shoulder rise, m, '+field,pa.get(field,{}).get('median_m'),pb.get(field,{}).get('median_m'))
            append('Median 300 m small minus large tributary rise, m',pa.get('all_junctions',{}).get('small_minus_large',{}).get('median_m'),pb.get('all_junctions',{}).get('small_minus_large',{}).get('median_m'))
        for group in ('flow','ledgers','timing','littoral'):
            for k,v in new.get(group,{}).items():
                if not isinstance(v,list):append(f'{group} {k}',None,v)
    header=['Development seed','Metric','Archived Gen12','Current run']
    with (out/'comparison.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(table)
    rows=['# Development measurements','',
          'The 60 m macro screens use matching 23.04 km windows and frozen Copernicus controls. '
          'The 20 m counts use a 25.6 km field. The archived lake mask omits shallow water. '
          'See the protocol for the unrounded grids and check limitations. '
          'R2 uses the final viewer sampler and the inherited provisional rank. Missing measurements remain unverified. '
          'Profiles and peak counts are descriptive. River supply checks cover the final saved annual routing network. '
          'A current run can differ in its geological history or temporal resolution. These are development seeds only.',
          '', '| '+' | '.join(header)+' |','|---|---|---:|---:|']
    for row in table:rows.append('| '+' | '.join(display(v) for v in row)+' |')
    (out/'comparison.md').write_text('\n'.join(rows)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'evidence'/'validation')
    p.add_argument('--seeds',nargs='+',default=['281115','321492'])
    a=p.parse_args()
    produce(a.out,a.seeds)
