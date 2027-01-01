"""Build route-blind finite-volume domains and independent first-contact forecasts."""
from types import SimpleNamespace as NS
from pathlib import Path
import json
import resource
import numpy as np
from terrain import Terrain, DEFAULT, SEEDS, state, digest
from banks import packed
from water import connections, divide, fan, area


def component(tri, center):
    """All edge-connected triangles reachable from the injected point."""
    joins = connections(tri)
    links = [[] for _ in tri]
    for i,j,_,_ in joins:
        if j >= 0:
            links[i].append(j)
            links[j].append(i)
    ring = (tri == center).any(1)
    at = np.flatnonzero(ring)
    if not len(at):
        raise ValueError('missing incident fan')
    todo = [at[0]]
    seen = np.zeros(len(tri),bool)
    seen[at[0]] = True
    for i in todo:
        for j in links[i]:
            if not seen[j]:
                todo.append(j)
                seen[j] = True
    if not seen[ring].all():
        raise ValueError('disconnected point inlet')
    return seen


def cut(p, q, borders):
    """First contact on a closed patch, including touch at a boundary vertex."""
    u = q-p
    v = borders[:,1]-borders[:,0]
    w = borders[:,0]-p
    det = lambda a,b: a[...,0]*b[...,1]-a[...,1]*b[...,0]
    d = det(u,v)
    use = abs(d) > 1.e-13*np.linalg.norm(u)*np.linalg.norm(v,axis=1)
    s,t = det(w[use],v[use])/d[use],det(w[use],u)/d[use]
    hits = (s >= -1.e-9)&(s <= 1.+1.e-9)&(t >= -1.e-9)&(t <= 1.+1.e-9)
    if hits.any():
        return p+s[hits].min()*u
    return None


def forecast(o, tin, source, borders, planes, widths):
    """Observe the point route up to first contact. No boundary is a source."""
    points = [o.xy[source]]
    seen = set()
    radii = []
    i = source
    while i not in seen:
        seen.add(i)
        legs = tin.path(i, planes)
        if not len(legs):
            break
        for leg in legs:
            p,q = leg[:2],leg[3:5]
            np.testing.assert_allclose(points[-1],p,atol=1.e-9,rtol=0.)
            hit = cut(p,q,borders)
            if not planes:
                radii += list(widths.get(i, ()))
            if hit is not None:
                points.append(hit)
                return np.array(points), np.array(radii), True
            points.append(q)
        if planes:
            # Traced endpoints are original, unrounded vertex coordinates.
            i = o.next[i]
        else:
            i = o.rec[i]
    return np.array(points), np.array(radii), False


def build(root,control,seed,work):
    from scipy.spatial import cKDTree
    record = work / f'{seed}-network.json'
    report = json.loads(record.read_text())
    o = state(root,seed)
    i,k,A = packed(control / f'{seed}.bin',o)
    if report['state_sha256'] != o.sha256 or o.pair != report['pairing']:
        raise ValueError('source identity')
    widths = dict(zip(i,np.c_[A['rw'][k],A['rw'][k+2]]))
    centroids = (o.xy[o.tri[:,0]]+o.xy[o.tri[:,1]]+o.xy[o.tri[:,2]])/3.
    land = o.dry[o.tri]
    valid = land.all(1)
    limits = land.sum(1) == 2
    pairs = o.tri[limits][land[limits]].reshape(-1,2)
    margin = set(map(tuple,np.sort(pairs,axis=1)))
    index = cKDTree(centroids)
    with Terrain(o.xy,o.bed,o.tri,o.rec,o.dry,work) as tin:
        o.next = tin.walk().to
        for site in report['sample']['sites']:
            center = site['donor']
            for radius in (60,120):
                near = np.sort(index.query_ball_point(o.xy[center],radius))
                raw = o.tri[near[valid[near]]]
                triangles = raw[component(raw,center)]
                ids, mapping = np.unique(triangles.ravel(),return_inverse=True)
                tri = mapping.reshape(-1,3).astype('i4')
                c = np.searchsorted(ids,center)
                offset = np.r_[o.xy[center],o.bed[ids].min()]
                x = np.c_[o.xy[ids],o.bed[ids]]-offset
                fan(x,tri,c)
                conn = connections(tri)
                out = conn[conn[:,1]<0,2:]
                exposed = np.array([tuple(sorted(ids[a])) in margin for a in out])
                borders = o.xy[ids[out]]
                old, bank, first = forecast(o,tin,center,borders,False,widths)
                ray, _, second = forecast(o,tin,center,borders,True,widths)
                if not len(bank):
                    raise ValueError('missing inlet width')
                name = work/f"{seed}-{site['label']}-{radius}.npz"
                np.savez_compressed(name, x=x, tri=tri, center=c, origin=offset, radius=radius,
                    source=center, q=site['q'], seed=seed, old=old-offset[:2], ray=ray-offset[:2],
                    old_ok=first, ray_ok=second, reach_widths=bank, limit_edges=x[out[exposed],:2],
                    raw_count=len(raw), record=digest(record))
                print(seed,site['label'],radius,len(tri),len(out),sum(exposed),first,second,flush=True)
    print(seed,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


def read(work,seed,label,radius,sub):
    with np.load(work/f'{seed}-{label}-{radius}.npz',allow_pickle=False) as z:
        mesh = NS(**{k:z[k] for k in z.files})
    if mesh.record != digest(work/f'{seed}-network.json') or int(mesh.seed) != seed:
        raise ValueError('source report changed')
    mesh.center = int(mesh.center)
    original = area(mesh.x,mesh.tri)
    for _ in range(sub):
        mesh.x,mesh.tri = divide(mesh.x,mesh.tri)
    a = area(mesh.x,mesh.tri)
    np.testing.assert_allclose(a,np.repeat(original/4**sub,4**sub),rtol=2.e-12)
    mesh.area = a
    mesh.fan = fan(mesh.x,mesh.tri,mesh.center)
    mesh.conn = connections(mesh.tri)
    return mesh


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('controls',type=Path)
    p.add_argument('--work',type=Path,default=DEFAULT)
    a = p.parse_args()
    for s in SEEDS:
        build(a.states,a.controls,s,a.work)
