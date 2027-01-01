"""W2 • steady strip energy balance coupled to a moving front."""
from dataclasses import dataclass
import itertools
import json
import math
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from platform_w1 import PITCH,RATE,T,TIDE

G=9.80665
DEPTH=(.6,2.,4.,8.)


def group(h,period):
    if not (math.isfinite(h) and math.isfinite(period) and h>0. and period>0.):
        raise ValueError('positive depth and period')
    omega=math.tau/period
    def dispersion(k):return G*k*math.tanh(k*h)-omega**2
    k=brentq(dispersion,0.,max(1.,2*omega**2/G,2*omega/math.sqrt(G*h)),xtol=1.e-15)
    x=2*k*h
    return .5*omega/k*(1.+(x/math.sinh(x) if x<700 else 0.))


def fraction(B):
    """Solve for -log(Qb) to avoid the trivial root at Qb=1."""
    if not math.isfinite(B) or B<0:raise ValueError(B)
    if B>=1:return 1.
    if B<1./746.:return 0.
    def eq(a):return (1. if a==0. else -math.expm1(-a)/a)-B
    return math.exp(-brentq(eq,0.,2./B,xtol=2.e-15))


def q_alt(B):
    # Independent fixed-point-free bisection on the logarithm, for time integration.
    if B>=1:return 1.
    if B<1./746.:return 0.
    l=0.;r=2./B
    for _ in range(51):
        m=(l+r)/2.
        if -math.expm1(-m)>B*m:l=m
        else:r=m
    return math.exp(-.5*(l+r))


@dataclass(frozen=True)
class Storm:
    height:float=5.
    period:float=10.
    gamma:float=.73

    def flux(self):
        if not (self.height>=0. and self.gamma>0. and math.isfinite(self.height+self.gamma)):
            raise ValueError('storm')
        return group(50.,self.period)*self.height**2/16.

    def kernel(self,h):
        if self.height<=0:raise ValueError('no incident flux')
        maximum=(self.gamma*h)**2
        return group(h,self.period)*maximum/(8*self.flux()),maximum/(4*self.period*self.flux())


class Shelf:
    def __init__(self,storm,h,entry,span):
        # e=F/F0, x metres of exposed platform, s speed x time
        if entry not in ('surplus','saturated') or span<=0:raise ValueError()
        self.span=span
        threshold,rate=storm.kernel(h)
        self.threshold=threshold
        self.rate=rate
        self.e0=1. if entry=='surplus' else min(1.,threshold)
        self.loss=1.-self.e0
        # Integrate the forced Q=1 portion exactly.
        self.initial=min(span,max(0.,(self.e0-threshold)/rate))
        x=self.initial
        e1=self.e0-rate*x
        s1=-math.log1p(-rate*x/self.e0)/rate
        self.s1=s1
        self.e1=e1
        self.sol=None
        if x<span:
            def rhs(x,y):
                if y[0]<=0:raise ArithmeticError('negative trial energy')
                return [-rate*fraction(y[0]/threshold),1./y[0]]
            t=solve_ivp(rhs,(x,span),[e1,s1],method='DOP853',rtol=2.e-12,
                        atol=[2.e-14,1.e-11],dense_output=True,first_step=min(span-x,.1*e1/rate))
            if not t.success:raise ArithmeticError(t.message)
            self.sol=t.sol
            if any(np.diff(t.y[0])>1.e-13) or any(np.diff(t.y[1])<=0):raise ArithmeticError('nonmonotonic')
    def at(self,x):
        if x<0 or x>self.span+1.e-9:raise ValueError('outside shelf')
        if x<=self.initial or self.sol is None:
            return self.e0-self.rate*x,-math.log1p(-self.rate*x/self.e0)/self.rate
        return tuple(self.sol(x))

    def reference(self,s):
        if s==0:return 0.,self.e0,0.
        def ode(t,y):
            e=y[1]
            q=q_alt(e/self.threshold)
            # Independent travel-time integrator, with a third variable
            # accumulating distributed breaking losses along the path.
            burn=self.rate*q*e
            return e,-burn,burn
        r=solve_ivp(ode,(0,s),[0.,self.e0,0.],method='DOP853',
                    first_step=min(s,.01/self.rate),rtol=2.e-12,atol=[1.e-11,2.e-14,2.e-14])
        if not r.success or min(r.y[1])<=0:raise ArithmeticError(r.message)
        return r.y[:,-1]

    def sweep(self,velocity,dx,parts):
        # Use the cumulative travel-time potential to traverse full faces.
        # Partial faces carry both the location and the consumed travel time.
        if velocity<=0:return 0.,self.e0,0
        at=self.at
        edges=np.arange(0.,T*velocity,dx)
        edges=np.append(edges,T*velocity)
        q=np.array([at(x)[1] for x in edges])
        if not (np.diff(q)>0).all():raise ArithmeticError('nonpositive travel time')
        k=0;within=0.;step=T*velocity/parts
        a=0.
        for _ in range(parts):
            remainder=step
            while k<len(edges)-1 and remainder>=q[k+1]-q[k]-within:
                remainder-=q[k+1]-q[k]-within
                within=0.
                k+=1
            if k==len(edges)-1:
                if remainder>1.e-8:raise ArithmeticError('unattenuated travel exceeded')
                a=edges[k]
                continue
            within+=remainder
            target=q[k]+within
            if target==q[k]:a=edges[k]
            elif target>=q[k+1]:a=edges[k+1]
            else:
                a=brentq(lambda x:at(x)[1]-target,edges[k],edges[k+1],xtol=2.e-11)
        return float(a),float(at(a)[0]),int(a//dx)


def forward(storm,h,entry,velocity,dx,parts):
    if storm.flux()==0:return 0.,0.,0
    return Shelf(storm,h,entry,T*velocity).sweep(velocity,dx,parts)


def main(out):
    out.mkdir(exist_ok=True,parents=True)
    primary=[]
    forcing=[]
    failed=[]
    for H,period,gamma,h0,entry in itertools.product((5.,2.),(10.,7.,14.),(.73,.60,.83),DEPTH,('saturated','surplus')):
        st=Storm(H,period,gamma)
        is_primary=st==Storm()
        shelf=Shelf(st,h0+TIDE,entry,T*max(RATE))
        for v in RATE:
            x,e,used=shelf.reference(T*v)
            old=dict(height=H,period=period,gamma=gamma,h=h0,entry=entry,speed=v)
            trial=dict(**old,initial=st.flux(),admission=shelf.e0,advance_m=float(x),
                       fraction=float(e),lost_at_entry=shelf.loss,distributed=float(used))
            for dx in (PITCH if is_primary else (60,)):
                arrivals=[]
                for update in (range(9) if is_primary else (4,)):
                    parts=2**update
                    y,f,count=shelf.sweep(v,dx,parts)
                    arrivals.append(y)
                    a=dict(**trial,dx=dx,updates=parts,distance_m=y,transmitted=f,
                           ledger_err=abs(f+used+shelf.loss-1.),travel_err_m=abs(y-x),
                           time_err_m=abs(y-arrivals[0]),faces=count)
                    if not (0<=y<=T*v+1.e-9 and 0<=f<=shelf.e0<=1 and
                            a['time_err_m']<1.e-6 and a['travel_err_m']<1.e-3 and a['ledger_err']<1.e-8):
                        failed.append(a)
                    if is_primary:primary.append(a)
            forcing.append(trial)
        print(H,period,gamma,h0,entry,len(primary),len(forcing),len(failed),flush=True)
    import csv,gzip
    for name,rows in [('primary',primary),('forcing',forcing)]:
        with gzip.open(out/f'{name}.csv.gz','wt',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader();writer.writerows(rows)
    summary=dict(failed=len(failed),primary=len(primary),forcing=len(forcing),
                 maxima={k:max(o[k] for o in primary) for k in ('ledger_err','travel_err_m','time_err_m')})
    (out/'summary.json').write_text(json.dumps(summary,allow_nan=False,indent=1)+'\n')
    if failed:
        (out/'failures.json').write_text(json.dumps(failed,allow_nan=False,indent=1)+'\n')
        raise ArithmeticError(summary)


if __name__=='__main__':
    import sys
    main(Path(sys.argv[1]))
