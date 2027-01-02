# A connected wet path still misses 314 m³ across the partition

![Submerged polygons and independently measured triangular water balances on the fixed 193556 partition](evidence/partition.jpg)

Take the [same 114 source-side triangles and 31 separating faces](../join/evidence/partition.csv) at 193556 on seed 321492, day 268. This is the original 60 m window with two subdivisions along each native edge. The cut is frozen across both clocks even when it no longer minimizes the head bound. The solver has no knowledge of the partition.

Let $I$ be admitted volume, $O$ all other perimeter output on that side, and $\Delta V$ its change in geometric water storage. The required mean outward crossing is $(I-O-\Delta V)/\Delta t$. The independently measured crossing is the signed sum of side discharge integrals over every accepted step, divided by the same duration. Their difference is the sum of local water residuals inside the cut per unit time. Positive values mean the stored water and boundary budget require more net discharge than the trace delivered.

## From a dry gap to a wet crossing

With the 50 ms clock, both 1 and 10 s observations have zero wet width and zero through-flow. The [previous calculation](../join/evidence/partition.csv) already reported wet widths of 10.01 and 18.19 m, with negligible water. The moving front removes this early numerical connection. From 10 to 30 s, the measured crossing then points **back toward the inlet** even though net water must leave.

| Interval (s) | Wet width at end (m) | Required (m³/s) | Measured (m³/s) | Difference (m³/s) | Difference at 25 ms (m³/s) |
|---|---:|---:|---:|---:|---:|
| 0–1 | 0 | ≈0 | 0 | ≈0 | ≈0 |
| 1–10 | 0 | ≈0 | 0 | ≈0 | ≈0 |
| 10–30 | 29.579 | +0.09907 | −0.04270 | +0.14177 | +0.14251 |
| 30–120 | 105.427 | +12.31326 | +8.81935 | +3.49391 | +3.49389 |
| 120–180 | 97.770 | +11.28119 | +9.04753 | +2.23366 | +2.23287 |

During 30–120 s the [inside account](evidence/fixed.csv.gz) gains 433.967 m³ of storage from 1,542.160 m³ admitted, with no other exterior loss. Of the 1,108.193 m³ required to leave across the cut, only 793.741 m³ appear there. The missing 314.452 m³ amount to 28.4% of the required crossing. The earlier discrepancy was 3.51032 m³/s. Halving the clock changes the new discrepancy by just 0.000021 m³/s.

The [individual faces](evidence/segments.csv.gz) show competing flow directions. During 10–30 s, edge 143 carries a mean +0.17792 m³/s while edge 142 carries −0.18509 m³/s. The eight positive net contributions sum to +0.17916 m³/s, the three negative ones to −0.22186 m³/s. During 30–120 s, nine positive mean contributions sum to 10.44515 m³/s and six negative ones to −1.62580 m³/s. The dominant outgoing edges are then 99 and 65. These opposing currents are outputs of a model that misses local conservation. They cannot certify physical recirculation.

## What cannot explain the discrepancy

* **Changing storage shares.** Split the change assigned to each triangle into the [change of vertex inventory and change of its geometric share](TRIALS.md#where-could-the-physical-triangles-get-the-water). The second term inside this cut is negligible in the 10–30 s interval. It is −0.20945 m³/s during 30–120 s. Even omitting that term would leave +3.28447 m³/s unexplained. The endpoints alone cannot recover any individual substep.
* **No room for flow.** At shutoff, 15 edges carry a combined wet section of 13.279 m². Their summed conditional steady bound is 71.53 m³/s at actual depth and 360.94 m³/s with freely optimized depths under the same head. This cut alone does not impose a low capacity at shutoff. Such instantaneous upper bounds give no guarantee of route continuity, delivery over the preceding interval or available reservoir head.
* **Comparing a snapshot with a mean.** The instantaneous trace at 120 s is 13.01148 m³/s. Comparing that rate with the earlier storage change would conceal the actual shortfall. The tabulated measured rate integrates every accepted step, including outward and inward motion.
* **The supply condition alone.** After shutoff, the source-side store falls by 720.537 m³ and the remaining perimeter releases 43.666 m³ during recovery. Even without admission, a further 134.020 m³ are missing across the cut. The earlier signal is not confined to times with positive supply.
