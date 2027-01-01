# G14 ecology experiment E1

Recorded 2027-01-01 before calculating any intervention response. Development
snapshots only, 281115 and 321492, same solver and observer for both. No fit
to either island, majority area or patch size. No selection between runs.

**Bottleneck.** The [published diagnosis](../../validation/grass/README.md)
shows G13 gaps close to woody cover or saturate. Almost every contributing
site has no drought. Every native majority-grass site in the lowland mask
lies in a narrow water-table band. Even an extremely favorable age correction
restricted to the last scar and burial resets could only change a small part
of the mask. First reproduce the baseline from native fields. A different
baseline blocks comparisons.

**Testable omission.** The weather model has strong directional storms but the
habitat observer has no mechanical wind disturbance. Does renewed damage
prevent closure on exposed ground while leaving sheltered forest, wetlands and
dry but thin substrate distinct? Calculate the expectation over daily gusts and
the exact woody occupancy solution over site age, retaining G13 recruitment,
hydrology, burial, salt, shade, temperature and substrate. Run over the entire
native island. The observer cannot change geology, hillslope stability or
drainage. Treat a null as an informative result. No area is a target.

- Use the existing atmospheric direction probabilities, with a sector spread
  of ±15°. Estimate upwind horizon and marine fetch over 4.32 km at a
  1.5 km roughness adjustment length. Use 60 m exposure cells. Preserve
  the current 20 m observation raster and 60 m nine-cell aggregation.
- Fit exposed Puysegur Point daily Weibull parameters to NIWA Southland
  table 4. Use Invercargill and Manapouri scales for inland and sheltered
  reference conditions. Treat South West Cape as an upper forcing alternative.
- Assume tree injury above 42 m/s, with fractional loss proportional to the
  share of kinetic pressure beyond onset. Test stems at 10 m and scrub at
  3 m in a neutral log profile with 0.03 m roughness. Treat the injury curve,
  canopy coupling and local wind attenuation as hypotheses. No measured
  vegetation frequency or stand mortality calibration is available.
- Controls include zero damage, no shrub impact, ±10% onset, quarter injury,
  upper forcing, reversed winds, narrower sectors, 120 m exposure, and
  half and double fetch lengths. Measure native fractions, both majority
  patch grids, four-neighbour sensitivity and interior size. Report the
  assumptions and sensitivities alongside the central response.
- Reject numerical results on any violated fraction, wet mask, baseline,
  station fit, directional symmetry or disabled-effect control. Inspect
  maps at whole island and lowland scale. Check for stripes, mesh imprints
  and coastline halos. Flag performance and unresolved causal limitations.
  No evidence here can establish original acceptance, actual plant species,
  meadow accessibility or calibrated occurrence probabilities.

# G14 ecology experiment E2

Recorded after seeing the first island's central E1 response and before any
replacement groundwater calculation. E1's 281115 canopy disturbance alone
produced just one eligible majority cell at 60 m. Independently test whether
the legacy equilibrium water-table diagnostic fragments vegetation because
it routes water down a single bed receiver and substitutes absolute bed
gradient for hydraulic gradient. Keep all E1 central parameters fixed. Run
with and without wind disturbance to separate the two effects.

- Recover local subsurface source by differencing cumulative total and quick
  discharge on the saved downstream network. Reproduce the original head
  computation first. Fail on unrecoverable local budgets.
- On native Voronoi-type faces, solve a steady recharge/discharge balance.
  Each pair exchanges water according to its common face conductance and
  the difference in water-table elevations. Retain G13's saturated
  transmissivity law and exponential depth scale. Use the harmonic mean of
  saturated conductances and the upslope hydraulic donor's relative
  transmissivity. Cap heads at the surface. Book excess as seepage. Existing
  channels over 0.15 m³/s, the ocean and standing water drain one-way.
- Require global absolute residual below 1e−8 of source, each local imbalance
  below 1e−5 of max(1 m³/year, source), conservation on synthetic fixtures,
  and a nonnegative depth on actual islands. Test constant planes, opposing
  divides, finite recharge, coastal drainage and grid sensitivity with an
  independent analytic case. Compare alternate transmissivity 0.5× and 2×.
- Measure saturation, neighbouring depth jumps, cover and grass patches
  at the same 20 m and 60 m supports with unaltered criteria. Compare E2 with
  G13 on the same native ground. Report mixed and adverse results. This is
  a diagnosis of an already budgeted flux. Do not add it to river supply or
  use these equilibrium heads as measured conditions.

## Post-trial robustness checks

After observing a 0.2340 km² largest central E2 patch on 281115, inspect
how much of this is diagonal adjacency or grid alignment. Use all nine
60 m block origins separated by 20 m on a shared one-block interior
margin. Preserve the published full-window eight-neighbour measurement.
Report four-neighbour connectivity, occupancy under a stricter ≥60% stress
test and the largest four-connected area after one erosion of the 60 m mask.
Select the centre of the largest E2 eight-connected patch by maximum interior
clearance to inspect actual native structure. This is a diagnostic follow-up.
It supplies neither a new acceptance test nor another independent sample.
