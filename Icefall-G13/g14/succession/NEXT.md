# A bounded test for the missing disturbance clock

**Design only.** Do not spread a 400-year geological increment over random
anniversaries, reset grass whenever a gauge rises, or treat a gravel class as
a disturbance record. The stored histories do not identify these dates. Use
separate clocks for water, sediment movement and plant injury.

## First screen with existing data

Take the two development archives only. Read [S1](../seasons/METHOD.md)
years 3–5 once in order. Each daily Q column in `q-2.npy` through `q-4.npy`
has a native vertex in `sites.npz`. Daily Q is m³/s. Annual Q in that file
is m³/year. There are 25,425 and 16,840 archived columns, at most 46,280,175
gauge-days together. Stream one day at a time and retain last-event dates,
peak stress, exposure days and interval histograms. This costs one pass per
parameter setting, O(gauges) memory and no extra aquifer integration.

1. Use all nonpond, nonice, terrestrial links with finite positive length,
   positive annual Q and a positive downstream bed drop. Limit a first
   normal-flow screen to slopes ≤0.15 as in the existing spillage code.
   Report censored counts and lengths for ungauged links, backwater,
   short or adverse gradients, cascades, pond and tidal influence. Preserve
   zeros on supported dry days. Without measured reach geometry, use
   the inherited channel width and roughness in
   [Spillage](../../engine/watershed.hpp) as hypotheses. Precompute a daily
   critical Q for each link. With rectangular area A(h), wetted perimeter
   P(h) and hydraulic radius R=A/P, use Q = A R^(2/3) √S / n. Test modest
   changes (±25% separately) in width and roughness and slope over one
   versus three links. Use n = 0.043 in SI and width from Spillage first.
   Flag subgrid widths, steep slopes, and nonuniform or supercritical cases.
2. Compute a *potential* gravel mobility clock. The total-shear Shields
   estimate is R S / ((s−1) D50), with s the grain-to-water density ratio
   (assume 2.65).
   This includes resistance from banks and bedforms. Also test a reduced
   grain-stress share of 50% as a sensitivity. Use the formation grain-size proxy based on upslope
   grade from [form.py](../../engine/form.py), also doubled and halved. It
   describes supply, with unknown relation to armour. [Sagehen Creek](https://pubs.usgs.gov/publication/70186200)
   motivates comparing 0.02 and 0.06 for an exposed fraction and substantial
   motion in gravel. These are screening alternatives from a different
   catchment. Neither justifies a biological reset.
3. Keep consecutive exceedance days as an episode. Record first and last
   day, peak excess and integrated excess. Show sensitivity to bridging one
   intervening non-exceedance day. Expose elapsed time continuously, marking
   a boundary-spanning episode as incomplete and the pre-record age as
   unknown. Report the count, longest quiet interval, time since last full
   episode, length affected and overlap with the independently classified
   substrate. Report a no-event span as a lower bound on quiet time. Compare
   only supported exposures between runs. No extrapolation to a return
   period, transport distance or channel width. The S1 upper-tail error,
   missing subdaily peaks and coarse energy slope can all dominate the result.

Check an immobile bed, monotone ramp, dry gap, joined hydrographs and
subdivision at year boundaries against hand-computed episodes. Compare
archived annual gauge volumes to their daily sums. Avoid double counting
throughflow by summing lengths or distinct area, never downstream Q at
successive sites. No event dose enters V1 in this first screen.

## A causal pilot if the screen is informative

For a **forward** experiment, start from the existing modern substrate
and inherited potential cover. Run the same three years once as a paired
test. Reserve any generalization for new weather and distinct terrain.

* Select a small number of complete non-nested gauged subcatchments by
  drainage area and slope stratum before measuring vegetation. Keep the
  selection algorithm and null sites. Use an independent copy of each
  terrain for the experiment. At open boundaries prescribe only external
  inflow. Do not inject the gauge discharge at every downstream node.
  Recompute lateral contributions and pond releases from a hydrologic
  replay. Track stage, floodplain water volume and dry-down by connected
  faces. Resolve the bed-flow split within a cell or with finer terrain
  if channel widths are smaller than the grid.
* Track available coarse and fine mass, new bed and overbank deposits,
  transport and export in separate ledgers. Limit entrainment to available
  material. Change bed height with net mass flux and porosity, and update
  flow paths as bed elevations change. Keep event-scale maximum scour
  depth, accumulated burial, exposed time and submerged duration at each
  horizontal fraction. An unchanged net height can hide deep scour and
  refill. Enforce water and sediment closure, nonnegative stores and
  step-size, mesh and routing-order checks before drawing inferences.
* Keep observed event ages distinct from cohort, seed production and root
  ages. Let burial and exposed root depth affect survival continuously by
  guild and juvenile stage. Use natural arrival onto exposed sites. Retain
  a no-injury control with identical transport, a no-transport hydraulic
  control and a fixed-bed V1 comparison. Never add the same deaths again
  through old flood duty or a terminal burial count.
* Evaluate against measured repeat bed change, repeat inundation and
  [native recovery sequences](COMPARISON.md) before interpreting patch
  area. Stop the pilot at three years. It can test budgets and early
  colonization only. A subsequent 30-year experiment would need distinct
  weather, evolving channels and water tables, measured substrate retention,
  and supported vital rates. Even that horizon is too short to establish
  centuries of mature forest turnover.
