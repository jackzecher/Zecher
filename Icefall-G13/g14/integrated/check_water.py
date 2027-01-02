"""A separate water-balance calculation. No simulation library or calls to hydro()."""
import argparse
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from audit import at_stage, equations, write, SEEDS, YEAR

def supply(x,level):
    """Survey reuses current ice for the previous ice. There is no draw on ice in this year."""
    sea=x['l_ocean']!=0
    area=x['area']
    land_area=area*(~sea)
    cold=max(0.,-level/125.)
    ice=x['l_H']>5
    rain=map_coordinates(x['R'],x['xy'][:,::-1].T/240-.5,order=1,mode='nearest')*(1-.2*cold)
    soil=x['f_sed']
    store=x['f_gw']
    emax=np.maximum(.07,.61-.00022*np.maximum(0.,x['f_bed']-level)-.24*cold)
    vegetated=soil/(soil+.25)
    evap=emax*rain/np.sqrt(rain**2+emax**2)*(.45+.55*vegetated)*np.where(ice,.12,1.)
    net=np.maximum(0.,rain-evap)
    recharge=net*(.18+.65*vegetated)/(1+.4*net)
    tau=.06+np.minimum(2.5,.35*soil)
    steady=recharge*tau
    final=np.clip(steady+(store-steady)*np.exp(-1/tau),0,.04+.24*soil)
    fast=net-recharge
    release=np.maximum(0.,recharge+store-final)
    total=(release+fast)*(~sea)
    mismatch=(total-x['l_run'])*area
    delta=final-store
    terms=np.zeros(9)
    terms[:4]=[np.dot(v,land_area) for v in (rain,evap,total,delta)]
    terms[6]=np.dot(fast,land_area)
    terms[7]=np.dot(area[sea],store[sea])
    terms[8]=terms[0]-terms[1]-terms[2]-terms[3]
    # Numerical checks on this one-year survey. All opening dates and stores are separate.
    worst=float(abs(mismatch).max(initial=0.))
    if worst>1.e-5 or abs(terms[8])>1.e-10*max(1.,terms[0]):
        raise ArithmeticError(('weather/soil mismatch',worst,terms[8]))
    return dict(annual_book_m3=terms,worst_cell_m3=worst,annual_run_m3=np.dot(x['l_run'],area),
                positive_sources=np.sum(total>0))

def bed_rises(x,q,rec,mode,sea,*,closing):
    z=x['f_bed']
    channel=(~sea)&(q>=.03*YEAR)
    reach=channel&~sea[rec]
    rise=z[rec]-z
    flagged=reach&(rise>.08)
    p=(mode==2)|(mode[rec]==2)
    ice=(mode==1)|(mode[rec]==1)
    i=np.flatnonzero(flagged)
    def report(j):
        k=rec[j]
        info=dict(link=[j,k],xy_m=x['xy'][[j,k]],flow_m3s=q[j]/YEAR,rise_m=rise[j],modes=mode[[j,k]])
        if closing:
            info.update(spill_depth_m=np.where(mode[[j,k]]==1,0.,
                np.maximum(0.,x['l_w'][[j,k]]-z[[j,k]])),ice_m=x['l_H'][[j,k]])
        return info
    return dict(channel_nodes=channel.sum(),in_pond=(channel&(mode==2)).sum(),
        ponded_share=(channel&(mode==2)).sum()/max(1,channel.sum()),interior_links=reach.sum(),
        adverse_links=len(i),pond_only=(flagged&p&~ice).sum(),ice_only=(flagged&ice&~p).sum(),
        pond_and_ice=(flagged&ice&p).sum(),dry_only=(flagged&~ice&~p).sum(),
        flow_weighted_share=q[i].sum()/max(q[reach].sum(),1.e-20),
        largest_rise=report(i[rise[i].argmax()]) if len(i) else None,
        greatest_supply=report(i[q[i].argmax()]) if len(i) else None,
        median_rise_m=np.median(rise[i]) if len(i) else 0.)

def rock_floor(x):
    d=np.hypot(*(x['xy']-[21500.,17300.]).T)
    rock=x['f_bed']-x['f_sed']
    ix=np.flatnonzero(d<=1500.)
    i=ix[np.argmin(rock[ix])]
    return dict(count=len(ix),deepest_rock_m=rock[i],vertex=i,xy_m=x['xy'][i],
        bed_m=x['f_bed'][i],loose_m=x['f_sed'][i],sea_at_vertex=x['l_ocean'][i],
        mode=x['l_mode'][i],ice_m=x['l_H'][i],cumulative_ice_cut_m=x['f_glac'][i],
        deepest_pond_m=np.where(x['l_mode'][ix]==2,x['l_w'][ix]-x['f_bed'][ix],0.).max(),
        below_zero_rock_km2=x['area'][ix[rock[ix]<0]].sum()/1.e6)

def check_stage(folder,n):
    x,meta=at_stage(folder,n)
    row=dict(stage=n,time=meta['time'],bed_sha256=meta['bed_sha256'])
    if n>=4 and int(x['seed'])==281115:row['depression']=rock_floor(x)
    for prefix,name in [('old_','opening'),('l_','closing')]:
        w={'area':x['area'],**{'l_'+k:x[prefix+k] for k in ('rec','ord','ocean','Q','run')}}
        eq=equations(w)[0]
        if eq['negative_Q'] or eq['negative_inputs'] or eq['local_max_abs_m3yr']>1.e-5 or eq['basin_max_abs_m3yr']>1.e-4:
            raise ArithmeticError(('node/outlet mismatch',n,name,eq))
        row[name]=dict(balance=eq,channels=bed_rises(x,w['l_Q'],w['l_rec'],x[prefix+'mode'],
                 w['l_ocean']!=0,closing=name=='closing'))
    expected=x['led'][-1,25]/x['led'][-1,2]
    delta=row['opening']['balance']['local_source_m3yr']-expected
    if abs(delta)>1.e-9*max(1.,expected):raise ArithmeticError(('opening supply',delta))
    row['opening']['runoff_minus_ledger_m3yr']=delta
    row['closing']['weather']=supply(x,meta['survey_sea'])
    if n==6:
        # Merely scaling both sides of continuity will escape the network check.
        bad=dict(x,l_Q=x['l_Q']*10,l_run=x['l_run']*10)
        row['tenfold_local_residual_m3yr']=equations(bad)[0]['local_max_abs_m3yr']
        try:supply(bad,meta['survey_sea'])
        except ArithmeticError:row['tenfold_rejected']=True
        else:raise AssertionError('supply check did not reject the negative control')
        row['warning_mean_after_2p7Ma']=x['led'][332:,20].mean()
        row['warning_mean_all']=x['led'][:,20].mean()
        row['opening_book_m3']=x['led'][-1,23:32]
    return row

def run(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    for n in range(1,7):
        try:
            result=check_stage(folder,n)
        except Exception as e:
            write(out/f'water{n}-failed.json',dict(stage=n,error=repr(e)))
            raise
        write(out/f'water{n}.json',result)
        print(n,result['closing']['channels']['adverse_links'],result['closing']['weather']['worst_cell_m3'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
