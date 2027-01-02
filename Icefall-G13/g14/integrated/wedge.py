"""Finite shallow failure screen on the unchanged I4 history. No survey locations."""
import argparse,ctypes as ct
from pathlib import Path
from types import SimpleNamespace as NS
import numpy as np
from audit import SEEDS,digest,write
from gauge import read

FIELDS='face b c down group area excess head forest fixed'.split()
STATS=('exposed eligible prisms positive candidates bonds selected selected_cells groups drive margins internal '
       'optimal error volume').split()
BASE=dict(depth=1.,weight=15.7,water=9.80665,cohesion=.9,angle=np.deg2rad(40.),roots=22.,decay=4.96)
TRIALS=dict(primary=(4,{}),drained=(4,dict(water=0.)),saturated=(4,{}),
        no_roots=(4,dict(roots=0.)),shallow=(4,dict(depth=.5)),deep=(4,dict(depth=2.)),
        coarse=(2,{}),fine=(8,{}))

def inputs(w,s):
    if s not in SEEDS:raise ValueError('development only')
    raw=w/'primary'/str(s)/'stage6.npz'
    v=w/'audits'/str(s)/'cover.npz'
    q=w/'season'/str(s)
    mirror=q/'day1095.npz'
    hashes=dict(terrain=digest(raw),cover=digest(v),pressure=digest(mirror))
    if read(q/'finished.json')['files'][mirror.name]!=hashes['pressure'] or read(q/'start.json')['input']!=hashes['terrain']:
        raise ValueError('stale water')
    with np.load(raw) as b,np.load(v) as f,np.load(mirror) as d:
        if str(f['input_sha256'])!=hashes['terrain']:raise ValueError('stale cover')
        if b['seed']!=s or b['t']!=0:raise ValueError('wrong history')
        stock=b['f_sed']
        fixed=(b['l_ocean']!=0)|(b['l_mode']==2)
        wet=fixed|(b['l_H']>0)|(b['l_mode']!=0)|(b['l_w']>b['f_bed'])
        scale=(.02+.18*(stock/(stock+.25)))*b['area']
        water=d['water']
        if np.any(water[fixed]!=0.) or water.max()>0:raise ValueError('aquifer range')
        ci=np.divide(1.,scale,where=~fixed,out=np.zeros_like(scale))
        return NS(xy=b['xy'],tri=b['tri'],z=b['f_bed'],stock=stock,wet=wet,
              deficit=-ci*water,forest=f['forest'].astype(float)),hashes

class Solver:
    def __init__(self,so):
        self.sha=digest(so)
        self.dll=ct.CDLL(str(so.resolve()))
        self.ptr=ct.POINTER(ct.c_double)
        def a(t):return np.ctypeslib.ndpointer(dtype=t,flags='C_CONTIGUOUS')
        r,i,b=a('f8'),a('i4'),a('u1')
        self.run=self.dll.wedge_survey
        self.run.argtypes=[ct.c_int]*3+[r,i,r,r,b,r,r,r,r,ct.POINTER(self.ptr),ct.c_char_p]
        self.run.restype=ct.c_int64
        self.dll.free_throws.argtypes=[self.ptr]
        self.dll.free_throws.restype=None
        self.opt=self.dll.wedge_cut
        self.opt.argtypes=[ct.c_int]*2+[r,i,r,b]
        self.opt.restype=ct.c_double

    def binary(self,value,links,cost):
        a=np.ascontiguousarray(value,'f8')
        e=np.ascontiguousarray(links,'i4').reshape(-1,2)
        c=np.ascontiguousarray(cost,'f8')
        if a.ndim!=1 or c.shape!=(len(e),) or c.min(initial=0)<0 or not np.isfinite(c).all() or not np.isfinite(a).all():
            raise ValueError('unaries')
        if e.min(initial=0)<0 or e.max(initial=-1)>=len(a) or np.any(e[:,0]==e[:,1]):
            raise ValueError('link')
        mask=np.zeros(len(a),'u1')
        value=self.opt(len(a),len(e),a,e,c,mask)
        return value,mask.astype(bool)

    def solve(self,m,n=4,**material):
        if not set(material)<=set(BASE) or n not in (1,2,4,8,16):raise ValueError('config')
        arr=[np.ascontiguousarray(getattr(m,k),dtype=t) for k,t in zip(
            'xy tri z stock wet deficit forest'.split(),'f8 i4 f8 f8 u1 f8 f8'.split())]
        xy,tri,z,stock,wet,deficit,tree=arr
        if any(v.shape!=(len(xy),) for v in arr[2:]) or xy.shape!=(len(z),2) or tri.shape!=(len(tri),3):
            raise ValueError('domain')
        param=np.array(list(dict(BASE,**material).values()),dtype='f8')
        if any(not np.isfinite(v).all() for v in arr+[param]) or min(stock.min(),deficit.min(),tree.min())<0. or tree.max()>1.:
            raise ValueError('material')
        result=self.ptr()
        error=ct.create_string_buffer(256)
        stats=np.empty(len(STATS))
        count=self.run(n,len(tri),len(xy),*arr,param,stats,ct.byref(result),error)
        if count<0:raise ArithmeticError(error.value.decode())
        data=np.empty((count,len(FIELDS)))
        if count:
            try:data[:]=np.ctypeslib.as_array(result,shape=data.shape)
            finally:self.dll.free_throws(result)
        if not np.isfinite(data).all() or not np.isfinite(stats).all():raise ArithmeticError('bad state')
        a=dict(zip(STATS,stats))
        if not (a['exposed']+1.e-6>=a['eligible'] and a['eligible']+1.e-6>=a['positive']
                and a['positive']+1.e-6>=a['selected']>=0.):raise ArithmeticError('area')
        if abs(a['selected']-data[:,5].sum())>max(1.e-6,1.e-11*a['selected']):raise ArithmeticError('area sum')
        idx,inv=np.unique(data[:,4],return_inverse=True)
        if len(idx)!=a['groups']:raise ArithmeticError('groups')
        size=np.bincount(inv,data[:,5])
        a['largest_area']=size.max(initial=0.)
        a['median_area']=float(np.median(size)) if len(size) else None
        a['one_cell_groups']=int((np.bincount(inv)==1).sum())
        return data,a

def corners(b,c,down,n):
    x=np.where(down[:,None],np.array([1,0,1]),np.array([0,1,0]))+b[:,None]
    y=np.where(down[:,None],np.array([1,1,0]),np.array([0,0,1]))+c[:,None]
    v=np.stack([n-x-y,x,y],axis=-1)
    if v.min(initial=0)<0:raise AssertionError('outside triangle')
    return v/n

def verify(m,n,rows,params):
    # Second physical calculation on the selected cells. Recover the
    # actual 3-D triangle normals rather than the force solver gradients.
    diff=0.
    count=0.
    mass=0.
    for lo in range(0,len(rows),40000):
        batch=rows[lo:lo+40000]
        f,b,c,down=batch[:,:4].astype(int).T
        cells=m.tri[f]
        if m.wet[cells].any():raise ArithmeticError('unsupported')
        p=corners(b,c,down,n)
        xyz=np.concatenate([m.xy[cells],m.z[cells,None]],axis=2)
        u=p@xyz
        normal=np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0])
        surface=np.linalg.norm(normal,axis=1)*.5
        area=normal[:,2]*.5
        cos=area/surface
        sin=np.linalg.norm(normal[:,:2],axis=1)/(2.*surface)
        def field(v):return (p@v[cells,None])[:,:,0]
        D=params['depth']
        if (field(m.stock)<D-1.e-10).any():raise ArithmeticError('overdraw')
        support=np.maximum(0.,D-field(m.deficit).mean(1))
        eff=params['weight']*D-params['water']*support
        shear=surface*(params['cohesion']+field(m.forest).mean(1)*params['roots']*np.exp(-params['decay']*D))
        balance=params['weight']*area*D*sin-shear-eff*area*cos*np.tan(params['angle'])
        if area.min()<=0 or balance.min()<-1.e-7:raise ArithmeticError('unstable')
        diff=max(diff,np.max(abs(balance-batch[:,6])))
        count+=area.sum()
        mass+=area.sum()*D
    if diff>1.e-7:raise ArithmeticError(('independent force',diff))
    return dict(maximum_difference_kN=diff,area_m2=count,volume_m3=mass)

def run(w,s,so,out,trials):
    m,source=inputs(w,s)
    solver=Solver(so)
    out.mkdir(parents=True,exist_ok=False)
    for label in trials:
        n,settings=TRIALS[label]
        bed=NS(**vars(m))
        if label=='saturated':bed.deficit=np.zeros_like(m.z)
        params=dict(BASE,**settings)
        data,account=solver.solve(bed,n,**settings)
        check=verify(bed,n,data,params)
        if abs(check['volume_m3']-account['volume'])>max(1.e-5,1.e-10*account['volume']):raise ArithmeticError('volume')
        archive=out/f'{label}.npz'
        with archive.open('xb') as fp:np.savez_compressed(fp,release=data)
        report=dict(seed=s,trial=label,n=n,input=source,material=params,solver=solver.sha,fields=FIELDS,
                    output=digest(archive),script=digest(Path(__file__)),account=account,check=check)
        write(out/f'{label}.json',report)
        print(s,label,int(account['candidates']),len(data),int(account['groups']),round(account['volume'],3),
             round(account['largest_area'],3),check['maximum_difference_kN'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('so',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('trials',nargs='+',choices=TRIALS)
    run(**vars(p.parse_args()))
