"""Compact the active ice forest and track the simultaneous pressure constraints."""
from pathlib import Path
import sys, argparse, json, ctypes as ct
import trial
from trial import grow, np, SEEDS, HOME, digest, write, array, K, paths
sys.path.insert(0,str(HOME/'g14/pressure'))
from head import permit, minimum, RHO

def forest(full,rec,mask):
    """Dense downstream-first indices, then the actual non-ice outlet vertices."""
    active=full[mask[full]]
    exits=np.unique(rec[active][~mask[rec[active]]])
    key=np.concatenate((active,exits))
    local=np.empty(len(full),full.dtype)
    ix=np.arange(len(key),dtype=full.dtype)
    local[key]=ix
    r=ix.copy()
    n=len(active)
    r[:n]=local[rec[active]]
    if n!=mask.sum() or (r[:n]==ix[:n]).any() or ((r[:n]>ix[:n])&(r[:n]<n)).any():
        raise ValueError('incomplete, unordered or cyclic')
    return key,ix[:n],r,ix<n

def evaluate(order,r,live,b,h,stage,water,area,cut,sed,fm,disk,mode):
    if np.any(cut[~live]) or np.any(cut<0) or not all(np.isfinite(x).all()
            for x in (b,h,stage,water,area,cut,sed)):raise ValueError('ice domain')
    upper=paths(order,r,live,cut*area*(1.-fm))
    run=(order,r,live,b,h,stage,water)
    y=cut if mode=='original' else permit(*run,upper,cut,K[mode]/RHO)
    if (y>cut).any() or (y<0).any():raise ArithmeticError('wear bound')
    solid=y*area
    src=solid*(1.-fm)
    rock=np.maximum(y-sed,0.)*area
    rock[~live]=0.
    flux=paths(order,r,live,src)
    if not np.isclose(flux[live&~live[r]].sum(),src.sum(),rtol=1.e-11,atol=1.e-6):
        raise ArithmeticError('tracer closure')
    report=dict(extracted_m3=float(solid.sum()),fresh_m3=float(src.sum()),
                rock_m3=float(rock.sum()),disk_rock_m3=float(rock[disk].sum()))
    zero=np.zeros_like(b)
    for name,alpha in (('unloaded',1.),('hydraulic',1.),('pure',K['pure']/RHO),('air',K['air']/RHO)):
        f=zero if name=='unloaded' else flux
        pre=minimum(*run,f,zero,alpha)
        post=minimum(*run,f,y,alpha)
        bad0=~np.isfinite(pre)
        bad1=~np.isfinite(post)
        bad=bad0|bad1
        if mode!='original' and alpha>=K[mode]/RHO and (flux[bad]>1.e-6).any():
            raise ArithmeticError('failed imposed head limit '+name)
        report[name]=dict(pre_m3=float(src[bad0].sum()),post_m3=float(src[bad1].sum()),
                          either_m3=float(src[bad].sum()),disk_rock_m3=float(rock[disk&bad].sum()))
    return y,report

class Drain(trial.Recorder):
    mode='original'
    def evac(self,*a):
        result=super().evac(*a)
        n=a[0]
        ice=array(a[5],n)
        active=(ice>5.)&(array(a[3],n,ct.c_uint8)==0)
        gl=array(a[7],n)
        idx,order,r,live=forest(self.order,self.r,active)
        flag=np.zeros(n,bool)
        flag[self.disk]=True
        if np.any(gl[~active]!=0.):raise ArithmeticError('inactive wear')
        y,report=evaluate(order,r,live,array(a[4],n)[idx],ice[idx],self.stage[idx],
                     self.flow[idx]*self.dt,self.mesh.area[idx],gl[idx],self.model.f['sed'][idx],
                     self.model.par['fm'],flag[idx],self.mode)
        self.row['pressure']=report
        if self.mode!='original':gl[idx]=y
        return result

    def exit(self):
        if 'pressure' in self.row and not np.isclose(self.row['pressure']['extracted_m3'],
                    self.model.led[-1][19],rtol=1.e-11,atol=1.e-6):
            raise ArithmeticError('committed ice excavation')
        super().exit()

def run(work,seed,series,mode,start,through):
    label=json.loads((work/'receipt.json').read_text())['model'] if (work/'receipt.json').exists() else 'I1'
    if not 0<=start<through<=6:raise ValueError('interval')
    if series=='primary':raise ValueError('keep control')
    trial.Recorder=Drain
    Drain.mode=mode
    restart=f'primary:{start}' if start else None
    grow.grow(work,seed,series,model=label+'-'+mode,observer=trial.attach,restart=restart,through=through)
    root=work/series/str(seed)
    report={'mode':mode,'sha256':{Path(p).name:digest(Path(p)) for p in
                                (trial.__file__,__file__,HOME/'g14/pressure/head.py',HOME/'g14/evacuation/budget.py')}}
    report['steps_sha256']=digest(root/'steps.jsonl')
    if mode=='original':
        for i in range(start+1,through+1):
            stage=f'stage{i}.json'
            primary=json.loads((work/'primary'/str(seed)/stage).read_text())['files']
            if primary!=json.loads((root/stage).read_text())['files']:
                raise ArithmeticError('control diverged')
        report['archives_identical']=True
    write(root/'pressure.json',report)
    print(report,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('work',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('series')
    p.add_argument('mode',choices=K)
    p.add_argument('--start',type=int,default=4)
    p.add_argument('--through',type=int,default=5)
    run(**vars(p.parse_args()))
