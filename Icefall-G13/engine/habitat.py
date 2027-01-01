"""Potential habitat cover for an unmodified terrain snapshot.

These are uncalibrated ecological response functions. The state represents
fractional opportunities for establishment and shading on the last surface.
No geographic targets, random texture, land-cover quotas or mesh indices enter
the equations. This observer does not feed back into the physical integrator.

Qualitative references, *not* sources for local coefficients:
Cieraad & McGlone (2014), NZ J Ecol 38, contrasting treeline climates
https://newzealandecology.org/nzje/3120
Wardle (1980), Westland primary succession
https://doi.org/10.1080/0028825X.1980.10426921
DOC Science & Technical DSIS 66, Westland alluvial forest regeneration
https://www.doc.govt.nz/globalassets/documents/science-and-technical/dsis66.pdf
DOC Directory of Wetlands in NZ, #73 Freshwater, regional wetland mosaic
https://www.doc.govt.nz/globalassets/documents/science-and-technical/nzwetlands13.pdf
"""
import numpy as np
from scipy.ndimage import label

def clip(x):
    return np.clip(x, 0., 1.)

def response(x, midpoint, width):
    return 1 / (1 + np.exp(np.clip((midpoint-x) / width,-50,50)))

def closure(rate, turnover, age):
    """dC/dt = rate (1-C) - turnover C, C(0)=0. Units are years."""
    k=rate + turnover
    return rate * (-np.expm1(-age*k)) / np.maximum(k, 1e-15)

def succession(*, elevation, grade, northness, sediment, rain, depth, drought,
               submerged, floodfreq, floodage, scarage, overbank, spray,
               water, climate_shift=0.):
    """SI units except rain in m/yr, age in years, slopes rise/run.
    depth is effective water table depth below the bed. drought and floodfreq
    are annual fractions. water is a final categorical exclusion mask.
    submerged is the fraction of ground occupied by an active river channel.
    """
    z=np.asarray(elevation)
    sediment=np.maximum(sediment, 0)
    age=np.maximum(0.,scarage)
    f=clip(floodfreq)
    waterdepth=np.maximum(depth,0.)
    # Broad proxy for heat supply. Follow the formation model's lapse rate,
    # with a solar anomaly on north-facing slopes in the southern hemisphere.
    heat=10.3-.0062*z+climate_shift+1.2*northness
    growing=response(heat,1.45,.65)
    woodland=response(heat,4.7,.60)
    # Site capacity. Sediment is a rooting-depth upper bound. Thin soil and
    # avalanche-prone steep slopes restrict all forms. Scar age controls recovery.
    roots=-np.expm1(-sediment/.090)
    treesub=-np.expm1(-sediment/.38)
    footing=response(-grade,-1.08,.15)
    salt=clip(spray)
    recharge=-np.expm1(-np.maximum(rain,0.)/.32)
    # A shallow aquifer supports roots in dry weather. At zero rain with no
    # shallow groundwater or flooding, no competing type can persist.
    capillary=np.exp(-waterdepth/.45)
    moisture=1-(1-recharge)*(1-capillary)*(1-f)
    deficit=clip(drought)*(1-capillary)
    # Oxygen stress precedes sustained saturation. Short, frequent floods
    # remove woody recruits before they exclude grasses. Persistent water
    # and inundation favour obligate wetland cover.
    anoxia=1-response(waterdepth,.42,.105)
    bog=1-response(waterdepth,.14,.047)*(1-response(f,.14,.035))
    # Forest disturbance acts by mortality and time since a reset. Overbank
    # deposition alone does not permanently bar trees on old alluvial flats.
    buried=-np.expm1(-np.maximum(0.,overbank)/.15)
    since=np.maximum(floodage,0.)
    standage=np.minimum(since,age)
    canopy_rate=(woodland*treesub*footing*moisture*(1-anoxia)**1.3*
                 (1-salt)**2*(1-deficit)**3/85.)
    woody_loss=.00065+.21*f+.027*anoxia+.012*deficit**2+.030*salt
    forest=(1-buried)*closure(canopy_rate,woody_loss,age)+buried*closure(canopy_rate,woody_loss,standage)
    # Woody pioneers occupy gaps, shaded out after canopy closure.
    start=.030*response(heat,3.,.60)*roots*moisture*(1-deficit)**2*(1-salt)*(1-.80*anoxia)
    loss=.006+.65*f+.018*anoxia+.034*deficit
    shrub=(1-buried)*closure(start,loss,age)+buried*closure(start,loss,standage)
    # Disturbed litter and herbs recover faster. No species is assigned the
    # unoccupied fraction by default. Bare or mobile soil may persist.
    room=np.where(water,0.,clip(1-submerged))*roots*footing*growing*moisture
    room*=1-.90*deficit**2
    room*=(-np.expm1(-age/3.))*(1-buried*np.exp(-since/1.8))
    room*=1-.7*salt
    wood=room*forest
    gaps=room-wood
    marsh=gaps*bog*(1-.85*f**3)
    gaps*=1-bog
    scrub=gaps*shrub
    herb=(gaps-scrub)*response(1-deficit,.17,.06)*(1-.80*f)
    return dict(forest=wood,shrub=scrub,grass=herb,wet=marsh,
                bare=clip(1-wood-scrub-herb-marsh),heat=heat)

def metrics(height, water_depth, grass, pitch):
    """Brief §Mature landscape inventory. Fractional grass and connected
    majority-grass on gentle, exposed land. A patch need not be accessible
    to a player. It is an opportunity, not a record of observed vegetation.
    """
    h=np.asarray(height,float)
    slope=np.hypot(*np.gradient(np.maximum(h,0.),pitch))
    dry=(h>0)&(water_depth<.05)
    low=dry&(h<200)&(slope<np.tan(np.deg2rad(8)))
    patch=low&(grass>=.5)
    px=(pitch/1000.)**2
    lab,count=label(patch,np.ones((3,3),dtype='u1'))
    return dict(pitch_m=pitch,
                gentle_km2=float(px*low.sum()),
                grass_equivalent_km2=float(px*grass[low].sum()),
                grass_majority_km2=float(px*patch.sum()),
                grass_majority_pct_of_gentle=float(100*patch.sum()/low.sum()) if low.any() else None,
                grass_largest_km2=float(px*np.bincount(lab.ravel())[1:].max(initial=0)),
                grass_patches=int(count))
