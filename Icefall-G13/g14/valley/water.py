"""Unstructured storage and settling experiment with independently summed balances."""
from types import SimpleNamespace as NS
import ctypes as ct
import numpy as np
from terrain import DEFAULT, ptr, compile_library, check_array

G = 9.80665
INLET = np.array([.0001, .0001])


def settling(d=np.array([20.e-6, 200.e-6])):
    # Ferguson and Church (2004) Eq. 4, intermediate grain shape.
    return 1.65*G*d**2/(18.e-6 + np.sqrt(.75*1.65*G*d**3))


def connections(tri):
    """Each undirected edge appears once. A negative second index denotes exterior."""
    n = len(tri)
    raw = np.column_stack([tri.ravel(), np.roll(tri, -1, axis=1).ravel()])
    key = np.sort(raw, axis=1)
    order = np.lexsort((key[:,1], key[:,0]))
    ix = np.r_[0, np.flatnonzero((np.diff(key[order], axis=0) != 0).any(1))+1, 3*n]
    both = np.diff(ix) == 2
    if (np.diff(ix) > 2).any():
        raise ValueError('nonmanifold mesh')
    a = order[ix[:-1]]
    b = order[ix[:-1][both]+1]
    if not np.array_equal(raw[a[both]], raw[b, ::-1]):
        raise ValueError('triangle winding')
    j = np.full(len(a), -1, int)
    j[both] = b//3
    return np.c_[a//3, j, raw[a]].astype('i4')


def area(x, tri):
    a,b,c = x[tri,:2].transpose(1,0,2)
    return ((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])*.5


def divide(x, tri):
    """Four equal-area children of every triangle, sharing their midpoint samples."""
    edge = np.sort(np.stack([tri, np.roll(tri, -1, axis=1)], axis=-1), axis=-1)
    vertices, mapping = np.unique(edge.reshape(-1,2), return_inverse=True, axis=0)
    new = x[vertices].mean(axis=1)
    a,b,c = tri.T
    ab,bc,ca = (mapping.reshape(-1,3)+len(x)).T
    children = np.stack([a,ab,ca, b,bc,ab, c,ca,bc, ab,bc,ca],axis=1).reshape(-1,3)
    return np.vstack([x,new]), children.astype('i4')


def fan(x, tri, center):
    """Angular share at a point inlet, independent of all routes and stage measurements."""
    q = np.zeros(len(tri))
    for k in range(3):
        select = tri[:, k] == center
        a = x[tri[select,(k+1)%3], :2]-x[center,:2]
        b = x[tri[select,(k+2)%3], :2]-x[center,:2]
        q[select] = np.arctan2(a[:,0]*b[:,1]-a[:,1]*b[:,0], (a*b).sum(1))
    if abs(q.sum()-2.*np.pi) > 1.e-9 or (q < 0).any():
        raise ValueError('incomplete inlet ring')
    return q/q.sum()


class Water:
    def __init__(self, work=DEFAULT):
        self.lib = compile_library('storage', work)
        self.lib.storage_error.restype = ct.c_char_p

    def call(self, name, *args):
        err = getattr(self.lib, name)(*args)
        if err:
            raise ArithmeticError(name+' '+self.lib.storage_error().decode())

    def geometry(self, xyz, h):
        xyz = check_array(xyz,'f8',(3,3))
        h = check_array(h,'f8',(len(h),))
        result = np.empty((len(h),6))
        self.call('columns', len(h), ptr(xyz), ptr(h), ptr(result))
        return result

    def face(self, xy, drag, heads):
        xy = check_array(xy,'f8',(2,3))
        heads = check_array(heads,'f8',(len(heads),2))
        result = np.empty((len(heads),7))
        self.call('pressure', len(heads), ptr(xy), ct.c_double(drag), ptr(heads), ptr(result))
        return result

    def interval(self, mesh, init, source, dt, duration, friction=.043, reverse=False,
                 concentration=INLET, fall=None):
        n, m, k = len(mesh.x), len(mesh.tri), len(mesh.conn)
        xyz = check_array(mesh.x, 'f8', (n,3))
        tri = check_array(mesh.tri, 'i4', (m,3))
        conn = check_array(mesh.conn, 'i4', (k,4))
        supply = check_array(source, 'f8', (m,))
        sed = check_array(concentration, 'f8', (2,))
        speed = check_array(settling() if fall is None else fall, 'f8', (2,))
        steps = int(round(duration/dt))
        if abs(dt*steps-duration) > 1.e-9:
            raise ValueError('inconsistent clock')
        state = check_array(init, 'f8', (m,8)).copy()
        edge, external, metrics = np.zeros((k,12)),np.zeros((m,3)),np.zeros(9)
        self.call('advance', n,m,k,ptr(xyz),ptr(tri),ptr(conn),ct.c_double(friction),
                  ct.c_double(dt),steps,int(reverse),ptr(supply),ptr(sed),ptr(speed),
                  ptr(state),ptr(edge),ptr(external),ptr(metrics))
        if (state[:,:5] < 0.).any() or (edge[:,:6] < 0.).any():
            raise ArithmeticError('negative inventory or flux')
        return NS(state=state, edge=edge, external=external, metrics=metrics,
                  duration=duration, supplied=duration*supply[:,None]*np.r_[1.,sed][None,:])


def audit(mesh, before, result):
    # All ledger entries are volumes of water or equivalent grain solid (m3).
    row, target, u, v = mesh.conn.T
    inside = target >= 0
    k = result.edge
    prev = before[:,:3]
    final = result.state[:,:3]
    receipts = result.supplied.copy()
    sent = np.zeros_like(receipts)
    np.add.at(sent, row, k[:,:3])
    np.add.at(receipts, row, k[:,3:6])
    np.add.at(sent, target[inside], k[inside,3:6])
    np.add.at(receipts, target[inside], k[inside,:3])
    settled = result.state[:,3:5]-before[:,3:5]
    sent[:,1:] += settled
    diff = final-prev
    residual = receipts-sent-diff
    scale = np.maximum.reduce([receipts,sent,abs(diff)])
    fraction = np.zeros_like(residual)
    np.divide(abs(residual),scale,out=fraction,where=scale>0)
    if not np.isfinite(fraction).all() or (settled < 0.).any():
        raise ArithmeticError('invalid ledger')
    supplied = result.supplied.sum(0)
    exported = k[~inside,:3].sum(0)
    sink = np.r_[0.,settled.sum(0)]
    change = final.sum(0)-prev.sum(0)
    gross = supplied-exported-sink-change
    norm = np.maximum.reduce([supplied,exported+sink,abs(change)])
    ratio = np.zeros(3)
    np.divide(abs(gross),norm,out=ratio,where=norm>0)
    if np.any((fraction>.001)&(abs(residual)>1.e-13)) or np.any((ratio>.001)&(abs(gross)>1.e-13)):
        raise ArithmeticError('water or solid budget')
    # Gravity potential in m4 above the minimum terrain datum. The face loss
    # bound excludes extra dissipation from backward integration.
    ein = result.external[:,0].sum()
    eout = k[:,8].sum()
    store = result.state[:,7].sum()-before[:,7].sum()
    loss = k[:,9].sum()
    extra = ein-eout-store-loss
    if extra < -1.e-8*max(1.,ein,eout,abs(store),loss):
        raise ArithmeticError('potential gain')
    # A hydraulic jump between level cells is an exposed model discontinuity,
    # even if there is a transfer across the face.
    h = result.state[:,5]
    low_edge = np.minimum(mesh.x[u,2],mesh.x[v,2])
    gap = np.maximum(h[row],h[target])-np.maximum(np.minimum(h[row],h[target]),low_edge)
    at = inside & (gap > 0.)
    return dict(inlet=supplied, exit=exported, settled=sink, stored=final.sum(0),
                residual=gross, ratio=ratio, max_cell_error=abs(residual).max(0),
                max_cell_ratio=fraction.max(0), large_cell_count=(fraction>.001).sum(0),
                input_m4=ein, exit_m4=eout, storage_delta_m4=store,
                dissipation_m4=loss, drag_m4=k[:,10].sum(), implicit_loss_m4=extra,
                peak_pressure_ratio=result.metrics[4], exchanges=int(result.metrics[5]),
                root_iterations=int(result.metrics[0]), max_bracket_m3=result.metrics[1],
                unresolved_roots=int(result.metrics[2]), unresolved_width_m3=result.metrics[3],
                storage_inversion_l1_m3=result.metrics[8],
                active_contacts=at.sum(), contact_gap_over_5cm=(gap[at]>.05).sum(),
                max_contact_gap_m=gap[at].max(initial=0.),
                wet_area_m2=result.state[:,6].sum())
