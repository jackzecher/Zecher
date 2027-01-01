"""Unit conversion, negative rock intercept and selected-input diagnostics."""
from bounds import line
from counterexample import call
from pathlib import Path
from math import expm1
import argparse
import json
import numpy as np


def prescribed(q):
    """Choose initial drop for 0.15 m loose and 0.05 m rock at Kr = 2 Ks."""
    x = line(1)
    x['q'][:] = q
    x['qc'][:] = 2.5*q
    x['Kr'][:] = 2.*x['Ks']
    x['sed'][0] = s = .15
    d = .2
    P = q**x['m']*(-expm1(-q/x['qc'][0]))/x['length'][0]
    load = x['area'][0]*d/x['dt']
    cost = (s/x['Ks'][0]+(d-s)/x['Kr'][0])/x['dt']
    x['bed'][0] = x['w'][0] = d+(cost+load/(x['Kt']*q))/P
    return x


def time_units(x,k):
    """Return the same physical column expressed in k units per year."""
    a = x.copy()
    for key in ('q','qc','extra','trap','fast'):
        a[key] = x[key]/k
    for key in ('Ks','Kr'):
        a[key] = x[key]*k**(x['m']-1.)
    a['Kt'] = x['Kt']*k**x['m']
    a['dt'] = x['dt']*k
    return a


def conversions(file):
    pairs = []
    for q in (2.e5,8000.):
        x = prescribed(q)
        cuts,clips = [],[]
        for scale in (1.,3.156e7):
            u = time_units(x,scale)
            w = call(file,u)
            assert w['book'][5]==w['floodlog'][0]==0.
            clips.append(float(w['book'][4]))
            d = u['bed'][0]-w['bed'][0]
            assert abs(w['out'][1]-u['area'][0]*d)<1.e-7
            cuts.append(float(d))
        assert abs(cuts[0]-.2)<1.e-10
        # A fixed numerical q floor in the original yr-based binary is expected
        # to break the second case when inputs alone are expressed in seconds.
        assert abs(cuts[1]-(.2 if q/3.156e7>.001 else 0.))<1.e-10
        pairs.append(dict(water_m3yr=q,cut_m_year_inputs=cuts[0],cut_m_second_inputs=cuts[1],
                          clipped_m3_year_seconds=clips))
    return dict(file=file.name,pairs=pairs)


def counts(path):
    with np.load(path,allow_pickle=False) as z:
        sel = (z['mode']==0)&(z['ocean']==0)
        ratio = z['Kr'][sel]/z['Ks'][sel]
        loose = z['sed'][sel]
        net = z['bed'][sel]-z['post_bed'][sel]
        large = ratio>1.
        return dict(file=path.name,ordinary=int(sel.sum()),ratio_quantiles=np.quantile(
            ratio,[0,.5,1]).tolist(),above_one=int(large.sum()),
            covered_above_one=int((large&(loose>0.)).sum()),
            net_through_cover_above_one=int((large&(loose>0.)&(net>loose)).sum()),
            at_or_below_guard_after_conversion=int((z['q'][sel]/3.156e7<=.001).sum()))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='*',type=Path)
    p.add_argument('--capture',type=Path)
    args = p.parse_args()
    rows = [conversions(f) for f in args.files]
    if args.capture:
        rows.append(counts(args.capture))
    print(json.dumps(rows,allow_nan=False,indent=1))

