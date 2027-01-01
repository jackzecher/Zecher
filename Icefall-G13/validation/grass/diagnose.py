"""Read-only diagnosis. In G13 run python -B validation/grass/diagnose.py."""
import os
from pathlib import Path
import sys
import types
import json
for k in ('OPENBLAS_NUM_THREADS','NUMBA_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
D=Path(__file__).resolve().parent
R=D.parents[1]
os.environ['TMPDIR']=os.environ['MPLCONFIGDIR']=os.environ['NUMBA_CACHE_DIR']=str(D)
sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'engine'),str(R/'validation')]
import numpy as np
from scipy import ndimage
from maturity import Field,function_copy
import form, world, kinds, habitat

def snapshot(seed):
    with np.load(R/'release'/str(seed)/'stage6.npz',allow_pickle=False) as z:
        M=form.Mesh.__new__(form.Mesh)
        for name in ('p','nb','area','tri','xy','L'):
            setattr(M,name,z[name])
        M.N=len(M.xy)
        return types.SimpleNamespace(mesh=M,expo=z['expo'],rainN=M.node(z['R']),t=float(z['t']),
            f={k:z['f_'+k] for k in ('bed','sed','wtdepth','drought','floodfreq','overbank','floodage','scar','dune') if 'f_'+k in z},
            last={k:z['l_'+k] for k in ('ocean','mode','w','Q')})
def block(x):return x.reshape(384,3,384,3).mean((1,3))
def gentle(z,w,s,p):
    return (z>0)&(z<200)&(w<.05)&(s<=.5)&(np.hypot(*np.gradient(np.maximum(z,0),p))<np.tan(np.deg2rad(8)))
def patch(mask,dx):
    lab,num=ndimage.label(mask,np.ones((3,3)))
    return dict(total_km2=float(mask.sum()*(dx/1000)**2),count=num,
                largest_km2=float(np.bincount(lab.ravel())[1:].max(initial=0)*(dx/1000)**2))
def run(seed):
    timing=json.loads((R/'release'/str(seed)/'timing.json').read_text())
    dt=float(timing['physical_plan'][-1][-1][2])
    I=snapshot(seed)
    assert I.t==0
    M,F,L=I.mesh,I.f,I.last
    kw={}
    def observe(**data):
        kw.update(data)
        return habitat.succession(**data)
    observer=function_copy(kinds.kinds,habitat=types.SimpleNamespace(succession=observe))
    K,h,sea,E=observer(I,with_habitat=True)
    field=Field(M.xy,M.tri,origin=7680.,n=1152,dx=20.)
    z=field(h)
    dep=field(np.where(L['mode']==1,0.,np.maximum(0.,L['w']-F['bed'])))
    coast=field(sea)>.5
    low20=gentle(z,dep,coast,20.)
    low=gentle(block(z),block(dep),block(coast),60.)
    g20=field(E['grass'])
    gr=block(g20)
    out=dict(seed=seed,climate_shift=float(kw['climate_shift']),gentle=patch(low,60),
        grass20=patch(low20&(g20>=.5),20),grass60=patch(low&(gr>=.5),60),
        grass60_equivalent_km2=float(gr[low].sum()*.0036),
        grass60_max=float(gr[low].max()),grass60_q90=float(np.quantile(gr[low],.9)))
    # Each 60 m mask cell averages nine projected cell centres. Transpose this
    # operator to attribute the mass of that same sample to its source nodes.
    pix=low.repeat(3,axis=0).repeat(3,axis=1)
    node=field.i[pix]
    a,b=field.w[pix].T
    w=np.bincount(node.ravel(),weights=np.c_[a,b,1-a-b].ravel(),minlength=M.N)*.0004
    np.testing.assert_allclose(w.sum(),out['gentle']['total_km2'],atol=1e-8)
    np.testing.assert_allclose((w*E['grass']).sum(),out['grass60_equivalent_km2'],atol=1e-8)
    selected=w>0
    d={k:(x[selected] if np.ndim(x) else x) for k,x in kw.items()}
    e={k:x[selected] for k,x in E.items()}
    np.testing.assert_allclose(sum(e[k] for k in ('grass','wet','bare','forest','shrub')),1.,atol=1e-12)
    weight=w[selected]
    def pct(x):return float((x*weight).sum()/weight.sum()*100)
    def stats(x):
        ix=np.argsort(x)
        idx=np.searchsorted(np.cumsum(weight[ix]),weight.sum()*np.array([.05,.5,.95]))
        return [float(y) for y in x[ix[idx]]]
    out['weighted_cover_pct']={k:pct(e[k]) for k in ('forest','shrub','wet','grass','bare')}
    out['weighted_p05_p50_p95']={k:stats(x) for k,x in (d|dict(heat=e['heat'])).items() if np.ndim(x) and k!='water'}
    out['last_dt_yr']=dt
    age=d['scarage']
    flood=d['floodage']
    out['support_pct']={
        'scarage_zero':pct(age==0),'scarage_gt0_lt_dt':pct((age>0)&(age<dt)),
        'scarage_ge_dt':pct(age>=dt),'scarage_ge1000':pct(age>=1000),
        'floodage_zero':pct(flood==0),'floodage_gt0_lt_dt':pct((flood>0)&(flood<dt)),
        'age_at_least_dt_both':pct(np.minimum(age,flood)>=dt),
        'annual_drought_zero':pct(d['drought']==0),
        'water_table_within_14cm':pct(d['depth']<=.14),
        'flood_duty_at_least_one_day':pct(d['floodfreq']>=1/365),
        'grass_at_least_half':pct(e['grass']>=.5),
        'per_channel_or_lake_masked':pct(d['water']|(d['submerged']==1)),
    }
    def summarize(g):
        v=np.zeros(M.N);v[selected]=g
        gr=block(field(v))
        return dict(cover_pct=pct(g),grass_equivalent_km2=float(gr[low].sum()*.0036),
                    **patch(low&(gr>=.5),60))
    # Conservative upper bound if all last-step resets had any other 
    # recovery ages. No change to other nodes, no assumption that 100% is plausible.
    out['last_reset_upper_bound']=summarize(np.where(np.minimum(age,flood)<dt,1.,e['grass']))
    # Native neighborhood structure. Each supporting grass node is weighted
    # by its contribution to accepted 60 m cells, then its eligible neighbors
    # are counted equally. No interpolation of water table before the comparison.
    depth=kw['depth']
    good=selected&(E['grass']>=.5)
    band=selected&(depth>=.14)&(depth<.42)
    src=np.repeat(np.arange(M.N),np.diff(M.p))
    ok=good[src]&selected[M.nb]
    so=src[ok]; to=M.nb[ok]; del src
    den=np.bincount(so,minlength=M.N)
    edge=w[so]/den[so]
    out['grass_neighbors']=dict(
      band_share_grass_pct=float(100*w[band&good].sum()/w[good].sum()),
      grass_to_grass_pct=float(100*edge[good[to]].sum()/edge.sum()),
      grass_to_band_pct=float(100*edge[band[to]].sum()/edge.sum()),
      grass_to_jump_over_28cm_pct=float(100*edge[abs(depth[to]-depth[so])>.28].sum()/edge.sum()),
      grass_without_supported_neighbors_pct=float(100*w[good&(den==0)].sum()/w[good].sum()))
    # Mechanism checks on copies, without refitting or selecting any coefficients.
    out['closure_disabled']={}
    for which in ('trees','shrubs','both'):
        calls=[]
        def record(rate,turnover,age):
            calls.append(1)
            mode='trees' if len(calls)<=2 else 'shrubs'
            if which=='both' or mode==which:
                return np.zeros_like(age)
            return habitat.closure(rate,turnover,age)
        v=function_copy(habitat.succession,closure=record)(**d)
        assert len(calls)==4
        out['closure_disabled'][which]=summarize(v['grass'])
    # Isolate the coarse timing of the old/fresh switch. Force a common age
    # only for this response test, never treat the results as landscape history.
    out['age_response']={}
    for yr in (0.,10.,50.,dt):
        v=habitat.succession(**(d|dict(scarage=yr,floodage=yr)))
        out['age_response'][str(int(yr))]=dict(cover_pct=pct(v['grass']),node_majority_pct=pct(v['grass']>=.5))
    out['wetness_bins']={}
    for start,end in [(0,.14),(.14,.42),(.42,1.),(1.,np.inf)]:
        mask=(d['depth']>=start)&(d['depth']<end)
        out['wetness_bins'][str(start)+'_to_'+str(end)]=dict(support_pct=pct(mask),
           **{k:100*pct(mask*e[k])/pct(mask) for k in ('forest','shrub','wet','grass','bare')})
    return out
def standard_response():
    tt=np.arange(0.,501.)
    x=habitat.succession(elevation=100.,grade=.01,northness=0.,sediment=1.,rain=2.,
         depth=1.,drought=0.,submerged=0.,floodfreq=0.,floodage=500.,
         scarage=tt,overbank=0.,spray=0.,water=False)
    return dict(years_majority=tt[x['grass']>=.50].astype(int).tolist(),
                grass_fraction={str(t):float(x['grass'][t]) for t in (0,10,50,400,500)})
if __name__=='__main__':
    for s in (281115,321492):
        data=run(s)
        data['test_habitat_standard_site']=standard_response()
        (D/f'{s}.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
        print(s,data['last_dt_yr'],data['last_reset_upper_bound'],data['grass_neighbors'],flush=True)
