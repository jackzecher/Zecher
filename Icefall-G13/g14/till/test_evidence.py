"""Negative controls for deterministic verification. No simulation or file writes."""
import argparse
import contextlib
import io
import json
from pathlib import Path

from stage_till import HERE
import verify
import verify_inventory


def reject(name,dataset,path,verify_action):
    obj=dataset
    for key in path[:-1]:
        obj=obj[key]
    key=path[-1]
    old=obj[key]
    if isinstance(old,bool):
        obj[key]=not old
    elif isinstance(old,str):
        obj[key]='bad_'+old
    else:
        obj[key]=old+1.
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            verify_action()
    except AssertionError:
        print('rejected',name)
        return
    finally:
        obj[key]=old
    raise AssertionError('Evidence alteration missed for '+name)


def check(root):
    series,controls,data=(json.loads((root/(k+'.json')).read_text())
                          for k in ('series','controls','inventory'))
    verify.check_runs(series)
    verify.check_controls(controls)
    verify_inventory.verify(data,series)
    stock='321492-5-500-stock-f50-d1-native-primary.json'
    moving=stock.replace('stock','moving')
    other=moving.replace('321492','281115')
    for label,fields in (
            ('historical state',['runs',stock,'runs',0,'hash']),
            ('comparison order',['runs',moving,'comparisons',0,'calls',1]),
            ('elapsed time',['runs',other,'runs',2,'ice_clock']),
            ('release checksum',['runs',stock,'checkpoint']),
            ('source checksum',['code','stores.py']),
            ('unsupported acceptance',['checks','G03'])):
        reject(label,series,fields,lambda:verify.check_runs(series))
    for desc,fields in (
            ('raw control count',['flux-stock.json','failed_controls']),
            ('manufactured slope',['pressure.json','pressure_velocity_mpy']),
            ('unresolved material',['subgrid-1-500.json','cases',0,'fields','inside','unsupported_m3'])):
        reject(desc,controls,fields,lambda:verify.check_controls(controls))
    test=[
        ('reservoir pulse','subdivide-321492-native.json',['controls',1,'pulse']),
        ('substep input','subdivide-281115-native.json',
              ['runs',3,'fields','duration','totals','input']),
        ('slide contact','ledger-321492-stock.json',['impact_m3']),
        ('inherited material','ledger-281115-moving.json',['origin','initial_m3',0]),
        ('wedge work','basal-321492-stock-primary.json',['at_toe','implied_work_deficit_m4']),
        ('change of ice input','phase-321492-moving-primary.json',['rows','first','bed_at_ice']),
        ('load ledger','response-321492-moving-stable.json',
              ['results',0,'nodes',0,'accounts_m3','in_D']),
        ('energy source','response-281115-stock-stable.json',
              ['results',0,'checks','initial_energy']),
        ('small energy alteration','response-321492-moving-stable.json',
              ['results',5,'checks','repose']),
        ('observer equality','carrier-321492-native.json',['writables_equal']),
        ('face receipt','carrier-281115-native.json',['frames',4,'incoming_m3']),
        ('raster continuity','carrier-321492-native.json',['nodes',0,'discrepancy_m','raster']),
        ('unsent material','passive-281115-native.json',
              ['measurements','speed','unresolved_source_m3']),
        ('unsupported material','passive-321492-native.json',
              ['measurements','first','mapped','unsupported_m3'])
    ]
    for desc,file,path in test:
        reject(desc,data,[file]+path,lambda:verify_inventory.verify(data,series))
    print('Negative controls passed',9+len(test))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=HERE/'evidence')
    check(p.parse_args().evidence)
