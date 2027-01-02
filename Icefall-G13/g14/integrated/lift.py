"""Move the existing loose mantle over a sparse refinement of the I4 bed."""
from pathlib import Path
from types import SimpleNamespace as NS
import argparse,ctypes as ct,json
import numpy as np
from audit import SEEDS,write,digest

METRICS=('radius requested boundary unavailable lifted deposited exported work dissipation path '
    'east north cut peak settled radius_end violation sweeps support').split()
COLUMNS='key face b c x y z stock area delta lifted landed last'.split()

def inputs(root,s):
    if s not in SEEDS:raise ValueError('seed')
    folder=root/'wood'/str(s)
    source=root/'primary'/str(s)/'stage6.npz'
    header=json.loads((folder/'trees.json').read_text())
    if digest(source)!=header['raw'] or digest(folder/'trees.npy')!=header['sha256']:
        raise ValueError('mismatched event file')
    with np.load(source) as f:
        bed=f['f_bed']
        wet=(f['l_ocean']>0)|(f['l_H']>0)|(f['l_w']>bed)|(f['l_mode']!=0)
        m=NS(xy=f['xy'],tri=f['tri'],z=bed,sed=f['f_sed'],wet=wet)
    return m,np.load(folder/'trees.npy'),header

class Solver:
    def __init__(self,so):
        self.identity=digest(so)
        self.lib=ct.CDLL(str(Path(so).resolve()))
        self.p=ct.POINTER(ct.c_double)
        self.call=self.lib.run_throws
        self.call.restype=ct.c_int64
        array=lambda k:np.ctypeslib.ndpointer(dtype=k,flags='C_CONTIGUOUS')
        self.call.argtypes=[ct.c_int]*3+[array('f8'),array('i4'),array('f8'),array('f8'),array('u1'),
           ct.c_int,array('f8'),array('f8'),ct.c_double,ct.c_int,ct.POINTER(self.p),ct.c_char_p]
        self.lib.free_throws.argtypes=[self.p]
        self.lib.free_throws.restype=None

    def run(self,m,events,n=32,gravity=True,tangent=.68):
        if not (1<=n<=128 and 0<tangent<50.):raise ValueError('resolution or friction')
        xy,tri,z,stock,wet,events=[np.ascontiguousarray(a,dtype=t) for a,t in
            zip((m.xy,m.tri,m.z,m.sed,m.wet,events),('f8','i4','f8','f8','u1','f8'))]
        if any(a.shape!=(len(z),) for a in (stock,z,wet)) or xy.shape!=(len(z),2):
            raise ValueError('node shape')
        if tri.shape!=(len(tri),3) or events.shape!=(len(events),10):raise ValueError('face or event shape')
        if not all(np.isfinite(a).all() for a in (z,xy,stock,events)):raise ValueError('nonfinite')
        if np.any((events[:,2]<0)|(events[:,2]>=len(tri))) or (stock< -1.e-10).any():raise ValueError('source')
        # The priority of a tie may not depend on the order in the file.
        # Rotate and sort by the three native vertex identifiers. Restore
        # the external face and its local barycentric axes on export.
        first=tri.argmin(axis=1)
        rotated=np.take_along_axis(tri,(first[:,None]+np.arange(3))%3,axis=1)
        order=np.lexsort((rotated[:,2],rotated[:,1],rotated[:,0]))
        inv=np.empty(len(order),np.int32)
        inv[order]=np.arange(len(order))
        tri=rotated[order]
        events=events.copy()
        events[:,2]=inv[events[:,2].astype(int)]
        stats=np.zeros((len(events),len(METRICS)))
        p=self.p()
        buf=ct.create_string_buffer(256)
        k=self.call(n,len(tri),len(z),xy,tri,z,stock,wet,len(events),events,stats,
                   tangent,int(gravity),ct.byref(p),buf)
        if k<0:raise ArithmeticError(buf.value.decode())
        if not k:return stats,np.empty((0,len(COLUMNS)))
        try:
            result=np.ctypeslib.as_array(p,shape=(k,len(COLUMNS))).copy()
        finally:self.lib.free_throws(p)
        face=order[result[:,1].astype(int)]
        w=np.c_[n-result[:,2]-result[:,3],result[:,2:4]]
        result[:,1]=face
        result[:,2:4]=np.take_along_axis(w,(np.array([1,2])-first[face,None])%3,axis=1)
        return stats,result

def summarize(events,stats,rows):
    if not np.isfinite(stats).all() or not np.isfinite(rows).all():raise ArithmeticError('nonfinite solve')
    z=NS(**dict(zip(METRICS,stats.T)))
    data=rows[np.r_[True,np.diff(rows[:,0])!=0]] if len(rows) else rows
    k=NS(**dict(zip(COLUMNS,data.T)))
    if (k.stock+k.delta< -1.e-9).any():raise ArithmeticError('rock exposed through soil')
    e=z.lifted-z.deposited-z.exported
    if np.any(abs(e)>np.maximum(1.e-8,z.lifted*1.e-10)):raise ArithmeticError('event closure')
    if (z.dissipation<0.).any():raise ArithmeticError('negative downslope work')
    net=k.area@k.delta
    np.testing.assert_allclose([k.lifted.sum(),k.landed.sum(),net],
       [z.lifted.sum(),z.deposited.sum(),-z.exported.sum()],rtol=0.,atol=1.e-6)
    if len(data):
        np.testing.assert_allclose(k.landed-k.lifted,k.area*k.delta,atol=1.e-9,rtol=0.)
    def peak(v):
        if not len(v):return None
        i=int(v.argmax())
        return dict(value=v[i],event=int(events[i,0]),xy=events[i,4:6])
    return dict(events=len(stats),nonpositive=int((events[:,7]<=0).sum()),
        nodes=len(data),changed=int((abs(k.delta)>1.e-10).sum()),moved=int((z.lifted>0).sum()),
        requested_m3=float(np.maximum(0.,events[:,7]).sum()),integrated_request_m3=z.requested.sum(),
        boundary_m3=z.boundary.sum(),unavailable_m3=z.unavailable.sum(),removed_m3=z.lifted.sum(),
        deposited_m3=z.deposited.sum(),to_boundary_m3=z.exported.sum(),net_m3=net,
        largest_error_m3=abs(e).max(initial=0.),downhill_loss_m4=z.dissipation.sum(),
        relocation_work_m4=z.work.sum(),gravity_path_m4=z.path.sum(),
        moment_m4=[z.east.sum(),z.north.sum()],max_excess_m=z.violation.max(initial=0.),
        max_queue=int(z.sweeps.max(initial=0.)),most_cut_m=peak(z.cut),most_settled_m=peak(z.settled),
        farthest_deposit_m=peak(z.radius_end),largest_volume_m3=peak(z.lifted))

def study(w,seed,so,out):
    m,e,header=inputs(w,seed)
    engine=Solver(so)
    out.mkdir(parents=True,exist_ok=False)
    uproot=e[e[:,8]<.23]
    subset=uproot[uproot[:,7]>0][:100]
    packet=dict(seed=seed,events=header,library=engine.identity,
                sources={k:digest(Path(__file__).with_name(k)) for k in ['lift.py','lift.cpp']},
                variables=METRICS,columns=COLUMNS)
    for label,n,events,gravity in [('none',32,e[:0],True),('coarse',16,subset,True),
                   ('middle',32,subset,True),('fine',64,subset,True),('gravity_off',32,subset,False),
                   ('primary',32,uproot,True),('unbroken',32,e,True)]:
        stats,rows=engine.run(m,events,n,gravity)
        result=summarize(events,stats,rows)
        if label=='primary':
            with (out/'soil.npz').open('xb') as f:
                np.savez_compressed(f,seed=seed,n=n,events=events,stats=stats,rows=rows,
                                    input=header['raw'],trees=header['sha256'])
            result['archive']=digest(out/'soil.npz')
        packet[label]=result
        print(seed,label,result['events'],result['moved'],result['changed'],
            result['removed_m3'],result['to_boundary_m3'],result['max_queue'],flush=True)
        with (out/(label+'.npy')).open('xb') as f:np.save(f,stats)
        del rows
    write(out/'lift.json',packet)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('seed',type=int,choices=SEEDS)
    p.add_argument('so',type=Path)
    p.add_argument('out',type=Path)
    study(**vars(p.parse_args()))
