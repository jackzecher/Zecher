"""Run one interval and independently balance cells, solid stores and work."""
import ctypes as ct
import hashlib
import os
import re
import subprocess
from types import SimpleNamespace as NS
import numpy as np
from patches import DEFAULT,HERE,area,connections,digest
from terrain import check_array,ptr

G=9.80665
RHO=2.65
REAL=np.longdouble
FILES=('solver.cpp','geometry.hpp','stores.hpp','exchange.hpp','supply.hpp','block.hpp')
SOURCES={file:digest(HERE/file) for file in FILES}
BUILD=hashlib.sha256(''.join(SOURCES.values()).encode()).hexdigest()


def fields(name):
    text=(HERE/'stores.hpp').read_text()
    body=re.search(r'enum '+name+r' \{([^{}]+)\}',text).group(1)
    names=[k.strip() for k in body.split(',')]
    if names[-1]!='n'+name:
        raise ValueError(name)
    return NS(**{k:j for j,k in enumerate(names)},names=names[:-1],size=len(names)-1)


S=fields('State')
C=fields('Column')
F=fields('Ledger')
B=fields('Record')


def layout(m):
    """Map ordered vertex pairs to triangle-local indices, also for periodic tests."""
    row,to,u,v=m.conn.T
    if len(m.bc)!=len(m.conn) or not np.array_equal(m.bc==0,to>=0):
        raise ValueError('incompatible boundary modes')
    i=np.arange(len(row))
    at=(m.t[row]==u[:,None]).argmax(1)
    if not (np.array_equal(m.t[row,at],u) and np.array_equal(m.t[row,(at+1)%3],v)):
        raise ValueError('wrong left edge')
    other=getattr(m,'periodic',m.conn[:,2:])
    bt=(m.t[to]==other[:,1,None]).argmax(1)
    keep=to>=0
    if not (np.array_equal(m.t[to,bt][keep],other[keep,1]) and
            np.array_equal(m.t[to,(bt+1)%3][keep],other[keep,0])):
        raise ValueError('wrong right edge')
    delta=m.x[v,:2]-m.x[u,:2]
    if not np.allclose((m.x[other[:,1],:2]-m.x[other[:,0],:2])[keep],delta[keep]):
        raise ValueError('unmatched faces')
    if not np.all(np.bincount(np.r_[row,to[keep]],minlength=len(m.t))==3):
        raise ValueError('incomplete assembly')
    m.faces=np.ascontiguousarray(np.c_[row,to,m.bc,at,(at+1)%3,(bt+1)%3,bt],dtype='i4')
    m.length=np.hypot(*delta.T)
    m.n=np.c_[delta[:,1],-delta[:,0]]/m.length[:,None]
    m.area=area(m.x,m.t)
    m.boundary=~keep
    return m


class Model:
    def __init__(self,work=DEFAULT):
        if np.finfo(REAL).nmant<63 or ct.sizeof(ct.c_longdouble)!=np.dtype(REAL).itemsize:
            raise EnvironmentError('extended precision required')
        work.mkdir(exist_ok=True,parents=True)
        so=work/('solver-'+BUILD[:18]+'.so')
        if not so.is_file():
            tmp=so.with_suffix('.'+str(os.getpid())+'.tmp')
            subprocess.run(['g++','-Wall','-Wextra','-std=c++17','-O3','-fno-fast-math',
                            '-ffp-contract=off','-shared','-fPIC','-o',tmp,HERE/'solver.cpp'],
                           env=dict(os.environ,TMPDIR=str(work.resolve())),check=True)
            tmp.replace(so)
        self.lib=ct.CDLL(str(so.resolve()))
        self.lib.drainage_error.restype=ct.c_char_p

    def call(self,name,*args):
        if getattr(self.lib,name)(*args):
            raise ArithmeticError(name+' '+self.lib.drainage_error().decode())

    def geometry(self,points,edge=False):
        rows=len(points)
        x=check_array(points,'f8',(rows,7 if edge else 5))
        y=np.empty((rows,10 if edge else 7))
        self.call('face_test' if edge else 'column_test',rows,ptr(x),ptr(y))
        return y

    def at_rest(self,m,H,region=True):
        z=m.x[m.t,2]
        h=np.broadcast_to(H,(len(z),))
        v=self.geometry(np.c_[m.area,z,h])[:,0]
        state=np.zeros((len(z),S.size),REAL)
        state[:,S.V]=np.where(region,v,0.)
        return state

    def interval(self,m,init,duration,dt,rough=.043,efficiency=.01,cap=0.,supply=0.,
                 fall=1.,carry=0.,reverse=False,permeable=False,simultaneous=True,post=False):
        if not hasattr(m,'faces'):
            layout(m)
        n,k,j=len(m.x),len(m.t),len(m.conn)
        points=check_array(m.x,'f8',(n,4))
        tri=check_array(m.t,'i4',(k,3))
        config=check_array([dt,rough,efficiency,cap,supply,fall,int(post)],'f8',(7,))
        steps=int(round(duration/dt))
        if steps<0 or abs(dt*steps-duration)>1.e-9 or supply<0.:
            raise ValueError('invalid forcing')
        pending=check_array([carry],REAL,(1,))
        state=check_array(init,REAL,(k,S.size)).copy()
        col=np.zeros((k,C.size),REAL)
        edge=np.zeros((j,F.size),REAL)
        report=np.zeros(B.size,REAL)
        timeline=np.zeros((steps,4),REAL)
        self.call('advance',n,k,j,ptr(points),ptr(tri),ptr(m.faces),ptr(config),
                  steps,int(reverse),int(permeable),int(simultaneous),ptr(pending),ptr(state),ptr(col),
                  ptr(edge),ptr(report),ptr(timeline))
        if not all(np.isfinite(x).all() for x in (state,col,edge,report)):
            raise ArithmeticError('nonfinite output '+str([np.argwhere(~np.isfinite(x)).tolist()[:6] for x in (state,col,edge,report)]))
        return NS(before=init,state=state,col=col,edge=edge,record=report,
                  book=dict(zip(B.names,report)),carry=pending[0],initial_carry=REAL(carry),
                  elapsed=duration,dt=dt,timeline=timeline,reversed=bool((steps+reverse)%2))


def division(x,scale):
    return np.divide(x,scale,out=np.zeros_like(x,dtype=REAL),where=scale!=0.)


def residuals(m,run):
    """Reassemble all cell balances without referring to integrated solver residuals."""
    prev,post,f,c=run.before,run.state,run.edge,run.col
    row,to=m.conn.T[:2]
    active=to>=0
    incoming=np.zeros((len(m.t),3),REAL)
    outgoing=np.zeros_like(incoming)
    np.add.at(incoming,row,f[:,3:6])
    np.add.at(outgoing,row,f[:,:3])
    np.add.at(incoming,to[active],f[active,:3])
    np.add.at(outgoing,to[active],f[active,3:6])
    erosion=c[:,C.SandOut:C.GranuleOut+1]
    settled=c[:,C.SandIn:C.GranuleIn+1]
    incoming[:,1:]+=erosion
    outgoing[:,1:]+=settled
    delta=post-prev
    bed=delta[:,S.B0:].reshape(-1,2,3).sum(2)
    mass_delta=delta[:,:3]
    cells=np.c_[incoming-outgoing-mass_delta,settled-erosion-bed]
    scales=np.c_[np.maximum.reduce([incoming,outgoing,abs(mass_delta)]),
                 np.maximum.reduce([settled,erosion,abs(bed)])]
    # Patch-scale balances include transfers between ground and load
    # separately, plus a combined account with only external transfers.
    extin=f[~active,3:6].sum(0)
    extout=f[~active,:3].sum(0)
    e,d=erosion.sum(0),settled.sum(0)
    begin=extin+np.r_[0.,e]
    end=extout+np.r_[0.,d]
    suspended=mass_delta.sum(0)
    ground=bed.sum(0)
    patch=np.r_[begin-end-suspended,d-e-ground,extin[1:]-extout[1:]-suspended[1:]-ground]
    gross=np.r_[np.maximum.reduce([begin,end,abs(suspended)]),
                np.maximum.reduce([d,e,abs(ground)]),
                np.maximum.reduce([extin[1:],extout[1:],abs(suspended[1:]+ground)])]
    # Pressure reaction from the actual sloping face is separate from
    # the momentum transported across it. Only net pressure acts at entry.
    mom=np.zeros((len(m.t),2),REAL)
    mag=np.zeros_like(mom)
    flux=f[:,F.FluxX:F.FluxY+1]
    left=m.n*f[:,F.BedL,None]
    right=m.n[active]*f[active,F.BedR,None]
    np.add.at(mom,row,left-flux)
    np.add.at(mag,row,abs(left)+abs(flux))
    np.add.at(mom,to[active],flux[active]-right)
    np.add.at(mag,to[active],abs(flux[active])+abs(right))
    for k in (C.DragX,C.SinkX,C.WallX):
        mom+=c[:,k:k+2]
        mag+=abs(c[:,k:k+2])
    dm=delta[:,S.Mx:S.My+1]
    momentum=mom-dm
    impulse=left.sum(0)-right.sum(0)-flux[~active].sum(0)
    for k in (C.DragX,C.SinkX,C.WallX):
        impulse+=c[:,k:k+2].sum(0)
    global_mom=impulse-dm.sum(0)
    return NS(cells=np.c_[cells,momentum],scale=np.c_[scales,np.maximum(abs(dm),mag)],
              patch=np.r_[patch,global_mom],gross=np.r_[gross,mag.sum(0)],external=extin,
              departure=extout,erosion=e,deposition=d,ground=ground)


LOSSES=('ArriveMix','ArriveSlack','PairGravity','PairViscosity','PairMix','BackwardP',
        'BackwardK','WallLoss','DragWork','SettledLoss','PickupLoss')


def audit(m,run,cell_floor=0.,patch_floor=0.):
    a=residuals(m,run)
    np.testing.assert_allclose(run.timeline.sum(0),np.r_[a.departure,a.external[0]],
                               atol=1.e-17,rtol=2.e-13)
    b=run.book
    losses=sum(b[k] for k in LOSSES)
    work=b['InitialW']+b['InitialK']+b['ArriveWork']-b['LeaveWork']-b['FinalW']-b['FinalK']
    hydraulic_error=work-losses+b['ChangeW']
    suspended=b['InitialS']-b['FinalS']-b['LeaveLoad']
    bed=b['InitialB']-b['FinalB']
    material_error=suspended+b['ChangeS']+b['MoveS']+b['InletS']+bed+b['ChangeB']
    budget=b['Issued']+run.initial_carry-run.carry-a.external[0]
    balance=work+suspended+bed
    gross=abs(b['ArriveWork'])+abs(b['LeaveWork'])+abs(b['InitialW'])+abs(b['InitialK'])
    return dict(input=a.external,output=a.departure,pickup=a.erosion,deposit=a.deposition,
                bed=a.ground,store=run.state[:,:3].sum(0),supply_error=budget,
                patch_error=a.patch,patch_scale=a.gross,
                cell_error=abs(a.cells).max(0),cell_scale=a.scale.max(0),
                cell_ratio=division(abs(a.cells),a.scale).max(0),
                cells_failed=(abs(a.cells)>.001*a.scale+cell_floor).sum(0),
                patch_failed=(abs(a.patch)>.001*a.gross+patch_floor).astype(int),
                hydraulic_error=hydraulic_error,material_error=material_error,
                balance=balance,losses=losses,energy_scale=gross,
                omitted=losses-balance,actual_work=work)
