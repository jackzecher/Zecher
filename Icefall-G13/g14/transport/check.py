"""Verify the compact public observations with standard Python alone."""
from collections import Counter
from pathlib import Path
import csv
import gzip
import json
import math
from condition import HERE,variant,sha

E=HERE/'evidence'
V=HERE.parent/'valley/evidence'
MAT=['water','sand','granules']
PATCH=MAT+['ground_sand','ground_granules','total_sand','total_granules','mom_x','mom_y']


def require(ok,label):
    if not ok:
        raise ArithmeticError(label)


def read(name):
    return json.loads((E/name).read_text())


def table(name):
    path=E/name
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'rt',newline='') as source:
        yield from csv.DictReader(source)


def source_hash(name,later):
    if name.endswith('-inlet.json'):
        data=(V/name).read_bytes()
    elif name.endswith('-inputs.json'):
        data=(E/name).read_bytes()
    elif name=='controls.json':
        data=(E/('conditioned-controls.json' if later else name)).read_bytes()
    else:
        data=(HERE/name).read_bytes()
    if later and name=='CLOCK.md':
        data+=b'\n'+(HERE/'CONDITION.md').read_bytes()
    return sha(data)


def index(tag,kind):
    rows={}
    for chunk in sorted(E.glob(f'{tag}-{kind}-*.csv.gz')):
        for row in table(chunk.name):
            k=(row['key'],float(row.get('end',row.get('at'))))
            require(k not in rows,'duplicate interval')
            rows[k]=row
    return rows


def close(x,y,scale):
    require(math.isfinite(x+y) and abs(x-y)<=2.e-13+2.e-8*abs(scale),'rounded total')


def verify(tag):
    later=tag=='conditioned'
    matrix=read(tag+'-matrix.json')
    data=read(tag+'-manifest.json')
    controls=read('conditioned-controls.json' if later else 'controls.json')
    require(sha((E/(tag+'-matrix.json')).read_bytes())==data['matrix'],'manifest')
    for name,digest in matrix['sources'].items():
        require(source_hash(name,later)==digest,name)
    require(matrix['build']==controls['build'],'control build')
    if later:
        expected=variant(False)[1]
    else:
        expected=sha(''.join(controls['source'].values()).encode())
        for name,digest in controls['source'].items():
            require(sha((HERE/name).read_bytes())==digest,name)
    require(matrix['build']==expected,'numerical kernel')
    accounts=index(tag,'balances')
    work=index(tag,'work')
    terrain=index(tag,'terrain')
    grouped=[r for seed in [281115,321492] for r in table(f'{tag}-{seed}.csv')]
    by_key={r['key']:r for r in grouped}
    require(len(grouped)==len(by_key),'unique keys')
    summary=[by_key[r['key']] for r in matrix['cases']]
    require(len(matrix['cases'])==len(summary)==len(data['cases'])==148,'matrix length')
    counts=Counter()
    floor=controls['floor']['patch_error']
    active=0
    for spec,record,row in zip(matrix['cases'],data['cases'],summary):
        key=row['key']
        require(key==spec['key']==record['key'] and row['status']==record['status'],key)
        counts[row['status']]+=1
        if row['status']!='integrated':
            require(not record.get('snapshots'),key)
            continue
        active+=1
        require(len(record['snapshots'])==len(record['report'])==64,key)
        source=spec['day'] is not None
        funded=float(row['funded'])
        if source:
            close(funded,float(row['rate'])*120.,funded)
        close(funded,float(row['out_water'])+float(row['store_water'])+float(row['withheld']),funded)
        volume=float(row['incision'])+float(row['aggradation'])
        close(float(row['net']),float(row['aggradation'])-float(row['incision']),volume)
        close(-float(row['net']),sum(float(row[j+'_'+k]) for j in ['out','store'] for k in MAT[1:]),volume)
        last=0.
        flags=0
        delta=0.
        for t in (1.,10.,30.,120.,180. if source else 360.):
            a,b,z=(book[key,t] for book in (accounts,work,terrain))
            require(float(a['start'])==float(b['start'])==last,key)
            last=t
            if not source or t>120.:
                require(float(b['Issued'])==0. and float(b['Admitted'])==0.,key)
            else:
                cap=float(row['cap'])
                require(float(b['ArriveWork'])<=float(b['Admitted'])*(cap+1.e-7)+1.e-11,key)
            require(float(b['LiftCost'])<=float(row['efficiency'])*float(b['DragWork'])+1.e-12,key)
            for j,field in enumerate(PATCH):
                fail=abs(float(a['patch_error_'+field]))>.001*float(a['patch_scale_'+field])+floor[j]
                require(fail==int(a['patch_failed_'+field]),key)
                flags+=fail
            for width in (5,10,20):
                for field in MAT:
                    def get(k):
                        return float(z[f'{width}_{k}_{field}'])
                    err=get('across')-get('back')+get('arrival')-get('leave')-get('change')
                    if field!='water':
                        err-=get('ground')
                    close(err,get('error'),get('scale'))
            delta+=float(a['output_water'])
            close(delta,float(z['out_water']),funded)
            close(float(z['aggradation'])-float(z['incision']),float(z['net']),float(z['incision']))
        require(flags==int(row['patch_fails']),key)
        close(delta,float(row['out_water']),funded)
    require(len(accounts)==len(terrain)==len(work)==5*active,'interval coverage')
    print(tag,dict(counts),len(accounts),'intervals')


if __name__=='__main__':
    for label in ['reference','conditioned']:
        verify(label)
    for file in E.iterdir():
        require(file.stat().st_size<150000,file.name)
