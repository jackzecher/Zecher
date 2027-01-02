"""Build a development viewer from a shared, independent survey cache.

Example from Icefall-G13 after running survey.py for the two seeds:
    python g14/flow/grid.py --factor 5 --panels 24 281115 321492
"""
from pathlib import Path
import argparse, json, gzip, struct, sys, time, hashlib, subprocess
import numpy as np

import survey
from hydraulics import free_sections, final_sections, backwater, area_at_reference
from convey import unpack

def blocks(hd,A,src,ratio,panel_ratio):
    """Stream only nested sample rows in physical order, retaining reach ends."""
    meta=json.loads((src/'provenance.json').read_text())
    dense=survey.layout(A,hd['rivers'],meta['factor'])
    if int(dense[-1])!=meta['sections']:
        raise ValueError('observation size')
    n=meta['panels']+1
    batch=meta['block']
    cursor=0
    for start in range(0,meta['sections'],batch):
        end=min(start+batch,meta['sections'])
        path=src/f'{start:09d}.bin'
        sample=np.fromfile(path,'<f4').reshape(end-start,n,2)
        ix=np.arange(start,end)
        i=np.searchsorted(dense,ix,'right')-1
        keep=(ix-dense[i])%ratio==0
        i=i[keep]
        j=np.minimum(i+1,len(A['rx'])-1)
        t=(ix[keep]-dense[i])/(dense[i+1]-dense[i])
        def get(k):
            return A[k][i]+t*(A[k][j]-A[k][i])
        params=np.stack([get(k) for k in ['rz','rw','rmean','rbank','rbend']],axis=1)
        yield slice(cursor,cursor+len(i)),sample[keep,::panel_ratio,:].copy(),params,A['rq'][i]
        cursor+=len(i)

def save_binary(path,hd,body,updates):
    """Copy native arrays verbatim and replace only the five water tables."""
    fields=[]
    pieces=[]
    pos=0
    for entry in hd['fields']:
        n=int(np.prod(entry['shape']))*{'d8':1,'d16':2,'f4':4}[entry['enc']]
        name=entry['name']
        if name in updates:
            data=updates.pop(name)
            if entry['enc']!='f4' or not np.isfinite(data).all():
                raise ValueError(name)
            pieces.append(data.astype('<f4').tobytes())
            fields.append({**entry,'shape':[len(data)]})
        else:
            fields.append(entry)
            pieces.append(body[pos:pos+n])
        pos+=n
    if pos!=len(body) or updates:
        raise ValueError('layout mismatch')
    h=json.dumps({**hd,'fields':fields}).encode()
    h+=b' '*((-len(h))%4)
    raw=struct.pack('<I',len(h))+h+b''.join(pieces)
    tmp=path.with_suffix('.part')
    tmp.write_bytes(gzip.compress(raw,6,mtime=0))
    tmp.replace(path)

def check_bytes(path,base):
    hd,body,obs=unpack(path)
    old,data,a=unpack(base)
    # The five hydraulic fields form the tail of the G13 controls file.
    vary=('rise','area','ctlOffset','ctlRise','ctlArea')
    if set(f['name'] for f in hd['fields'][-5:])!=set(vary):
        raise ValueError('unexpected water fields')
    prefix=len(data)-sum(4*len(a[k]) for k in vary)
    if body[:prefix]!=data[:prefix] or old['rivers']!=hd['rivers']:
        raise ValueError('nonhydraulic data changed')
    p=obs['ctlOffset'].astype(int)
    if p[0]!=0 or np.any(np.diff(p)<=0) or not np.array_equal(p,obs['ctlOffset']):
        raise ValueError('spacing')
    if p[-1]!=len(obs['ctlRise'])-1 or len(obs['ctlArea'])!=p[-1]+1:
        raise ValueError('table bounds')
    if not np.all(obs['ctlArea']>0) or obs['ctlRise'].min() < -1.e-6:
        raise ValueError('invalid water states')
    mask=np.ones(len(p)-1,bool)
    max_up=-np.inf
    joins=0
    for start,end,dest in hd['rivers']:
        if end<len(p):
            mask[end-1]=False
        sub=slice(p[start],p[end-1]+1)
        water=np.interp(np.arange(p[start],p[end-1]+1),p[start:end],a['rz'][start:end])+obs['ctlRise'][sub]
        max_up=max(max_up,float(np.diff(water).max()))
        if dest>=0:
            if any(obs[k][end-1]!=obs[k][dest] for k in ['rz','area','rise']):
                raise ArithmeticError('junction mismatch')
            joins+=1
    dx=np.hypot(np.diff(a['rx']),np.diff(a['ry']))/np.diff(p)
    if max_up>=2.e-5 or np.max(dx[mask])>1.+1.e-6:
        raise ArithmeticError('invalid hydraulic table')
    return dict(frozen_prefix_sha256=hashlib.sha256(data[:prefix]).hexdigest(),
                max_uphill_m=max_up,maximum_spacing_m=float(np.max(dx[mask])),junctions=joins)

def quadrature(A,off,links):
    """Length weights for a reach integral. The gap between reaches has no length."""
    n=int(off[-1])
    dx=np.hypot(np.diff(A['rx']),np.diff(A['ry']))
    for a,b,c in links:
        if b<len(off)-1:
            dx[b-1]=0.
    ds=np.repeat(dx/np.diff(off[:-1]),np.diff(off[:-1]))
    weights=np.zeros(n)
    weights[:-1]=.5*ds
    weights[1:]+=.5*ds
    if not np.isclose(weights.sum(),dx.sum(),rtol=1.e-12,atol=1.e-9):
        raise ArithmeticError('inconsistent surveyed length')
    return weights

def solve(seed,args,folder):
    start=time.perf_counter()
    src=args.work/survey.prefix(seed,args.source_factor,args.source_panels)
    m=json.loads((src/'provenance.json').read_text())
    if (m['seed'],m['factor'],m['panels'],m['footprint'])!=(seed,args.source_factor,args.source_panels,.05):
        raise ValueError('cache metadata')
    signature=hashlib.sha256(args.html.read_bytes()+Path(survey.__file__).read_bytes()).hexdigest()
    if signature!=m['html_and_program']:
        raise ValueError('viewer or survey source changed')
    if m['factor']%args.factor or m['panels']%args.panels:
        raise ValueError('requested grid must be nested in observed grid')
    hd,body,A=survey.load(args.html,seed,args.work/'base')
    off=survey.layout(A,hd['rivers'],args.factor)
    count=int(off[-1])
    if count>=2**24:
        raise ValueError('float offset overflow')
    links=[(int(off[a]),int(off[b]),int(off[c]) if c>=0 else -1) for a,b,c in hd['rivers']]
    def stream():
        return blocks(hd,A,src,m['factor']//args.factor,m['panels']//args.panels)
    normal=np.full(count,np.nan)
    ref=np.empty(count)
    err=0.; nbound=0
    for sl,profiles,params,flux in stream():
        values,delta,active=free_sections(profiles,params)
        normal[sl]=values
        ref[sl]=params[:,0]
        err=max(err,delta)
        nbound+=active
    if not np.isfinite(normal).all() or err>1.e-6:
        raise ArithmeticError('incomplete sections')
    stage=backwater(normal,links,args.junction)
    print('inversion',seed,count,round(time.perf_counter()-start,1),flush=True)
    # Duplicate endpoints have a common head, area and discharge in the viewer.
    area=np.full(count,np.nan)
    speed=np.empty(count,dtype=np.float32)
    fast=above=wet_side=0
    deficit=0.
    terminal=off[np.array([b-1 for a,b,c in hd['rivers'] if c>=0],int)]
    above_only=0
    prior_area=np.full(count,np.nan)
    prior_spills=still_spills=0
    if not np.array_equal(A['ctlOffset'],survey.layout(A,hd['rivers'],1)[:-1]):
        raise ValueError('baseline control spacing changed')
    for sl,profiles,params,flux in stream():
        # For donor end knots use the single receiving cross-section below.
        mask=np.ones(len(profiles),bool)
        local=terminal[(terminal>=sl.start)&(terminal<sl.stop)]-sl.start
        mask[local]=False
        updated,rapid,overtop,wet,miss=final_sections(profiles[mask],params[mask],stage[sl][mask],flux[mask])
        j=np.arange(sl.start,sl.stop)[mask]
        k=np.searchsorted(off,j,'right')-1
        base_index=A['ctlOffset'][k]+(j-off[k])/args.factor
        lo=base_index.astype(int)
        hi=np.minimum(lo+1,len(A['ctlRise'])-1)
        base=A['ctlRise'][lo]+(base_index-lo)*(A['ctlRise'][hi]-A['ctlRise'][lo])
        prior_area[sl][mask]=area_at_reference(profiles[mask],params[mask],base)
        bank=params[mask,3]-params[mask,2]
        prior_spills+=int(np.sum(base>bank))
        still_spills+=int(np.sum((base>bank)&(stage[j]-params[mask,0]>bank)))
        area[sl][mask]=updated
        speed[sl][mask]=flux[mask]/updated
        deficit=max(deficit,miss)
        fast+=rapid
        above+=overtop
        wet_side+=wet
        is_new=np.ones(sl.stop-sl.start,bool)
        is_new[off[np.searchsorted(off,sl.start):np.searchsorted(off,sl.stop)]-sl.start]=False
        above_only+=int(np.sum(is_new&(stage[sl]>params[:,0]+params[:,3]-params[:,2])))
    for a,b,c in links:
        if c>=0:
            area[b-1]=area[c]
            speed[b-1]=speed[c]
            prior_area[b-1]=prior_area[c]
    if not np.isfinite(area).all() or (area<=0).any() or deficit>1.e-6:
        raise ArithmeticError(f'area minimum={area.min()}, capacity deficit={deficit}')
    weight=quadrature(A,off,hd['rivers'])
    baseline_vol=float(weight@prior_area)
    adjusted_vol=float(weight@area)
    rise=stage-ref
    knots=off[:-1]
    target=folder/f'{seed}.bin'
    save_binary(target,hd,body,dict(ctlOffset=knots,ctlRise=rise,ctlArea=area,
                                    rise=rise[knots],area=area[knots]))
    checks=check_bytes(target,args.work/'base'/target.name)
    def values(x):
        return np.percentile(x,[0,50,95,99,100]).tolist()
    stats=dict(seed=seed,subdivisions=args.factor,panels=args.panels,junction=args.junction,
        controls=count,deduplicated_sections=int(count-len(terminal)),reference_limited=nbound,
        normal_residual_max=err,final_capacity_deficit_max=deficit,
        max_backwater_m=float((stage-normal).max()),backed_up_gt_5mm=int((stage-normal>.005).sum()),
        length_m=float(weight.sum()),reference_nominal_m3=baseline_vol,
        adjusted_nominal_m3=adjusted_vol,change_in_nominal_m3=adjusted_vol-baseline_vol,
        reference_above_nominal_bank=prior_spills,newly_above_nominal_bank=above-still_spills,
        no_longer_above_nominal_bank=prior_spills-still_spills,
        above_nominal_bank=above,interior_above_bank=above_only,
        wet_at_observed_edge=wet_side,supercritical_section_estimate=fast,
        percentiles=[0,50,95,99,100],speed_m_s=values(speed),rise_m=values(rise),
        checks=checks,solver_wall_s=round(time.perf_counter()-start,3))
    (folder/f'{seed}-solve.json').write_text(json.dumps(stats,indent=2,allow_nan=False)+'\n')
    print(json.dumps(stats),flush=True)
    return target

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('seeds',type=int,nargs='+')
    cli.add_argument('--html',type=Path,default=survey.DEMO)
    cli.add_argument('--work',type=Path,default=survey.WORK)
    cli.add_argument('--source-factor',type=int,default=20)
    cli.add_argument('--source-panels',type=int,default=24)
    cli.add_argument('--factor',type=int,required=True)
    cli.add_argument('--panels',type=int,default=24)
    cli.add_argument('--junction',choices=['receiver','maximum'],default='receiver')
    args=cli.parse_args()
    if args.factor<=0 or args.panels<4 or args.panels%2:
        cli.error('factor > 0 and even number of panels >= 4 required')
    folder=args.work/f'solve-{args.factor}-{args.panels}-{args.junction}'
    folder.mkdir(parents=True,exist_ok=True)
    bins=[solve(s,args,folder) for s in args.seeds]
    subprocess.run([sys.executable,str(survey.ROOT/'controls/build.py'),str(folder/'candidate.html'),*map(str,bins)],check=True)
