"""Stage 5 replay. Raw stage 4 and stage 5 remain read only."""
import argparse,ctypes as ct,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from budget import solve,K

def array(x,n,t=ct.c_double):
    return np.ctypeslib.as_array(ct.cast(x,ct.POINTER(t)),(n,))
def sha(p):
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()

class Gate:
    def __init__(self,model,lib,mode):
        self.m,self.lib,self.mode=model,lib,mode
        self.focus=np.sum((self.m.mesh.xy-[21600.,17200.])**2,axis=1)<=500.**2
        self.wear=np.zeros(self.m.mesh.N)
    def __getattr__(self,k):return getattr(self.lib,k)
    def start(self,dt):
        self.row={'dt_yr':dt}
        self.dt=dt
        self.before={k:self.m.f[k].copy() for k in ('bed','sed','cum','pend','onice')}
        self.captured=False
    def route(self,*a):
        n=self.lib.route(*a)
        self.r=array(a[10],n,ct.c_int32)
        self.order=array(a[12],n,ct.c_int32)
        self.stage=array(a[9],n)
        self.first=True
        return n
    def accum(self,*a):
        c=self.lib.accum(*a)
        if self.first:
            self.flow=array(a[4],a[0])
            self.first=False
        return c
    def evac(self,*a):
        assert not self.captured
        self.captured=True
        n=a[0];live=(array(a[5],n)>5.)&(array(a[3],n,ct.c_uint8)==0)
        gl=array(a[7],n)
        area=self.m.mesh.area
        self.row['demand_m3']=float(area@gl)
        c=self.lib.evac(*a)
        self.row['allowed_m3']=float(area@gl)
        fm=self.m.par['fm']
        cut,checks=solve(self.order,self.r,live,array(a[4],n),array(a[5],n),self.stage,self.flow*self.dt,
                         area,gl,fm,self.mode)
        self.row['audit']=checks
        self.row['fresh_waterborne_m3']=float((1.-fm)*(area@cut))
        for region,ind in [('all',slice(None)),('circle',self.focus)]:
            s=self.m.f['sed'][ind];y=cut[ind];A=area[ind]
            self.row[region]=dict(ice_bedrock_m3=float(A@np.maximum(y-s,0.)),ice_cover_m3=float(A@np.minimum(y,s)))
        self.wear+=cut
        if self.mode!='original':gl[:]=cut
        return c
    def fluvial13(self,*a):
        if not self.captured:raise ArithmeticError('no glacial call')
        c=self.lib.fluvial13(*a)
        self.fl=self.m.f['bed'].copy()
        return c
    def dump(self,*a):
        initial=float(array(a[7],a[0]).sum())
        c=self.lib.dump(*a)
        bk=array(a[11],8)
        if not np.isclose(initial,bk[0]+bk[1],atol=1e-5,rtol=1e-10):
            raise ArithmeticError('till budget')
        self.row['till_in_m3']=initial
        self.row['till_deposition_m3']=float(bk[0])
        self.row['till_displaced_m3']=float(bk[1])
        self.after_dump=self.m.f['bed'].copy()
        return c
    def finish(self):
        f=self.m.f; a=self.m.mesh.area;before=self.before
        z=f['bed'];s=f['sed'];rock=z-s
        row=self.row
        l=self.m.led[-1]
        change=sum((f[k]-before[k]) for k in ('bed','onice','pend'))
        error=float(a@change-l[3]+l[4])
        if abs(error)>1.e-4+1.e-8*(abs(l[3])+abs(l[4])):raise ArithmeticError(('solids',error))
        if abs(l[19]-row['fresh_waterborne_m3']/(1.-self.m.par['fm']))>.0001:raise ArithmeticError('wear')
        row.update(t=int(l[0]),sea_m=float(l[1]),solid_error_m3=error,export_m3=float(l[4]),
                 ice_km2=float(l[18]),peak_ice_m=float(l[17]),max_runoff_m3s=float(l[16]))
        uplift=f['cum']-before['cum']
        r0=before['bed']-before['sed']+uplift
        for region,idx in [('all',slice(None)),('circle',self.focus)]:
            def vol(x):return float(a[idx]@x[idx])
            row[region].update(rock_lowered_m3=vol(r0-rock),uplift_m3=vol(uplift),
                fluvial_and_wear_m3=vol(self.fl-before['bed']-uplift),till_deposit_m3=vol(self.after_dump-self.fl),
                subsequent_surface_m3=vol(z-self.after_dump),loose_change_m3=vol(s-before['sed']),
                pending_change_m3=vol(f['pend']-before['pend']),onice_change_m3=vol(f['onice']-before['onice']),
                min_rock_m=float(rock[idx].min()),max_cover_m=float(s[idx].max()))
        active=np.flatnonzero(self.wear>0)
        def report(i):
            return dict(id=int(i),xy_m=self.m.mesh.xy[i].tolist(),rock_m=float(rock[i]),cover_m=float(s[i]),
                        H_m=float(self.m.last['H'][i]),wear_m=float(self.wear[i]),water_m3yr=float(self.m.last['Q'][i]))
        row['lowest_excavated']=report(active[rock[active].argmin()])
        row['most_wear']=report(int(self.wear.argmax()))
        row['lowest_circle']=report(np.flatnonzero(self.focus)[rock[self.focus].argmin()])
        return row

def check(obj,path):
    obj.hydro()
    expected={'H':obj.H,'R':obj.R,'expo':obj.expo.astype('f4'),'led':np.array(obj.led)}
    expected.update({'f_'+k:v for k,v in obj.f.items()})
    expected.update({'l_'+k:v for k,v in obj.last.items() if isinstance(v,np.ndarray)})
    with np.load(path) as a:
        assert set(expected)=={k for k in a.files if k.startswith(('f_','l_')) or k in ('R','H','led','expo')}
        for k,v in expected.items():
            b=a[k]
            if v.shape!=b.shape or v.dtype!=b.dtype or v.tobytes()!=b.tobytes():
                raise ArithmeticError((k,v.shape,b.shape,np.max(np.abs(v.astype(float)-b.astype(float)))))
        for k in ('step','t','pitch'):
            if getattr(obj,k)!=a[k]:raise ArithmeticError(k)
    return len(expected)
def run(build,root,seed,out,mode):
    out.mkdir(exist_ok=False,parents=True)
    sys.path.insert(0,str(build.resolve()/'engine'))
    import form
    path=root/str(seed)/'stage4.npz'
    m=form.Island.load(path,out)
    assert (m.step,m.t,m.pitch,m.seed)==(762,-60000.,30.,seed)
    # Stage 4 saves the last rainfall raster. The rain update cadence is
    # every fourth step. Reconstruct the currently held samples at 762.
    m.rainN=m.mesh.node(m.R)
    form.lib=g=Gate(m,form.lib,mode)
    stats=dict(seed=seed,variant=mode,start=sha(path),world=sha(build/'engine/world.py'),
        lib=sha(build/'engine/land.so'),trace=[],check_order=['adverse_source_m3','work_or_adverse_source_m3',
        'potential_lift_J','unfunded_lift_J','adverse_throughput_m3','edge_throughput_m3'])
    t=time.monotonic()
    while m.t< -22000:
        dt=min(750.,-22000.-m.t)
        g.start(dt)
        m.advance(dt)
        row=g.finish();stats['trace'].append(row)
        print(row['t'],round(row['all']['ice_bedrock_m3']),round(row['circle']['min_rock_m'],2),
              round(row['audit']['hydraulic_post'][0]),round(time.monotonic()-t,2),flush=True)
    assert len(stats['trace'])==51
    if mode=='original':stats['verified_arrays']=check(m,path.with_name('stage5.npz'))
    else:m.hydro()
    stats['floor_m']=float(np.min((m.f['bed']-m.f['sed'])[g.focus]))
    stats['seconds']=time.monotonic()-t
    (out/'stage5.json').write_text(json.dumps(stats,allow_nan=False,separators=(',',':'))+'\n')
    np.savez_compressed(out/'final.npz',bed=m.f['bed'].astype('f4'),sed=m.f['sed'].astype('f4'),
        wear=g.wear.astype('f4'),H=m.last['H'].astype('f4'),m=m.last['mode'],rec=m.last['rec'],Q=m.last['Q'].astype('f4'))
    print('complete',stats.get('verified_arrays','variant'),time.monotonic()-t,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('build','root','out'):p.add_argument(key,type=Path)
    p.add_argument('seed',type=int);p.add_argument('mode',choices=K)
    run(**vars(p.parse_args()))
