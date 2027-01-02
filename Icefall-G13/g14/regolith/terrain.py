"""Native local relief and connectivity. Never called from a formation update."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from inventory import graph, patterns


def shape(m,z,take):
    """Planar fit through neighbours, including a free intercept but no centre."""
    ids = np.flatnonzero(take)
    out = np.empty((len(ids),4))
    for a in range(0,len(ids),20000):
        here = ids[a:a+20000]
        start = m.p[here]
        count = m.p[here+1]-start
        at = np.r_[0,np.cumsum(count)[:-1]]
        source = np.repeat(here,count)
        edge = np.arange(len(source))+np.repeat(start-at,count)
        dest = m.nb[edge]
        xy = m.xy[dest]-m.xy[source]
        q = np.column_stack((np.ones(len(dest)),xy))
        rhs = (z[dest]-z[source])
        # Weight each neighbour equally. This is a descriptive plane fit.
        gram = np.add.reduceat(q[:,:,None]*q[:,None,:],at,axis=0)
        cross = np.add.reduceat(q*rhs[:,None],at,axis=0)
        r = np.linalg.solve(gram,cross[...,None])[...,0]
        out[a:a+len(here)] = np.c_[-r[:,0],np.hypot(r[:,1],r[:,2]),
            np.maximum(0.,np.maximum.reduceat(-rhs/m.L[edge],at)),
            np.maximum(0.,np.maximum.reduceat(rhs/m.L[edge],at))]
    return out


def patches(w,l,r,selection):
    m = len(w)
    take = selection[l]&selection[r]
    p,q = l[take],r[take]
    graph = csr_matrix((np.ones(len(p),'u1'),(p,q)),shape=(m,m))
    _,lab = connected_components(graph,directed=False)
    area = np.bincount(lab[selection],weights=w[selection])
    count = np.bincount(lab[selection])
    return dict(components=int((area>0).sum()),area_km2=float(area.sum()/1.e6),
        solitary_km2=float(area[count==1].sum()/1.e6),
        up_to_5_km2=float(area[count<=5].sum()/1.e6),
        above_ha_km2=float(area[area>=10000.].sum()/1.e6),
        largest_km2=float(area.max(initial=0.)/1.e6))


def degree_table(m,z,h,take):
    ids,degree,l,r = graph(m.p,m.nb,take)
    local = shape(m,z,take)
    residual,grad,down,up = local.T
    labels = np.searchsorted([15.,25.,35.,45.],np.rad2deg(np.arctan(grad)))
    w,hh = m.area[ids],h[ids]
    x = np.exp(-np.maximum(hh,0.)/.09)
    jump = abs(x[l]-x[r])>=.50
    table = dict(soil=patterns(ids,degree,l,r,hh),area_km2=float(w.sum()/1.e6),
        relief_rms_m=float(np.sqrt(np.average(residual**2,weights=w))),
        relief_p95_m=float(np.quantile(abs(residual),.95)),
        above_45_km2=float(w[labels==4].sum()/1.e6),
        mass_m3=float(w@hh),exposed=patches(w,l,r,hh<=0.),
        thin=patches(w,l,r,hh<=.03),thick=patches(w,l,r,hh>=.15))
    for q,name in enumerate(('under15','15to25','25to35','35to45','over45')):
        valid = labels==q
        edges = valid[l]&valid[r]
        tiny = valid & (hh<=.03)
        rich = valid & (hh>=.15)
        table[name] = dict(nodes=int(valid.sum()),area_km2=float(w[valid].sum()/1.e6),
            exposed_km2=float(w[valid&(hh==0.)].sum()/1.e6),
            thin_km2=float(w[tiny].sum()/1.e6),thick_km2=float(w[rich].sum()/1.e6),
            thin_intercept_m=float(np.mean(residual[tiny])) if tiny.any() else None,
            thick_intercept_m=float(np.mean(residual[rich])) if rich.any() else None,
            like_grade_edges=int(edges.sum()),like_grade_jumps=int((edges&jump).sum()))
    return table


def analyze(m,z,h,soil):
    record = {}
    for key,take in [('low',soil&(z<200.)),('hills',soil&(z>=200.)&(z<600.)),
                     ('upper',soil&(z>=600.))]:
        record[key] = degree_table(m,z,h,take)
    return record



def main(release,succession,work,seed):
    import json
    from terminal import surface, used
    m = surface(release,succession,work,seed)
    assert m.identity and m.entire_ledger
    data = analyze(m,m.h,m.s,m.soil)
    for key,selector in (('low',m.soil&(m.h<200.)),
                         ('hills',m.soil&(m.h>=200.)&(m.h<600.)),
                         ('upper',m.soil&(m.h>=600.))):
        total = m.area[selector].sum()/1.e6
        assert abs(data[key]['area_km2']-total)<1.e-9
        assert data[key]['exposed']['area_km2']<=data[key]['thin']['area_km2']+1.e-9
    (m.folder/'terrain.json').write_text(json.dumps(data,allow_nan=False,indent=1)+'\n')
    print(seed,data['hills']['soil'],used(),flush=True)


if __name__=="__main__":
    from terminal import args
    main(**vars(args().parse_args()))

