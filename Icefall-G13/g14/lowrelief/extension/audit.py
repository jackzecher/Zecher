"""Recalculate matched summaries independently with rational weights from the count records."""
import csv
from fractions import Fraction as F
import json
from pathlib import Path

import contrast as q

QUOTED={(281115,'triple'):64.1,(281115,'triple05'):59.8,(281115,'triple02'):43.8,
        (321492,'triple'):29.9,(321492,'triple05'):30.8,(321492,'triple02'):28.1}


def independent(native,plane):
    """(sample size, histogram or summed RMS in micrometres) per observed setting."""
    if plane:
        return {k+b:(v[0],(round(v[1]*1_000_000),)) for k,item in native.items()
                for b,v in item['plane'].items()}
    return {k:(sum(v['n']),tuple(v['n'])) for k,v in native.items()}


def weights(observed,minimum):
    pools={name:sum(v[0] for v in obs.values()) for name,obs in observed.items()}
    common={}
    for x in sorted(next(iter(observed.values()))):
        if all(x in table and table[x][0]>=minimum for table in observed.values()):
            common[x]=min(F(table[x][0],pools[name]) for name,table in observed.items())
    return common,pools


def compare(value,target):
    q.s.verify(abs(float(value)-float(target))<=5.001e-9,f'{value} differs from {float(target)}')


def distance(a,b):
    return sum(abs(x-y) for x,y in zip(a,b,strict=True))/2


def expect(inputs,source,seed,plane,minimum):
    reports={field:independent(raw,plane) for field,raw in inputs.items()}
    coeff,pools=weights(reports,minimum)
    mass=sum(coeff.values(),F())
    q.s.verify(mass>0,'original trial should have support')
    dimension=1 if plane else 7
    rates={field:{k:[F(x,data[k][0]) for x in data[k][1]] for k in coeff}
           for field,data in reports.items()}
    mix={field:[sum(coeff[k]*local[k][j] for k in coeff)/mass for j in range(dimension)]
         for field,local in rates.items()}
    for arm,table in reports.items():
        summary=dict(pool=pools[arm],strata=len(coeff),cells=sum(table[k][0] for k in coeff),
                     overlap=mass)
        if plane:
            summary['mean_rms_m']=mix[arm][0]/1_000_000
        else:
            summary.update(zip(q.c.BANDS,mix[arm]))
            summary.update(gentle=sum(mix[arm][:4]),ramps=sum(mix[arm][2:5]))
            if arm!=source:
                summary['tv']=distance(mix[arm],mix[source])
                summary['mean_tv']=sum(coeff[k]*distance(rates[arm][k],rates[source][k])
                                       for k in coeff)/mass
                q.s.verify(summary['mean_tv']>=summary['tv'],'cancellation inequality')
        yield (seed,source,minimum,arm),summary


def audit(raw,results):
    def read(path):
        return json.loads((raw/path).read_bytes())

    checks=0
    for plane in (False,True):
        with (results/('plane.csv' if plane else 'slopes.csv')).open() as f:
            records=list(csv.DictReader(f))
        found={(int(row['seed']),row['reference'],int(row['minimum']),row['field']):row
               for row in records}
        q.s.verify(len(found)==len(records),'duplicate estimate')
        for seed in q.s.SEEDS:
            histories={}
            for role in q.ALL:
                path=('L1d/' if role in q.ARMS else 'L1/')+role+f'-{seed}.json'
                model=read(path)
                histories[role]=model['native']
                if (seed,role) in QUOTED:
                    gentle=sum(model['dry']['counts'][:4])*60**2/1_000_000
                    q.s.verify(round(gentle,1)==QUOTED[seed,role],'published gentle area')
            for name in q.islands.AREAS:
                obs=read('L1c/'+name.replace(' ','')+'.json')
                data={name:obs['native'],**histories}
                for minimum in (1,50):
                    for key,stats in expect(data,name,seed,plane,minimum):
                        row=found.pop(key)
                        for metric,value in stats.items():
                            compare(row[metric],value)
                        checks+=1
        q.s.verify(not found,'unaccounted row')
    print(checks,'estimates matched exact-weight computations, six dry areas matched the source.')


if __name__=='__main__':
    p=q.ArgumentParser(description=__doc__)
    p.add_argument('raw',type=Path)
    p.add_argument('results',type=Path)
    a=p.parse_args()
    audit(a.raw,a.results)
