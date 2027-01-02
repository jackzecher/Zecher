"""B2 limiting hydraulic heads. Same ABI, domain, starts, time and receipts as B1."""
from pathlib import Path
import argparse,sys
import numpy as np
from numba import njit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evacuation'))
import replay
from budget import paths, K, RHO, solve as original_check

@njit(cache=True)
def minimum(order,r,live,b,H,stage,liquid,flux,y,alpha):
    """Solve both inequalities directly. NaN marks no feasible route."""
    need=np.full(b.shape,np.nan)
    for i in order:
        j=r[i]
        pj=need[j] if live[j] else max(0.,stage[j]-b[j])
        if not np.isfinite(pj) or liquid[i]<=0.:continue
        dz=b[j]-y[j]-b[i]+y[i]
        add=(dz+1.65*max(0.,dz)*flux[i]/liquid[i])/alpha
        pi=max(0.,pj+max(dz,add))
        # A floating point tolerance in metres only. Count theoretical ties.
        if pi<=.917*H[i]+1.e-9:need[i]=pi
    return need

@njit(cache=True)
def permit(order,r,live,b,H,stage,liquid,upper,initial,alpha):
    y=np.zeros_like(b)
    pstart=minimum(order,r,live,b,H,stage,liquid,upper,y,alpha)
    pend=np.full_like(b,np.nan)
    for i in order:
        j=r[i]
        if not np.isfinite(pstart[i]):continue
        pj=pend[j] if live[j] else max(0.,stage[j]-b[j])
        if not np.isfinite(pj):continue
        margin=.917*H[i]-pj
        ratio=(1.+1.65*upper[i]/liquid[i])/alpha
        dmax=margin/ratio if margin>0. else margin
        room=dmax-(b[j]-b[i]-y[j])
        if room< -1.e-9:continue
        y[i]=min(initial[i],max(0.,room))
        rise=b[j]-b[i]+y[i]-y[j]
        pend[i]=max(0.,pj+rise*(ratio if rise>0. else 1.))
        if pend[i]>.917*H[i]+2.e-9:raise ArithmeticError('pressure above flotation')
    return y

def solve(full,r,live,b,H,stage,liquid,area,initial,fm,mode):
    order=full[live[full]]
    if len(order)!=live.sum() or np.any(initial[~live]!=0.) or np.any(initial<0):
        raise ValueError('source outside active graph')
    if not all(np.isfinite(u).all() for u in (b,H,liquid,initial,area,stage)):
        raise ValueError('nonfinite input')
    upper=paths(order,r,live,initial*area*(1.-fm))
    y=initial if mode=='original' else permit(order,r,live,b,H,stage,liquid,upper,initial,K[mode]/RHO)
    src=y*area*(1.-fm)
    actual=paths(order,r,live,src)
    # Preserve B1's distinct prescribed pressure check as the counterexample.
    _,rows=original_check(full,r,live,b,H,stage,liquid,area,y,fm,'original')
    zero=np.zeros_like(b)
    for phase,z,h in [('pre',zero,H),('post',y,H),('fixed',y,H+y)]:
        for name,alpha,f in [('empty',1.,zero),('hydraulic',1.,actual),('pure',K['pure']/RHO,actual),
                             ('air',K['air']/RHO,actual)]:
            p=minimum(order,r,live,b,h,stage,liquid,f,z,alpha)
            fail=~np.isfinite(p)
            # Distinct fields so these cannot be mistaken for B1 fixed pressure values.
            rows['free_'+name+'_'+phase]=float(src[fail].sum())
            if mode!='original' and (name=='empty' or K[name]>=K[mode]) and phase!='fixed':
                if actual[fail&live].sum()>1.e-6:raise ArithmeticError((phase,name,'bad passage'))
    return y,rows

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('build','root','out'):a.add_argument(key,type=Path)
    a.add_argument('seed',type=int);a.add_argument('mode',choices=K)
    replay.solve=solve
    replay.run(**vars(a.parse_args()))
