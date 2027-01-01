"""Coupled catchment controls without mutating the archived formation.

python validation/physics.py runs/281115/stage6.npz [--half]
Requires the compiled G13 engine. The current forcing is varied uniformly
on one immutable whole-island bed. No place is selected by its outcome.
"""
import argparse, ctypes as ct, hashlib, json, os, sys, time, tempfile, subprocess
from pathlib import Path
from types import SimpleNamespace
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[k]='1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
import numpy as np
import form, world
from form import lib,v,d
TOL=.001
SEC=3.156e7

def total(x):
    return float(np.sum(x,dtype=np.float64))

def record(y,through,floor,labels):
    """Independent signed residual in m3. No adjustable epsilon in decision."""
    exceed=np.abs(y)>TOL*through+floor
    ratio=np.divide(abs(y),through,out=np.zeros_like(y),where=through>0)
    k=int(np.argmax(abs(y)-TOL*through-floor))
    return dict(failed=int(exceed.sum()),n=int(len(y)),max_abs_m3=float(np.max(np.abs(y))),
        largest_fraction_nonzero_throughput=float(ratio.max()),
        largest_excess_m3=max(0.,float(abs(y[k])-TOL*through[k]-floor[k])),
        critical_unit=int(labels[k]),critical_signed_residual_m3=float(y[k]),
        critical_throughput_m3=float(through[k]),critical_floor_m3=float(floor[k]))

def inventory(z):
    A=z['area']
    return np.array([total(A*z['f_'+s]) for s in ('bed','pend','onice','overbank','gw','iceprev')])

def history(path,z):
    """Cross-check endpoints against recorded transfers, using no reconstructed erosion."""
    l=z['led']
    if l.shape[1]!=46: raise ValueError('Requires a G13 ledger with exactly 46 columns')
    t=l[:,0].astype(int)
    w=l[:,23:32]; f=l[:,32:38]; m=l[:,38:46]
    zeros=np.zeros(len(l))
    def compare(a,b,r=zeros):
        scale=np.maximum.reduce([a,b,abs(r)])
        return record(a-b-r,scale,zeros,t)
    check={}
    check['ice_adjustment_unmatched_net_m3']=total(w[:,5])
    check['ice_adjustment_gross_m3']=total(abs(w[:,5]))
    check['water_without_counting_an_ice_import']=compare(w[:,0],w[:,1]+w[:,2],w[:,3]+w[:,4])
    check['coarse_outlet_partition']=compare(form.PAR['coarse']*m[:,3],m[:,1]+m[:,5])
    check['fine_outlet_partition']=compare((1.-form.PAR['coarse'])*m[:,3],m[:,2]+m[:,6])
    check['offshore_export_partition']=compare(m[:,0],m[:,5]+m[:,6])
    check['wet_cells_with_lost_storage_m3']=total(w[:,7])
    check['coastal_deliveries_isolated_m3']=total(m[:,4])
    check['coastal_isolated_fraction']=total(m[:,4])/total(m[:,3]) if total(m[:,3]) else None
    check['months_or_weather_resolved']=False
    check['unphysical_sign_counts']={
        'offshore_exceeds_all_export':int((m[:,0]>l[:,4]).sum()),
        'isolated_exceeds_deposits':int((m[:,4]>m[:,1]+m[:,2]+1.e-6).sum()),
        'settled_overbank_exceeds_available':int((f[:,0]>f[:,3]+1.e-6).sum()),
        'negative_incoming_soil_or_outgoing_water':int(((m[:,3]<0)|(w[:,2]<0)).sum())}
    # Independently difference integrated snapshots. Each interval includes any
    # regridding between stages. The reported bed change is never subtracted.
    check['snapshot_intervals']=[]
    keys=['bed','pend','onice','overbank','gw','iceprev']
    files=sorted(path.parent.glob('stage[1-6].npz'))
    last=None
    for fn in files:
        if fn.name>path.name:continue
        with np.load(fn,allow_pickle=False) as prev:
            n=int(prev['step'])
            if n>len(l) or int(prev['seed'])!=int(z['seed']):continue
            if not np.array_equal(prev['led'],l[:n]): raise ValueError('history mismatch '+str(fn))
            vals=inventory(prev)
        if last is not None:
            name,base,ix=last
            a=l[ix:n]; delt=vals-base
            def endpoint(src,sink,storage):
                residual=src-sink-storage;through=max(src,sink,abs(storage))
                return dict(input_m3=src,output_m3=sink,change_m3=float(storage),residual_m3=float(residual),
                            within_band_zero_floor=bool(abs(residual)<=TOL*through))
            check['snapshot_intervals'].append(dict(start=name,stop=fn.stem,rows=n-ix,
                uplift_solid_export_bed_and_pending=endpoint(total(a[:,3]),total(a[:,4]),sum(delt[:3])),
                cumulative_overbank=endpoint(total(a[:,32]),0,delt[3]),
                groundwater=endpoint(total(a[:,26]),total(a[:,30]),delt[4]),
                ice_column_provisional=endpoint(total(a[:,27]),0,.9*delt[5]),
                storage_delta_m3=dict(zip(keys,map(float,delt)))))
        last=(fn.stem,vals,n)
    check['notes']=['critical_unit is the end year of a step. Zero floor is used for history screens.',
        'The bed includes all rock and loose sediment. Pending debris and entrained supraglacial rubble are additional stocks.',
        'Ice inventory uses a uniform 0.9 water equivalent. Ocean ice transitions are absent from the land-only delta, so a mismatch remains visible.',
        'The groundwater ledger records land change and drowned groundwater separately. No first-interval closure is inferred without an initial archive.']
    return check

def observer():
    """Compile a scratch copy with one read-only transfer probe in Spillage.
    The native version is always run and retained for comparison.
    """
    engine=ROOT/'engine'
    native=(engine/'land.cpp').read_text()
    head=native.split('#include "watershed.hpp"')[0]
    kernel=native[native.index('X int fluvial13('):native.index('// G12 test ABI.')]
    header=(engine/'watershed.hpp').read_text()
    where='settled+=dv;'
    if header.count(where)!=1:raise ValueError('Observer needs review for changed Spillage')
    probe="""
    if(dv>0. && catchment[b]!=catchment[i]) {
        other_in[catchment[b]]+=dv;
        other_out[catchment[i]]+=dv;
    }
    """
    sidecar=head+"""
    static const I*catchment=nullptr;
    static D*other_in=nullptr,*other_out=nullptr;
    X void observe(const I*id,D*in,D*out){catchment=id;other_in=in;other_out=out;}
    """+header.replace(where,where+probe)+kernel
    with tempfile.TemporaryDirectory() as folder:
        so=Path(folder)/'transfer.so'
        subprocess.run(['g++','-std=c++17','-O3','-march=native','-fno-math-errno',
          '-fopenmp','-shared','-fPIC','-x','c++','-','-o',str(so)],
          input=sidecar,text=True,check=True)
        result=ct.CDLL(str(so))
        result.observe.restype=None
        return result

class Controls:
    def __init__(self,z):
        self.mesh=M=form.Mesh.__new__(form.Mesh)
        M.N=self.N=len(z['area'])
        M.maps={}
        for k in ('area','xy','p','nb','L','rim'):
            setattr(M,k,np.ascontiguousarray(z[k]))
        n=self.N
        self.A=M.area
        self.sea=world.sealevel(float(z['t']))
        self.cold=world.cold(float(z['t']))
        self.b=z['f_bed'];self.s=z['f_sed'];self.K=z['l_K']
        self.P=np.maximum(0.,M.node(z['R']))
        self.zero=np.zeros(n)
        self.oc=np.empty(n,'u1');self.w=np.empty(n);self.rec=np.empty(n,'i4')
        self.order=np.empty(n,'i4');self.length=np.empty(n)
        count=lib.route(n,v(M.p),v(M.nb),v(M.L),v(self.b),v(self.zero),v(M.rim),d(self.sea),
                        v(self.oc),v(self.w),v(self.rec),v(self.length),v(self.order))
        if count!=n:raise ValueError('unrouted nodes')
        self.land=self.oc==0
        self.mode=((self.w-self.b>.05)&self.land).astype('u1')*2
        root=self.rec.copy()
        for _ in range(n.bit_length()):
            p=root[root]
            if np.array_equal(p,root):break
            root=p
        if not (self.oc[root]==1).all():raise ValueError('nonmarine routing terminal')
        self.labels,self.map=np.unique(root[self.land],return_inverse=True)
        self.B=len(self.labels)
        self.catch=np.full(n,-1,dtype='i4')
        self.catch[self.land]=self.map
        self.probe=observer()
        # The same competence and roughness parameters as the active fluvial solver.
        # Hold the archived resistance field fixed across controlled interventions.
        par=form.PAR
        dT=-par['dT']*self.cold**.8+(2.5 if float(z['t'])<-2.7e6 else 0.)
        def uptake(h):return np.clip(self.P/1.2,0,1)/(1+np.exp(np.clip((self.b-self.sea-h-dT/.0062)/(70 if h==960 else 90),-40,40)))
        veg=np.maximum(uptake(960),.6*uptake(1560))
        hold=1-par['veg']*veg
        self.kr=par['Kr']*self.K*hold;self.ks=par['Ks']*hold
        ua=self.acc(self.land*self.A)
        h=np.maximum(self.b,self.w)
        s=np.maximum(0,(h-h[self.rec])/self.length)
        gm=self.acc(self.land*self.A*np.minimum(s,1.5))/np.maximum(ua,1.e-9)
        soil=self.acc(self.land*self.A*np.clip(self.s/.4,0,1))/np.maximum(ua,1.e-9)
        size=np.exp(np.interp(gm,[.38,.83,.95],np.log([par['Dlow'],10*par['Dlow'],.5])))
        self.qraw=2.23e6*size**3*np.clip(s,.01,.2)**-2.24*(1+(s/par['Sriv'])**4)
        self.mod=par['bare']+(1-par['bare'])*soil

    def acc(self,x):
        y=np.empty(self.N)
        lib.accum(self.N,v(self.rec),v(self.order),v(x),v(y));return y

    def by(self,vol):
        return np.bincount(self.map,vol[self.land],minlength=self.B)

    def flux(self,g0,scale,dt):
        """Production rain partition then discharge, independently recompute ET and expected storage."""
        gw=g0.copy()
        p=self.P*scale
        harness=SimpleNamespace(mesh=self.mesh,rainN=p,f=dict(gw=gw,bed=self.b,sed=self.s,iceprev=self.zero.copy()))
        runoff,fast,wbook=form.Island.budget(harness,dt,self.sea,self.cold,self.zero,self.oc)
        Q=self.acc(runoff*self.A)
        Qf=self.acc(fast*self.A)
        rain=p*(1-.2*self.cold)
        pet=np.maximum(.07,.61-.00022*np.maximum(0,self.b-self.sea)-.24*self.cold)
        part=self.s/(.25+self.s)
        evap=(rain/np.hypot(1,rain/pet))*(.45+.55*part)
        net=np.maximum(0,rain-evap)
        tau=.06+np.minimum(2.5,.35*self.s)
        recharge=net*(.18+.65*part)/(1+.4*net)
        analytic=np.minimum(.04+.24*np.maximum(self.s,0),tau*recharge+(g0-tau*recharge)*np.exp(-dt/tau))
        stores=np.max(np.abs(analytic[self.land]-gw[self.land]))
        src=self.by(rain*self.A*dt)
        out=self.by(evap*self.A*dt)+Q[self.labels]*dt
        dv=self.by((gw-g0)*self.A)
        water=dict(rain_m3=total(src),groundwater_delta_m3=total(dv),river_out_m3=total(Q[self.labels])*dt,
                groundwater_end_m3=total(gw*self.A),max_independent_storage_error_m=float(stores),
                max_discharge_m3_s=float(Q.max()/SEC),quick_flow_exceeds_total=int((Qf>Q+1e-8).sum()),
                production_ice_import_m3=float(wbook[5]),negative_storage_nodes=int((gw<0).sum()))
        return water,src-out-dv,np.maximum.reduce([src,out,abs(dv)]),gw,runoff,Q,Qf

    def sediment(self,Q,Qf,runoff,dt,trace=True):
        m=self.mesh;par=form.PAR
        crit=np.clip(self.qraw,runoff*2400.,par['qc'])*self.mod
        def invoke(compiled):
            bed=self.b.copy();sed=self.s.copy()
            hist=np.zeros(self.N);age=hist.copy();freq=hist.copy();load=hist.copy()
            book=np.zeros(8);flood=np.zeros(6)
            passes=compiled.fluvial13(self.N,v(self.rec),v(self.length),v(self.order),v(self.A),v(self.oc),v(self.mode),v(self.w),
                v(np.maximum(Q,.001)),v(self.kr),v(self.ks),d(par['Kt']),v(crit),d(par['m']),d(dt),v(self.zero),v(self.zero),
                d(1200.),v(bed),v(sed),v(load),v(book),v(m.p),v(m.nb),v(m.L),v(Qf),v(hist),v(age),v(freq),v(flood))
            return bed,sed,hist,load,book,flood,passes,age,freq
        current=invoke(lib)
        bed,sed,hist,load,book,flood,passes,_,_=current
        dz=bed-self.b
        diff=dz*self.A
        src=self.by(np.maximum(-diff,0))
        dst=self.by(np.maximum(diff,0))+load[self.labels]
        detail=dict(eroded_m3=total(src),deposited_m3=total(np.maximum(diff,0)),outlet_m3=total(load),
            overbank_m3=total(hist*self.A),overbank_record_discrepancy_m3=total(hist*self.A)-float(flood[0]),
            lake_deposit_m3=float(book[3]),max_abs_bed_change_m=float(abs(dz).max()),negative_sediment_nodes=int((sed<0).sum()),
            active_set_passes=int(passes),active_set_unresolved=int(book[5]),negative_outlets=int((load<0).sum()),
            annual_overbank_water_m3=float(flood[1]),annual_two_pulse_supply_m3=float(flood[2]),
            island_residual_m3=total(src)-total(dst))
        if trace:
            detail['basins_ignoring_cross_divide_exchange']=record(src-dst,np.maximum(src,dst),self.floor,self.labels)
            if flood[0]>0.:
                sidein=np.zeros(self.B);sideout=np.zeros(self.B)
                self.probe.observe(v(self.catch),v(sidein),v(sideout))
                twin=invoke(self.probe)
                exact=all(np.array_equal(lhs,rhs) for lhs,rhs in zip(current,twin))
                detail['observer_exactly_matches_numerical_outputs']=exact
                detail['observer_peak_bed_error_m']=float(np.max(abs(current[0]-twin[0])))
                detail['cross_divide_observed_m3']=total(sidein)
                detail['cross_divide_debit_minus_credit_m3']=total(sideout)-total(sidein)
                detail['cross_divide_basin_importers']=int((sidein>0).sum())
                detail['cross_divide_basin_exporters']=int((sideout>0).sum())
                if exact:
                    src+=sidein
                    dst+=sideout
            else:
                detail['cross_divide_observed_m3']=0.
        return detail,src-dst,np.maximum(src,dst)

    def evaluate(self,half=False):
        # Separate null experiments establish scale-specific numerical floors.
        # Short coupled interventions are expressed in years of annualized rates.
        gw_zero=np.zeros(self.N)
        initial_store=np.where(self.land,np.minimum(.01,.5*(.04+.24*np.maximum(self.s,0))),0.)
        _,err,_,g,r,q,u=self.flux(initial_store,0.,1.)
        water_floor=abs(err)
        _,err,_=self.sediment(self.zero,self.zero,self.zero,1.,trace=False)
        self.floor=solid_floor=abs(err)
        cases={}
        def test(name,g0,mul,dt):
            detail,y,t,gw,r,q,u=self.flux(g0,mul,dt)
            solid,z,k=self.sediment(q,u,r,dt)
            detail['basins']=record(y,t,water_floor,self.labels);solid['basins']=record(z,k,solid_floor,self.labels)
            detail['island_residual_m3']=total(y)
            cases[name]=dict(rain_multiplier=mul,years=dt,water=detail,fluvial_solid=solid)
            return gw
        test('source_off',gw_zero,0.,1.)
        test('dry',gw_zero,.25,1.)
        test('baseline',gw_zero,1.,1.)
        g=test('wet',gw_zero,1.5,1.)
        g=test('high_input',g,3.,1./12)
        g=test('recession',g,0.,1.)
        g=test('depletion',g,0.,20.)
        test('recovery',g,1.,1.)
        offset=cases['source_off']
        signal=lambda name:cases[name]['water']['river_out_m3']
        checks=dict(no_supply_exact_zero_flow=signal('source_off')==0.,
            no_supply_no_overbank=offset['fluvial_solid']['overbank_m3']==0.,
            no_supply_max_motion_under_1e_minus_9_m=offset['fluvial_solid']['max_abs_bed_change_m']<=1e-9,
            rainfall_increases_discharge=signal('wet')>signal('baseline')>signal('dry')>0.,
            recession_has_decreasing_stored_water=signal('recession')>signal('depletion')/20.>0.,
            recovery_positive_flow=signal('recovery')>0.,
            independent_groundwater_max_error_under_1e_minus_10_m=all(x['water']['max_independent_storage_error_m']<1e-10 for x in cases.values()))
        halfstep=None
        if half:
            _,_,_,g0,_,q0,_=self.flux(gw_zero,1.,.5)
            _,_,_,g1,_,q1,_=self.flux(g0,1.,.5)
            _,_,_,g2,_,q2,_=self.flux(gw_zero,1.,1.)
            halfstep=dict(scenario='Fixed baseline rain, empty stores, 2 × 0.5 vs 1 year. Hydrology only.',
                outlet_l1_m3=total(np.abs((.5*(q0+q1)-q2)[self.labels])),
                max_storage_error_m=float(np.max(abs(g1-g2))))
        return dict(nodes=self.N,land_km2=total(self.A[self.land])/1e6,basins=self.B,
            floor_calibration=dict(water='Zero atmospheric input with initial 10 mm aquifer, 1 y',
              solids='No water, no imported sediment, no pending material, 1 y',
              max_water_basin_m3=float(water_floor.max()),max_solid_basin_m3=float(solid_floor.max())),
            controls=cases,checks=checks,local_halves=halfstep)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('state',type=Path)
    ap.add_argument('--half',action='store_true')
    ap.add_argument('--out',type=Path,default=ROOT/'evidence/physics')
    args=ap.parse_args();t=time.perf_counter()
    with np.load(args.state,allow_pickle=False) as z:
        seed=int(z['seed'])
        with args.state.open('rb') as stream: sha=hashlib.file_digest(stream,'sha256').hexdigest()
        result=dict(seed=seed,stage=args.state.stem,simulation_year=float(z['t']),sha256=sha,
                     archive_checks=history(args.state,z),interventions=Controls(z).evaluate(args.half))
    result['observer']='Only if the temporary flux observer matches native output exactly are measured cross-divide flood deposits credited and debited. Residuals ignoring interbasin exchange are retained too.'
    result['limitation']='Subset of M04/G04. Active production budget, route, accumulation and fluvial kernels on a frozen, ice-free stage bed. Annualized forcing experiments, no tectonic, reach-to-reach flood-wave, channel migration or marine reworking. Each sediment response uses the same initial bed. Only groundwater is carried between wet, high_input, recession, depletion and recovery cases. Water is returned to its channel after temporary flooding. The test does not certify actual flood-wave routing. Diagnostics cannot certify full physical acceptance.'
    result['elapsed_s']=time.perf_counter()-t
    args.out.mkdir(parents=True,exist_ok=True)
    path=args.out/f'{seed}-{args.state.stem}.json'
    path.write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
    print(path,result['elapsed_s'],'s')
    print(result['interventions']['checks'])
    for name,record_ in result['interventions']['controls'].items():
        print(name,'water, solids basin failures',*(record_[i]['basins']['failed'] for i in ['water','fluvial_solid']))
if __name__=='__main__':main()
