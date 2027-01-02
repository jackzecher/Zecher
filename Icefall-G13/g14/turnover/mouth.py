"""T4: recover river and wave deliveries separately and audit their connectivity."""
from pathlib import Path
import ctypes as ct
import json, sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from trace import history, ROOT, REF, BUILD, DATES
from capture import KEYS, CONSTANT
from minimax import mesh


def load_case(form,M,source,aux,step):
    """Recreate original C7, coast and mouth calls. No use of inferred source totals."""
    with np.load(source/f'stages{step}.npz') as data, np.load(aux/f'coast{step}.npz') as extra:
        x = {**data,**extra}
    x['sea'] = float(x['sea'])
    with np.load(aux/f'river{step}.npz') as data:
        c = dict(data)
    c.update(area=M.area,p=M.p,nb=M.nb,L=M.L,book=np.zeros(8),out=np.zeros(M.N),
             floodlog=np.zeros(6))
    for k in KEYS:
        if k not in CONSTANT:
            assert c[k].flags.c_contiguous
            if k in ('rec','ord','p','nb'):
                assert c[k].dtype==np.int32
            elif k in ('ocean','mode'):
                assert c[k].dtype==np.uint8
            else:
                assert c[k].dtype==np.float64
    call = ct.CDLL(str((ROOT/'column0.so').resolve())).fluvial13
    v,d = form.v,form.d
    code = call(M.N,*(d(float(c[k])) if k in CONSTANT else v(c[k]) for k in KEYS))
    assert 0<=code<12 and c['book'][5]==0
    assert np.array_equal(c['bed'],x['z_fluvial13']) and np.array_equal(c['sed'],x['s_fluvial13'])
    x['river'] = c['out'].copy()
    x.update(Ks=c['Ks'],qc=c['qc'])
    with np.load(source/f'pre{step}.npz') as pre:
        notch,wear = pre['field_notch'],pre['field_wear']
    b,s = x['z_repose'].copy(),x['s_repose'].copy()
    o,e = x['ocean'].copy(),x['expo'].copy()
    rate = form.PAR['wave']*np.minimum(x['K'],9.)**1.6
    x['total'] = x['river'].copy()
    volume = form.lib.coast13(M.N,*map(v,(M.p,M.nb,M.L,M.area,o,e,rate)),
                              d(x['sea']),d(25000.),*map(v,(notch,b,s,x['total'],wear)))
    assert np.array_equal(o,x['oc2']) and np.array_equal(b,x['z_coast13'])
    assert np.array_equal(s,x['s_coast13'])
    x['ex2'] = e
    x['wave'] = x['total']-x['river']
    assert x['wave'].min()>=0 and abs(volume-x['wave'].sum())<1.e-4
    book = settle(form,M,x,b,s,x['total'])
    assert np.array_equal(b,x['z_mouths13']) and np.array_equal(s,x['s_mouths13'])
    x['book'] = book
    return x


def settle(form,M,x,b,s,load,ocean=None,rec=None,Q=None):
    args = (M.p,M.nb,M.xy,M.L,M.fw,M.area,x['oc2'] if ocean is None else ocean,
            M.rim,x['H'],x['rec'] if rec is None else rec,x['Q'] if Q is None else Q,
            x['ex2'],load)
    book = np.zeros(8)
    form.lib.mouths13(M.N,*map(form.v,args),form.d(form.PAR['coarse']),
                      form.d(x['sea']),*map(form.v,(b,s,book)))
    return book


def connected(M,b,H,sea,ocean):
    # The productive tide may overtop the mean-sea shore.
    depth = sea+.5-b
    wet = (depth>0.) & (H<1.12*depth)
    i = np.repeat(np.arange(M.N),np.diff(M.p))
    keep = wet[i] & wet[M.nb] & (i<M.nb)
    g = csr_matrix((np.ones(keep.sum(),bool),(i[keep],M.nb[keep])),shape=(M.N,M.N))
    _,labels = connected_components(g,directed=False)
    return np.isin(labels,labels[wet & (M.rim!=0) & (ocean!=0)])


def origins(M,x):
    b = x['z_coast13']
    sea = x['sea']
    dry = ~connected(M,b,x['H'],sea,x['oc2'])
    stranded = dry & (x['total']>0.)
    from_river = float(x['river'][stranded].sum())
    from_wave = float(x['wave'][stranded].sum())
    difference = from_river+from_wave-x['book'][4]
    assert abs(difference)<1.e-4, difference
    increased = x['z_mouths13']-b
    assert np.max(np.abs(increased[stranded]-x['total'][stranded]/M.area[stranded]),
                  initial=0.)<1.e-9
    ids = np.flatnonzero(stranded)
    peak = None
    if len(ids):
        i = int(ids[np.argmax(increased[ids])])
        heights = {k:float(z[i]) for k,z in x.items() if k.startswith('z_')}
        peak = dict(id=i,xy=M.xy[i].tolist(),area=float(M.area[i]),heights=heights,
                    water_m3yr=float(x['Q'][i]),river_m3=float(x['river'][i]),
                    wave_m3=float(x['wave'][i]),rise=float(increased[i]))
    return dict(sea=sea,n=len(ids),isolated_m3=float(x['book'][4]),
                river_m3=from_river,wave_m3=from_wave,river_total_m3=float(x['river'].sum()),
                wave_total_m3=float(x['wave'].sum()),excess_m3=float(difference),peak=peak,
                above_tide=int(np.sum(stranded&(b>=sea+.5))),
                no_carrier_m3=float(x['river'][stranded&(x['Q']==0)].sum()))


def cases(work,seed,dates):
    _,form,_ = history.setup(BUILD,REF,0)
    M = mesh(form,seed)
    for step in dates:
        assert step in DATES
        aux, = [p for p in work.glob(f'verify{seed}*') if (p/f'coast{step}.npz').is_file()]
        x = load_case(form,M,work/f't{seed}_0',aux,step)
        yield form,M,x,step


if __name__=='__main__':
    work,seed = Path(sys.argv[1]),int(sys.argv[2])
    for form,M,x,step in cases(work,seed,list(map(int,sys.argv[3:]))):
        print(json.dumps(dict(step=step,seed=seed,**origins(M,x)),allow_nan=False),flush=True)
