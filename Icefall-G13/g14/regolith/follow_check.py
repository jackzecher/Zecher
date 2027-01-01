"""Cross-check the coupled endpoint and the paired old-law call on that bed."""
from terminal import args, call, mass, surface, used
from audit import content, sha
from water import contrasts, flood, kinds
from terrain import analyze
import json
from pathlib import Path
import numpy as np


def outlet(rec,marine):
    ids = rec.copy()
    for i in range(32):
        end = ids[ids]
        if np.array_equal(end,ids):
            assert marine[end].all()
            return end
        ids = end
    raise ArithmeticError('unresolved routing')


def hydro(m,fields):
    mode,marine = fields['mode'],fields['ocean']>0
    land = ~marine
    soil = land & (mode==0)
    water = land & (mode==2)
    ice = land & (mode==1)
    q = fields['Q']/3.156e7
    peak = int(np.argmax(np.where(land,q,0.)))
    rec = fields['rec']
    discharge = q[land&marine[rec]].sum()
    generated = float(m.area[land]@fields['run'][land])/3.156e7
    record = dict(marine_km2=float(m.area[marine].sum()/1.e6),
        soil_km2=float(m.area[soil].sum()/1.e6),pond_km2=float(m.area[water].sum()/1.e6),
        ice_km2=float(m.area[ice].sum()/1.e6),max_nonmarine_q_m3s=float(q[peak]),
        max_node=peak,land_outlet_q_m3s=float(discharge),
        local_yield_m3s=generated,closure_m3s=float(discharge-generated))
    return record,outlet(rec,marine),soil


def branch(m,inputs,reviewed):
    local = dict(bed=inputs['bed'],sed=inputs['sed'],zone=inputs['zone'],
                 mob=inputs['mob' if reviewed else 'prior'].copy())
    width = m.fw
    mask = inputs['grounded']
    if reviewed:
        local['mob'][mask] = 0.
        if mask.any():
            m.fw = np.where(np.repeat(mask,np.diff(m.p)) | mask[m.nb],0.,width)
    try:
        z,h,_,meta = call(m,'spread',local)
    finally:
        m.fw = width
    return z,h,dict(budget=mass(m,inputs['bed'],z,inputs['sed'],h),
                    stats=meta['metrics'],covered_motion_m3=float(
                        m.area[mask]@abs(z[mask]-inputs['bed'][mask])))


def common_differences(m,fresh,old,z,h):
    a,ea,ta = hydro(m,old)
    b,eb,tb = hydro(m,fresh)
    ja = old['ocean']>0
    jb = fresh['ocean']>0
    both = ~ja&~jb
    distance = np.linalg.norm(m.xy[ea[both]]-m.xy[eb[both]],axis=1)
    shift = abs(m.h-z)
    same = ta&tb
    data = dict(reference=a,corrected=b,
                ocean_xor_km2=float(m.area[ja!=jb].sum()/1.e6),
                soil_xor_km2=float(m.area[ta!=tb].sum()/1.e6),
                nonmarine_both_km2=float(m.area[both].sum()/1.e6),
                shifted_250m_km2=float(m.area[both][distance>250.].sum()/1.e6),
                peak_outlet_shift_m=float(distance.max()),
                changed_over_10m_km2=float(m.area[both&(shift>10.)].sum()/1.e6),
                mean_abs_bed_m=float(np.average(shift[both],weights=m.area[both])),
                node_bed_p95_m=float(np.quantile(shift[both],.95)),
                peak_bed_m=float(shift[both].max()),
                peak_bed_id=int(np.argmax(np.where(both,shift,0.))),
                stock_loss_m3=float(m.area[same]@np.maximum(0.,m.s[same]-h[same])),
                stock_gain_m3=float(m.area[same]@np.maximum(0.,h[same]-m.s[same])))
    return data,tb


def paired(release,work,m):
    folder = work/'paired'/str(m.seed)
    trial = json.loads((folder/'trial.json').read_text())
    assert sha(folder/'shadow.npz')==trial['trace']['spread']['input_sha256']
    assert sha(folder/'routing.npz')==trial['routing_sha256']
    assert len(trial['ledger'])==52
    with np.load(folder/'shadow.npz') as x:
        inputs = {k:x[k] for k in x.files}
    for k,a in inputs.items():
        assert a.shape==(m.N,) and a.flags.c_contiguous
        assert a.dtype==dict(zone='?',grounded='?',marine='u1').get(k,'f8')
    with np.load(folder/'routing.npz') as x:
        fresh = {k:x[k] for k in x.files}
    with np.load(release/str(m.seed)/'stage6.npz') as x:
        orig = {k:x['l_'+k] for k in fresh}
        rim = x['rim']
    assert np.array_equal(inputs['ice'],fresh['H'])
    assert np.array_equal(inputs['grounded'],(inputs['marine']==0)&(inputs['ice']>0.))
    z,h,a = branch(m,inputs,True)
    zz,hh,b = branch(m,inputs,False)
    assert content(z)==trial['final_bed']==trial['trace']['spread']['bed_sha256']
    assert content(h)==trial['final_sed']==trial['trace']['spread']['soil_sha256']
    assert a['covered_motion_m3']==0.
    result,soil = common_differences(m,fresh,orig,z,h)
    status,water = flood(m.form,m,inputs['bed'],inputs['ice'],rim)
    active = (inputs['prior']>.03)&(inputs['prior']*400.>.05*m.area)&(inputs['sed']>1.e-4)
    hills = soil&(z>=200.)&(z<600.)
    stable = hills&m.soil&(m.h>=200.)&(m.h<600.)
    target = hills&active
    exposed = target&(status==0)&~inputs['zone']
    change = inputs['old_head']-inputs['head']
    record = dict(peak_solid_relative=max(abs(row[6]) for row in trial['ledger']),
        peak_solid_error_m3=max(abs(row[5]) for row in trial['ledger']),
        direct_check=dict(original_rule_active_hills=kinds(status[target]),
            draining_nonwave_active=int(exposed.sum()),
            old_head_minus_new_head_quantiles_m=np.quantile(change[exposed],[0.,.1,.5,.9,1.]).tolist()
            if exposed.any() else [],new_rule_active_there=int(np.count_nonzero(
                (inputs['mob']>.03)&(inputs['mob']*400.>.05*m.area)&exposed)),
            verified_final_bytes=True),flow=result,
        paired_mean_abs_bed_m=float(np.average(abs(z[hills]-zz[hills]),weights=m.area[hills])),
        original_centres_still_in_hills={k:int(hills[i].sum()) for k,i in m.groups.items()},
        common_hills_km2=float(m.area[stable].sum()/1.e6),
        common_old_exposed_km2=float(m.area[stable&(m.s<=0.)].sum()/1.e6),
        common_new_exposed_km2=float(m.area[stable&(h<=0.)].sum()/1.e6))
    return z,h,zz,hh,inputs,soil,a,b,record


def main(release,succession,work,seed):
    m = surface(release,succession,work,seed)
    z,h,zz,hh,inputs,soil,a,b,summary = paired(release,work,m)
    # Keep the coupled corrected support and heights for both terminal calls.
    # V1 IDs remain the original cohorts, including any changed membership.
    m.soil,m.h = soil,z
    summary.update(seed=seed,source_sha256=sha(Path(__file__)),
        entering=contrasts(m,inputs['sed']),corrected={**contrasts(m,h),**a},
        reintroduced={**contrasts(m,hh),**b},terrain=analyze(m,z,h,soil))
    summary['peak'] = used()
    (work/'paired'/str(seed)/'fresh.json').write_text(json.dumps(
        summary,indent=1,allow_nan=False)+'\n')
    print(seed,'checked',summary['flow'],summary['direct_check'],summary['peak'],flush=True)


if __name__=='__main__':
    main(**vars(args().parse_args()))

