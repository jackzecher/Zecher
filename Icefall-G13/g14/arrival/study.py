"""Execute the fixed reduced study. No calls into the terrain solver."""
from argparse import ArgumentParser
from pathlib import Path
import json
import resource
from decimal import Decimal as D,getcontext
from cases import (OUT,HERE,GAPS,TOL,SCALES,CLOCKS,SEED,sha,table,actual,fixed_controls,
                   lake,lake_reference,geometries,joint)
from moments import (MODES,ZERO,ONE,Jet,State,stores,layers,direct,check_trace,
                     primitives,depth,dot,BASIS)
from quadrature import quadrature,sampled

NAMES=('volume','potential')


def report(s,mode,n=1):
    standard=direct(s,mode)
    exact=quadrature(s,mode,n)
    checks=check_trace(s,mode)
    checks.update(water_error=standard['volume']-sum(stores(s)),
                  split_volume_error=exact['volume']-standard['volume'],
                  split_potential_error=exact['potential']-standard['potential'],
                  partition_error=exact['partition_error'],
                  negative_depth_error=min(ZERO,exact['min_depth']))
    return dict(**standard,**checks,wet=exact['area'],pieces=exact['pieces'])


def trial_geometry(samples):
    levels=[]
    scales=[]
    for name,s in samples.items():
        chosen=not name.startswith('seeded-') or int(name.split('-')[-1])<4
        for mode in MODES:
            status=report(s,mode)
            levels.append(dict(case=name,mode=mode,**status))
            if chosen:
                # Height at corner zero is an independent perturbation for
                # all occupied cases. The dry control is left dry.
                delta=State((Jet(s.h[0]),*s.h[1:]),s.z,s.f,s.area) if s.h[0]>0 else s
                base=quadrature(delta,mode)
                for n in SCALES:
                    t=base if n==1 else quadrature(delta,mode,n)
                    approx=sampled(s,mode,n)
                    item=dict(case=name,mode=mode,n=n,split_count=t['pieces'],
                              water=t['volume'],potential=t['potential'],area=t['area'],
                              gradient_volume=t['gradient_volume'],gradient_potential=t['gradient_potential'],
                              volume_error=t['volume']-status['volume'],
                              potential_error=t['potential']-status['potential'],
                              area_error=t['area']-status['wet'],partition_error=t['partition_error'],
                              gradient_volume_error=t['gradient_volume']-base['gradient_volume'],
                              gradient_potential_error=t['gradient_potential']-base['gradient_potential'],
                              sampling_volume=approx['sampled']-status['volume'],
                              sampling_potential=approx['sampled_potential']-status['potential'])
                    scales.append(item)
    return levels,scales


def hydrostatic():
    rows=[]
    for level in [D('.8')]+[ONE-d for d in GAPS]+[ONE,D('1.2')]:
        area,volume,expected=lake_reference(level)
        s=lake(level)
        for mode in MODES:
            t=direct(s,mode)
            q=quadrature(s,mode)
            check=primitives(s,mode)
            points=[(D(i)/10,D(j)/10,D(10-i-j)/10) for i in range(11) for j in range(11-i)]
            miss=max(abs(depth(p,check)-max(ZERO,level-dot(p,s.z))) for p in points)
            row=dict(head=level,mode=mode,wet=q['area'],volume=t['volume'],potential=t['potential'],
                     depth_error=miss,area_error=q['area']-area,volume_error=t['volume']-volume,
                     potential_error=t['potential']-expected)
            if level!=ONE:
                moving=quadrature(lake(Jet(level)),mode)
                v=moving['gradient_volume']
                p=moving['gradient_potential']
                row.update(dv=v,dp=p,area_gradient_error=v-area,head_gradient_error=p-level*v)
            rows.append(row)
    return rows


def time_series(measured):
    out=[]
    for tag in CLOCKS:
        for mode in MODES:
            prior=None
            for relative in range(-3,4):
                s,water,obs=measured[tag,relative]
                t=direct(s,mode)
                p=next(x for x in layers(s,mode) if x.index==5)
                row=dict(clock=tag,mode=mode,relative=relative,at=D(obs['at']),volume=t['volume'],
                         bed=t['bed'],quadratic=t['quadratic'],potential=t['potential'],
                         original=D(obs['potential']),geometry_change=t['potential']-D(obs['potential']),
                         corner_error=max(abs(a-b) for a,b in zip(stores(s),water)),
                         blend=p.blend,peak_x=p.peak[0],peak_y=p.peak[1],peak_z=p.peak[2],
                         elevation=dot(s.z,p.peak),reach=s.f[0])
                if prior:
                    old,amount,energy=prior
                    work=sum((z+h)*(b-a) for z,h,a,b in zip(old.z,old.h,amount,water))
                    row.update(storage_change=t['volume']-sum(amount),linear=work,
                               change=t['potential']-energy,remainder=t['potential']-energy-work)
                    if mode=='original':
                        row.update(prior_remainder_error=row['remainder']-D(obs['local']))
                if mode=='original':
                    row['prior_potential_error']=row['geometry_change']
                prior=s,water,t['potential']
                out.append(row)
    return out


def limits(controls,prior):
    rows=[]
    for key,build in controls.items():
        for mode in MODES:
            end=direct(build(ONE),mode)
            for gap in GAPS+(ZERO,):
                f=ONE-gap
                s=build(f)
                q=direct(s,mode)
                row=dict(case=key,mode=mode,gap=gap,**q,
                         volume_error=q['volume']-end['volume'],
                         remaining=end['potential']-q['potential'])
                if key in CLOCKS and mode=='original':
                    row['prior_potential_error']=q['potential']-prior[key,gap]
                if gap>0:
                    jet=quadrature(build(Jet(f)),mode)
                    eps=gap*D('1e-6')
                    a=direct(build(f-eps),mode)
                    b=direct(build(f+eps),mode)
                    row.update(secant=row['remaining']/gap,
                               slope_difference=row['remaining']/gap-jet['gradient_potential'])
                    for k in NAMES:
                        slope=(b[k]-a[k])/(2*eps)
                        derivative=jet['gradient_'+k]
                        row.update({k+'_derivative':derivative,k+'_central':slope,
                                    k+'_derivative_error':(derivative-slope)/max(ONE,abs(slope))})
                rows.append(row)
    return rows


def joint_limits():
    out=[]
    for mode in MODES:
        p0=direct(joint(0,0,ZERO),mode)
        for gap in GAPS:
            row=dict(mode=mode,gap=gap)
            for x,y in [(1,0),(0,1),(1,1)]:
                t=direct(joint(x,y,gap),mode)
                for k in NAMES:
                    row[k+f'_{x}{y}']=(t[k]-p0[k])/gap
            for k in NAMES:
                row[k+'_defect']=row[k+'_11']-row[k+'_10']-row[k+'_01']
            out.append(row)
    return out


def run(folder):
    if not __debug__:
        raise RuntimeError('assertions required')
    folder.mkdir(parents=True,exist_ok=True)
    if (folder/'study.json').exists():
        raise FileExistsError('retain the prior result and select a fresh evidence folder')
    measured,prior,origin=actual()
    controls=fixed_controls(measured)
    geometry=dict(geometries(measured,controls))
    files=('PLAN.md','cases.py','moments.py','quadrature.py','study.py')
    info=dict(source={k:sha(HERE/k) for k in files},inputs=origin,precision=getcontext().prec,
              seed=SEED,tolerance=str(TOL),count={},results={},max_abs={},tests={})

    def save(name,rows):
        file=folder/(name+'.csv.gz')
        table(file,rows)
        cols=sorted({k for row in rows for k in row if k.endswith('_error')})
        maxima={k:max(abs(r.get(k,ZERO)) for r in rows) for k in cols}
        info['results'][file.name]=sha(file)
        info['count'][name]=len(rows)
        info['max_abs'][name]={k:f'{v:.15g}' for k,v in maxima.items()}
        info['tests'][name]=all(v<TOL for v in maxima.values())
        print(name,len(rows),'maximum',max(maxima.values(),default=ZERO),
              'RSS KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
    save('events',time_series(measured))
    gradient=limits(controls,prior)
    save('approach',gradient)
    corners=joint_limits()
    save('simultaneous',corners)
    save('rest',hydrostatic())
    direct_check,partitions=trial_geometry(geometry)
    save('layers',direct_check)
    save('subdivision',partitions)
    info['tests']['primary_continuity']=all(abs(v['remaining'])<TOL for v in gradient
                                           if v['mode']=='primary' and v['gap']==GAPS[-1])
    info['tests']['primary_additivity']=all(abs(v['potential_defect'])<TOL for v in corners
                                           if v['mode']=='primary' and v['gap']==GAPS[-1])
    (folder/'study.json').write_text(json.dumps(info,indent=1,allow_nan=False)+'\n')
    print('reduced tests',info['tests'])
    if not all(info['tests'].values()):
        raise ArithmeticError('one or more reduced checks failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--evidence',type=Path,default=OUT)
    run(cli.parse_args().evidence)
