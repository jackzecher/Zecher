"""Preserve failed release intervals. Keep compensated sums diagnostic only."""
from math import fsum
import numpy as np
from inlet import FLOOR,ledger
from rounding import cells


def sums(sent,prior,after):
    """One component. Include all signed contributions in the final sum."""
    sent = list(sent)
    values = list(after)+[-x for x in prior]
    flux = fsum(sent)
    change = fsum(values)
    error = -fsum(sent+values)
    scale = max(flux,abs(change))
    return error,scale


def patch(m,initial,r):
    if r.supplied.any():
        raise ValueError('nonzero input into free release')
    free = m.conn[:,1]<0
    actual = r.edge[free,:3]
    settled = r.state[:,3:5]-initial[:,3:5]
    if (settled<0.).any():
        raise ArithmeticError('decreased deposit')
    out = actual.sum(0)
    deposition = np.r_[0.,settled.sum(0)]
    change = r.state[:,:3].sum(0)-initial[:,:3].sum(0)
    err = -out-deposition-change
    through = np.maximum(out+deposition,abs(change))
    rel = np.zeros(3)
    np.divide(abs(err),through,out=rel,where=through>0.)
    failed = abs(err)>.001*through+FLOOR
    return out,deposition,change,err,through,rel,failed


def review(m,initial,r):
    stopped = False
    try:
        raw = ledger(m,initial,r)
    except ArithmeticError as error:
        if str(error)!='water or solid budget':
            raise
        stopped = True
    out,deposit,change,err,scale,rel,bad = patch(m,initial,r)
    if stopped:
        residual,size,ratio = cells(m,initial,r)
        large = abs(residual)>.001*size+FLOOR
        flags = [[i,k,residual[i,k],size[i,k],ratio[i,k]] for i,k in zip(*np.where(ratio>.001))]
        # Reconstruct the original energy and head-jump observers on the
        # unchanged state. Energy generation would still be a hard stop.
        k = r.edge
        eout = k[:,8].sum()
        store = r.state[:,7].sum()-initial[:,7].sum()
        dissipation = k[:,9].sum()
        implicit = -eout-store-dissipation
        if implicit < -1.e-8*max(1.,eout,abs(store),dissipation):
            raise ArithmeticError('potential gain')
        i,j,u,v = m.conn.T
        h = r.state[:,5]
        sill = np.minimum(m.x[u,2],m.x[v,2])
        jump = np.maximum(h[i],h[j])-np.maximum(np.minimum(h[i],h[j]),sill)
        raw = dict(patch_closed=False,exit=out,settled=deposit,residual=err,ratio=rel,
                   max_cell_ratio=ratio.max(0),above_floor=large.sum(0),flags=flags,
                   peak_pressure_ratio=r.metrics[4],max_contact_gap_m=jump[j>=0].max(initial=0.),
                   unresolved_width_m3=r.metrics[3],exit_m4=eout,storage_delta_m4=store,
                   implicit_loss_m4=implicit)
    else:
        np.testing.assert_array_equal(raw['residual'],err)
        np.testing.assert_array_equal(raw['ratio'],rel)
        if bool(raw['patch_closed'])!=bool(~bad.any()):
            raise ArithmeticError('audit disagreement')
    if stopped or bad.any() or raw['above_floor'].any():
        corrected = []
        for j in range(3):
            exports = list(r.edge[m.conn[:,1]<0,j])
            if j:
                exports.extend(r.state[:,j+2]-initial[:,j+2])
            e,q = sums(exports,initial[:,j],r.state[:,j])
            corrected.append(dict(residual=e,throughput=q,failed=abs(e)>.001*q+FLOOR[j]))
        raw['diagnostic'] = dict(original_stop=stopped,patch_failed=bad,export=out,deposition=deposit,
                                 storage_change=change,throughput=scale,compensated=corrected)
    return raw
