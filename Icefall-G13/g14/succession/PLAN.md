# V1 · Can a gap stay open?

Registered on 2027-01-01 before the first V1 trajectory. This is an
experimental vegetation observer on two **development** histories in the
existing G13 project, which continued G12. The clean-start condition remains
unmet. Read the old [grass diagnosis](../../validation/grass/README.md) and
[G14 groundwater trials](../ecology/RESULTS.md) separately.

## Hypothesis

The inherited observer consumes an equilibrium head and allocates suitable
space left over after canopy, marsh and scrub to herbs. It can miss both
reproductive exclusion by an established stand and brief oxygen stress during
the tree establishment season. On a wet maritime island I expect limited
drought away from shallow substrates, little lowland snow control, persistence
of forest on deep drained sites, wetland rather than grass in continually
saturated depressions, and gaps on some intermittently saturated, recently
disturbed or wind-exposed sites. Can fractional graminoid stands recruit and
resist canopy replacement for multiple decades? Open ground can also become
shrubland, wetland or remain bare. Absence is an admissible result.

## Data and locked comparison

* Use all native sites of stages 6 of 321492 and 281115. S1 years 3–5, every
  day in sequence from the year-2 restart. Reproduce each saved year-end
  state, daily gauge flow at float32 precision and daily ledgers. Retain the
  existing water budgets. Require a valid checksum, deterministic weather
  identity, no negative stores or nonfinite output, and identical archived
  trajectories before interpreting any cover. No interpolation of a storm
  between quarterly snapshots. Where there is no terrestrial S1 soil, no
  root uptake or establishment. Keep the annual coupled map's active-channel
  footprint. Do not use transient channel counts as a vegetation driver.
* Compute unburied growing days over 0.9°C, their mean temperature, snow days
  at 10 mm SWE, stress from low available soil water and the expected fraction
  of roots below the daily water table. Use exponential profiles with β 0.943
  for temperate grass and 0.977 for conifer forest, an intermediate woody
  scale, and a separate surface saturation indicator. Calculate daily using
  **end-of-day** root storage and heads. Keep daily rainfall direction and
  interannual differences. In a paired isolated column experiment homogenize
  daily precipitation over contributing land without changing its island
  total or timing. Re-run the soil and snow balance from the same initial
  state and hold groundwater exposure fixed to isolate the direct climatic
  pathway. This cannot establish a new equilibrium or total rain-shadow effect.
* Use a competitive patch model, with distinct forest, woody pioneers, dry
  graminoids, wetland and unoccupied space. All recruits need a seed source
  and suitable soil. Model dispersal across native neighbours, background
  arrival, wetland invasion, overgrowth, mortality and recolonization.
  Reproduce a transition from a bare substrate under benign conditions on
  a synthetic site. Use no initial plant locations or minimum area. Start
  bare everywhere in the primary test. Compare a longer spin-up to bound
  reliance on initial conditions. Use the last modeled scar and significant
  burial, chronic flood exposure, salt spray and wind loss. Do not invent
  precise ages within 400-year geological intervals. Modern climatic cycles
  approximate a set of recurring exposures on static terrain, not a dated
  botanical reconstruction or a coupled alteration to erosion or supply.
* Controls on both islands include no wind, no disturbance history, no
  recurrent flooding, no snow exclusion, no aeration penalty, no soil deficit,
  uniform rainfall (column only), no local dispersal, seed saturation, no woody
  overgrowth, changed root sensitivity and longer integration. Carry other
  causal drivers unchanged. Synthetic controls isolate closure, arrival,
  recovery, substrate, wet and dry limits and competition. Require each
  share finite, bounded, sum to one, exclusions honored. Record null and
  adverse outcomes as well as sensitivities. Time and memory count separately
  from geological formation.
* Reproduce G13 and apply the same observer over 23.04 km. Report total
  ground, grass-equivalent, number, area and largest 8-connected majority
  patch on both 20 and 60 m grids. Use the same strict 0–200 m, slope <8°,
  standing water <5 cm, sea ≤50%, grass ≥50%. Also measure cardinal
  connectivity, cores, three-year and multi-decade persistence, a stricter
  ≥60% diagnostic, interior clearance, and separation from rugged surroundings.
  Compare continuous fractions, forest, woody and wetland responses by
  habitat. No observation masks or statistics enter the solver.
* Inspect each full land-cover map, its largest opening, and independent
  area-weighted sites (12 draws per island with fixed external RNG seed
  20270101, independent of cover). Include an unselected ordinary place and
  compare structures with photographed forested alluvium, exposed slopes and
  wet transitions from southern New Zealand. Inspect real images directly.
  Neither the imagery nor the regression islands define regional prevalence.
  Evaluate seam/grid risks and near-threshold fragility. No claim of a
  successful named feature, realistic incidence, blind review or acceptance
  on these data.

Primary rationale for the inputs comes from [Paulsen & Körner on climatic
treeline](https://edoc.unibas.ch/entities/publication/6f9f772b-9674-46cd-9520-a1bf3e374a91),
[Jackson et al. on rooting profiles](https://jacksonlab.stanford.edu/publications/belowground-ecology-roots-microbes-and-soils/global-analysis-root-distributions),
[South Westland succession observations](https://newzealandecology.org/nzje/2727),
[experimental barriers to tree establishment](https://doi.org/10.1111/1365-2664.14331)
and [the South Westland bog–forest sequence](https://newzealandecology.org/nzje/2746).
These specify processes or scales, not plant transition rates for this island.

## Occupancy design frozen before the first exposure year

Use a bare start 300 years before present and a 600-year sensitivity, cycling
the same last three S1 exposure years. Use 1 year steps and a half-year
sensitivity. Treat the latest reported scar as a complete loss. Where an
overbank event was recorded use 5 cm, the **minimum** thickness resetting its
clock in G13, not the accumulated overbank stock. Remaining shares there
decay exponentially with thickness scales 30, 15, 5, 5 cm in forest,
shrub, dry grass and wetland respectively. Also test a 200-year shift of
zero-age events inside the final 400-year interval. Neither timing is
credible as a precise observation.

Use open-site recruitment scales of 40, 10, 2 and 2 years, stand turnover
scales of 300, 50, 20 and 20 years. Favor tree recruitment through shrubs
over bare ground, dense dry grass or wet cover in ratios 1, 0.55, 0.20 and
0.25. Woody pioneers establish in grass and wet cover at 0.6 and 0.25 of
their open rates. All rates refer to projected area, not individual stem
or blade lifetimes. Model seed supply from a Gaussian-weighted native
one-ring including self with 20 m scale plus spatially constant background
equivalent to 0.025 mature local occupancy. Half-saturation parameter 0.125,
normalized to unit response at full occupancy. Avoid imposing a minimum
cover anywhere. Base the substrate, storm, salt and flood controls on the
inherited indices, with mortality and growth hypotheses documented alongside
the implementation. Compare to published seral timings independently.
Test reduced root hypoxia effects and an untruncated root profile separately.

In addition to unchanged masks, describe exposure of openings to adjacent
rocky terrain using a 300 m square half-width at 60 m spacing and a 100 m
rise as a diagnostic. It is not an accessibility criterion or a second
definition of eligible grass. Retain end-of-year majority for every year in
the last 3 and last 30 to test persistence, not a majority of annual means.

Programming note. A first invocation failed to compile the new diagnostic at
the first day due to unpacking eight instead of nine returned fields from
the existing S1 column. The final melt components are all ignored in this
comparison. The fix discards the ninth field too, with a fresh replay from
the unmodified year-2 restart.

Before running vegetation, add two discriminating controls. Freeze only the
root aeration and surface wetness estimates at the annual atlas head while
keeping transient soil deficit and season. For a separate rooting uncertainty
test use the grouped growth-form coefficients from Jackson et al. in place
of the biome profiles. Interpolate recorded immersion between the adjacent
profiles for β 0.970 (trees) and 0.952 (grasses), and use the closest recorded
profile, 0.977, for the grouped shrub estimate of 0.978. This approximates a
second interpretation of the source, not an exact replay with new rooting.
