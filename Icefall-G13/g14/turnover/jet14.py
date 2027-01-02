"""Tie the inherited marine plume to actual last-edge river supply."""
from pathlib import Path
import os,sys,ctypes as ct,subprocess,hashlib
import numpy as np
import bar,turns,chronology
from trace import BUILD
from seagate import accumulate
from fringe import Separated


def build(dest):
    engine = (BUILD/'engine').resolve()
    raw = (engine/'shore.hpp').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='1192c8f50ae1b73948001b152ea9fc1a1b02b9c175f00fc7dc4ae2d801c3a0fc'
    src = raw.decode()
    old = src[src.index('X void mouths13('):src.index('// Time-of-arrival')]
    start = old.index('        D xx=0.')
    end = old.index('        if(qq>0.)',start)
    legacy = old[start:end].replace('D xx=0.,yy=0.,qq=0.;','')
    new = old[:start]+'''        D xx=0.,yy=0.,qq=0.;
        if(jet[3*i+2]<0.){
'''+legacy+'''
        }else{
            xx=jet[3*i]; yy=jet[3*i+1]; qq=jet[3*i+2];
        }
'''+old[end:]
    new = new.replace('mouths13(','arrival14(').replace('D*book) {','D*book,const D*jet) {')
    assert new.count('const D*jet')==1
    dest.mkdir(exist_ok=False,parents=True)
    code = dest/'jet.cpp'
    code.write_text(bar.PREFIX.split('#include "bar.hpp"')[0]+new)
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-march=native','-O3',
        '-fopenmp','-fno-math-errno','-fPIC','-shared','-I',engine,code,'-o',dest/'jet.so'],check=True)


def vector(xy,i,j,q):
    if len(i)!=len(j) or len(i)!=len(q) or not np.all(q>=0):
        raise ValueError('incoming discharge')
    delta = xy[j]-xy[i]
    length = np.linalg.norm(delta,axis=1)
    if (length<=0).any():
        raise ValueError('zero-length inlet')
    jet = np.zeros((len(xy),3))
    np.add.at(jet[:,:2],j,delta*(q/length)[:,None])
    np.add.at(jet[:,2],j,q)
    assert np.all(np.linalg.norm(jet[:,:2],axis=1)<=jet[:,2]*(1.+1.e-12)+1.e-9)
    return jet


def inflow(xy,x,parent,wet,water,stored,passed,dt):
    """Reconstruct water released per edge from storage changes."""
    if dt<=0 or min(water.min(),stored.min(),passed.min())<0:
        raise ValueError('water stores or duration')
    wet = np.asarray(wet,dtype=bool)
    original = x['ocean']!=0
    r,q = x['rec'],x['Q']
    assert np.array_equal(parent==np.arange(len(parent)),wet)
    i, = np.where((~original)&original[r]&(q>0))
    sent = np.bincount(r[i],weights=q[i]*dt,minlength=len(q))
    np.testing.assert_allclose(sent,original*q*dt,rtol=1.e-11,atol=1.e-5)
    stock = water-sent
    tol = max(1.e-5,1.e-11*water.sum())
    assert stock.min()>=-tol and not np.any(stored[wet])
    traveling = accumulate(parent,water-stored)
    assert traveling.min()>=-tol
    residual = np.max(abs(traveling*wet-passed))
    assert residual<tol
    direct = wet[r[i]]
    buried = direct&wet[i]
    real = i[direct&~wet[i]]
    k, = np.where((~wet)&wet[parent]&(traveling>0))
    live = vector(xy,np.r_[real,k],np.r_[r[real],parent[k]],np.r_[q[real],traveling[k]/dt])
    quiet = np.maximum(stock,0.)*wet
    np.add.at(quiet,r[i[buried]],q[i[buried]]*dt)
    check = abs(live[:,2]*dt+quiet-passed)
    assert check.max()<tol and check.sum()<tol
    # Reconstruct the old jet exactly in meaning, using the wave mask as in mouths13.
    o, = np.where((x['oc2']==0)&(r!=np.arange(len(q)))&(q>0))
    prior = vector(xy,o,r[o],q[o])
    changed = np.any(abs(prior-live)>1.e-10*np.maximum(1.,abs(prior)),axis=1)
    stats = dict(direct_m3=float(dt*q[real].sum()),rerouted_m3=float(traveling[k].sum()),
                 submerged_m3=float(dt*q[i[buried]].sum()),quiet_m3=float(quiet.sum()),
                 passed_m3=float(passed.sum()),error_m3=float(check.sum()),
                 max_outlet_m3=float(residual))
    return live,prior,changed,stats


def kernel(dest):
    op = ct.CDLL(str((dest/'jet.so').resolve())).arrival14
    op.argtypes = [ct.c_int]+[ct.c_void_p]*13+[ct.c_double]*2+[ct.c_void_p]*4
    op.restype = None
    return op


def deposit(op,form,M,x,b,s,load,jet):
    args = M.p,M.nb,M.xy,M.L,M.fw,M.area,x['oc2'],M.rim,x['H'],x['rec'],x['Q'],x['ex2'],load
    assert jet.dtype==np.float64 and jet.flags.c_contiguous and jet.shape==(M.N,3)
    book = np.zeros(8)
    op(M.N,*map(form.v,args),form.d(form.PAR['coarse']),form.d(x['sea']),
       *map(form.v,(b,s,book,jet)))
    return book


class Arrival:
    def __init__(self,dest,enabled=True):
        self.op = kernel(dest)
        self.enabled = enabled
        self.rows = []
        self.pending = None
        self.convey,self.settle = turns.convey,turns.settle

    def transfer(self,M,x,b,route,river,water,dt,*args):
        result = self.convey(M,x,b,route,river,water,dt,*args)
        if self.pending is None and self.expect:
            self.pending = inflow(M.xy,x,route[2],route[0],water,result[0],result[3],dt)
            self.expect = False
        return result

    def apply(self,form,M,x,b,s,load):
        jet,prior,changed,d = self.pending
        self.pending = None
        assert not self.expect
        active = load>0
        assert not np.any(active&(x['H']>0.))
        d.update(load_m3=float(load.sum()),changed_m3=float(load[changed].sum()),
                 newly_aimed_m3=float(load[(prior[:,2]==0.)&(jet[:,2]>0.)].sum()),
                 lost_jet_m3=float(load[(prior[:,2]>0.)&(jet[:,2]==0.)].sum()),
                 changed_count=int((active&changed).sum()),inputs=int(active.sum()))
        off = np.full_like(jet,-1.)
        old,pile = b.copy(),s.copy()
        ctrl = self.settle(form,M,x,old,pile,load)
        u,v = b.copy(),s.copy()
        disabled = deposit(self.op,form,M,x,u,v,load,off)
        for a,r in ((old,u),(pile,v),(ctrl,disabled)):
            np.testing.assert_array_equal(a,r)
        # Keep identical summation order and distances on untouched inlets.
        jet[~changed] = -1.
        done = deposit(self.op,form,M,x,b,s,load,jet if self.enabled else off)
        d.update(max_direct_m=float(abs(b-old).max()),abs_direct_m3=float(abs(b-old)@M.area),
                 export_change_m3=float(done[0]-ctrl[0]))
        if not self.enabled or d['changed_count']==0:
            for a,r in ((old,b),(pile,s),(done,ctrl)):
                np.testing.assert_array_equal(a,r)
        assert abs((b-old)@M.area+d['export_change_m3'])<max(1.e-4,1.e-10*load.sum())
        self.rows.append(d)
        return done


    def cycle(self,form,M,x,b,s,notch,wear,stock,start,n,clock,rule,attack=None,period=25000.):
        assert n==1 and clock=='dated' and rule=='water'
        self.rows.clear()
        self.expect = True
        ice = np.flatnonzero(x['H']>0.)
        protected = Separated(M,ice,attack) if len(ice) else attack
        turns.convey,turns.settle = self.transfer,self.apply
        try:
            out = turns.cycle(form,M,x,b,s,notch,wear,stock,start,n,clock,rule,protected,period)
        finally:
            turns.convey,turns.settle = self.convey,self.settle
        assert not self.expect and self.pending is None and len(self.rows)==1
        if len(ice):
            assert protected.calls==1
        out[2]['jet'] = dict(self.rows[0],enabled=self.enabled,ice=int(len(ice)))
        return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('require checks')
    if sys.argv[1]=='build':
        build(Path(sys.argv[2]))
    elif sys.argv[1]=='run':
        import candidate12
        path,source,output,seed,n,enabled = sys.argv[2:]
        solver = Arrival(Path(path),bool(int(enabled)))
        candidate12.cycle_for = lambda path,f:solver.cycle
        candidate12.integrate(Path(source),Path(output),int(seed),int(n),Path(path),0.)
    else:
        raise ValueError('mode')
