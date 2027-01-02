"""Account for isolated river and wave loads before marine spreading."""
from pathlib import Path
import json, argparse, ctypes as ct
import trial, drain
from trial import np, grow, SEEDS, array, write, digest
from numba import njit

@njit(cache=True)
def sea_component(p,nb,b,ice,rim,ocean,tide):
    good=(b<tide)&(ice<1.12*(tide-b))
    seen=good&(rim!=0)&(ocean!=0)
    stack=np.empty(len(b),np.int32)
    end=0
    for i in range(len(b)):
        if seen[i]:
            stack[end]=i
            end+=1
    k=0
    while k<end:
        i=stack[k]
        k+=1
        for h in range(p[i],p[i+1]):
            j=nb[h]
            if good[j] and not seen[j]:
                seen[j]=True
                stack[end]=j
                end+=1
    return seen

def relax(lib,mesh,sea,bed,loose,stock):
    """The native plume already added the disconnected stock to bed and loose."""
    import form
    if (stock<0.).any() or not np.isfinite(stock).all():raise ValueError('stock')
    volume=stock.sum()
    h=stock/mesh.area
    base=loose-h
    if base.min() < -1.e-8:raise ArithmeticError('unavailable grains')
    substrate=bed-h
    moved=0.
    for sweep in range(1,201):
        amount=lib.repose(mesh.N,*map(form.v,(mesh.p,mesh.nb,mesh.L,mesh.area)),
                          form.d(sea),form.d(.68),form.d(.12),60,form.v(bed),form.v(h),None)
        if amount==0.:break
        moved+=amount
    else:raise ArithmeticError(('gravity iteration exhausted',amount))
    err=h@mesh.area-volume
    if abs(err)>max(1.e-5,volume*1.e-11) or h.min()<0.:
        raise ArithmeticError(('stock',err,h.min()))
    if np.max(np.abs(bed-h-substrate))>1.e-8:
        raise ArithmeticError('substrate changed')
    loose[:]=base+h
    return dict(sweeps=sweep,moved_m3=float(moved),stock_error_m3=float(err),
                thickest_m=float(h.max()))

class Observer(drain.Drain):
    mobile=False

    def enter(self,dt):
        super().enter(dt)
        self.inherited=getattr(self,'previous',None)
        self.previous=None

    def coast13(self,*a):
        self.river=array(a[13],a[0]).copy()
        return super().coast13(*a)

    def plume(self,*a):
        n=a[0]
        m=self.mesh
        ocean=array(a[7],n,ct.c_uint8)
        ice=array(a[9],n)
        load=array(a[13],n)
        sea=a[15].value
        bed=array(a[16],n)
        loose=array(a[17],n)
        book=array(a[18],8)
        b=bed.copy()
        z=loose.copy()
        result=self.lib.mouths13(*a)
        info=dict(input_m3=float(load.sum()),exported_m3=float(book[0]),blocked_m3=float(book[4]),
                  native_max_rise_m=float(np.max(bed-b)),mobilized=self.mobile)
        if load.max()>0.:
            connected=sea_component(m.p,m.nb,b,ice,m.rim,ocean,sea+.5)
            stranded=(~connected)&(load>0.)
            stock=np.where(stranded,load,0.)
            if not np.isclose(stock.sum(),book[4],rtol=1.e-11,atol=1.e-6):
                raise ArithmeticError(('component mismatch',stock.sum(),book[4]))
            info.update(points=int(stranded.sum()),river_m3=float(self.river[stranded].sum()),
                        grounded_m3=float(stock[(ice>0.)&(ice>=1.12*(sea+.5-b))].sum()))
            if stranded.any():
                i=int(stock.argmax())
                info.update(largest_i=i,freeboard_m=float(b[i]-sea-.5),
                            river_at_i_m3=float(self.river[i]),stage0_m=float(b[i]),
                            volume_m3=float(load[i]),plume_m=float(bed[i]))
                if self.mobile:info.update(relax(self.lib,m,sea,bed,loose,stock))
                info['settled_m']=float(bed[i])
        error=(loose-z)@m.area+book[0]-load.sum()
        if abs(error)>max(1.e-5,load.sum()*1.e-10) or np.max(abs(bed-loose-(b-z)))>1.e-8:
            raise ArithmeticError(('plume',error))
        info['balance_m3']=float(error)
        self.row['orphan']=info
        self.river=None
        return result

    def mouths13(self,*a):return self.mark('delivery',self.plume,*a)

    def exit(self):
        f=self.model.f
        if self.inherited is not None and self.inherited[0] is self.model.mesh:
            i=self.inherited[1]
            self.row['follow']=dict(i=i,bed_m=float(f['bed'][i]),loose_m=float(f['sed'][i]))
        spot=self.row.get('net_marine',self.row['delivery']['rise'])
        i=spot['i']
        self.previous=(self.mesh,i)
        self.row['end']=dict(i=i,bed_m=float(f['bed'][i]),loose_m=float(f['sed'][i]),
                             summit_m=float(f['bed'].max()))
        super().exit()

def prepare(work,dest,label):
    if label not in ('I3','I4'):raise ValueError('treatment')
    trial.prepare(work,dest,'I2')
    write(dest/'treatment.json',dict(label=label,pressure='hydraulic' if label=='I4' else 'original',
        code={Path(p).name:digest(Path(p)) for p in (__file__,trial.__file__,drain.__file__)}))

def run(work,seed,control=False,start=0,through=6,repeat=None):
    if control and repeat:raise ValueError('two labels')
    if not 0<=start<through<=6:raise ValueError('date order')
    receipt=json.loads((work/'receipt.json').read_text())
    if receipt['form_sha256']!=digest(work/'build/engine/form.py'):raise ValueError('changed build')
    label='I2'
    if not control:
        treatment=json.loads((work/'treatment.json').read_text())
        label=treatment['label']
        for p in (__file__,trial.__file__,drain.__file__):
            if treatment['code'][Path(p).name]!=digest(Path(p)):raise ValueError('changed observer')
    Observer.mobile=not control
    Observer.mode='original' if control else treatment['pressure']
    trial.Recorder=Observer
    series=('coast-check' if start==1 else f'coast-check-{start}') if control else (repeat or 'primary')
    restart=f'primary:{start}' if start else None
    grow.grow(work,seed,series,model=label,observer=trial.attach,through=through,restart=restart)
    root=work/series/str(seed)
    if control or repeat:
        matches=[]
        for k in range(start+1,through+1):
            path=f'stage{k}.json'
            files=json.loads((work/'primary'/str(seed)/path).read_text())['files']
            check=json.loads((root/path).read_text())['files']
            matches.append({p:check.get(p)==h for p,h in files.items()})
        write(root/'match.json',matches)
        if not all(all(m.values()) for m in matches):raise ArithmeticError('control diverged')
        print('all archives reproduced',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    cmd=p.add_subparsers(dest='cmd',required=True)
    q=cmd.add_parser('prepare')
    q.add_argument('work',type=Path)
    q.add_argument('dest',type=Path)
    q.add_argument('label',choices=['I3','I4'])
    q=cmd.add_parser('run')
    q.add_argument('work',type=Path)
    q.add_argument('seed',type=int,choices=SEEDS)
    q.add_argument('--control',action='store_true')
    q.add_argument('--repeat')
    q.add_argument('--start',type=int,default=0)
    q.add_argument('--through',type=int,default=6)
    a=vars(p.parse_args())
    fn=prepare if a.pop('cmd')=='prepare' else run
    fn(**a)
