"""Explicit ice-carried and surface stocks on the native unstructured mesh."""
import ctypes as ct
import math
import time

import numpy as np


def v(array):
    if not array.flags.c_contiguous:
        raise ValueError('Expected contiguous array')
    return array.ctypes.data_as(ct.c_void_p)


d = ct.c_double
BOOK = (
    'active', 'arcs', 'internal_edge_m3', 'surface_edge_m3', 'exposed_m3', 'calving_m3',
    'stranded_m3', 'offload_m3', 'max_internal_fraction', 'max_surface_m', 'blocked_donors',
    'max_courant', 'advective_distance_m4', 'slices', 'peak_excess_ice_m3',
    'left_internal_m3yr', 'left_surface_m3yr', 'surface_drop_m4', 'surface_gain_m4',
    'passive_refusals_m3','max_node_residual_m3','max_node_relative',
    'abs_sum_node_residual_m3','node_checks',
)


def march(lib,M,bed,H,active,vx,vy,ratio,ablation,calving,years,interval,passive,
          input_depth,internal,surface):
    """Modify carried and surface stock. Return only material released this interval."""
    area = M.area
    active = np.ascontiguousarray(active,np.uint8)
    columns = (area,bed,H,vx,vy,ratio,ablation,calving,input_depth,internal,surface)
    if any(x.dtype != np.float64 or x.shape != (M.N,) for x in columns):
        raise ValueError('Bad state column type or shape')
    if (active.shape!=(M.N,) or M.p.dtype!=np.int32 or M.nb.dtype!=np.int32 or
        M.p.shape!=(M.N+1,) or M.L.shape!=M.nb.shape or M.fw.shape!=M.nb.shape or
        M.xy.shape!=(M.N,2) or any(x.dtype!=np.float64 for x in (M.L,M.fw,M.xy))):
        raise ValueError('Unexpected mesh')
    before=float(area@(internal+surface+input_depth))
    landed,calved=np.empty(M.N),np.empty(M.N)
    book=np.empty(24)
    code=lib.ice_transport(M.N,*map(v,(M.p,M.nb,M.L,M.fw,M.xy,area,bed,H,active,
                              vx,vy,ratio,ablation,calving)),d(years),d(interval),int(passive),
                          *map(v,(input_depth,internal,surface,landed,calved,book)))
    if code:
        raise ArithmeticError(('transport status',code))
    after=float(area@(internal+surface+landed+calved))
    if (not np.isfinite(after) or not np.isfinite(book).all() or
        min(x.min() for x in (surface,internal,landed,calved))<0. or
        abs(after-before)>1.e-8+1.e-10*abs(before)):
        raise ArithmeticError(('invalid inventory',before,after))
    stats=dict(zip(BOOK,map(float,book)))
    stats['residual_m3']=after-before
    return landed,calved,stats


def deposit(f,volume):
    # Depth is stored as solid volume per plan area, as in G13.
    f['bed']+=volume
    f['sed']+=volume
    if 'ice_landing' in f:
        # Cumulative event volume only. Later fluvial reworking, local
        # sediment and bed changes are accounted for by their own operators.
        f['ice_landing']+=volume


def settle(s,lib,H,active,landed,log):
    """Dry gravity only. Newly exposed solid and moving surface cover can relax."""
    M,f=s.mesh,s.f
    A=M.area
    free=f['onice']
    free+=landed
    if not free.any():
        return
    support=np.where(active,H,0.)
    initial=float(A@free)
    potential=float((A*free)@(f['bed']+support+.5*free))
    book=np.zeros(6)
    count=lib.equilibrate(M.N,*map(v,(M.p,M.nb,M.L,A,f['bed'],support,free)),
                          d(.68),d(.001),v(book))
    ending=float((A*free)@(f['bed']+support+.5*free))
    moved=np.where(active,0.,free)
    free[~active]=0.
    mass=float(A@moved)
    residual=math.fsum((mass,float(A@free),-initial))
    mechanical=potential-ending-book[1]
    if (count<0 or min(moved.min(),free.min())<0. or book[1]<0. or
        not np.isfinite(residual+mechanical) or
        abs(residual)>1.e-8+1.e-10*initial or
        abs(mechanical)>1.e-5+1.e-10*max(abs(potential),abs(ending),book[1])):
        raise ArithmeticError(('gravity',count,residual,mechanical))
    deposit(f,moved)
    s.till+=mass
    log['deposited_m3']+=mass
    log['max_static_residual_m3']=max(log['max_static_residual_m3'],abs(residual))
    log['max_static_energy_check_m4']=max(log['max_static_energy_check_m4'],abs(mechanical))
    log['max_static_iterations']=max(log['max_static_iterations'],count)
    log['max_static_node_residual_m3']=max(log['max_static_node_residual_m3'],book[2])
    log['max_static_node_relative']=max(log['max_static_node_relative'],book[3])
    log['summed_static_node_residual_m3']+=book[4]
    log['static_node_checks']+=book[5]
    log['summed_static_edge_m3']+=book[0]
    log['summed_static_dissipation_m4']+=book[1]


def boundaries(s,lib,H,active,log):
    """When support disappears there is no future-call waiting inventory."""
    carried=s.f['inside']
    stranded=np.where(active,0.,carried)
    carried[~active]=0.
    log['end_support_loss_m3']+=float(s.mesh.area@stranded)
    settle(s,lib,H,active,stranded,log)


def transfer(s,lib,H,ocean,source,dt):
    start=time.process_time()
    f,M,A=s.f,s.mesh,s.mesh.area
    active_end=(H>5.)&(ocean==0)
    inside,surface=f['inside'],f['onice']
    s.till=getattr(s,'till',0.)
    moments=s._moments
    s._moments=None
    interval=float(s.par.get('transport_years',1.))
    passive=bool(s.par.get('passive_cover',True))
    nt=0 if moments is None else len(moments)
    log=s._cargo=dict(start_year=s.t,dt=dt,glacier_years=s._ice_years if nt else 0.,
            interval_years=interval,passive=passive,frames=[],deposited_m3=0.,
            initial_internal_m3=float(A@inside),initial_surface_m3=float(A@surface),
            wear_entrained_m3=float(A@source),end_support_loss_m3=0.,
            max_static_residual_m3=0.,max_static_energy_check_m4=0.,
            max_static_iterations=0,summed_static_edge_m3=0.,summed_static_dissipation_m4=0.,
            max_static_node_residual_m3=0.,max_static_node_relative=0.,
            summed_static_node_residual_m3=0.,static_node_checks=0.,
            mixed_coverage_km2=0.,changed_support_km2=0.,emerging_source_m3=0.,
            coverage_transitions_km2=0.)
    inventory=float(A@(inside+surface+source))
    if inventory>0. and nt:
        # Partition the existing abrasion pulse by the fraction of time
        # covered in each frame. G13 supplies abrasion only from terminal
        # grounded cells. A newly arrived cell may have no active average.
        duration=np.zeros(M.N)
        for moment in moments:
            h=M.node(moment[0])
            cover=M.node(moment[6])
            duration+=np.where((h>5.)&(ocean==0),cover,0.)
        residual=np.where(duration==0.,source,0.)
        log['emerging_source_m3']=float(A@residual)
        log['mixed_coverage_km2']=float(A[(duration>0.)&(duration<nt-1.e-8)].sum()/1.e6)
        load=np.divide(source,duration,out=np.zeros(M.N),where=duration>0.)
        prior=None
        toggled=np.zeros(M.N,bool)
        for frame in moments:
            h,vx,vy,ratio,ablate,calve,cover=map(M.node,frame)
            active=(h>5.)&(ocean==0)
            cover[~active]=0.
            if prior is None:
                boundaries(s,lib,h,active,log)
            else:
                toggled|=active!=prior
                log['coverage_transitions_km2']+=float(A[active!=prior].sum()/1.e6)
            prior=active
            # Accepted glacier flux averages yield the depth-mean speed and
            # the physically elapsed fraction for which ice was present.
            inverse=np.divide(1.,h,out=np.zeros(M.N),where=active)
            ratio*=inverse
            rate=cover*inverse
            for array in (vx,vy,ablate,calve):
                array*=rate
            landed,calved,stats=march(lib,M,f['bed'],h,active,vx,vy,ratio,
                ablate,calve,dt/nt,interval,passive,load*cover,inside,surface)
            stats.update(internal_m3=float(A@inside),surface_before_gravity_m3=float(A@surface),
                         surface_speed_mpy=np.percentile(np.hypot(vx[active],vy[active])*ratio[active],
                              [50.,95.,99.,100.]).tolist() if active.any() else [])
            # Calved solids settle into the local bed as a closed-system
            # end member. The experiment has no iceberg or fjord plume model.
            if calved.any():
                deposit(f,calved)
                mass=float(A@calved)
                log['deposited_m3']+=mass
                s.till+=mass
            settle(s,lib,h,active,landed,log)
            stats.update(surface_after_gravity_m3=float(A@surface),
                         max_settled_surface_m=float(surface.max()))
            log['frames'].append(stats)
        toggled|=active_end!=prior
        log['changed_support_km2']=float(A[toggled].sum()/1.e6)
        log['coverage_transitions_km2']+=float(A[active_end!=prior].sum()/1.e6)
        inside+=residual
    else:
        inside+=source
    if inventory>0.:
        boundaries(s,lib,H,active_end,log)
    discrepancy=math.fsum((float(A@inside),float(A@surface),log['deposited_m3'],-inventory))
    if not np.isfinite(discrepancy) or abs(discrepancy)>1.e-8+1.e-10*inventory:
        raise ArithmeticError(('step stock',discrepancy,inventory))
    log.update(transit_residual_m3=discrepancy,internal_m3=float(A@inside),
               surface_before_rockfall_m3=float(A@surface),
               internal_over_ice_volume_m3=float(A@np.maximum(inside-H,0.)),
               transit_cpu_s=time.process_time()-start)


def finish(s,lib,H,active):
    start=time.process_time()
    log=s._cargo
    M=s.mesh
    A=M.area
    free=s.f['onice']
    before=float(A@free)
    arrivals=before-log['surface_before_rockfall_m3']
    if free.any():
        settle(s,lib,H,active,np.zeros(M.N),log)
    final=float(A@free)
    residual=math.fsum((log['deposited_m3'],final,log['internal_m3'],
                         -log['initial_internal_m3'],-log['initial_surface_m3'],
                         -log['wear_entrained_m3'],-arrivals))
    if not np.isfinite(residual) or abs(residual)>1.e-8+1.e-10*(final+log['deposited_m3']+log['internal_m3']):
        raise ArithmeticError(('landslide stock',residual))
    exposed=free>0.
    log.update(rockfall_received_m3=arrivals,surface_m3=final,
               residual_m3=residual,finish_cpu_s=time.process_time()-start,
               surface_km2=float(A[exposed].sum()/1.e6),
               surface_depth_m=np.percentile(free[exposed],[50.,95.,99.,100.]).tolist()
                        if exposed.any() else [])
