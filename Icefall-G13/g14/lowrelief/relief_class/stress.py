"""Endpoint-only follow-up. Keep original model mix even after near-constant model exclusion."""
import csv
import json
import numpy as np
import match_high as m
import regroup as g
import survey as s


def all_fields(raw,refs):
    old=json.loads((raw/'real-islands.json').read_bytes())['real']
    out={name:('new',report,b[4]) for name,(report,b) in refs.items()}
    for name in m.h.islands.AREAS:
        doc,bounds=m.im.island(raw/'L1c'/(name.replace(' ','')+'.json'),name,old[name])
        s.verify(not doc.get('error') and not doc['border_occupied'] and not doc['near_gap'],
                 'missing earlier observation')
        out[name]=('initial',doc,bounds[4])
    with np.load(m.observe.CONTROLS,allow_pickle=False) as stack:
        for name in m.c.REFS:
            out[name]=('mainland',m.c.read(raw/(name+'.json'),name),
                       m.limits.reference(stack[name],'native')[4])
    return out


def trim(model,keys):
    """Within-setting removal, no transfer of weight from depleted settings."""
    mass=sum(v for _,v,_ in keys)
    lower=upper=removed=0.
    for k,w,pair in keys:
        n=pair[1][0]
        counts=np.asarray(model['plateau_out'].get(k,{'n':[0]*7})['n'])
        s.verify(np.all(counts>=0) and np.all(counts<=model['native'][k]['n']),'invalid trimming')
        keep=sum(counts)
        removed+=w*(1.-keep/n)
        if keep==0:
            upper+=w
        else:
            fraction=sum(counts[:4])/keep
            lower+=w*fraction
            upper+=w*fraction
    return lower/mass,upper/mass,removed/mass


def stress(sites,models,group,seed,arm,minimum):
    for name,(case,doc,stats) in sites.items():
        fields={name:doc,**models}
        overlap,cells=g.fractions(fields,name,arm,minimum)
        pieces={r['level']:r for r in g.collapse(cells,0)}
        for band in ('0','3'):
            line=dict(group=group,seed=seed,source=case,reference=name,
                      minimum=minimum,overlap=overlap,level=band)
            if band in pieces:
                p=pieces[band]
                keys=[row for row in cells if row[0][0]==band]
                lo,hi=sum(w*stats[k][2:] for k,w,_ in keys)/p['weight']
                s.verify(lo<=p['ref_gentle']+1e-12 and hi>=p['ref_gentle']-1e-12,'bounds')
                a,b,removed=trim(models[arm],keys)
                line.update(weight=p['weight'],measured=p['ref_gentle'],ref_min=lo,ref_max=hi,
                            model=p['model_gentle'],trim_min=a,trim_max=b,removed=removed)
            else:
                line.update(weight=0.)
            yield line


def main(raw,out,refs):
    data=[]
    sites=all_fields(raw,refs)
    for seed in s.SEEDS:
        models=m.arms(raw,seed)
        for group,arm in g.GROUPS.items():
            for k in (1,50):
                data.extend(stress(sites,models[group],group,seed,arm,k))
    def code(row):
        return tuple(str(row[k]) for k in ('group','seed','reference','minimum','level'))
    with (out/'elevation.csv').open() as f:
        targets={code(r):r for r in csv.DictReader(f) if r['level'] in ('0','3')}
    for row in data:
        if row['source']!='new':
            continue
        match=targets.pop(code(row))
        for k,t in [('overlap','overlap'),('weight','weight'),('ref_min','ref_min'),
                    ('ref_max','ref_max'),('measured','ref_gentle'),('model','model_gentle')]:
            if k in row:
                m.rational.compare(row[k],match[t])
    s.verify(not targets,'missing endpoint contrast')
    m.c.write(out/'stress.csv',data)
