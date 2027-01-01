"""T8. Keep the C2 spatial support test while sharing the marine clock."""
import numpy as np
from trace import LINEAR
from turns import cycle,discharge,levels
from wetbed import fields,summary
from finite import graph,solve
from krylov import GMRES


class Grade:
    def __init__(self,x):
        rec = x['rec']
        dry = (x['ocean']==0)&(x['mode']==0)
        self.i, = np.where(dry&dry[rec]&(rec!=np.arange(len(rec))))
        self.j = rec[self.i]
        self.q = x['Q'][self.i]
        self.flow = float(self.q.sum())

    def flag(self,b):
        return b[self.i]<b[self.j]-.08

    def count(self,flag):
        return [int(flag.sum()),float(self.q[flag].sum())]

    def transition(self,left,right):
        a,b = self.flag(left),self.flag(right)
        return dict(before=self.count(a),after=self.count(b),
                    new=self.count(b&~a),repaired=self.count(a&~b))


def stretch(M,bed,sed,mob,pot,fw,parts,gm,footprint='original'):
    """Separate duration from the 25 kyr mask threshold."""
    c = dict(p=M.p,nb=M.nb,L=M.L,area=M.area,fw=fw,
             bed=bed,sed=sed,mob=mob,pot=pot)
    nodes,u,v,g = graph(c,25000.,footprint)
    gm.iterations.clear()
    a,b,d = solve(c,dt=25000./parts,linear=gm,support=(nodes,u,v,g/parts))
    d.pop('seconds')
    d['iterations'] = sum(gm.iterations)
    return a,b,d


def check_transition(r,total):
    for i in (0,1):
        assert abs(r['before'][i]+r['new'][i]-r['repaired'][i]-r['after'][i])<(
            .5 if i==0 else max(1.e-6,total*1.e-11))


def projection(q,sea,form,M,x,bed,sed,expo,parts,gm):
    f = dict(x,sea=sea,expo=expo,oc2=x['ocean'])
    mob,pot,fw = fields(np,form,M,form.PAR,f,bed,sed,'full')
    b,s,info = stretch(M,bed,sed,mob,pot,fw,parts,gm)
    info.update(q.transition(bed,b))
    check_transition(info,q.flow)
    return b,s,info


def advance(form,M,x,b,s,notch,wear,stock,start,n,clock,policy,gm=None,attack=None):
    """Run one step in place. Route all displaced stored water after each spread."""
    if policy not in ('moving','defer','split') or n not in (1,2,4,8,16,32,64,128):
        raise ValueError('unsupported scheme')
    if gm is None:
        gm = GMRES(LINEAR)
    times = levels(form.world.sealevel,start,25000.,n,clock)
    assert times[-1]==x['sea']
    q = Grade(x)
    book = np.zeros(8)
    segments,spreads = [],[]
    before = b.copy()
    old = float(stock.sum())
    dt = 25000./n
    for i,sea in enumerate(times):
        sub = dict(x,river=x['river']/n,sea=sea)
        when = start+(i if clock=='dated' else n-1)*dt
        opening = b.copy()
        mb,stock,r,expo,ocean,ex2 = cycle(form,M,sub,b,s,notch,wear,stock,
                                         when,1,'dated','water',attack,dt)
        book += mb
        entry, = r['records']
        entry.update(q.transition(opening,b))
        check_transition(entry,q.flow)
        entry.update(reflux_m3=0.,parts=0)
        segments.append(entry)
        if i+1==n or policy=='moving':
            count = n if policy=='split' else 1
            for _ in range(count):
                z,soil,info = projection(q,sea,form,M,x,b,s,expo,
                                         1 if policy=='defer' else n,gm)
                b[:],s[:] = z,soil
                info['turn'] = i+1
                spreads.append(info)
            entry['parts'] = count
            stock,release = discharge(form,M,sub,b,stock,dt*count if policy!='defer' else 25000.)
            entry['reflux_m3'] = release
        entry['retained_m3'] = float(stock.sum())
    assert len(spreads)==(1 if policy=='defer' else n)
    def total(k):
        return sum(a[k] for a in segments)
    mass = float(x['river'].sum())
    net = float((b-before)@M.area+book[0]-mass)
    supply = total('water_in_m3')
    passed = total('water_out_m3')+total('reflux_m3')
    stored = float(stock.sum())
    err = old+supply-passed-stored
    tol = max(1.e-4,1.e-10*book[3])
    assert max(abs(net),abs(book[3]-mass-total('wave_m3')),abs(book[7]))<tol
    assert abs(err)<max(1.e-5,1.e-11*(old+supply))
    final = summary(np,form,M,x,b)
    assert final['flow']==q.flow and final['bad']==spreads[-1]['after']
    result = dict(turns=n,clock=clock,policy=policy,input_m3=mass,initial_m3=old,
                  water_in_m3=supply,water_out_m3=passed,stored_m3=stored,water_error_m3=err,
                  book=book.tolist(),rock_m3=total('rock_m3'),wave_m3=total('wave_m3'),
                  export_m3=float(book[0]),net_m3=net,final=final,spreads=spreads,
                  segments=segments,peak_load_m=max(a['peak_load_m'] for a in segments))
    return stock,result,expo,ocean,ex2
