"""C2. Implicit, conservative face flux with finite mobile sediment.
Use reciprocal dual mesh arrays from the G13 shoreline transfer call.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from time import perf_counter


def graph(c, dt, footprint):
    a, p, j, w, L, b, m = (c[k] for k in 'area p nb fw L sed mob'.split())
    if not (np.isfinite(dt) and dt>0 and np.all(a>0) and np.all(b>=0)
            and np.all(w>=0) and np.all(L>0) and np.all(m>=0)):
        raise ValueError('physical parameters')
    i = np.repeat(np.arange(len(a),dtype=np.int32), np.diff(p))
    if footprint == 'original':
        core = (m>.03)&(m*dt>.05*a)&(b>1.e-4)
        inside = core.copy()
        inside[j[core[i]]] = True
        take = inside[i]&inside[j]
    elif footprint == 'full':
        take = True
    else:
        raise ValueError(footprint)
    keep = (i<j)&take&((m[i]>0)|(m[j]>0))&(w>0)
    i,j = i[keep],j[keep]
    nodes = np.union1d(i,j)
    loc = np.empty(len(a),dtype=np.int32)
    loc[nodes] = np.arange(len(nodes))
    return nodes, loc[i], loc[j], dt*(w[keep]/L[keep])


def solve(c, dt=25000., footprint='original', limit=100, linear=None, support=None):
    tic = perf_counter()
    idx,i,j,g = graph(c,dt,footprint) if support is None else support
    n = len(idx)
    old, area, m, bed, pot = [np.asarray(c[k][idx],dtype=float) for k in 'sed area mob bed pot'.split()]
    # Compute each opening difference once. Retain that precision through Newton.
    dh = (bed[i]-bed[j])+(pot[i]-pot[j])
    def sums(u,v):
        return np.bincount(i,u,minlength=n)+np.bincount(j,v,minlength=n)
    d = np.arange(n,dtype=np.int32)
    rows = np.concatenate((d,i,j))
    cols = np.concatenate((d,j,i))
    def evaluate(s, with_matrix=False):
        e = s-old
        h = dh + (e[i]-e[j])
        k = m*np.minimum(1.,s/.5)
        w = g*np.where(h>0,k[i],np.where(h<0,k[j],(k[i]+k[j])*.5))
        flux = h*w
        residual = area*e+sums(flux,-flux)
        if not with_matrix:
            return residual
        deriv = np.where(s<.5,2.*m,0.)
        a = w + g*np.maximum(0.,h)*deriv[i]
        b = w - g*np.minimum(0.,h)*deriv[j]
        if linear is not None:
            return residual, linear(i,j,a,b,area,-residual)
        values = np.concatenate((area+sums(a,b),-b,-a))
        return residual, coo_matrix((values,(rows,cols)),shape=(n,n)).tocsc()
    x = old.copy()
    backs = 0
    peak = lambda r: float(np.max(abs(r)/area,initial=0.))
    for step in range(limit+1):
        f = evaluate(x)
        scale = np.sum(area*abs(x-old))
        if peak(f)<2.e-9 and abs(np.sum(area*(x-old)))<max(5.e-7,5.e-12*scale):
            break
        if step==limit or not np.all(np.isfinite(f)):
            raise ArithmeticError(('Newton',step,peak(f)))
        f, J = evaluate(x,True)
        dx = J if linear is not None else spsolve(J,-f,permc_spec='MMD_AT_PLUS_A',use_umfpack=False)
        price = np.sum(abs(f))
        for cut in range(40):
            alpha = 2.**(-cut)
            trial = np.maximum(0., x+alpha*dx)
            if np.sum(abs(evaluate(trial))) <= price*(1.-1.e-4*alpha):
                x = trial
                backs += cut
                break
        else:
            raise ArithmeticError(('search',step,peak(f),price))
    # Independent balance using the actual new surface. Scatter instead of
    # sums(), and use both one-sided fluxes. Center H for the energy identity.
    s = np.array(c['sed'],float)
    z = np.array(c['bed'],float)
    s[idx] = x
    z[idx] += x-old
    A = c['area']
    delta = s-c['sed']
    H = z+c['pot']
    u,v = idx[i],idx[j]
    t = H[u]-H[v]
    r = c['mob']*np.clip(2*s,0.,1.)
    q = g*(r[u]*np.maximum(0.,t)-r[v]*np.maximum(0.,-t))
    balance = A*delta
    np.add.at(balance,u,q)
    np.add.at(balance,v,-q)
    total = float(abs(np.sum(A*delta)))
    rock = float(np.max(abs((z-s)-(c['bed']-c['sed']))))
    error = float(np.max(abs(balance)/A))
    dissip = float(2*np.dot(q,t)+np.dot(A,delta*delta))
    drop = float(-np.dot(A*delta,2*H-delta))
    energy_err = abs(drop-dissip)
    checked = dict(steps=step,backtracks=backs,active=n,edges=len(i),
                   seconds=perf_counter()-tic,rock_err_m=rock,balance_m3=total,
                   absolute_volume_m3=float(scale),residual_m=error,
                   min_s_m=float(s.min()),dissip_m4=dissip,energy_err_m4=energy_err,
                   max_change_m=float(np.max(abs(delta))),exchange_m3=float(np.sum(abs(q))))
    if not (np.isfinite([*checked.values()]).all() and np.isfinite(s).all()
            and np.isfinite(z).all() and error<1.e-8 and rock<1.e-8 and s.min()>=0.
            and total<max(1.e-6,scale*1.e-11)
            and energy_err<max(1.e-5,1.e-9*dissip)
            and drop>=-1.e-5):
        raise ArithmeticError(checked)
    return z,s,checked


if __name__=='__main__':
    from pathlib import Path
    import argparse, json
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('inputs',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--mode',nargs='+',default=['original','full'])
    args=cli.parse_args()
    out={}
    for mode in args.mode:
        for step in (9,50,73):
            ref=None
            for k in range(4):
                with np.load(args.inputs/f'a{k}-{step}.npz') as file:
                    case=dict(file)
                if k==0:base=case
                else:case={**base,**case}
                try:
                    z,s,report=solve(case,footprint=mode)
                    if k==0:ref=z
                    if ref is not None:
                        change=abs(z-ref)
                        report.update(peak_m=float(change.max()),node=int(change.argmax()))
                    report.update(vs_history_m=float(abs(z-case['result']).max()))
                except ArithmeticError as err:
                    report=dict(failure=str(err))
                out[f'{mode}-{step}-{k}']=report
                args.output.write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
                print(mode,step,k,report.get('steps'),report.get('peak_m'),report.get('seconds'),report.get('failure',''),flush=True)
