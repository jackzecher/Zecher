"""Targeted G02/G03 sensitivity. No writes to the actual formation or source.
Run from release root with python -B validation/recurrence.py 321492 281115.
"""
from pathlib import Path
import os,sys,time,json,argparse,tempfile,hashlib,gc
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[key]='1'
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
ENGINE=Path(os.environ.get('ICE_RECURRENCE_ENGINE',ROOT/'engine')).resolve()
sys.path.insert(0,str(ENGINE))
import numpy as np
import form
YEAR=3.156e7
FIELDS=('bed','sed','overbank','river','marine','slid','glac','wear','gw')
def hashfile(path):
    with path.open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()
def signature(I):
    records={}
    def mark(k,v):
        a=np.ascontiguousarray(v)
        h=hashlib.sha256(str((a.dtype,a.shape)).encode())
        h.update(a.view(np.uint8))
        records[k]=h.hexdigest()
    for key,v in I.f.items():mark('f_'+key,v)
    for key,v in I.last.items():mark('l_'+key,v)
    for k in ('xy','area','p','nb','tri','L','fw','rim'):mark(k,getattr(I.mesh,k))
    for k in ('H','R','expo','led','diffusion','step','t'):mark(k,getattr(I,k))
    return records
def branch(path,folder,plan):
    I=form.Island.load(path,folder)
    assert I.pitch==30. and I.t==-22000.
    first=I.step
    snapshots=[]
    for dt in plan:
        count=len(getattr(I,'diffusion',[]))
        I.advance(float(dt))
        led=I.led[-1]
        snapshots.append(dict(t=I.t,dt=dt,sea_level_m=led[1],step=I.step,
            spreading_executed=len(getattr(I,'diffusion',[]))>count,
            landslide_count=int(led[10]),routed_bed_reversal_before_refresh=led[20],
            peak_ice_m=led[17],solid_residual_engine_fraction=led[6],marine_export_m3=led[38]))
    I.hydro()
    hashes=signature(I)
    state={k:I.f[k] for k in FIELDS}
    state.update({k:I.last[k] for k in ('rec','ord','mode','ocean','H','Q','run','w')})
    state['ocean']=state['ocean']==1
    state['Q']=state['Q']/YEAR
    report=dict(t=I.t,start_step=first,steps=snapshots,hashes=hashes,final_reversed=I.final_reversed)
    I.log.close()
    return report,state

def outlets(s):
    sea=s['ocean'];rec=s['rec']
    node=np.arange(len(rec))
    terminal=sea|sea[rec]
    root=np.where(terminal,node,rec)
    for i in range(len(rec).bit_length()):
        q=root[root]
        if np.array_equal(root,q):break
        root=q
    assert np.all(terminal[root])
    assert np.all(~sea[root[~sea]])
    return root
def difference(a,b,xy,area):
    land=(~a['ocean'])&(~b['ocean'])
    flow=land&((a['Q']>=.02)|(b['Q']>=.02))
    rise=b['bed']-a['bed']
    shift=np.abs(rise)
    recv=a['rec']!=b['rec']
    mouths=[outlets(s) for s in [a,b]]
    delta=np.linalg.norm(xy[mouths[0]]-xy[mouths[1]],axis=1)
    def km(mask):return float(area[mask].sum()/1.e6)
    def summary(mask):
        total=km(mask)
        if not total:return None
        x=shift[mask]
        return dict(nodes=int(mask.sum()),area_km2=total,
            abs_bed_delta_p50_95_99_max_m=np.percentile(x,[50,95,99,100]).tolist(),
            abs_bed_delta_area_mean_m=float(np.average(x,weights=area[mask])),
            over_1m_km2=km(mask&(shift>1)),over_10m_km2=km(mask&(shift>10)),
            changed_receiver_km2=km(mask&recv),changed_receiver_fraction=km(mask&recv)/total,
            changed_outlet_km2=km(mask&(delta>0)),outlet_shift_over_250m_km2=km(mask&(delta>250)),
            outlet_shift_over_1km_km2=km(mask&(delta>1000)),
            abs_discharge_delta_p50_95_99_max_m3s=np.percentile(abs(b['Q'][mask]-a['Q'][mask]),[50,95,99,100]).tolist())
    def local(i):
        def classify(s):
            return dict(mode=int(s['mode'][i]),marine=bool(s['ocean'][i]),bed_m=float(s['bed'][i]),
                pond_head_m=float(s['w'][i]),ice_m=float(s['H'][i]),flow_m3s=float(s['Q'][i]),receiver=int(s['rec'][i]))
        return dict(node=int(i),xy_m=xy[i].tolist(),coarse=classify(a),half=classify(b),
            changes_m={k:float(b[k][i]-a[k][i]) for k in FIELDS},outlet_shift_m=float(delta[i]))
    def worst(mask,v):
        ids=np.flatnonzero(mask)
        return local(int(ids[np.argmax(v[ids])])) if len(ids) else None
    peaks=[]
    cand=np.argsort(-shift)
    for i in cand:
        if all(np.linalg.norm(xy[i]-xy[j])>=500 for j in peaks):peaks.append(i)
        if len(peaks)>=6:break
    def delivery(s):
        sea=s['ocean'];tips=(~sea)&sea[s['rec']]
        peak=np.argmax(np.where(tips,s['Q'],-1.))
        return dict(outlet_count_above_0p02=int((tips&(s['Q']>=.02)).sum()),largest_m3s=float(s['Q'][peak]),
             largest_position_m=xy[peak].tolist(),total_m3s=float(s['Q'][tips].sum()),
             exposed_km2=km(~sea),glacier_km2=km(~sea&(s['mode']==1)))
    shelf=land&((a['bed']<0)|(b['bed']<0))
    dry=land&(a['mode']==0)&(b['mode']==0)
    return dict(both_nonmarine=summary(land),nonmarine_below_present_sea_level=summary(shelf),
        both_nonmarine_above_0m=summary(land&~shelf),both_nonmarine_open=summary(dry),
        nonmarine_in_either_flow_mask=summary(flow),
        marine_class_flips_km2=km(a['ocean']!=b['ocean']),
        changed_channel_threshold_km2=km(land&((a['Q']>=.02)!=(b['Q']>=.02))),
        coarse=delivery(a),half=delivery(b),
        worst_separated_bed_changes_all_six=[local(i) for i in peaks],
        worst_nonmarine_bed_change=worst(land,shift),largest_nonmarine_outlet_shift=worst(land,delta),
        largest_discharge_change=worst(land,np.abs(a['Q']-b['Q'])))
def test(seed,root,out,dt,repeat):
    path=root/str(seed)/'stage5.npz'
    digest=hashfile(path)
    with np.load(path) as f:xy=f['xy'];area=f['area'];assert seed==int(f['seed'])
    out.mkdir(exist_ok=True,parents=True)
    t0=time.perf_counter();started=time.process_time()
    report=dict(seed=seed,checkpoint_sha256=digest,pitch_m=30,dt_y=dt,nodes=len(area),
        source_sha256={k:hashfile(ENGINE/k) for k in ['form.py','land.cpp','spread_pc.hpp','world.py','land.so']},
        G02='UNVERIFIED',G03='UNVERIFIED',full_steps=[],diff_fields=[])
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for j in range(repeat):
            record,state=branch(path,Path(tmp)/f'full{j}',[dt])
            print(seed,'repeat',j+1,round(time.perf_counter()-t0,1),flush=True)
            if j==0:baseline=state
            else:
                first=report['full_steps'][0]['hashes']
                report['diff_fields'].append([k for k in sorted(set(first)|set(record['hashes'])) if first.get(k)!=record['hashes'].get(k)])
            report['full_steps'].append(record)
            del state
            gc.collect()
        report['identical_fields']=not any(report['diff_fields'])
        record,split=branch(path,Path(tmp)/'halves',[dt/2,dt/2])
        report['split_steps']=record
        report['changes']=difference(baseline,split,xy,area)
        assert record['t']==report['full_steps'][0]['t']
    report['source_unchanged']=digest==hashfile(path)
    assert report['source_unchanged']
    report['cpu_s']=time.process_time()-started
    report['wall_s']=time.perf_counter()-t0
    target=out/f'{seed}-{dt}y.json'
    target.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(seed,report['identical_fields'],report['wall_s'],report['changes']['both_nonmarine'],flush=True)
def stocks(seed,root,out,dt):
    """Inspect sediment held for later transfer in the archived stage 5 state."""
    path=root/str(seed)/'stage5.npz'
    with np.load(path) as a:
        area=a['area'];xy=a['xy'];ice=a['l_H'];on=a['f_onice'];pend=a['f_pend'];sea=a['l_ocean']==1
        mode=a['l_mode'];bed=a['f_bed'];sed=a['f_sed']
        def case(i):
            return dict(node=int(i),xy_m=xy[i].tolist(),area_m2=float(area[i]),bed_m=float(bed[i]),
                loose_cover_m=float(sed[i]),mode=int(mode[i]),sea=bool(sea[i]),ice_m=float(ice[i]),
                onice_m_equiv=float(on[i]),onice_m3=float(area[i]*on[i]),
                pending_m_equiv=float(pend[i]),pending_m3=float(area[i]*pend[i]))
        def statement(x):
            ids=np.flatnonzero(x>0)
            if not len(ids):return dict(positive=0,volume_m3=0.)
            subset=x[ids]
            return dict(positive=len(ids),volume_m3=float(area@x),max_node_m3=float(max(area*x)),
                p50_95_99_max_m=np.percentile(subset,[50,95,99,100]).tolist(),
                largest_equivalent=case(int(np.argmax(x))))
        result=dict(seed=seed,year=float(a['t']),onice=statement(on),pending=statement(pend),
            onice_greater_than_local_ice_nodes=int((on>ice).sum()),
            onice_greater_than_local_ice_m3=float((area*on)[on>ice].sum()),
            method='Thickness equivalents are queued transfer divided by node area, not represented deposit surface thickness.')
        report=out/f'{seed}-{dt}y.json'
        if report.exists():
            row=json.loads(report.read_text())['changes']['worst_nonmarine_bed_change']
            i=row['node'];p=a['p'];neighbors=a['nb'][p[i]:p[i+1]]
            result.update(focus=case(i),neighbors=[case(j) for j in neighbors],
                max_change_m=float(row['changes_m']['bed']),
                max_change_local_net_m3=float(area[i]*row['changes_m']['bed']),
                adjacent_queued_onice_m3=float((on[neighbors]*area[neighbors]).sum()))
    out.mkdir(exist_ok=True,parents=True)
    (out/f'{seed}-stocks.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(seed,result['onice'],result.get('adjacent_queued_onice_m3'),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('seeds',type=int,nargs='+')
    p.add_argument('--release',type=Path,default=ROOT/'release')
    p.add_argument('--out',type=Path,default=ROOT/'evidence'/'recurrence')
    p.add_argument('--dt',type=int,choices=[400,500],default=500)
    p.add_argument('--repeat',type=int,choices=[2,3],default=3)
    p.add_argument('--stocks',action='store_true',help='Inspect prior transfer stocks next to recorded discrepancies without advancing formation')
    args=p.parse_args()
    for seed in args.seeds:
        if args.stocks:stocks(seed,args.release,args.out,args.dt)
        else:test(seed,args.release,args.out,args.dt,args.repeat)
