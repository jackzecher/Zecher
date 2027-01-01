"""T3 temporal controls, event location and independent balances."""
from math import fsum
from pathlib import Path
import argparse, json, sys, time
import numpy as np
from pond import Tree, Failed

GRADE = Path(__file__).resolve().parents[1]/'grade'
sys.path.insert(0,str(GRADE))
from grade import panel


def budget(t,old,trial,dt,feedback):
    """Independent, scalar, topological replay from the committed arrays."""
    nxt = trial.state
    w = [float(u*dt) for u in t.local]
    load = [float(u*dt) for u in t.add]
    def surface(z):
        out = []
        for i in range(t.n):
            peak = t.sea
            while i<t.n:
                peak = max(peak,z[i])
                i = t.r[i]
            out.append(peak)
        return out+[t.sea]
    e0 = surface(old.z)
    e = surface(nxt.z)
    residual = [0.,0.,0.,0.]
    for i,j in enumerate(t.r):
        A = t.A[i]
        dz = nxt.z[i]-old.z[i]
        q = trial.flow[i]
        solid = trial.solid[i]
        dv = A*((e[i]-nxt.z[i])-(e0[i]-old.z[i]))
        err = [abs(w[i]-q*dt-dv),abs(load[i]-solid-A*dz),
               abs(nxt.s[i]-max(0.,old.s[i]+dz))]
        cost = max(dz,-old.s[i])/t.Ks[i]+min(dz+old.s[i],0.)/t.Kr[i]
        p = q**t.m*(-np.expm1(-q/t.qc[i]))/t.L[i]
        work = cost + dt*p*(e[i]-e[j]) - solid/(t.Kt*q)
        err.append(abs(work)/(1./max(t.Ks[i],t.Kr[i])+dt*p+t.A[i]/(t.Kt*q)))
        residual = [max(u,v) for u,v in zip(residual,err)]
        if j<t.n:
            w[j] += q*dt
            load[j] += solid
        if e[i]<e[j] or q<=0 or solid< -1.e-7 or nxt.s[i]<0:
            raise Failed(('infeasible state',i,j))
        if feedback and err[0]>1.e-7+5.e-12*abs(w[i]):
            raise Failed(('local water',i,err[0]))
        if err[1]>1.e-7+5.e-12*abs(load[i]) or max(err[2:])>1.e-10:
            raise Failed(('local grains, cover, work',i,err[1:]))
    return residual


def locate(t,state,dt,candidate,feedback):
    """Return first endpoint onset bracket. Do not mutate either state."""
    dry = t.gap(state.z)>0.
    def reaches(a):
        return np.flatnonzero(dry & (t.gap(a.state.z)<=0.))
    ids = reaches(candidate)
    if not len(ids):
        return dt,candidate,None
    lo,hi = 0.,dt
    for _ in range(36):
        mid = (lo+hi)*.5
        test = t.propose(state,mid,feedback)
        if len(reaches(test)):
            hi,candidate = mid,test
        else:
            lo = mid
    return hi,candidate,dict(edge=int(reaches(candidate)[0]),width=hi-lo)


def advance(t,parts,policy):
    feedback = policy!='free'
    state = t.start
    maxerr = [0.]*4
    used = 0
    events = []
    out_s,out_w = [],[]
    peak = 0
    lowest = 1.
    for k in range(parts):
        elapsed = k*t.duration/parts
        end = (k+1)*t.duration/parts
        trials = 0
        while elapsed<end:
            trials += 1
            if trials>4*t.n+4:
                raise Failed(('chatter',elapsed))
            dt = end-elapsed
            a = t.propose(state,dt,feedback)
            if policy!='fixed':
                dt,a,event = locate(t,state,dt,a,feedback)
                if event is not None:
                    event.update(year=elapsed+dt)
                    events.append(event)
            if elapsed+dt<=elapsed:
                raise Failed(('lost clock resolution',elapsed))
            err = budget(t,state,a,dt,feedback)
            maxerr = [max(u,v) for u,v in zip(maxerr,err)]
            used += 1
            peak = max(peak,a.steps)
            lowest = min(lowest,float(np.min(a.flow/t.q0)))
            out_s.append(float(a.solid[t.out].sum()))
            out_w.append(float(a.flow[t.out].sum())*dt)
            state = a.state
            elapsed = min(end,elapsed+dt)
    dv = t.inventory(state.z)-t.inventory(t.start.z)
    rock = t.A*(state.z-t.start.z)
    source = fsum(t.add)*t.duration
    water = fsum(t.local)*t.duration
    net_s = fsum([*rock,*out_s,-source])
    net_w = fsum([*dv,*out_w,-water])
    if abs(net_s)>1.e-7+5.e-12*(source+fsum(map(abs,rock))):
        raise Failed(('whole solid',net_s))
    if feedback and abs(net_w)>1.e-7+5.e-12*water:
        raise Failed(('whole water',net_w))
    b = np.append(state.z,t.sea)
    adverse = (state.z<b[t.r]-.08)&~t.out
    return dict(events=events,accepted=used,peak_newton=peak,min_flow_ratio=lowest,
                terminal_m=state.z.tolist(),cover_m=state.s.tolist(),
                water_store_m3=float(dv.sum()),source_m3=source,export_m3=fsum(out_s),
                runoff_m3=water,outflow_m3=fsum(out_w),solid_error_m3=net_s,
                water_error_m3=net_w,local_max=maxerr,warning_links=int(adverse.sum()),
                warning=float(t.q0[adverse].sum()/t.q0[~t.out].sum()))


def evaluate(maximum):
    benchmark = json.loads((GRADE/'evidence/continuous.json').read_text())
    known = {r['name']:r for r in benchmark['results']}
    for tree in panel():
        t = Tree(tree)
        for policy in ('fixed','event','free'):
            for k in range(maximum.bit_length()):
                parts = 2**k
                row = dict(name=t.name,parts=parts,policy=policy)
                try:
                    result = advance(t,parts,policy)
                    row.update(result)
                    if policy!='fixed':
                        first = result['events'][0]
                        assert first['edge']==known[t.name]['barrier']
                        row['event_error_yr'] = first['year']-known[t.name]['event_year']
                except (ArithmeticError,AssertionError,IndexError,ValueError) as e:
                    row['failure'] = repr(e)
                print(json.dumps(row,separators=(',',':'),allow_nan=False),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--maximum',type=int,default=256)
    args = parser.parse_args()
    evaluate(args.maximum)
