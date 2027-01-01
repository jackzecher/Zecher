"""T10. Integrate first marine arrivals under a continuously moving boundary."""
import numpy as np


def occupation(height,branches,level):
    """Fraction of elapsed time with sea strictly above a connection threshold.

    The caller supplies every breakpoint and one-sided levels on continuous
    monotone intervals. Isolated values, including the end jump, have zero mass.
    """
    h = np.asarray(height,float)
    wet = np.zeros_like(h)
    span = branches[-1]-branches[0]
    if not np.all(np.diff(branches)>0):
        raise ValueError('breakpoints')
    for start,end in zip(branches,branches[1:]):
        a,b = level(start),level(end)
        duration = end-start
        wet[h<min(a,b)] += duration
        sel = (h>=min(a,b))&(h<max(a,b))
        if not np.any(sel):
            continue
        targets = h[sel]
        lo,hi = np.full_like(targets,start),np.full_like(targets,end)
        for _ in range(55):
            mid = (lo+hi)*.5
            move = (level(mid)<=targets) if b>a else (level(mid)>targets)
            lo = np.where(move,mid,lo)
            hi = np.where(move,hi,mid)
        cross = (lo+hi)*.5
        wet[sel] += end-cross if b>a else cross-start
    return np.clip(wet/span,0.,1.)


def root(parent):
    p = np.asarray(parent)
    if p.max()>=len(p) or p.min()<0:
        raise ValueError('invalid receiver')
    i = np.arange(len(p))
    for _ in range(len(p).bit_length()+1):
        i = p[i] if _==0 else i[i]
    if np.any(i!=p[i]):
        raise ValueError('loop')
    return i


def topology(parent):
    """Strictly decreasing distance in edges to the permanent ocean."""
    i = np.arange(len(parent))
    jumps = parent.copy()
    length = (jumps!=i).astype(np.int64)
    for _ in range(len(parent).bit_length()+1):
        length += length[jumps]
        jumps = jumps[jumps]
        if np.all(parent[jumps]==jumps):
            break
    if not np.all((parent==i)|(length[parent]<length)):
        raise ValueError('loop')
    return length


def accumulate(parent,local):
    q = local.copy()
    distance = topology(parent)
    order = np.argsort(distance,kind='stable')
    for k in np.split(order,np.flatnonzero(np.diff(distance[order])!=0)+1)[:0:-1]:
        np.add.at(q,parent[k],q[k])
    return q


def release(parent,local,flux,wet):
    """An edge exits at j only for the time i is dry while j is marine."""
    i = np.arange(len(parent))
    if np.any((parent==i)&(wet!=1)):
        raise ValueError('root outside sea')
    share = wet[parent]-wet
    if share.min()<-1.e-12:
        raise ValueError('upstream contact before receiver')
    direct = local*wet[:,None]
    result = direct.copy()
    for k in range(local.shape[1]):
        result[:,k] += np.bincount(parent,weights=flux[:,k]*np.maximum(share,0.),minlength=len(i))
    total = local.sum(axis=0)
    err = result.sum(axis=0)-total
    if np.any(abs(err)>np.maximum(1.e-6,1.e-10*total)) or result.min()<0.:
        raise ArithmeticError('mass balance')
    return result,direct.sum(axis=0),err


def transport(parent,local,contact):
    """Independent point sampling. Follow every source parcel to first wet cell."""
    dest = root(np.where(contact,np.arange(len(parent)),parent))
    if not np.all(contact[dest]):
        raise ValueError('dry terminal')
    answer = np.zeros_like(local)
    np.add.at(answer,dest,local)
    return answer


def tracer(parent,water,load):
    """Preserve the Integrated T1 load at each outlet with uniform concentration."""
    outlet = root(parent)
    total = np.bincount(outlet,weights=water,minlength=len(parent))
    if min(water.min(),load.min())<0.:
        raise ValueError('negative source')
    if np.any((outlet!=np.arange(len(parent)))&(load>0.)):
        raise ValueError('load is not at outlet')
    orphan = (total==0)&(load>0)
    c = np.divide(load,total,out=np.zeros_like(total),where=total>0.)
    grains = water*c[outlet]
    returned = np.bincount(outlet,weights=grains,minlength=len(parent))
    np.testing.assert_allclose(returned[~orphan],load[~orphan],atol=1.e-6,rtol=1.e-11)
    return np.c_[water,grains],float(load[orphan].sum())


def distance(a,b):
    x,y = a.sum(axis=0),b.sum(axis=0)
    np.testing.assert_allclose(x,y,atol=1.e-6,rtol=1.e-10)
    return (.5*abs(a-b).sum(axis=0)/np.where(x>0.,x,1.)).tolist()


def sample(h,levels):
    """Marine fraction by counting levels strictly above each height."""
    return 1.-np.searchsorted(np.sort(levels),h,side='right')/len(levels)
