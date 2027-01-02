"""Numerical refinement of G13 section conveyance. SI units throughout.

The obstacle integrations use the undisturbed section as the local reference
for the supplied discharge. We only solve the additional head needed to recover
its strip conveyance. This is a resistance closure, not a momentum balance.
"""
import math
import numpy as np
from numba import njit

GRAVITY = 9.80665

@njit(cache=True)
def section_grid(bend, mean_depth, bank_depth, datum, obstacle, z, weights):
    """G13 lateral coordinate and trapezoidal quadrature on physical abscissae.

    z is measured relative to the water datum. The incident terrain can undercut
    the nominal channel. The grain lies on the lower of those two surfaces.
    """
    n=len(z)-1
    if not (mean_depth>0 and bank_depth>0 and abs(bend)<.5):
        raise ValueError('invalid mean section geometry')
    if obstacle.shape[0]!=n+1 or n<2:
        raise ValueError('inconsistent panels')
    target=0.
    for j in range(n+1):
        u=2.*j/n-1.
        a=max(0,j-1)*2./n-1.
        b=min(n,j+1)*2./n-1.
        # Integral normalized by the full width, x(u)=u+bend*(1-u²).
        w=.25*(b-a)*(1.-bend*(a+b))
        weights[j]=w
        ideal=mean_depth-bank_depth*u*u
        terrain=obstacle[j,0]-datum
        protrusion=obstacle[j,1]
        if not (math.isfinite(terrain+protrusion) and protrusion>=0):
            raise ValueError('invalid bed observation')
        z[j]=min(-ideal,terrain)+protrusion
        if ideal>0:
            target+=w*ideal**(5./3.)
    return target

@njit(cache=True)
def conveyance(z, weights, level):
    val=0.
    slope=0.
    for j in range(len(z)):
        depth=level-z[j]
        if depth>0:
            factor=weights[j]*depth**(2./3.)
            val+=factor*depth
            slope+=factor
    return val,slope*(5./3.)

@njit(cache=True)
def stage_increment(z, weights, target):
    """Bracket the monotone inverse and use safeguarded Newton iterations.

    If zero rise suffices, the original water datum controls. Return a
    dimensionless deficit/residual and whether the constraint was active.
    """
    if not target>0 or not math.isfinite(target):
        raise ValueError('normal-flow target must be positive')
    capacity,grad=conveyance(z,weights,0.)
    if capacity>=target:
        return 0.,0.,True
    lo=0.
    hi=max(0.,z.max())+target**.6
    y=min(hi, (target-capacity)/grad) if grad>0. else hi
    for _ in range(64):
        val,d=conveyance(z,weights,y)
        err=val/target-1.
        if abs(err)<2.e-10:
            return y,abs(err),False
        if err>0:
            hi=y
        else:
            lo=y
        candidate=y-(val-target)/d if d>0 else lo
        if not lo<candidate<hi:
            candidate=(lo+hi)*.5
        y=candidate
    raise ArithmeticError('no convergence on control')

@njit(cache=True)
def measure(z, weights, rise, width):
    """Integrate the actual updated section including ponded knots."""
    area=0.
    topwidth=0.
    for j in range(len(z)):
        d=rise-z[j]
        if d>0:
            area+=d*weights[j]
            topwidth+=weights[j]
    return 2.*width*area,2.*width*topwidth

@njit(cache=True)
def free_sections(profiles, params):
    n=profiles.shape[0]
    z=np.empty(profiles.shape[1],np.float64)
    weights=np.empty_like(z)
    head=np.empty(n,np.float64)
    low=0
    err=0.
    for j in range(n):
        ref,half,mean,bank,bend=params[j]
        target=section_grid(bend,mean,bank,ref,profiles[j],z,weights)
        dh,r,active=stage_increment(z,weights,target)
        low+=int(active)
        err=max(err,r)
        head[j]=ref+dh
    return head,err,low

@njit(cache=True)
def final_sections(profiles,params,stage,flux):
    n=profiles.shape[0]
    z=np.empty(profiles.shape[1],np.float64)
    weights=np.empty_like(z)
    area=np.empty(n,np.float64)
    fast=0
    overtopped=0
    open_side=0
    deficit=0.
    for j in range(n):
        ref,half,mean,bank,bend=params[j]
        target=section_grid(bend,mean,bank,ref,profiles[j],z,weights)
        rise=stage[j]-ref
        a,top=measure(z,weights,rise,half)
        if not (a>0. and flux[j]>0. and math.isfinite(a)):
            raise ValueError('invalid wet area or flux')
        area[j]=a
        overtopped+=int(rise>bank-mean)
        open_side+=int(rise>min(z[0],z[-1]))
        fast+=int(flux[j]**2*top>GRAVITY*a*a*a)
        k,_=conveyance(z,weights,rise)
        deficit=max(deficit,1.-k/target)
    return area,fast,overtopped,open_side,deficit

def backwater(stage, links, junction='receiver'):
    """Level-pool lower bound at each upstream section in the reach DAG.

    Every receiving reach starts at the node duplicated at the donor's end.
    G13 uses the receiver direction there. The optional 'maximum' experiment
    also considers section restrictions from each incident direction.
    """
    if junction not in ('receiver','maximum'):
        raise ValueError('unknown junction assumption')
    result=np.asarray(stage,dtype=np.float64).copy()
    if not np.isfinite(result).all():
        raise ValueError('nonfinite head')
    donors={a:[] for a,b,c in links}
    if len(donors)!=len(links):
        raise ValueError('duplicate reaches')
    todo=[]
    cursor=0
    for a,b,c in links:
        if not (a==cursor and a+1<b<=len(result)):
            raise ValueError('incorrect reach offsets')
        cursor=b
        if c<0:
            todo.append((a,b,c))
        else:
            if c not in donors:
                raise ValueError('dangling reach')
            if junction=='maximum':
                result[c]=max(result[c],result[b-1])
            donors[c].append((a,b,c))
    if cursor!=len(result):
        raise ValueError('reach coverage')
    done=0
    while todo:
        a,b,c=todo.pop()
        if c>=0:
            result[b-1]=result[c]
        z=result[a:b][::-1]
        np.maximum.accumulate(z,out=z)
        done+=1
        todo.extend(donors[a])
    if done!=len(links):
        raise ValueError('cyclic reach graph')
    return result

@njit(cache=True)
def area_at_reference(profiles,params,rise):
    """Nominal-channel area, including dry sections, for a competing stage."""
    z=np.empty(profiles.shape[1],np.float64)
    weights=np.empty_like(z)
    out=np.empty(len(rise),np.float64)
    for j in range(len(out)):
        ref,half,mean,bank,bend=params[j]
        section_grid(bend,mean,bank,ref,profiles[j],z,weights)
        out[j],_=measure(z,weights,rise[j],half)
    return out
