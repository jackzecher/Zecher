"""Run a controlled formation with per-process records and identical survey dates."""
import argparse, ctypes as ct, json, shutil, sys
from pathlib import Path
import grow
from grow import np
from audit import HOME, SEEDS, write, digest
sys.path.insert(0,str(HOME/'g14/numerics'))
sys.path.insert(0,str(HOME/'g14/evacuation'))
import pond_stage
from budget import paths, inspect, K

def prepare(work,dest,model):
    work=work.resolve()
    dest=dest.resolve()
    if dest.exists():raise FileExistsError(dest)
    dest.mkdir(parents=True)
    for part in ('build','c7'):
        shutil.copytree(work/part,dest/part)
    receipt={'model':model,'source':digest(Path(__file__))}
    if model=='I2':
        receipt['pond']=pond_stage.stage(dest/'build')
    elif model!='I1':raise ValueError('unknown model')
    receipt['form_sha256']=digest(dest/'build/engine/form.py')
    write(dest/'receipt.json',receipt)

def array(a,n,t=ct.c_double):
    return np.ctypeslib.as_array(ct.cast(a,ct.POINTER(t)),(n,))

class Recorder:
    """Single-process passive instrumentation. No copy is passed back into a kernel."""
    def __init__(self,model,lib):
        self.model=model
        self.lib=lib
        self.record=(model.out/'steps.jsonl').open('x')
        self.running=False
        self.mesh=None

    def __getattr__(self,name):return getattr(self.lib,name)

    def enter(self,dt):
        self.dt=dt
        self.running=True
        m=self.model
        if self.mesh is not m.mesh:
            self.mesh=m.mesh
            self.disk=np.flatnonzero(np.hypot(*(m.mesh.xy-[21500.,17300.]).T)<=1500)
        self.row=dict(step=m.step+1,time=m.t+dt,dt=dt,pitch=m.pitch)
        self.need_route=True
        self.need_flow=False

    def route(self,*a):
        result=self.lib.route(*a)
        if self.running and self.need_route:
            n=a[0]
            self.need_route=False
            self.need_flow=True
            self.level=a[7].value
            self.r=array(a[10],n,ct.c_int32)
            self.order=array(a[12],n,ct.c_int32)
            self.stage=array(a[9],n)
            self.row['sea']=self.level
        return result

    def accum(self,*a):
        result=self.lib.accum(*a)
        if self.running and self.need_flow:
            self.flow=array(a[4],a[0])
            self.need_flow=False
        return result

    def evac(self,*a):
        n=a[0];ice=array(a[5],n)
        live=(ice>5.)&(array(a[3],n,ct.c_uint8)==0)
        gl=array(a[7],n)
        area=self.mesh.area
        self.row['requested_m3']=float(area@gl)
        result=self.lib.evac(*a)
        # Account for the whole connected subglacial path. No tuning of cuts.
        order=self.order[live[self.order]]
        cut=gl*area
        src=cut*(1.-self.model.par['fm'])
        flux=paths(order,self.r,live,src)
        if not np.isclose(flux[live&~live[self.r]].sum(),src.sum(),rtol=1.e-11,atol=1.e-6):
            raise ArithmeticError('ice path closure')
        bad,work,cost,deficit,_,_=inspect(order,self.r,live,array(a[4],n),ice,self.stage,
                                           self.flow*self.dt,flux,gl,K['hydraulic'],False)
        rock=np.maximum(gl-self.model.f['sed'],0.)*area
        idx=self.disk
        self.row.update(allowed_m3=float(cut.sum()),fresh_m3=float(src.sum()),
            adverse_pressure_m3=float(src[bad].sum()),failed_work_or_pressure_m3=float(src[work].sum()),
            work_deficit_J=float(deficit),work_J=float(cost),ice_rock_m3=float(rock.sum()),
            disk_rock_m3=float(rock[idx].sum()),disk_failed_rock_m3=float(rock[idx][work[idx]].sum()))
        return result

    def mark(self,name,fn,*args):
        m=self.model
        z=m.f['bed']
        before=z.copy()
        result=fn(*args)
        diff=z-before
        high=int(diff.argmax());low=int(diff.argmin())
        def data(i):
            return dict(i=i,xy_m=m.mesh.xy[i].tolist(),before_m=float(before[i]),after_m=float(z[i]),
                        change_m=float(diff[i]),area_m2=float(m.mesh.area[i]))
        self.row[name]=dict(rise=data(high),fall=data(low),
            deposition_m3=float(m.mesh.area@np.maximum(diff,0.)),
            erosion_m3=float(m.mesh.area@np.maximum(-diff,0.)))
        if name=='coast':self.before_sea=before
        if name=='spread':
            delta=z-self.before_sea
            i=int(delta.argmax())
            self.row['net_marine']=dict(i=i,xy_m=m.mesh.xy[i].tolist(),before_m=float(self.before_sea[i]),
                after_m=float(z[i]),change_m=float(delta[i]))
            self.before_sea=None
        return result

    def coast13(self,*a):return self.mark('coast',self.lib.coast13,*a)
    def mouths13(self,*a):return self.mark('delivery',self.lib.mouths13,*a)
    def spread_pc(self,*a):return self.mark('spread',self.lib.spread_pc,*a)

    def exit(self):
        self.running=False
        m=self.model
        rock=m.f['bed'][self.disk]-m.f['sed'][self.disk]
        j=int(self.disk[rock.argmin()])
        self.row.update(disk_min_rock_m=float(rock.min()),disk_position_m=m.mesh.xy[j].tolist(),
                        disk_floor_cover_m=float(m.f['sed'][j]),old_grade=float(m.led[-1][20]))
        print(json.dumps(self.row,allow_nan=False,separators=(',',':')),file=self.record,flush=True)
        self.r=self.order=self.stage=self.flow=None

def attach(island):
    import form
    watch=Recorder(island,form.lib)
    form.lib=watch
    real=island.advance
    def advance(dt):
        watch.enter(dt)
        row=real(dt)
        watch.exit()
        return row
    island.advance=advance

def run(dest,seed):
    receipt=json.loads((dest/'receipt.json').read_text())
    if receipt['form_sha256']!=digest(dest/'build/engine/form.py'):raise ValueError('changed build')
    grow.grow(dest,seed,'primary',model=receipt['model'],observer=attach)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    c=p.add_subparsers(dest='what',required=True)
    s=c.add_parser('prepare')
    s.add_argument('work',type=Path)
    s.add_argument('dest',type=Path)
    s.add_argument('model',choices=['I1','I2'])
    r=c.add_parser('run')
    r.add_argument('dest',type=Path)
    r.add_argument('seed',type=int,choices=SEEDS)
    a=p.parse_args()
    if a.what=='prepare':prepare(a.work,a.dest,a.model)
    else:run(a.dest,a.seed)
