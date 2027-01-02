"""Geological inputs for I6. Lengths and phase are independent of the land surface."""
import numpy as np
from scipy.ndimage import map_coordinates

TAN=0.70
SIZE=2049
MID=SIZE//2
SCALE=np.hypot(1.,TAN)

def units(seed):
    # A typical observation samples a unit in proportion to its width.
    # Biasing a log-uniform width by length gives a uniform width.
    r=np.random.default_rng([seed,20270102,6])
    thickness=np.exp(r.uniform(np.log(20.),np.log(200.),SIZE))
    thickness[MID]=r.uniform(20.,200.)
    edges=np.r_[0.,np.cumsum(thickness*SCALE)]
    edges-=edges[MID]+r.random()*thickness[MID]*SCALE
    strength=np.exp(.32*r.normal(size=SIZE)-.5*.32**2)
    if edges[0]>=-45000. or edges[-1]<=45000.:raise ValueError('finite column')
    return edges,strength

def across(xy,theta):
    x,y=(xy-19200.).T
    return y*np.cos(theta)-x*np.sin(theta)

def phase(z,warp,u,dip=TAN):
    return (z-warp)-dip*u

def assign(a,edges):
    # At a contact the first finite excavation consumes the lower layer.
    ids=np.searchsorted(edges,a,side='left')-1
    if np.any(ids<0) or np.any(ids>=len(edges)-1):raise ValueError('beyond stack')
    return ids.astype(np.int32)

def sample(geo,g,z,coord):
    if not hasattr(geo,'strata'):geo.strata=units(geo.seed)
    edges,factors=geo.strata
    if '_across' not in g:g['_across']=across(g['xy'],geo.strike)
    a=phase(z,g['warp'],g['_across'])
    dist=z-(g['zu']+g['warp'])
    basement=dist<0.
    states=assign(a,edges)
    coarse=map_coordinates(geo.broad,coord,order=1,mode='grid-wrap')
    # Match I5 in the cover, including its existing five-component texture.
    g['mass']=np.where(basement,coarse*factors[states],g['mass'])
    background=(1+.9*g['units']-.3*g['pluton'])*(1+2.2*g['damage']+1.5*g['corr'])
    states[~basement]=-1
    g['_sheet']=(a,states,coarse*background,dist)
