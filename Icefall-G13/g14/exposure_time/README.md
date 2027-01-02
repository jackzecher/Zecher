# How a 25,000-year update loses the timing of the sea

**E2 · 1 January 2027 · Development experiment on the G13 clock and two saved islands**

At a fixed bed elevation of −6 m the original right-end rule gets the stage-wide fraction of time below sea level within **0.058 percentage points**. Yet it assigns the wrong state to **54.26% of the years**. A simulation can nearly match the total water exposure while applying it at the wrong times.

This packet implements a [local interval solver](forcing.py), a [single-worker array version](batch.py) and a separate [path solver](gate.cpp) for changing connectivity. They measure the prescribed forcing on stated bed paths. They have no effect on island generation. The [independent stage-one experiment](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8286464273) motivated this timing check. No repaired simulation enters the results below.

## A fixed elevation and two moving controls

[The standard plan](../../run.py) has 332 updates of 25,000 years before −2.7 Ma. [The sea curve](../../engine/world.py) includes a 41,000-year oscillation. Those equally spaced observations cannot distinguish that component from a slower 64,062.5-year oscillation with a suitable phase. The model uses the level at the end of each step. The figures below hold that level and the endpoint bed classification throughout each substep.

![Chronological mismatch on the first 400,000 years and total stage-one timing error by bed elevation.](evidence/timing.png)

At a fixed 0 m datum, the prescribed sea is higher for part of **301 of the 332** original windows. A missed window has some positive duration but no positive sample, even after subdivision. Time wrong counts missed years plus extra years. The head column integrates the positive part of sea minus bed. Head divided by 8.30 million years gives the mean positive depth across all dates.

| G13 forcing sampled at | Positive duration, Myr | Time wrong | Windows missed | Integrated head, million m·yr |
|---|---:|---:|---:|---:|
| 25,000 yr | 2.500 | 45.59% | 201 | 11.656 |
| 12,500 yr | 2.688 | 29.51% | 101 | 11.733 |
| 6,250 yr | 2.706 | 15.28% | 43 | 11.796 |
| Integrated curve | 2.694 | — | — | 11.820 |

At −20 m the original clock is wrong for 7.73% of the time. At +12 m the prescribed first-stage sea never exceeds that threshold. The risk depends on elevation.

A moving threshold can also reverse the sign of the error. In local fixtures where the bed rises from −5 to +5 m in each 25 kyr window, the integrated positive time sums to 2.591 Myr. Right-end sampling yields 1.100 Myr. Reverse that bed path and the integral is 2.589 Myr while endpoint sampling gives 3.975 Myr. The fixtures reset each window. They test quadrature under equal and opposite slopes, with no inference of historical uplift.

[Every window at zero](evidence/windows.csv) · [Dated events at zero](evidence/events.csv) · [All levels, ramps and later stages](evidence/summary.csv)

## One endpoint switches climate regimes

At −2.7 Ma the prescribed sea jumps downward from an older limit of −19.008 m to −78.111 m. The new level applies to the entire preceding 25 kyr under the endpoint approximation. At a −20 m bed, the prescribed sea is higher throughout that interval except at the final instant. The right endpoint credits **zero years**.

To check the spatial scale, freeze each archived stage-one mesh, bed and ice. Require a simultaneously open path to the model rim. The resulting classification matches all **75,795** saved endpoint ocean labels. The same geometry is used for the three adjacent windows. This is a sensitivity test on terrain that has *already* experienced the model forcing.

![Archived first-stage node areas, showing which paths remain open until the prescribed sea jump and which open for only part of the last interval.](evidence/switch.png)

Time-mean connected area in km² over the entire 1,474.56 km² frame, including deep water. An endpoint error is sampled area minus the integrated mean. Both neighbouring windows have errors of the opposite sign.

| Fixed geometry | Penultimate 25 kyr error | Last 25 kyr mean | Last 25 kyr endpoint | Last 25 kyr error | Next 10 kyr error |
|---|---:|---:|---:|---:|---:|
| 281115 | +32.21 | 1,307.16 | 1,178.00 | −129.16 | +35.15 |
| 321492 | +30.08 | 1,337.65 | 1,224.06 | −113.59 | +35.20 |

Replacing only that last sample with its older limit still misses 63.66 and 65.40 km² respectively. Quarter steps reduce the net deficits to 24.75 and 19.42 km² but retain timing errors within some intervals. **These figures cannot predict a change in island size.** The bed, ice, routing geometry and resistance do not respond to the alternative forcing here.

[All switches in the prescribed curve](evidence/jumps.csv) · [Threshold and rim comparisons, including the endpoint nonmarine subset](evidence/frozen.csv) · [Frozen protocol](FROZEN.md)

## A single positive observation in the late archive

The [earlier shelf check](../lowrelief/shelf/README.md) found that deleting one snapshot from a union of ocean masks removes most of the evidence of former marine contact. That observation at −124,750 years is the only positive sampled sea level among 47 recent dates. The prescribed curve itself stays above zero for **7,425.8 years**. It peaks at +5 m **2,750 years after** the positive snapshot.

![Prescribed highstand with archived dates, simultaneous open-path fractions and conditional average connected years on two lowland footprints.](evidence/pulse.png)

Here the footprint is present gentle ground at 2 to below 20 m in the L1g observation frame. Count the entire fixed area, including locations with zero exposure. Reconstruct bed and ice linearly between saved observations and require an open path to the edge of the 80 m frame. Retain the true sea curve. Compare from −130,000 to −119,500 years, spanning two archive intervals and six model updates.

| Mean years across that area | 281115 | 321492 |
|---|---:|---:|
| Local sea higher than bed | 4,278 | 4,318 |
| Eight-neighbour connection | 4,272 | 4,314 |
| Four-neighbour connection | 4,260 | 4,305 |
| Connected flags held at two archive endpoints | 3,209 | 3,234 |
| Connected flags held at six update endpoints | 4,220 | 4,248 |
| Connected with middle bed and ice omitted | 3,855 | 3,951 |

Under these assumptions, open water reaches 70.23% and 69.60% of the fixed areas at some time. The upper 120–200 m gentle controls have zero local positive duration even over the complete −138,750 to 0 record. The two near-sea controls have 4,418 and 4,417 local positive years over that record. Almost all this time falls in the highstand window. Removing ice from the highstand calculation leaves the eight-neighbour totals unchanged on these selections.

**The underlying bed is poorly constrained near the highstand.** Withhold each of 45 interior observations and predict it from its two neighbours. The worst near-sea mean absolute bed errors occur at the positive snapshot on both islands, **1.74 and 1.81 m**, compared with median errors across dates of 0.15 m each. At that date the estimated connected shares become 52.45% and 53.68%, compared with 60.56% and 60.61% on the actual snapshots. If one also connects the two outer *sea levels* with a straight line, the peak is erased almost completely. These withheld checks are internal to the same generated histories.

[Threshold comparisons](evidence/compare.csv) · [All dated masks](evidence/dates.csv) · [Every interval](evidence/late.csv) · [Path comparison](evidence/connection.csv) · [Withheld observations](evidence/withheld.csv)

## What the correction can do

For a prescribed bed path the operator identifies when the local sea is higher and integrates the positive head. In the late record the path solver can additionally require an open route at that same time on the interpolated grid. A next simulation trial would use chronological crossings to schedule **rerouting and flux evaluation**, then revisit the crossings after material movement. Multiplying an old wave-erosion rate by mean wet time would retain erroneous geometry, cold forcing, fetch and process ordering. A full coupled stability test still belongs ahead of adoption.

[Initial measurement plan](PLAN.md) · [Path protocol](CONNECTION.md) · [Interpolation check](INTERPOLATION.md) · [Numerical details](METHODS.md) · [Reproduction](REPLAY.md)
