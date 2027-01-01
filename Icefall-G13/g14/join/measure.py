"""Conservative balances and independent physical edge checks."""
import numpy as np
from model import B,N,T,E,REAL


def errors(vertex,tri):
    wind=abs(vertex[:,N.WaterResidual])
    force=np.hypot(vertex[:,N.XResidual],vertex[:,N.YResidual])
    mass=abs(tri[:,T.VolumeResidual])
    impulse=np.hypot(tri[:,T.MomentumResidualX],tri[:,T.MomentumResidualY])
    return dict(vertex=(wind,vertex[:,N.WaterScale]),impulse=(force,vertex[:,N.PScale]),
                physical=(mass,tri[:,T.VolumeScale]),physical_impulse=(impulse,tri[:,T.MomentumScale]))


def audit(r,j,floor=None):
    if floor is None:
        floor={}
    b=r.budgets[j]
    node,tri,edge=r.node[j],r.tri[j],r.edge[j]
    stats={}
    for key,(defect,scale) in errors(node,tri).items():
        stats[key+'_max']=defect.max()
        stats[key+'_sum']=defect.sum()
        stats[key+'_scale']=scale.sum()
        stats[key+'_failed']=(defect>.001*scale+floor.get(key,0.)).sum()
        stats[key+'_active']=(scale>0.).sum()
    old=0. if j==0 else r.budgets[j-1]['Withheld']
    stats['supply']=b['Offered']+old-b['Admitted']-b['Withheld']
    stats['global_water']=b['InitialV']-b['FinalV']+b['Admitted']-b['Exported']
    stats['global_x']=node[:,N.XResidual].sum()
    stats['global_y']=node[:,N.YResidual].sum()
    stats['storage']=b['FinalV']-tri[:,T.Stored].sum()
    stats['integral']=tri[:,T.VolumeResidual].sum()
    stats['geometric_energy']=b['FinalP']+b['FinalK']-b['InitialP']-b['InitialK']-b['EntryWork']+b['ExitWork']
    stats['nodal_energy']=b['FinalLump']+b['FinalK']-b['InitialLump']-b['InitialK']-b['EntryWork']+b['ExitWork']
    stats['energy_in']=abs(b['InitialP'])+b['InitialK']+abs(b['EntryWork'])
    stats['hydraulic_loss']=b['DragLoss']+b['MixLoss']+b['ViscousLoss']+b['JumpLoss']
    stats['transfer_residual']=b['DualWater']-(edge[:,E.Forward]+edge[:,E.Backward]).sum()
    stats['min_volume']=node[:,N.MinVolume].min()
    stats['min_depth']=node[:,N.Depth].min()
    budget=max(b['InitialV']+b['Admitted'],REAL(1.e-12))
    if min(stats['min_depth'],stats['min_volume'])<0.:
        raise ArithmeticError('negative water')
    for name in ['supply','global_water','storage','integral','transfer_residual']:
        if abs(stats[name])>1.e-11+2.e-10*budget:
            raise ArithmeticError('balance discrepancy '+name)
    np.testing.assert_allclose(stats['geometric_energy'],b['EnergyDefect'],atol=1.e-10,rtol=1.e-10)
    return stats


def combined(r,floor=None):
    rows=[audit(r,j,floor) for j in range(len(r.times))]
    data={}
    for k in rows[0]:
        items=[t[k] for t in rows]
        data[k]=max(items) if k.endswith('_max') else min(items) if k.startswith('min_') else sum(items)
    for k in ('Steps','ClosedBefore','ClosedAfter','Broken','Fronts','Transfers','DualWater',
              'AfterVolume','EarlyVolume','CrossStep','PassStep','Offered','Admitted','Exported',
              'EntryWork','ExitWork','PositiveDefect','PowerResidual'):
        data[k]=sum(o[k] for o in r.budgets)
    for k in ('StorageResidual','MaxIterations','PeakDepth','PeakSpeed','MaxFraction',
              'BoundViolation','HighestEntryGap'):
        data[k]=max(o[k] for o in r.budgets)
    for k in ('FinalV','FinalWet','Withheld'):
        data[k]=r.budgets[-1][k]
    data['Smallest']=min((o['Smallest'] for o in r.budgets if o['Steps']),default=0.)
    data['InitialV']=r.budgets[0]['InitialV']
    return data
