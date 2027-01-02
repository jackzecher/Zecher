# When the whole pulse is too small to wet the inlet

[Original pulse](PULSES.md) · [Inlet protocol](INLET.md) · [Fixed initial condition](RELEASE.md) · [Hydrostatic geometry](METHOD.md#hydrostatic-storage)

A horizontal storage cell can accept water in a low corner even if the point delivering it is well above the local water surface. The [forced experiments](PULSES.md) provide the actual inlet rate and the potential change they imposed. Here we test a necessary condition for a common water surface at that point and an alternative with a finite initial inventory and no continuing input.

![The two steepest transverse slopes require large volumes to wet the full inlet. As subdivisions increase the requirement falls and the modeled share of fine sediment deposited rises.](evidence/inlet.svg)

## The minimum connected volume

Let B be the original emitter elevation. For each incident triangle integrate the positive part of B minus its bed. Sum over all triangles touched by the angular source. The result is the minimum volume to bring every horizontal pool up to the emitter. Positive depth there requires strictly more. If even the entire patch contains less, no rearrangement of its water within these storage cells could simultaneously wet the emitter in every angular sector.

Under uniform division by a factor d along each original edge, the area of each incident triangle scales as 1/d². Its vertical differences from the source scale as 1/d. Thus the minimum volume scales as 1/d³. This explains why a finer calculation can appear to improve forcing even if its hydraulic law is unchanged. [The observer](inlet.py) checks every measured volume against this relation. It also computes area, volume, potential and horizontal moments with an independent wet-polygon integral on the actual planes.

| Seed | Subdivisions | Selections | First step has too little water | Entire pulse could connect | Enough stored at shutoff | Connected pool within forced work |
|---|---:|---:|---:|---:|---:|---:|
| 281115 | 1 | 8 | 6 | 2 | 2 | 0 |
| 281115 | 2 | 8 | 6 | 2 | 2 | 0 |
| 281115 | 4 | 8 | 6 | 3 | 2 | 1 |
| 281115 | 8 | 4 | 3 | 3 | 2 | 0 |
| 281115 | 16 | 4 | 3 | 3 | 3 | 0 |
| 321492 | 1 | 8 | 8 | 2 | 1 | 2 |
| 321492 | 2 | 8 | 8 | 3 | 3 | 1 |
| 321492 | 4 | 8 | 8 | 4 | 4 | 0 |
| 321492 | 8 | 4 | 3 | 3 | 3 | 0 |
| 321492 | 16 | 4 | 3 | 4 | 4 | 0 |

The first-step comparison gives the fan *all* of that step's input, prior to any loss or export. At eight divisions on 321492, only three of four fail this test, but all four fail for at least one individual angular allocation. At the steepest side on 281115, the four-division requirement is 104.76 m³ for a pulse of 1.193 m³. Even at sixteen divisions the minimum is 1.37 times the entire pulse. At the steepest side on 321492 the initial ratio falls from 9.73 at four divisions to 0.152 at sixteen, but 73.8% of the incident angle still has water below B at shutoff.

## Release without adding water or work

Set the source to zero and use the same total pulse volume as an initial condition. Find the common level H for the incident fan by inverting its summed storage. Use only pools with H above B, so the water connects at the original source. Require their integrated gravitational potential to be no larger than the work actually supplied in the corresponding forced experiment. A common elevation minimizes the initial potential on this fixed footprint since the marginal cost of an added unit volume is the surface elevation. Initial concentration is uniform, giving each class the same total volume as in the original test. Realization of this inventory is an independent question. No dam or subsequent artificial boundary holds it back.

Four of 48 original mesh and source choices fit both conditions. The other 44 remain infeasible under this test. None of the sixteen finer trials fit. Each of the four fits its forced peak stage. Only one fits the additional comparison to total head on the archived, incised G13 section. The table gives the separate checks, with differences in potential divided by density and gravity.

| Source | Divisions | V (m³) | Minimum (m³) | H − B (cm) | Forced peak above B (cm) | Archive head above B (cm) | Work left over (m⁴) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 draw1 | 4 | 3.264 | 2.870 | 2.16 | 13.37 | 1.29 | 0.196 |
| 321492 draw1 | 2 | 13.169 | 9.021 | 5.71 | 14.24 | 4.95 | 0.567 |
| 321492 highest Q | 1 | 135.489 | 126.044 | 3.62 | 37.40 | 10.93 | 20.903 |
| 321492 lower grade | 1 | 135.430 | 42.637 | 17.59 | 29.63 | 8.01 | 7.610 |

### What the change of inlet does

Each arrow compares the original 120 s forcing to the instantaneous release. In the first case the horizontal shift measures the accumulated first moment introduced by the source. For the release it is the initial centroid of the stored water relative to the same emitter. Both give a distance on the actual terrain.

| Source | Offset (m) | Export by 120 s | Fine grains settled by 360 s | Sand settled by 360 s | Largest jump at 120 s (m) |
|---|---|---|---|---|---|
| 281115 draw1 | 1.50 → 3.33 | 55.25 → 99.99% | 40.73 → 24.54% | 100 → 100% | 0.141 → 0.010 |
| 321492 draw1 | 3.04 → 7.10 | 6.65 → 45.10% | 65.76 → 55.04% | 100 → 100% | 0.167 → 0.118 |
| 321492 highest Q | 6.32 → 13.63 | 86.00 → 100% | 4.83 → 1.23% | 82.25 → 44.64% | 0.551 → 0.012 |
| 321492 lower grade | 5.15 → 11.53 | 20.54 → 69.85% | 41.48 → 31.63% | 99.99 → 99.91% | 0.332 → 0.280 |

The four unforced releases close water and both solid ledgers under the same interval rule. Each has positive net potential release. The 321492 highest Q case starts with 135.489 m³ of water and roughly 0.01355 m³ per solid class. Its potential is 324.257 m⁴ relative to the local patch datum, against 345.160 m⁴ supplied by the original forcing. It sends about 55.36% of the input sand out of the patch. The equal point forecasts still lie 16.35–22.10 m from the water exits in the volume-weighted distance test.

These outcomes establish a conditional trajectory that uses the measured initial inventory. They also identify a misleading comparison. At 120 s much of the unforced water has already left, so an apparently low jump at that time can simply indicate an empty cell. A connected inlet can shift the centroid even farther downhill.

## Refine the flow while holding the starting water fixed

[The fixed-pool comparison](RELEASE.md) takes the four eligible initial states and preserves each entire wetted footprint. When a parent triangle is divided, each of its children inherits exactly the same initial surface elevation wherever the bed is below that surface. The maximum disagreement with the target starting water is 3.13 × 10⁻¹³ m³. Initial potential agrees within 5.69 × 10⁻¹⁴ m⁴, and each horizontal first moment within 4.55 × 10⁻¹³ m⁴. Observe at 1, 10, 30, 120 and 360 s. On the original meshes at the original time step, restarting at the extra observations changes the final exported and deposited fractions by less than 9 × 10⁻¹⁶.

Across 22 combinations of footprint, mesh and clock, the number with a surface jump above 5 cm is **22, 22, 22, 10 and 6** at the five successive observations. Every interval releases positive potential. The largest ratio of momentum rate to available pressure is 0.845 or less. The brief initial gap is a major failure of the hydrostatic approximation even where the later surface looks nearly level.

The strongest starting condition is the 321492 highest Q pool, whose entire starting surface is below the head computed from the archived G13 control. Hold the 135.49 m³ initial shape fixed. All eight runs with this pool stay within the interval material tolerances. The four with the shorter 0.25 s step illustrate the remaining sensitivity.

| Divisions | Largest gap at 1 s | Gap at 30 s | Water out by 10 s | Water out by 30 s | Sand out by 360 s | Exit error (m) |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 1.353 m | 0.303 m | 67.03% | 98.51% | 56.84% | 16.36–22.13 |
| 2 | 1.039 m | 0.274 m | 66.70% | 98.76% | 56.52% | 8.82–12.23 |
| 4 | 0.776 m | 0.294 m | 57.84% | 98.00% | 53.74% | 5.31–7.37 |
| 8 | 0.465 m | 0.296 m | 33.80% | 87.55% | 42.17% | 4.03–5.15 |

With eight divisions at 0.5 s instead, the same water has 69.01% out at 30 s and exports 31.99% of the sand by 360 s. Even the favorable inlet condition therefore lacks numerical stability in arrival and sediment delivery at these resolutions. Halving a cell edge shortens each pressure-driven exchange, whose incoming momentum is dissipated. This mechanism also changes the computed travel time.

Other initial pools show different effects at the same 0.25 s clock. On 281115 draw1, refining from four to eight divisions raises fine deposition from 22.70% to 33.95%. On 321492 draw1, refining from two to four reduces water out by 120 s from 47.54% to 21.36%. On its lower-grade donor, one division gives overlapping distance intervals for the two forecasts. Four give 7.95–11.22 m on the original edge and 5.13–7.82 m across planes. The short lower-grade intervals also expose the following accounting limitation.

## The ten failed short balances

All 110 regional intervals and their individual triangle accounts are preserved. No cell has relative error above 7.23 × 10⁻¹³ in these trials. **Ten water intervals fail the patch check**, one on 281115 and nine on 321492. The large relative patch errors occur very early, while water is moving internally and almost none has left the patch. The two sediment classes remain within their interval tolerances.

[The interval review](INTERVALS.md) retains the 0.1% throughput rule and the original 1.22124533 × 10⁻¹⁵ m³ water floor. The first observer differences separately rounded totals for initial and final storage. For example, the original 321492 lower-grade run at four divisions and a 0.25 s step stopped on a first-second discrepancy of 1.137 × 10⁻¹³ m³. The observation replay catches that budget exception, preserves the failure, and continues reporting the trajectory. Repeating 281115 reproduced every physical observation and earlier flag exactly.

Summing the signed individual storage and exit terms with compensated summation brings seven of the ten within the same floor. The remaining three are all on 321492's lower-grade donor. The largest remaining discrepancy is 7.73 × 10⁻¹⁵ m³. A small absolute number does not excuse a failed comparison against the premeasured tolerance.

[The event trace](EVENTS.md) checks each actual update in the eight affected configurations. The instrumented and original states, edge transfers and solver metrics agree exactly. Record each sending stock u, receiving stock v and amount x immediately before the transfer and both stocks afterward. At an open face the receiving stock is that face's export counter. Represent every logged value by an integer multiple of the smallest positive binary64 increment. The two local signed gains are

    debit gain  = u_after − u_before + x
    credit gain = v_after − v_before − x

Over 35,208 transfers, including 34,912 in the ten failing intervals, the signed gains account for every unit of the difference between the exact sums of the represented inventories. No unobserved transfer remains. In 139 events the receiving addition had no effect at binary64 precision. The greatest such amount was 8.32 × 10⁻²² m³. No sender subtraction vanished. Applying those same volumes to exact inventories yields no negative stock during the checked intervals.

This separates errors of final summation from precision lost during updates. The exact inventories are a diagnostic that holds the event sequence fixed. A future solver could preserve small per-cell increments with an explicit remainder account and test the resulting head feedback on closed controls and these short intervals. The original ten failures stand.

**Arithmetic** · [281115 events](evidence/281115-events.json) · [321492 events](evidence/321492-events.json) · [Independent trace implementation](events.py)

**Data** · [281115 inlet](evidence/281115-inlet.json) · [321492 inlet](evidence/321492-inlet.json) · [281115 fixed pool](evidence/281115-release.json) · [321492 fixed pool](evidence/321492-release.json)
