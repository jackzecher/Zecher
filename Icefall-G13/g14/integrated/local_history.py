"""I7 development only. Drive the existing I6 history with the checked local selector."""
import argparse,ctypes as ct,shutil
from pathlib import Path
import numpy as np
import trial,grow,coastal,sheetbuild
from sheetbuild import ptr,invoke
from audit import SEEDS,digest,write
from work_probe import read

HERE=Path(__file__).resolve().parent
LIMIT=256
CODE=('local_history.py','local_law.py','pivot.py','work_probe.py','sheetbuild.py','trial.py','grow.py')
FILES=('probe.cpp','probe.so','probe.json','controls.json','boundary.json','forks.json')

def verify(w):
    receipt=read(w/'local.json')
    if receipt['prior']!=sheetbuild.identify(w):raise ValueError('I6 receipt')
    for key,root,names in [('code',HERE,CODE),('checked',w/'law',FILES)]:
        assert receipt[key]=={p:digest(root/p) for p in names}
    return receipt

def prepare(w,b,out,forks):
    src=sheetbuild.identify(w)
    stamp=read(b/'probe.json')
    assert stamp['local_law']==digest(HERE/'local_law.py')
    assert stamp['original']==digest(w/'c7/sheets.cpp')
    assert stamp['source']==digest(b/'probe.cpp') and stamp['binary']==digest(b/'probe.so')
    assert stamp['python']==digest(HERE/'work_probe.py') and stamp['pivot']==digest(HERE/'pivot.py')
    assert read(b/'controls.json')['build']==stamp
    assert read(b/'boundary.json')['probe']==stamp
    tests=read(forks)
    assert tests['code']==digest(HERE/'test_forks.py') and tests['build']==stamp
    assert tests['tests']['candidate']['tested']==tests['tests']['candidate']['passed']==96
    out.mkdir(parents=True,exist_ok=False)
    for name in ('c7','build'):shutil.copytree(w/name,out/name)
    for name in ('contact','treatment','receipt','sheets'):
        shutil.copyfile(w/(name+'.json'),out/(name+'.json'))
    law=out/'law'
    law.mkdir()
    for name in FILES:shutil.copyfile(forks if name=='forks.json' else b/name,law/name)
    write(out/'local.json',dict(model='I7',prior=src,limit=LIMIT,
        code={p:digest(HERE/p) for p in CODE},checked={p:digest(law/p) for p in FILES}))
    verify(out)

def compare(cut,k,pre,unit,sed,kr,ks,profile):
    # Exclude prescribed ice, pond and ocean vertices. The sampled cut
    # is before any subsequent bank-spreading transfer.
    phase,top,material,cover,fraction,edges,factors,rotten=profile
    active=np.flatnonzero((unit!=-9)&(cut>0.))
    depth=cut[active]
    soft=np.minimum(sed[active],depth)
    hard=depth-soft
    cost=soft/ks[active]+hard/kr[active]
    selection=np.where(hard>0.,top[active],-2)
    rock=np.flatnonzero((hard>0.)&(top[active]>=0))
    loc=active[rock]
    bottom=phase[loc]-hard[rock]
    end=np.searchsorted(edges,bottom,side='left')-1
    if (end<0).any() or (end>top[loc]).any():raise ArithmeticError('bounds')
    selection[rock]=end
    # Intersect the physical depth with every layer it actually visited.
    crossing=np.flatnonzero(end!=top[loc])
    for j in crossing:
        i=loc[j]
        r=rock[j]
        section=slice(end[j],top[i]+1)
        overlap=np.minimum(phase[i],edges[1:][section])-np.maximum(bottom[j],edges[:-1][section])
        strength=material[i]*factors[section]
        effective=strength+fraction[i]*np.maximum(0.,rotten-strength)
        cost[r]=soft[r]/ks[i]+np.sum(overlap/(kr[i]*effective/effective[-1]))
    delta=np.abs((depth-pre[active])-cost*k[active])
    if not np.isfinite(delta).all():raise ArithmeticError('work')
    at=int(np.argmax(delta)) if len(delta) else None
    return dict(positive=len(active),rock=len(rock),crossing=len(crossing),
            wrong=int(np.count_nonzero(unit[active]!=selection)),
            over=int(np.count_nonzero(delta>1.e-8)),peak_m=float(delta.max(initial=0.)),
            worst=int(active[at]) if at is not None else None)

class Checked:
    def __init__(self,dll):
        self.lib=dll

    def call(self,args,profile):
        n=args[0]
        old=trial.array(args[19],n).copy()
        cut,k,pre=[np.zeros(n) for _ in range(3)]
        unit=np.full(n,-9,dtype='i4')
        changes=np.zeros(LIMIT,dtype='i4')
        labels=np.zeros(LIMIT,dtype='u8')
        def fn(*a):
            return self.lib.sheet_fluvial(*a,LIMIT,-1,ptr(cut),ptr(k),ptr(pre),
                    ptr(unit),ptr(changes),labels.ctypes.data_as(ct.c_void_p))
        code,work=invoke(fn,args,*profile)
        if code>=LIMIT or changes[code]:raise ArithmeticError('unsettled')
        audit=compare(cut,k,pre,unit,old,trial.array(args[9],n),trial.array(args[10],n),profile)
        audit.update(passes=code+1,first_changes=int(changes[0]),final_label=f'{labels[code]:016x}',
            budget=LIMIT,after_ten=code>=10,over_original_budget=code>=12)
        if abs(audit['peak_m']-work['peak_defect_m'])>1.e-9 or audit['over']!=work['defects_over_1e8th_m']:
            raise ArithmeticError(('work audits disagree',audit,work))
        return code,work,audit

class River(coastal.Observer):
    mode='hydraulic'
    mobile=True
    operator=None
    def fluvial13(self,*args):
        m=self.model
        columns=m.g['_sheet']
        frac=1.-np.exp(-m.f['rot']/4.)
        profile=(*columns,frac,*m.geo.strata,m.par['Krot'])
        val,report,check=self.operator.call(args,profile)
        self.row.update(sheets=report,work_check=check)
        return val

def run(w,s):
    if s not in SEEDS:raise ValueError('development only')
    verify(w)
    River.operator=Checked(ct.CDLL(str(w.resolve()/'law/probe.so')))
    trial.Recorder=River
    grow.grow(w,s,'primary',model='I7',observer=trial.attach)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    modes=parser.add_subparsers(required=True,dest='mode')
    build=modes.add_parser('prepare')
    for name in ('w','b','out','forks'):build.add_argument(name,type=Path)
    launch=modes.add_parser('run')
    launch.add_argument('w',type=Path)
    launch.add_argument('s',type=int,choices=SEEDS)
    a=vars(parser.parse_args())
    {'prepare':prepare,'run':run}[a.pop('mode')](**a)
