"""Observe the first accepted step as well as the nominal observation window."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
import model
from model import B,WORK,EVIDENCE,HERE,signature,table,read,emit,rows
from extended import code,fresh
from shore import reservoir


class First(model.Model):
    def __init__(self,work):
        self.clock=[]
        folder=work/'single'
        folder.mkdir(parents=True,exist_ok=True)
        for name in model.FILES:
            data=code(name)
            if name=='step.cpp':
                mark='d.time=dt>=R(remain)?limit:d.time+dt;'
                data=fresh(data,mark,mark+'\n                break;')
            (folder/name).write_text(data)
        try:
            model.HERE=folder
            super().__init__(work)
        finally:
            model.HERE=HERE

    def run(self,*args,**kwargs):
        r=super().run(*args,**kwargs)
        assert len(r.book)==1 and r.book[0,B.Steps]==1
        self.clock.append(r.book[0,B.Smallest])
        return r


def run(work,evidence):
    app=First(work)
    ref=read(evidence/'shore.json')
    floor=read(evidence/'extended'/'controls.json')['floor']
    full=rows(evidence/'shore-gate.csv.gz')
    result=reservoir(app,floor)
    count=0
    for old,row,dt in zip(full,result,app.clock,strict=True):
        assert row['status']==old['status']=='integrated'
        assert 0.<dt<=row['dt']
        if float(old['steps'])==1.:
            for k,v in row.items():
                if k!='status':
                    np.testing.assert_equal(float(old[k]),float(v))
        else:
            count+=1
        row.update(accepted=dt)
    table(evidence/'shore-first.csv.gz',result)
    emit(evidence/'first.json',dict(original=ref['build'],diagnostic=app.build,shortened=count,
                    source={k:signature(HERE/k) for k in ('BREAK.md','single.py')}))
    print(len(result),'first updates',count,'shortened')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=EVIDENCE)
    p.add_argument('--work',type=Path,default=WORK)
    opts=p.parse_args()
    run(opts.work,opts.evidence)
