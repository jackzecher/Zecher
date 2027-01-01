# A daily discharge is only one part of the inlet condition

[Selection and boundary law](METHOD.md#finite-incoming-supply) · [Tributary inventory](TRIBUTARIES.md) · [Entry bounds](ENTRY.md) · [Larger domains](NESTED.md)

The calculations start dry. They spend 120 seconds of the [S1 daily mean](../seasons/METHOD.md) on the largest eligible entering tributary by original annual flow. The exterior donor's dry bed elevation is a ceiling on delivery head. The two perimeter legs at the receiving vertex share a single delivery head at each step. This combination of exposure, head and opening is a hypothesis. S1 supplies a daily volume and a routed graph. It gives neither a local wetted cross section nor a subdaily pressure history.

Only 14 of the 16 selected 60 m windows have an eligible tributary. On 281115 the highest Q and lowest grade selections share original donor 86881. Two exterior arcs contribute and neither is an ordinary exposed donor. This excludes four primary runs and nine sensitivities, including the 120 m highest Q case. The original interior site's day-268 mean of 81.29 m³/s is left out of the solver. Reintroducing that volume there would bypass the very upstream transition that needs explanation.

## Each daily source

The two rates are in m³/s and refer to the selected exterior point. Admission is relative to the amount offered before shutoff. The exit share includes all crossings of the perimeter through 180 s, divided by the amount offered. A displayed 100% can include small residual storage or unspent supply. Distance is a lower bound on displacement from the original receiving vertex for **every** part of the direct inflow on day 268.

| Seed | Selection | Day 54 | Day 268 | Day 268 admitted | Day 268 exited | Minimum displacement (m) |
|---|---|---:|---:|---:|---:|---:|
| 281115 | Draw 1 | 0.00960 | 0.494 | 100% | 100% | 0 |
| 281115 | Draw 2 | 0.0000215 | 0.0678 | 100% | 100% | 0 |
| 281115 | Draw 3 | 0.0000563 | 0.0574 | 100% | 100% | 15.51 |
| 281115 | Draw 4 | 0.000439 | 0.0469 | 100% | 100% | 15.30 |
| 281115 | Highest Q | — | — | — | — | — |
| 281115 | Steepest bank | 0.00108 | 0.130 | 100% | 100% | 19.64 |
| 281115 | Peak Q × slope | 0.0619 | 7.60 | 100% | 100% | 0 |
| 281115 | Low grade | — | — | — | — | — |
| 321492 | Draw 1 | 0.00880 | 2.02 | 100% | 98.87% | 0 |
| 321492 | Draw 2 | 0.00109 | 0.110 | 100% | 100% | 0 |
| 321492 | Draw 3 | 0.00116 | 0.254 | 100% | 100% | 0 |
| 321492 | Draw 4 | 0.00119 | 0.158 | 100% | 100% | 19.71 |
| 321492 | Highest Q | 0.155 | 22.02 | 70.92% | 70.73% | 0 |
| 321492 | Steepest bank | 0.0107 | 0.565 | 100% | 100% | 11.15 |
| 321492 | Peak Q × slope | 0.142 | 16.02 | 100% | 100% | 3.99 |
| 321492 | Low grade | 0.00279 | 0.256 | 3.01% | 2.21% | 0 |

Day 54 starts the longest meteorological dry spell. Its 14 eligible cases all admit the offered volume. Low grade on 321492 still has 31.01% of that volume inside at 180 s. Day 268 has the largest regional weather total after the two spin-up years. The [S1 sensitivity study](../seasons/REFINEMENT.md) finds substantial routing errors, so these are tests of the archived rates, without a claim that those rates are accurate. No scheduled input follows 120 s and withheld water stays outside. At highest Q on 321492, 2,642.14 m³ is available, 1,873.77 m³ enters, 1,868.78 m³ leaves and 4.98 m³ remains. The time to export half the offered water is 111.65 s. The low-grade trial never reaches even 10% of its offer by 180 s.

**Coverage of the original hydrograph.** The [S1 inventory](evidence/source-shares.csv) shows that on day 268 pond 93178 supplies 81.28884 of 81.29118 m³/s at the highest-flow crossing on 281115. Pond 193556 supplies 22.01593 of 22.28565 m³/s at the low-grade crossing on 321492. At low grade on 321492 the 0.256 m³/s selected inflow is only 1.15% of the original target's 22.286 m³/s. The admitted 0.925 m³ in 120 s is only 0.035% of 120 s at that target rate. This also happens to be the only primary case with a continuous path from the original inlet to another perimeter edge at shutoff. Its physical relevance is sharply limited by what the source excludes.

## When delivery moves downhill

A common head over the two legs can admit the entire supply in a low part of one leg without ever reaching the original crossing point. Grant the receiving triangle **all** its eventual gross erosion before the start of each observation interval, and put that entire lowering at whichever corner is most favorable. Even under this bound the peak delivery head misses the nominated vertex on seven day-54 and six day-268 primaries. The [complete entry observations](evidence/entry.csv) count 39 positive lower bounds across all 91 daily runs.

On day 268, five of the fourteen primaries admit all their water at least 10 m away. On 281115 at the steepest bank, the most favorable vertex margin is −8.32 m and the mean displacement lies between 20.26 and 20.51 m. Draw 4 on 321492 has a margin of −11.52 m. At 321492's peak Q × slope, at least 91.12% of the supply enters more than 10 m away. The mean displacement is at least 16.97 m, even though the minimum possible displacement is 3.99 m. Water can subsequently approach the original vertex from inside. A zero lower bound leaves direct contact unverified.

## Let the larger patch supply the same perimeter

In the registered 120 m cases the exterior source is chosen again. Every original 60 m triangle and edge is matched to the larger domain. No new delivery is made at the inner perimeter. The table reports the larger experiment through 180 s. On each inner subedge subtract cumulative outflow from cumulative inflow, then add positive differences only. Use this same **net inward by edge** calculation separately for each solid class. This avoids counting same-edge recirculation twice. Returning water on a different edge can still make the inward total exceed original admission.

| Case | Larger offer (m³) | Admitted (m³) | Inner inflow (m³) | On original legs | On subedges touching vertex | Mean distance bound (m) | Inner solids (m³) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 draw 1 | 55.47 | 55.47 | 55.43 | 100% | 100% | 0–8.91 | 0.0926 |
| 281115 steepest bank | 12.25 | 12.25 | 12.63 | 78.95% | 57.08% | 9.48–19.86 | 0.00264 |
| 281115 peak Q × slope | 888.93 | 888.93 | 805.92 | 89.54% | 60.14% | 4.73–13.46 | 1.879 |
| 281115 highest Q | — | — | — | — | — | — | — |
| 321492 draw 1 | 241.67 | 241.67 | 241.29 | 100.00% | 96.84% | 0.37–11.82 | 0.128 |
| 321492 steepest bank | 37.46 | 37.46 | 37.45 | 67.77% | 42.60% | 7.17–15.00 | 0.114 |
| 321492 peak Q × slope | 1,909.05 | 1,909.05 | 1,909.02 | 61.01% | 33.50% | 11.98–20.23 | 4.584 |
| 321492 highest Q | 30.40 | 0.0413 | 0.00841 | 98.54% | 96.18% | 0.75–10.20 | $2.33\times10^{-10}$ |

On 321492 at peak Q × slope the two exterior offers differ by less than 1%. In the larger run 39% of water and 40% of solid enter the inner domain outside the two formerly selected legs. In the smaller run no sediment is supplied to either leg. The additional terrain changes both the water distribution and the available load. At highest Q the much larger change of tributary, from 193546 to 200158, makes a direct comparison of the two rates misleading. The largest inner cumulative water discrepancy in the compact records is $9.24\times10^{-14}$ m³. Neither grain class exceeds $2.72\times10^{-16}$ m³.

[Inner budgets](evidence/perimeter.csv) · [Each perimeter edge](evidence/perimeter-faces.csv.gz) · [Larger domain observer](nested.py)

## Outflow back through the inlet

The primary inlet admits inward flow only during supply. Open both original legs also to dry exterior discharge immediately after injection at each step. Five of the seven wet-day comparisons have unchanged aggregate allocations. At 321492's peak Q × slope, 444.58 m³ now leaves by those legs. The exit centroid moves 25.94 m and the total variation of allocation is 22.93% of funding. At highest Q the corresponding values are 387.75 m³, 16.88 m and 14.37%.

In the peak-product case 444.57 m³ of **all** perimeter exports occur with negative final outward velocity. At highest Q this volume is 387.75 m³. The gravity wave term at a dry exterior can still transfer water outward while the advective velocity points inward. It also accounts for 19.76% of all exports in the low-grade primary. This sensitivity exposes a limitation of using a dry exterior beside active delivery.

[Route sensitivity](SENSITIVITY.md) · [Back to the experiment](README.md)
