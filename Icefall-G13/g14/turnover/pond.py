"""T3. Joint implicit surface, water inventory and grain transport on small trees."""
from dataclasses import dataclass
import numpy as np


class Failed(ArithmeticError):
    """The full-spill branch could not be established."""


@dataclass
class State:
    z: np.ndarray
    s: np.ndarray


@dataclass
class Trial:
    state: State
    flow: np.ndarray
    solid: np.ndarray
    residual_m: float
    steps: int


class Tree:
    """Indices increase towards the single fixed-height outlet n."""
    def __init__(self,x):
        self.name = x['name']
        self.n = n = x['n']
        self.r = r = np.asarray(x['receiver'],int)
        assert len(r)==n and np.all(r>np.arange(n)) and r.max()==n
        self.A,self.L,self.Ks,self.Kr,self.qc = [
            np.asarray(x[k],float) for k in ('area','length','Ks','Kr','qc')]
        self.m,self.Kt = x['m'],x['Kt']
        self.sea = float(x['initial'][-1])
        self.q0 = np.asarray(x['q'][:-1],float)
        self.add = np.asarray(x['supply'],float)
        self.local = self.q0.copy()
        self.inc = np.eye(n)
        for i,j in enumerate(r):
            if j<n:
                self.inc[j] += self.inc[i]
                self.local[j] -= self.q0[i]
        self.eye = np.eye(n)
        self.out = r==n
        self.start = State(np.array(x['initial'][:-1],float),np.asarray(x['cover'],float))
        self.duration = float(x['dt'])
        self.solid0 = self.inc@self.add
        self.transfer = self.inc*self.A
        assert self.local.min()>=-1.e-9 and np.allclose(self.inc@self.local,self.q0)
        assert self.add.min()>=0 and np.all(self.q0>0)
        assert np.all(self.A>0) and np.all(self.L>0) and self.start.s.min()>=0

    def surface(self,z):
        """Crest elevation and derivative, reached by a downstream scan."""
        eta = np.empty(self.n+1)
        eta[-1] = self.sea
        grad = np.zeros((self.n+1,self.n))
        for i in range(self.n-1,-1,-1):
            j = self.r[i]
            if z[i]>=eta[j]:
                eta[i] = z[i]
                grad[i,i] = 1.
            else:
                eta[i] = eta[j]
                grad[i] = grad[j]
        return eta,grad

    def gap(self,z):
        return z-self.surface(z)[0][self.r]

    def inventory(self,z):
        return self.A*(self.surface(z)[0][:-1]-z)

    def system(self,old,dt,delta,feedback=True):
        """Residual in time-integrated work units and its branch derivative."""
        z = old.z+delta
        eta,g = self.surface(z)
        jump = eta[:-1]-eta[self.r]
        djump = g[:-1]-g[self.r]
        store = self.A*(eta[:-1]-z)
        if feedback:
            q = self.q0-self.inc@(store-self.inventory(old.z))/dt
            dq = (self.transfer@(self.eye-g[:-1]))/dt
        else:
            q = self.q0.copy()
            dq = np.zeros_like(self.eye)
        if np.any(q<=0):
            raise Failed('insufficient through-flow')
        F = self.solid0*dt-self.transfer@delta
        # End-surface power and derivative in the through-flow.
        a = q**self.m/self.L
        P = a*(-np.expm1(-q/self.qc))
        dP = self.m*P/q + a*np.exp(-q/self.qc)/self.qc
        resistance = np.maximum(delta,-old.s)/self.Ks + np.minimum(delta+old.s,0.)/self.Kr
        dr = 1./np.where(delta>=-old.s,self.Ks,self.Kr)
        B = self.Kt*q
        residual = resistance + dt*P*jump - F/B
        J = self.eye*dr + (dt*P)[:,None]*djump + self.transfer/B[:,None]
        J += (dt*dP*jump+F/(B*q))[:,None]*dq
        scale = dr + dt*P + self.A/B
        return residual,J,scale,q,F

    def propose(self,old,dt,feedback=True):
        if not dt>0.:
            raise ValueError(dt)
        delta = np.zeros(self.n)
        rejected = None
        for k in range(35):
            f,J,scale,q,F = self.system(old,dt,delta,feedback)
            norm = float(np.max(abs(f)/scale))
            if norm<1.e-13:
                if F.min() < -1.e-7:
                    raise Failed('negative outlet sediment')
                return Trial(State(old.z+delta,np.maximum(old.s+delta,0.)),q,F,norm,k)
            direction = np.linalg.solve(J,-f)
            for back in range(36):
                alpha = 2.**(-back)
                trial = delta+alpha*direction
                try:
                    new = self.system(old,dt,trial,feedback)[0]
                except Failed as failure:
                    rejected = str(failure)
                    continue
                if np.max(abs(new)/scale)<(1.-1.e-4*alpha)*norm:
                    delta = trial
                    break
            else:
                raise Failed(('line search',k,norm,rejected))
        raise Failed(('Newton',norm,rejected))
