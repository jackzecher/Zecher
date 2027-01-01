"""T7 static catchment supply. Elevation and horizontal area are in SI units."""
import numpy as np


def roots(z,marine,u,v,length):
    """Steepest strictly downhill. Tied descents take the lower vertex index."""
    n = len(z)
    if np.any(length<=0):
        raise ValueError('zero distance')
    src,dst = np.r_[u,v],np.r_[v,u]
    g = (z[src]-z[dst])/np.r_[length,length]
    best = np.zeros(n)
    np.maximum.at(best,src,g)
    choice = (g>0)&(g==best[src])&(~marine[src])
    down = np.full(n,n,int)
    np.minimum.at(down,src[choice],dst[choice])
    parent = np.where(down==n,np.arange(n),down)
    for _ in range(n.bit_length()+1):
        parent = parent[parent]
    if np.any(parent!=parent[parent]):
        raise ArithmeticError('cycle')
    return np.unique(np.where(marine[parent],-1,parent),return_inverse=True)[1]


def level(z,area,amount):
    """Exact inverse of the sum of piecewise linear, area-weighted columns."""
    if amount<0 or not len(z) or np.any(area<=0):
        raise ValueError('invalid storage')
    p = np.argsort(z,kind='stable')
    heights = z[p]
    wetted = np.cumsum(area[p])
    required = np.r_[0.,np.cumsum(np.diff(heights)*wetted[:-1])]
    i = int(np.searchsorted(required,amount,side='right'))-1
    return heights[i]+(amount-required[i])/wetted[i]


class Basins:
    def __init__(self,z,area,sea,marine,u,v,length,flip=False):
        self.z = np.asarray(z,dtype=float)
        self.area = np.asarray(area,dtype=float)
        self.sea = sea
        self.marine = np.asarray(marine,dtype=bool)
        if not self.marine.any() or np.any(self.area<=0.) or not np.isfinite(self.z).all():
            raise ValueError('invalid mesh or boundary')
        height = np.where(self.marine,sea,self.z)
        u,v = np.asarray(u,int),np.asarray(v,int)
        leaf = self.leaf = roots(height,self.marine,u,v,np.asarray(length))
        k = self.k = int(leaf.max())+1
        size = 2*k-1
        parent = self.parent = np.arange(size)
        sibling = self.sibling = np.full(size,-1,int)
        portal = self.portal = np.full(size,-1,int)
        height_at = self.crest = np.full(size,np.inf)
        connected = self.connected = np.zeros(size,bool)
        connected[0] = True
        group = np.argsort(leaf,kind='stable')
        ids = self.ids = list(np.split(group,np.cumsum(np.bincount(leaf))[:-1]))
        ids += [None]*(k-1)
        cap = self.capacity = np.full(size,np.inf)
        active = leaf[u]!=leaf[v]
        u,v = u[active],v[active]
        spill = np.maximum(height[u],height[v])
        edge = np.arange(len(u))
        order = np.lexsort((-edge if flip else edge,spill))
        rep = parent.copy()
        def find(i):
            while rep[i]!=i:
                rep[i] = rep[rep[i]]
                i = rep[i]
            return i
        next_id = k
        boundary = self.boundary = np.full(size,-1,int)
        for j in order:
            a,b = leaf[u[j]],leaf[v[j]]
            left,right = find(a),find(b)
            if left==right:
                continue
            g = next_id
            next_id += 1
            for i,other,target,dest in ((left,right,b,v[j]),(right,left,a,u[j])):
                parent[i] = rep[i] = g
                sibling[i] = other
                portal[i] = target
                boundary[i] = dest
                height_at[i] = spill[j]
                if not connected[i]:
                    t = ids[i]
                    cap[i] = np.maximum(0.,spill[j]-self.z[t])@self.area[t]
            connected[g] = connected[left] or connected[right]
            if not connected[g]:
                ids[g] = np.r_[ids[left],ids[right]]
            if next_id==size:
                break
        if next_id!=size:
            raise ValueError('mesh has no complete connection to sea')
        # Highest possible fill at each finite node before draining to sea.
        self.limit = np.zeros_like(self.z)
        for i in np.flatnonzero(~connected & connected[parent]):
            t = ids[i]
            self.limit[t] = np.maximum(0.,height_at[i]-self.z[t])
        self.volume = float(self.limit@self.area)


    def fill(self,source,reverse=False):
        """Fill a dry hierarchy, assigning inflow to its physical side of each pass."""
        if np.any(source<0) or not np.isfinite(source).all():
            raise ValueError('invalid input')
        amount = np.bincount(self.leaf,weights=source,minlength=self.k)
        out = float(amount[0])
        stores = np.zeros(len(self.parent))
        root = np.arange(len(self.parent))
        active = root<self.k
        def find(i):
            while root[i]!=i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        origins = np.flatnonzero(amount[1:]>0)+1
        steps = 0
        for leaf in origins[::-1] if reverse else origins:
            i = find(leaf)
            remaining = amount[leaf]
            for _ in range(4*self.k+1):
                steps += 1
                if i==0:
                    out += remaining
                    break
                assert active[i] and not self.connected[i]
                space = max(0.,self.capacity[i]-stores[i])
                if remaining<=space:
                    stores[i] += remaining
                    break
                stores[i] = self.capacity[i]
                remaining -= space
                j = self.sibling[i]
                if active[j] and stores[j]>=self.capacity[j]:
                    joined = self.parent[i]
                    root[i] = root[j] = joined
                    active[i] = active[j] = False
                    active[joined] = True
                    stores[joined] = stores[i]+stores[j]
                    i = joined
                else:
                    i = find(self.portal[i])
            else:
                raise ArithmeticError('spill cycle')
        depth = np.zeros_like(self.z)
        for node in np.flatnonzero(active & (stores>0)):
            t = self.ids[node]
            z = self.z[t]
            eta = self.crest[node] if stores[node]>=self.capacity[node] else level(z,self.area[t],stores[node])
            depth[t] = np.maximum(0.,eta-z)
        held = float(depth@self.area)
        available = float(np.sum(source))
        err = available-out-held
        if abs(err)>max(1.e-6,available*1.e-10) or (depth-self.limit).max()>1.e-7:
            raise ArithmeticError(('water inventory',err,(depth-self.limit).max()))
        return depth,dict(input_m3=available,held_m3=held,sea_m3=out,residual_m3=err,
                          active=int(np.count_nonzero(active&(stores>0))),passes=steps)
