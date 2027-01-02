"""Finite-volume water and ice on the modern G13 terrain. One step in days.
All fluxes in the ledgers are m³ over a step, depths in m water equivalent.
"""
import math
import numpy as np
from numba import njit

@njit(cache=True)
def thaw(t,amplitude):
    # Daily integral of positive temperature for a sinusoidal daily cycle.
    if t>=amplitude:return t
    if t<=-amplitude:return 0.
    theta=math.acos(-t/amplitude)
    return (t*theta+amplitude*math.sin(theta))/math.pi

@njit(cache=True)
def column(amount,t,amp,dt,snow,ice,root,fc,pet,alpha):
    # HBV-style moisture accounting, no reset at the start of a water year.
    fraction=min(1.,max(0.,(2.3-t)*.5))
    snow+=fraction*amount
    degree=thaw(t,amp)*dt
    sm=min(snow,.0045*degree)
    im=min(ice,.0072*max(0.,degree-sm/.0045))
    snow-=sm
    ice-=im
    liquid=(1.-fraction)*amount+sm+im
    if fc<=0.:
        # No soil column at an ice or open water boundary.
        return snow,ice,root,0.,liquid,0.,fraction*amount,sm,im
    # Integrate dS/dP = 1 - (S/FC)^2 for finite additions, rather than
    # evaluating the wet fraction once at the start of a large shower.
    x=root/fc
    v=math.tanh(liquid/fc)
    held=min(liquid,fc-root,fc*((1.-x)*(1.+x)*v/(1.+x*v)))
    root+=held
    et=min(root,pet*dt*min(1.,root/(.7*fc)))
    root-=et
    drainage=liquid-held
    return snow,ice,root,et,drainage*(1.-alpha),drainage*alpha,fraction*amount,sm,im

@njit(cache=True)
def columns(depth,t0,amp,dt,rain,elev,area,fc,pet,alpha,snow,ice,root,quick,slow):
    # independent aggregates for the source ledger
    terms=np.zeros(11)
    for i in range(len(area)):
        p=rain[i]*depth
        s,b,r,e,f,h,a,m,j=column(p,t0-.0062*elev[i],amp,dt,snow[i],ice[i],root[i],fc[i],pet[i],alpha[i])
        w=area[i]
        terms[0]+=w*p
        terms[1]+=w*e
        terms[2]+=w*(s-snow[i])
        terms[3]+=w*(b-ice[i])
        terms[4]+=w*(r-root[i])
        terms[5]+=w*f
        terms[6]+=w*h
        terms[7]+=w*a
        terms[8]+=w*m
        terms[9]+=w*j
        terms[10]+=w*(s>=.01)
        snow[i]=s;ice[i]=b;root[i]=r
        quick[i]=w*f;slow[i]=w*h
    return terms

@njit(cache=True)
def pair(donor,receiver,diff,g,head,ci,decay,fixed,water,returns):
    # Exact pair relaxation for frozen transmissivity at the upstream head.
    # Fixed outlet heads cannot supply. Positive water is measured relative
    # to the saturation datum, so water[i] <= 0 upstream of all seepage faces.
    if fixed[donor] or diff<=0:return 0.
    r=ci[donor]+ci[receiver]
    c=g*math.exp(water[donor]*ci[donor]/decay[donor])
    f=diff*(-math.expm1(-r*c))/r
    water[donor]-=f
    head[donor]-=ci[donor]*f
    take=min(-water[receiver],f)
    water[receiver]+=take
    head[receiver]+=ci[receiver]*take
    returns[receiver]+=f-take
    return f

@njit(cache=True)
def aquifer(dt,reverse,i,j,conduct,cap,ci,decay,fixed,water,slow,returns,mouth):
    head=np.empty_like(cap)
    a=0.;gross=0.;cross=0.;b=0.;discharged=0.
    for k in range(len(cap)):
        a+=water[k]
        v=water[k]+slow[k]
        returns[k]=max(0.,v)
        water[k]=min(0.,v)
        head[k]=cap[k]+water[k]*ci[k]
    for t in range(len(i)):
        k=len(i)-1-t if reverse else t
        u=i[k];v=j[k]
        if head[u]<head[v]:u,v=v,u
        move=pair(u,v,head[u]-head[v],conduct[k]*(dt/365.),head,ci,decay,fixed,water,returns)
        gross+=move
        if mouth[u]!=mouth[v]:cross+=move
    for k in range(len(cap)):
        b+=water[k]
        discharged+=returns[k]
    return b-a,discharged,gross,cross

@njit(cache=True)
def spill(excess,area,width,seconds):
    # Backward-Euler storage-indication method on flat area above the sill.
    # Solve y + a y^(3/2) = 1 with monotone Newton steps from above.
    if excess<=0.:return 0.
    a=seconds*1.6*width*math.sqrt(excess/area)/area
    y=min(1.,a**(-2./3.)) if a>0 else 1.
    for k in range(18):
        t=a*math.sqrt(y)
        nxt=(1.+.5*y*t)/(1.+1.5*t)
        if abs(nxt-y)<1.e-14*y:
            return excess*(1.-nxt)
        y=nxt
    raise ArithmeticError('spill iteration')

@njit(cache=True)
def route(order,rec,sea,quick,returns,q,pool,footprint,volume,width,dt,pet,pond,delay):
    q[:]=quick+returns
    direct=0.;out=0.;stored=0.;evap=0.
    for i in order:
        if sea[i]:
            direct+=returns[i]
            out+=q[i]
            continue
        k=pool[i]
        if k==i and delay:
            initial=pond[i]
            total=initial+q[i]
            e=min(total,pet[i]*footprint[i]*dt)
            flux=spill(total-e-volume[i],footprint[i],width[i],86400.*dt)
            pond[i]=total-e-flux
            stored+=pond[i]-initial
            evap+=e
            q[i]=flux
        q[rec[i]]+=q[i]
    return stored,evap,out,direct

@njit(cache=True)
def lakes(order,rec,mode,area,z,stage,p,adj,span):
    # Each equal-level chain inherits the most downstream pond label.
    n=len(rec)
    root=np.full(n,-1,np.int32)
    a=np.zeros(n); v=np.zeros(n); b=np.zeros(n)
    for i in order[::-1]:
        if mode[i]!=2:continue
        r=rec[i]
        k=root[r] if root[r]!=-1 and abs(stage[i]-stage[r])<1.e-6 else i
        root[i]=k
        a[k]+=area[i]
        v[k]+=(stage[i]-z[i])*area[i]
        if k==i:
            for e in range(p[i],p[i+1]):
                if adj[e]==r:b[i]=span[e]
            if b[i]<=0.:raise ArithmeticError('no sill face')
    return root,a,v,b

@njit(cache=True)
def accumulate(order,rec,sea,raw):
    ans=raw.copy()
    for i in order:
        if not sea[i]:ans[rec[i]]+=ans[i]
    return ans
