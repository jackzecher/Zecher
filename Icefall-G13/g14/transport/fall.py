"""Instrument an unchanged replay to detect transfers across dry receiving faces."""
from pathlib import Path
import argparse
import ctypes as ct
import json
import shutil
import time
import numpy as np
import model
from model import Model,REAL,G,S,C,F
from patches import DEFAULT,HERE,SEEDS,digest
from controls import emit,grid,load
from condition import variant,sha
from field import inputs,designs,integrate
from report import table,read

METRICS=('count','total','total_s','total_g','crossed','water','fine','coarse','height5',
         'fast','potential','distance','max_fall','max_gap')
FIELDS=[name+'_'+k for name in ('pair','block','source') for k in METRICS]
FIELDS+=['speed2','at_volume','at_ke','above','max_volume','max_momentum','max_kinetic']


def instrument():
    files,build=variant(False)
    if build not in (HERE/'CONDITION.md').read_text():
        raise ValueError('conditioned solver signature')
    def attach(name,tag,hook,after=True):
        b=files[name].decode()
        if b.count(tag)!=1:
            raise ValueError('ambiguous callback '+tag)
        fragment=tag+'\n'+hook if after else hook+'\n'+tag
        files[name]=b.replace(tag,fragment).encode()
    attach('stores.hpp','struct Cell {',(HERE/'fall.inc').read_text(),False)
    attach('stores.hpp','book.peak(MaximumSpeed,speed2);',
           '        observed.speed(speed2,p[V],m,ke);')
    attach('exchange.hpp','const int offset=reverse?ReturnV:SendV;',
           '    Real part_s=x*d[Sand],part_g=x*d[Granule];')
    attach('exchange.hpp','d.refresh(book);a.refresh(book);','''
    observed.watch(0,a.b,a.level,reverse?face.a:face.c,reverse?face.b:face.d,
                   face.L,q,part_s,part_g);''')
    attach('block.hpp','''            book.peak(MaxLocalRatio,app[i].out/app[i].water);
        }''','''
        for(auto& f:links){
            const auto& e=faces[f.k];
            auto& d=app[f.q>0.?e.i:e.j];
            auto& r=cells[f.q>0.?e.j:e.i];
            Real q=abs(f.q);
            observed.watch(1,r.b,r.level,f.q>0.?e.c:e.a,f.q>0.?e.d:e.b,e.L,
                           q,q*d.fraction[0],q*d.fraction[1]);
        }''')
    attach('supply.hpp','        r.refresh(book);','''
        for(auto& row:gates)if(row.f.q){
            const auto& e=row.face;
            observed.watch(2,r.b,r.level,e.a,e.b,e.L,v*row.f.q/q,0.,0.);
        }''')
    signature=sha(''.join(sha(files[k]) for k in model.FILES).encode())
    return files,signature


class Monitor(Model):
    def __init__(self,base):
        folder=base/'code'
        folder.mkdir(parents=True,exist_ok=True)
        files,self.signature=instrument()
        for name,data in files.items():
            (folder/name).write_bytes(data)
        original=(model.HERE,model.BUILD)
        try:
            model.HERE,model.BUILD=folder,self.signature
            super().__init__(base)
        finally:
            model.HERE,model.BUILD=original
        self.lib.trace_start.argtypes=[ct.c_double,ct.c_double]
        self.lib.trace_start.restype=None
        self.lib.trace_copy.argtypes=[ct.c_int,ct.c_void_p]
        self.lib.trace_copy.restype=ct.c_int
        self.traces=[]

    def interval(self,m,init,duration,dt,**kwargs):
        ceiling=max(m.x[:,2].max(),kwargs.get('cap',0.))
        floor=(m.x[:,2]-m.x[:,3]).min()
        reference=np.sqrt(2.*G*(ceiling-floor))
        self.lib.trace_start(reference,dt)
        out=super().interval(m,init,duration,dt,**kwargs)
        values=np.zeros(len(FIELDS),REAL)
        if self.lib.trace_copy(len(values),values.ctypes.data):
            raise ValueError('trace signature')
        r=dict(reference=reference,**dict(zip(FIELDS,values)))
        r['gravity']=out.book['PairGravity']
        r['slack']=out.book['ArriveSlack']
        r['gravity_margin']=r['gravity']-r['pair_potential']-r['block_potential']
        r['slack_margin']=r['slack']-r['source_potential']
        inside=out.edge[m.conn[:,1]>=0,:6].reshape(-1,2,3).sum((0,1))
        direct=out.edge[m.bc==3,F.ReturnV].sum()
        totals=[r['pair_'+k]+r['block_'+k] for k in ['total','total_s','total_g']]
        defects=np.r_[np.array(totals)-inside,r['source_total']-direct]
        r['water_residual'],r['sand_residual'],r['granules_residual'],r['direct_residual']=defects
        np.testing.assert_allclose(inside,totals,rtol=1.e-12,atol=1.e-16)
        np.testing.assert_allclose(direct,r['source_total'],rtol=1.e-12,atol=1.e-16)
        np.testing.assert_allclose(np.sqrt(r['speed2']),out.book['MaximumSpeed'],rtol=1.e-12)
        self.traces.append(r)
        return out


def control(app):
    out=[]
    for angle in (0.,.7):
        m=grid(1,1,width=1.,breadth=1.,angle=angle,
               height=lambda x,y:1.-((x<0.)&(y>0.)))
        # Both diagonal endpoints at 1 m, opposite receiving corner at 0.
        init=app.at_rest(m,1.2,np.array([True,False]))
        load(init,concentration=(.001,.002))
        result=app.interval(m,init,.025,.025,rough=0.,efficiency=0.,fall=0.)
        r=app.traces[-1]
        depth=result.col[1,C.Depth]
        v=result.state[1,S.V]
        np.testing.assert_allclose([r['pair_total'],r['pair_water'],r['pair_fine'],r['pair_coarse'],
                                   r['pair_potential'],r['pair_distance']],
                                   [v,v,.001*v,.002*v,v*(1.-depth),v*(1.-depth)/np.sqrt(2.)],
                                   rtol=1.e-12)
        if r['gravity_margin']<0. or r['pair_fast']!=v:
            raise ValueError('manufactured pair fall')
        out.append(dict(angle=angle,wet=v,depth=depth,**r))
        level=app.at_rest(m,1.2)
        app.interval(m,level,.025,.025,rough=0.,efficiency=0.)
        if app.traces[-1]['pair_water']+app.traces[-1]['block_water']!=0.:
            raise ArithmeticError('motion at rest')
    np.testing.assert_allclose(out[0]['wet'],out[1]['wet'],rtol=1.e-12)
    return out


def run(work,evidence):
    start=time.perf_counter()
    base=work/'fall'
    source=work/'conditioned'
    app=Monitor(base)
    cases=inputs(source)
    opts=designs(cases)
    controls=read(source/'controls.json')
    for item in cases.values():
        for seed in SEEDS:
            name=f"{seed}-{item['label']}-{item['radius']}.npz"
            if not (base/name).exists():
                shutil.copyfile(source/name,base/name)
    report=dict(observer=app.signature,control=control(app),records=[])
    rows=[]
    for spec in opts:
        if spec['variant'] not in ('primary','native','refined','clock'):
            continue
        key=spec['key']
        record=read(source/(key+'.json'))
        result=dict(key=key,status=record['status'])
        if result['status']=='integrated' and time.perf_counter()-start>2000.:
            result['status']='resource limit'
        if result['status']=='integrated':
            item=cases[spec['seed'],spec['label'],spec['radius']]
            app.traces=[]
            try:
                product=integrate(app,base,item,spec,controls['floor'])
                result['expected']=record['snapshots']
                result['observed']=product['snapshots']
                if result['expected']!=result['observed']:
                    result['status']='different snapshot'
                else:
                    for observation,row in zip(product['observations'],app.traces,strict=True):
                        rows.append(dict(key=key,start=observation['from_s'],end=observation['at'],**row))
            except (ArithmeticError,ValueError,AssertionError) as exc:
                result.update(status='failed',reason=str(exc))
        report['records'].append(result)
        emit(base/'fall.json',report)
        table(base/'fall.csv.gz',rows,False)
        print(key,result['status'],round(time.perf_counter()-start,2),flush=True)
    for name in ['fall.json','fall.csv.gz']:
        shutil.copyfile(base/name,evidence/name)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=DEFAULT)
    parser.add_argument('--evidence',type=Path,default=HERE/'evidence')
    opt=parser.parse_args()
    run(opt.work,opt.evidence)
