"""Regroup exactly the original setting weights, leaving the match unchanged."""
from collections import defaultdict
import csv
import numpy as np

import match_high as m
import compare as c
import survey as s

GROUPS={'local':'F1','triple':'triple'}
TAGS=('z','high','coast')


def fractions(fields,source,target,minimum):
    """Independent weights from raw observed frequencies."""
    observed={key:{j:sum(v['n']) for j,v in row['native'].items()} for key,row in fields.items()}
    pools={key:sum(counts.values()) for key,counts in observed.items()}
    mass={}
    for k in sorted(observed[source]):
        if all(counts.get(k,0)>=minimum for counts in observed.values()):
            mass[k]=min(counts[k]/pools[name] for name,counts in observed.items())
    overlap=sum(mass.values())
    cells=[]
    for k,mass_k in mass.items():
        sides=[]
        for field in (source,target):
            n=observed[field][k]
            sides.append((n,np.asarray(fields[field]['native'][k]['n'])/n))
        cells.append((k,mass_k/overlap,sides))
    return overlap,cells


def collapse(cells,step):
    """TV of weighted profiles within each subgroup, and its weighted average."""
    groups=defaultdict(list)
    for code,w,x in cells:
        groups[code[step] if step is not None else '*'].append((w,x))
    for level,items in sorted(groups.items()):
        mass=sum(w for w,_ in items)
        row=dict(level=level,strata=len(items),weight=mass)
        profiles=[]
        for i,side in enumerate(('ref','model')):
            hist=sum(w*x[i][1] for w,x in items)/mass
            row[side+'_n']=sum(x[i][0] for _,x in items)
            row[side+'_gentle']=hist[:4].sum()
            row[side+'_steep']=hist[-1]
            profiles.append(hist)
        row['gap']=c.distance(*profiles)
        yield row


def altitude(head,items,cells,table):
    for i in range(4):
        level=str(i)
        line={**head,'level':level}
        piece=next((r for r in items if r['level']==level),None)
        if piece:
            part=sum(w*np.asarray(table[k]['bounds']['4'][2:])/pair[0][0]
                     for k,w,pair in cells if k[0]==level)/piece['weight']
            a,b=part
            s.verify(a<=piece['ref_gentle']+1e-10 and piece['ref_gentle']<=b+1e-10,
                     'inconsistent perturbation')
            line.update(**piece,ref_min=a,ref_max=b)
        else:
            line.update(weight=0.)
        yield line


def aggregate(group,role,seed,ref,fields,minimum,stored):
    overlap,cells=fractions(fields,ref,role,minimum)
    head=dict(group=group,arm=role,seed=seed,reference=ref,minimum=minimum,overlap=overlap)
    info=[]
    by_z=[]
    s.verify(abs(overlap-float(stored['overlap']))<5.01e-9,'overlap changed')
    if not cells:
        return head,info,by_z
    pooled,=collapse(cells,None)
    full=sum(w*c.distance(a[1],b[1]) for _,w,(a,b) in cells)
    for actual,key in ((pooled['gap'],'tv'),(full,'mean_tv')):
        m.rational.compare(actual,stored[key])
    head.update(pooled=pooled['gap'],within=full)
    values={}
    for i,key in enumerate(TAGS):
        groups=list(collapse(cells,i))
        gap=sum(v['weight']*v['gap'] for v in groups)
        s.verify(abs(sum(v['weight'] for v in groups)-1)<1e-12 and
                 pooled['gap']-1e-12<=gap<=full+1e-12,'regrouping identity')
        if key=='z':
            by_z.extend(altitude(head,groups,cells,fields[ref]['native']))
        elif ref=='Yakushima':
            info.extend(dict(**head,split=key,**v) for v in groups)
        values[key]=gap
    return dict(**head,**values),info,by_z


def main(raw,out,refs):
    all_rows=[]
    zoom=[]
    altitude_rows=[]
    for group,role in GROUPS.items():
        with (out/(group+'-slopes.csv')).open() as f:
            stored={(int(row['seed']),row['reference'],int(row['minimum'])):row
                    for row in csv.DictReader(f) if row['field']==role}
        for seed in s.SEEDS:
            models=m.arms(raw,seed)[group]
            for name,(doc,_) in refs.items():
                fields={name:doc,**models}
                for minimum in (1,50):
                    row,detail,by_z=aggregate(group,role,seed,name,fields,minimum,stored[seed,name,minimum])
                    all_rows.append(row)
                    zoom.extend(detail)
                    altitude_rows.extend(by_z)
    c.write(out/'regroup.csv',all_rows)
    c.write(out/'yakushima.csv',zoom)
    c.write(out/'elevation.csv',altitude_rows)
