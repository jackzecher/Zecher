"""Check whether chart compression accounts for 321492's straight east flank."""
import argparse
import json
from pathlib import Path

import numpy as np
from oblique import ROOT, TEMP, SITE, FILM, digest, table
from sight import Surface
from flanks import fit, wings


def along(surface,origin,end,x):
    ids,a,b,left,right = surface.intersect(origin,end-origin)
    p = (x-origin[0])/(end[0]-origin[0])
    hit = (p[:,None]>=left-1.e-9)&(p[:,None]<=right+1.e-9)
    if not hit.any(axis=1).all():
        raise ValueError('uncovered profile')
    k = hit.argmax(axis=1)
    coeff = a[k]+p[:,None]*b[k]
    if coeff.min() < -1.e-7:
        raise ValueError('negative weight')
    return ids[k],coeff


def sample(items,z):
    return np.mean([(z[i]*a).sum(axis=1) for i,a in items],axis=0)


def inspect(archive,history,key):
    z = archive['f_bed']
    xy = archive['xy']-19200.
    surf = Surface(np.column_stack((xy,z)),np.zeros(len(xy),bool),archive['tri'])
    out=[]
    n = len(history)
    for spacing in [80.,5.]:
        east = np.arange(12760.,12760.-(n-1)*80.-1.,-spacing)
        items = [along(surf,np.array([8900.,y]),np.array([12800.,y]),east) for y in (-40.,40.)]
        bed = sample(items,z)
        diff = np.max(np.abs(bed[::int(80./spacing)]-history))
        if diff>.001:
            raise ValueError('inconsistent history')
        terms = dict(bed=bed,uplift=sample(items,archive['f_cum']),
                     marine=sample(items,archive['f_marine']),sediment=sample(items,archive['f_sed']))
        terms['bed_minus_uplift'] = bed-terms['uplift']
        for field,d in terms.items():
            out.append(dict(dx_m=spacing,history_max_error_m=round(diff,6),version=key,
                            field=field,mean_m=round(d.mean(),4),**fit(d,spacing)))
    return out


def run(old,new,out):
    seed = '321492'
    ids=json.loads((out/'holds.json').read_text())
    audit=json.loads((SITE/'inputs.json').read_text())['fields']
    sections = []
    for key,root in [('G13',old),('F1',new)]:
        hist,src = root/seed/'stage6-hist.npz',root/seed/'stage6.npz'
        if digest(hist)!=ids[seed][key] or digest(src)!=audit[f'{key}-{seed}']['stage_sha256']:
            raise ValueError('unregistered state')
        with np.load(hist,allow_pickle=False) as h:
            profile = dict(wings(h['bed'][-1]))['E']
        with np.load(src,allow_pickle=False) as archive:
            sections.extend(inspect(archive,profile,key))
    table(out/'trace321492.csv',sections)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--old',type=Path,default=ROOT/'release')
    cli.add_argument('--new',type=Path,default=FILM.parent/'output')
    cli.add_argument('--out',type=Path,default=TEMP/'evidence')
    run(**vars(cli.parse_args()))
