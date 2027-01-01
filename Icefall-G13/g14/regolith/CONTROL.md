# R1 water controls

Registered 2027-01-01 UTC, following the completed 321492 observation
and the interrupted 281115 continuations. The 281115 observational replay
is under way. No control has yet been applied. The 321492 evidence already
contradicts the original primary explanation. Terminal production and
creep largely erase the 200–600 m contrasts, repose creates some, and
G13 spreading rebuilds most. Of 715 barer singleton centres, 713 enter
the spreading active mask outside the original shore zone. Average
pre-spreading thickness is 1.237 m. It ends at about 0.0027 m.

## Candidate mechanism

Initial priority flooding sees an earlier bed and ice surface. Downhill
export by erosion or creep on a draining slope can leave the old water
head above the new terrain. The solver can then diffuse material as
though the slope were a lake bottom. Loose cover can vanish into nearby
deposits even as global volume closes. Small oscillations in this
classification across steps could turn this into repeated spatial bands.
Steep, genuinely bare rock and real ponds are possible competing causes.

## Tests in order

1. From each retained pre-spreading surface and its actual ice, rerun
   the original priority flood. Count contemporaneously possible fresh
   standing water above 5 cm, lesser positive depths, draining ground,
   marine connection, grounded ice, and overlap with the original
   shore zone. Compare active donors and actual losses. Contrast final
   mode and modern terrestrial support. The filling solution is an
   upper bound on sustained water without a water budget. It can
   distinguish a physically draining slope from a wet candidate.
2. Hold the complete last spreading input fixed and apply two independent
   exclusions. First set mobility to zero at exposed, non-marine points
   outside the archived wave zone that lack more than 5 cm of standing
   water on the current bed. Second exclude all current grounded ice,
   blocking incident faces in both directions. Run each alone, then
   together. Use the same face law, shore potential, duration, residual
   criterion and stock limit. This is a **one-sided falsification test**.
   It leaves existing wet coefficients unchanged and creates no new
   mobile donors. The original lake mobility was determined before
   drift and dunes. The retained state here is just before the actual
   solver. These timing and exposure conventions differ from the full
   control below.
3. Run one integrated paired continuation of both original stage 5
   histories with only [the reviewed pond correction](../numerics/POND-REVIEW.md)
   added. Use the original numerical solver with the checked Python
   transformation. Refresh the flood after mouth deposition, use
   the 5 cm criterion and actual water depth there, keep the earlier
   marine mask for coastal terms and block all incident faces at
   non-marine ice-covered nodes. Retain the original swash, wind and
   erosion clocks. This comparison tests the entire correction, including
   its potential to activate formerly missing wet donors. Chaotic
   topographic changes are possible. It cannot guarantee hydrological
   realism, convergence or an improvement in downstream vegetation.
4. Retain nonnegative stock, volume error and rock-interface checks on
   isolated calls. Report solid ledger errors throughout the coupled run.
   Compare exposure, patch connectivity, local relief, matched support,
   grade classes, ice, marine and pond area, runoff, major outlet shifts
   and discharge where possible. Retain the original V1 cohorts only as
   retrospective diagnostics. Use all vertices and current support for
   candidate morphology. A reduction in counts does not establish success.
   No mask of sites, target, count, cover field or evaluation criterion
   is passed to the physical equations.

Time and memory apply to every run. If either complete continuation fails,
record its extent and keep the isolated controls. There is no seed search
or replacement, altered slope threshold, adjustment of the plant response,
forced recovery of soil or change to production files.

## Paired closing call

Before executing either water comparison I added a further direction
check. On the coupled correction's **own** incoming terminal state save
the original head-based mobility alongside recalculated mobility. Use
the same intervening coast, drift, dune and swash decisions on that
history. Replay the last spread with both sets of coefficients and
corresponding face widths. Require the corrected replay to match its
integrated output. A substantial return of the isolated jumps when the
old rule is reintroduced would be evidence for a direct mechanism even
on a surface formed without the suspected error. Save original masks
and the fresh water depth for classification. The stock interventions
above remain on the released G13 histories.
