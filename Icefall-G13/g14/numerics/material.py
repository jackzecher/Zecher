"""Conservative supraglacial sediment experiment for a private G13 build."""
import ctypes as ct
import numpy as np


def move(s, lib, v, d, H, iced, stage, dt=0.0):
    """Move loose debris above the ice only. Record measured, unbalanced ledgers."""
    M, f = s.mesh, s.f
    A, bed, mobile = M.area, f['bed'], f['onice']
    if not mobile.any():
        return
    mass = float(A @ mobile)
    hmax = float(mobile.max())
    book = np.zeros(2)
    advection = np.zeros(4)
    if dt:
        ux, uy = M.node(s.ice_vx), M.node(s.ice_vy)
        code = lib.ride(M.N, *map(v, (M.p, M.nb, M.L, M.fw, M.xy, A, bed, H,
                                        iced, ux, uy)), d(dt), v(mobile), v(advection))
        if code:
            raise ArithmeticError(('ride', code))
    transfer_error = float(A @ mobile) - mass
    before = float((A*mobile) @ (bed+H+0.5*mobile))
    cap = float(mobile.max())
    sweeps = lib.equilibrate(M.N, *map(v, (M.p, M.nb, M.L, A, bed, H, mobile)),
                             d(0.68), d(0.001), v(book))
    after = float((A*mobile) @ (bed+H+0.5*mobile))
    residual = float(A @ mobile) - mass
    if (sweeps < 0 or not np.isfinite(mobile).all() or float(mobile.min()) < 0.
            or abs(transfer_error) > 1.e-6 + 1.e-12*mass
            or abs(residual) > 1.e-6 + 1.e-12*mass or book[1] < 0
            or abs(before-after-book[1]) > 1.e-5 + 1.e-12*max(abs(before),abs(after),book[1])):
        raise ArithmeticError((stage,sweeps,residual,before,after,book))
    # Adhesion to ice and an immediate ground deposit are mutually exclusive.
    landed = np.where(iced, 0., mobile)
    f['onice'] = np.where(iced, mobile, 0.)
    f['bed'] += landed
    f['sed'] += landed
    delivered = float(A @ landed)
    s.till = getattr(s, 'till', 0.) + delivered
    if hasattr(s, 'budget_trace'):
        active = np.flatnonzero(mobile > 0.)
        # Check slope residual independently on the finite-volume edges.
        z = bed + H + f['onice']
        edges = np.repeat(active, np.diff(M.p)[active])
        e = np.flatnonzero(np.repeat(mobile>0.,np.diff(M.p)))
        violation = float((z[edges]-z[M.nb[e]]-.68*M.L[e]).max(initial=0.))
        if violation > .00100001:
            raise ArithmeticError(('friction residual', violation))
        s.budget_trace.append(dict(stage=stage, t0=s.t, sweeps=sweeps, initial_m3=mass,
            delivered_to_ground_m3=delivered, retained_m3=float(A@f['onice']),
            advection_residual_m3=transfer_error, total_residual_m3=residual,
            prior_max_m=hmax, before_gravity_max_m=cap, settled_max_m=float(mobile.max()),
            slope_residual_m=violation, gravity_drop_m4=book[1],
            gravity_check_m4=before-after-book[1], gravity_moved_m3=book[0],
            advected_edges_m3=advection[0], advection_basal_drop_m4=advection[1],
            courant_max=advection[2], bare_arrival_m3=advection[3]))


def shore_masks(ocean, mode, H, w, bed):
    """Partition covered substrate from open lake-bottom candidates."""
    ground = (ocean == 0) & (H > 0)
    lake = (ocean == 0) & ~ground & ((mode == 2) | (w - bed - H > .08))
    return ground, lake


def shore_width(ground, src, nb, width):
    """Block both directions, even where the uncovered cell is uphill."""
    return np.where(ground[src] | ground[nb], 0., width)


def pond_head(lib,v,d,M,bed,H,sea):
    """Re-evaluate present standing water after erosion, deposition and marine attack."""
    ocean=np.empty(M.N,np.uint8)
    water=np.empty(M.N)
    result=lib.route(M.N,v(M.p),v(M.nb),v(M.L),v(bed),v(H),v(M.rim),d(sea),
                     v(ocean),v(water),v(np.empty(M.N,np.int32)),v(np.empty(M.N)),
                     v(np.empty(M.N,np.int32)))
    if result!=M.N:
        raise ArithmeticError(('shore routing',result,M.N))
    lake=(ocean==0)&(H==0)&(water-bed>.05)
    return lake,water
