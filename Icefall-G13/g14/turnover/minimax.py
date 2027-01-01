"""Independent checks on the geometric spill surfaces and the fixed flow weights."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import (connected_components, minimum_spanning_tree,
                                    breadth_first_order)


def spill(n, u, v, rim, z, ice, sea):
    """Undirected edges once each. Return marine component and minimax height.

    Collapse every marine vertex to the same level by adding an exterior vertex.
    Rank edge weights to handle negative elevations, zero and exact ties. On a
    minimum spanning tree the path to the exterior minimizes the highest pass.
    """
    rim = np.asarray(rim, bool)
    if not rim.any():
        raise ValueError('no boundary')
    wet = rim | ((z < sea) & (ice < 1.12*(sea-z)))
    ok = wet[u] & wet[v]
    grid = csr_matrix((np.ones(ok.sum(),bool),(u[ok],v[ok])),shape=(n,n))
    _,component = connected_components(grid, directed=False)
    marine = np.isin(component,component[rim])
    surface = np.where(marine,sea,np.maximum(sea,z+ice))
    m = np.flatnonzero(marine)
    e = np.r_[np.maximum(surface[u],surface[v]),np.full(len(m),sea)]
    levels, ix = np.unique(e,return_inverse=True)
    graph = csr_matrix((ix+1,(np.r_[u,m],np.r_[v,np.full(len(m),n)])),
                       shape=(n+1,n+1))
    tree = minimum_spanning_tree(graph)
    order, parent = breadth_first_order(tree,n,directed=False)
    if len(order)!=n+1:
        raise ValueError('a component has no outlet')
    # Pointer doubling for the maximum along each path.
    h = np.r_[surface, sea]
    parent[n] = n
    for _ in range((n+1).bit_length()):
        h = np.maximum(h,h[parent])
        parent = parent[parent]
        if np.all(parent==n):
            break
    assert np.all(parent==n)
    return marine, h[:-1]


def flux_error(rec, q, src):
    transmit = rec!=np.arange(len(q))
    received = np.bincount(rec[transmit],weights=q[transmit],minlength=len(q))
    local = np.abs(q-received-src)
    total = np.sum(q[~transmit])-np.sum(src)
    return float(local.max()),float(total)


def mesh(form, seed):
    y,x = (np.indices((160,160))+.5)*240.
    fine = np.hypot(x-form.world.C,y-form.world.C)<11800.
    return form.Mesh(120.,fine,seed)


def audit(folder,seed,dates):
    import json
    from pathlib import Path
    from trace import history, BUILD, REF, STAGES, fresh
    _, form, _ = history.setup(BUILD, REF, 0)
    folder = Path(folder)
    M = mesh(form,seed)
    src = np.repeat(np.arange(M.N),np.diff(M.p))
    half = src<M.nb
    u,v = src[half],M.nb[half]
    rows = {r['step']:r for line in (folder/'trace.jsonl').open()
            if line.endswith('\n') for r in [json.loads(line)]}
    for date in dates:
        report = dict(seed=seed,step=date,vertices=M.N)
        with np.load(folder/f'stages{date}.npz') as data:
            h,sea,base,Q = data['H'],float(data['sea']),data['rec'],data['Q']
            water = data['run']*M.area*(data['ocean']==0)
            local,total = flux_error(base,Q,water)
            report.update(max_local_m3yr=local,net_m3yr=total,
                          runoff_m3yr=float(water.sum()))
            assert local<=1.e-11*max(1,Q.max())
            assert abs(total)<=1.e-11*max(1,water.sum())
            land = (data['mode']==0) & (data['ocean']==0)
            a = np.flatnonzero(land & land[base] & (np.arange(M.N)!=base))
            b = base[a]
            assert len(a)==rows[date]['links']
            verified = 0
            for name in STAGES:
                if 'z_'+name not in data:
                    continue
                z = data['z_'+name]
                marine, w = spill(M.N,u,v,M.rim,z,h,sea)
                mask,level,r,_,_ = fresh(np,form,M,z,h,sea)
                assert np.array_equal(marine,mask), (date,name,'sea')
                assert np.array_equal(w,level), (date,name,'spill')
                assert np.all(w[r]<=w)
                # Independently assign the two-endpoint categories in reverse priority.
                depth = w-z-h
                category = np.where(base==r,5,4)
                for k,hit in [(3,depth>0),(2,depth>.05),(1,h>5),(0,marine)]:
                    category[hit | hit[base]] = k
                old = rows[date]['processes'][name]
                bad = a[z[a]<z[b]-.08]
                assert len(bad)==old['bad'][1][0]
                for k, pair in enumerate(old['fate']):
                    points = bad[category[bad]==k]
                    assert len(points)==pair[0] and float(Q[points].sum())==pair[1]
                verified += 1
            report['surfaces'] = verified
            report['samples'] = verified*M.N
            print(json.dumps(report,allow_nan=False),flush=True)


if __name__=='__main__':
    import sys
    audit(sys.argv[1],int(sys.argv[2]),list(map(int,sys.argv[3:])))
