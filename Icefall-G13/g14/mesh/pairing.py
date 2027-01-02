"""Reject river/formation mismatches before the native surface is assembled."""
import numpy as np
from scipy.spatial import cKDTree

def check(hd,a,archive):
    """Compare every native link, including links to terminal sea and storage nodes.

    The historical exporter packs world coordinates to float32 before removing
    its offset. Use the existing 5 mm coordinate allowance and compare the
    once-rounded float32 discharge on every donor and intermediate point.
    """
    nodes=np.concatenate([np.arange(i,j-1,2) for i,j,_ in hd['rivers']])
    if 2*len(nodes)!=sum(j-i-1 for i,j,_ in hd['rivers']):raise ValueError('invalid knot order')
    if not len(nodes):raise ValueError('no paired river observations')
    ids=np.r_[nodes,nodes+2]
    xyz=np.c_[a['rx'][ids],a['ry'][ids]]
    dist,index=cKDTree(archive['xy']-np.array(hd['origin'])).query(xyz,workers=1)
    src,dst=np.split(index,2)
    if not np.isfinite(dist).all() or dist.max()>.005:raise ValueError('state and viewer locations differ')
    if not np.array_equal(archive['l_rec'][src],dst):raise ValueError('state and viewer routing differ')
    if len(np.unique(src))!=len(src):raise ValueError('duplicate donor')
    q=(archive['l_Q'][src]/3.156e7).astype('f4')
    if not np.isfinite(q).all() or not np.all(q>0.) or not all(
            np.array_equal(q,a['rq'][nodes+i]) for i in (0,1)):
        raise ValueError('state and viewer flow differ')
    return dict(links=len(nodes),maximum_displacement_m=float(dist.max()))
