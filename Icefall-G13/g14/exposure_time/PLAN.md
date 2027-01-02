# E2 · How long is the model sea above the ground?

1 January 2027, 17:18 UTC. Registered after the time-step concern raised in the independent GitHub review and the [L1g highstand finding](../lowrelief/shelf/README.md), before calculating the exposure contrasts. Development evidence only. No change to any island or formation code.

## Observer

Read the prescribed [G13 sea curve](../../engine/world.py) as a function of chronological years before zero. Given two dated elevations at a single location, connect those **bed** elevations linearly. Measure years with sea strictly above that line, and the integral of positive sea-minus-bed in m·yr. Retain event intervals. Separate the discontinuities at regime boundaries, the orbital terms and the prescribed knots. A threshold crossing alone cannot establish connection to the ocean, ice flotation, inundation by inland water, elapsed wave attack, fetch, sediment transport or erosion.

Test constant, crossing, coincident and tangent levels, moving beds, isolated extrema, cut-and-rejoin consistency, curve agreement at branch interiors and knots, and independent dense sampling. Preserve any unresolved duration and integral bounds. Numerical accuracy on this prescribed curve is separate from temporal support of the underlying histories.

## Early clock

1. Use the actual [standard plan](../../run.py), stage 1, from −11 Ma to −2.7 Ma in 332 consecutive 25 kyr windows. Compute all constant levels −24 through +12 m in 1 m increments, plus thresholds with one fixed ±0.4 mm/yr gradient across each window at five midpoint elevations −20, −10, −6, 0 and +8 m. The latter are local slope fixtures, reset each interval. Show every window at the primary fixed datum 0 m. Keep the actual boundary convention for sampled right endpoints.
2. Compare each with right-end observations in one, two and four equal subdivisions of the same window. Accumulate signed and absolute errors in both quantities after window integration. Count missed and invented exposure in whole windows. Also measure the amount of mis-timed exposure inside each window where feasible. A small net bias can coexist with many wrong intervals. Compare the final boundary sample with its left limit separately. Keep the forcing and bed path fixed throughout.
3. As broader support controls use the same fixed 0 m threshold and the actual clocks in all later stages. Use additional fixed levels −60, −20 and +4 m to show dependence on the receiving elevation. No inference of island-wide effect from a series of fixed thresholds.

## Late observation

Use both G13 development histories on 281115 and 321492, excluding F1 and evaluation seeds. Retain the full L1g gentle 2–<20 m present footprint and the upper gentle control at 120–200 m. Intersect those areas with the 80 m snapshot lattice using the original area weights. For every pair of adjacent snapshots from −138,750 to 0 use the same linear interpolation of the measured bed and the exact prescribed sea curve. Report all dates, with a separate contrast across −130,000 to −119,500 surrounding the only sampled positive sea at −124,750. Verify the original dated ocean masks independently of threshold duration.

Compare right-end checks on the archive intervals and on the [G13 update clock](../../run.py) within the same intervals. Use one, two and four equal subdivisions at each cadence. Report two sensitivity tests. Hold the bed at the earlier or later snapshot for each interval. Remove only the −124,750 bed observation and linearly connect the other two beds across that highstand, retaining the true sea. Neither operation reproduces the unobserved terrain between dates. Distinguish area with at least one crossing from area-mean exposure time. No inference of past ocean residence or material provenance.
