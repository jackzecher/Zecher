# Where does a finite pulse go?

**Water leaves the mapped corridor, sometimes returns, and can settle much of its load before reaching the outer boundary.** The result depends on the inlet, time step and available space downstream. A line of steepest descent predicts some exits better, and misses others. A displaced exit alone does not establish a different marine destination.

[Original plan](PLAN.md) · [Equations and controls](METHOD.md#water-and-sediment-on-actual-planes) · [Downstream continuation](CONTINUATION.md) · [Outlet challenge](DIVERSION.md) · [Refinement](REFINE.md) · [Numerical audit](ROUNDING.md)

## A pulse on the archived triangles

Supply an ordinary donor's original rate for 120 s, then observe 240 s with zero input. Make no change to the bed. The source is shared by angle among triangles incident on the emitter, without telling them the mapped river direction. Integrate partially submerged triangles and partly wet edges. Water and suspended solids leaving a pool debit that same pool. Incoming material either remains in suspension, settles locally, or passes through further exchanges. The external source carries 20 and 200 µm quartz at 0.0001 volume fraction each. Deposited material remains on a fixed-bed ledger.

Use the component of exposed triangles connected to the emitter within a centroid radius of 60 or 120 m. Open boundaries allow export with no outside pressure. The reference comparison below uses four equal intervals per original edge, a 0.5 s step and the G13 Manning coefficient of 0.043. This gives 16 similar children per original triangle. The two radii select native triangles, so their boundaries are irregular.

The original eight selections on each island comprise four length-weighted draws, the highest rate, the greatest transverse fall per horizontal metre, the greatest product of rate and transverse fall, and the highest rate on positive grade below 0.02. The highest rate and the last selection on 281115 coincide. The repeat stays in all summaries. These deliberately difficult cases describe 15 distinct emitters. They cannot estimate island prevalence.

### Three different measurements

* **Outside the corridor** means beyond the original straight route and nominal radii before first perimeter contact. A boundary face that lies entirely outside supplies a lower bound on outgoing volume there. Add ambiguous faces for the upper bound. The same construction on triangles bounds deposited material. Each share uses the entire input of its own substance as denominator.
* **Exit error** measures distance to the point where a forecast first touches the perimeter. For each exiting face the distance from its flux centroid gives the lower bound. The farther endpoint gives the upper bound. The table averages by actual outgoing water volume. A smaller distance can still represent a serious miss.
* **Destination** follows the boundary exit downhill, first to the lower endpoint of the native edge, then by one of the measured network graphs. Reentry or an unresolved interface keeps the corresponding volume in its own account. There is no second input to the annual network.

## Opposite conclusions on the same island

| 60 m trial | Q (m³/s) | Water certainly outside | Fine deposit certainly outside | Sand deposit certainly outside | Edge error (m) | Plane error (m) |
|---|---:|---:|---:|---:|---:|---:|
| 281115, steepest side | 0.00995 | 95.2% | 9.4% | 40.7% | 18.85–20.25 | 10.29–14.03 |
| 281115, largest product | 0.37573 | 95.4% | 2.4% | 25.8% | 13.21–16.07 | 16.23–19.16 |
| 321492, steepest side | 0.04523 | 94.1% | 22.9% | 48.5% | 19.24–20.40 | 14.24–15.92 |
| 321492, largest product | 0.83413 | 74.2% | 12.5% | 36.2% | 13.66–14.37 | 10.15–11.35 |

![Steepest side on 281115. Point routes diverge, and the water and settling load follow several faces.](evidence/281115-peakCross.svg)

The first case favors the path across the planes. Its best possible mean distance is still over 10 m from the pulse. Forced storage inserts the water at a mean potential equivalent to 3.44 m below the emitter, with a 2.06 m shift in its horizontal first moment. This is a severe inlet error in the model comparison.

![Largest product on 281115. The original edge predicts a nearer exit despite extensive spill.](evidence/281115-peakProduct.svg)

The second case favors the original edge even though 95.4% of input exits outside the nominal strip. On 321492 both corresponding comparisons favor the plane path. See [the steepest side](evidence/321492-peakCross.svg) and [the largest product](evidence/321492-peakProduct.svg). All four pairs of point forecasts coincide at their 120 m perimeter.

Across the sixteen 60 m selections, ten forecasts coincide. Disjoint distance intervals favor planes in four selections and original edges in two. Five have a lower bound above 50% for export outside the old route. On the 120 m domains fourteen forecasts coincide and two favor planes. One of those two, draw4 on 321492, favors the edge at 60 m. At 60 m, removing friction makes one edge advantage and one plane advantage ambiguous. Quadrupling the input also makes the plane advantage at the lower-grade 321492 selection ambiguous.

| Median at 60 m | 281115 | 321492 |
|---|---:|---:|
| Input water already exported by 120 s | 67.0% | 55.9% |
| Input fine grains settled by 360 s | 18.3% | 41.9% |
| Input sand settled by 360 s | 99.63% | >99.99% |
| Fine deposit certainly outside as share of input fine grains | 8.4% | 10.3% |
| Sand deposit certainly outside as share of input sand | 5.5% | 8.4% |
| Horizontal shift of supplied water | 1.70 m | 1.36 m |
| Inlet angle still below emitter elevation at 120 s | 39.6% | 48.4% |
| Largest active surface jump at 120 s | 0.156 m | 0.267 m |
| Additional implicit dissipation as share of total potential release | 4.51% | 5.50% |

All sixteen reference patches have a jump above 5 cm at shutoff. The maxima reach 0.874 and 0.425 m. At peak Q on 281115, input equivalent to 528.47 m³ in two minutes requires a mean potential 0.739 m above the emitter. Additional implicit dissipation accounts for 53.3% of the potential release. Energy cannot be assumed to be available at a jet downstream.

## What a second perimeter reveals

[The nested test](CONTINUATION.md) embeds the same inner triangles inside the larger domain. During each phase the inner balance receives the external source and any return from the annulus. The annulus receives gross outward transfer and loses returns to the interior. Each region books its own open exits, settling and change in storage. The largest relative imbalance across both regions and all three materials is below 2.7 × 10⁻¹⁴ in the original sample.

* At the steepest side on 281115, 1.19339 m³ enters. Across the inner edge, 1.31115 m³ goes out and 0.11776 m³ returns, equal to 109.87% and 9.87% of input. Counting gross crossings as new sources would create water. Almost all of the water exits the larger domain, but only 24.38% of input has a resolved continuation to the original marine node. The remaining 75.62% reaches an interface. The larger domain also retains 50.25% of the fine grains as deposit, compared with 12.96% inside the isolated small domain.
* At draw1 on 321492, an isolated 60 m domain exports 91.63% of a 13.16921 m³ input. With the annulus present 90.91% transfers out of the inner region, yet only 0.00003337 m³ leaves the full domain by 360 s. The remaining 13.16918 m³ is stored. Moving the open boundary completely changes the interpretation of delivery.
* For the original sixteen choices, both steady trajectories start with the same first marine identity per emitter. None of their outer exports has a resolved continuation to a different first marine node under either rule. At several sites most of the export is unresolved. Passive transfer downstream of the perimeter assumes no further settling. It bounds direct delivery of the remaining suspension with no new entrainment.

## Can changing the downstream rule change a destination?

The original emitter choices contain no conflict in first marine node identity. A [separate challenge](DIVERSION.md) uses the complete exposed one-ring requirement and selects only mapped donors on which the two *annual* graphs disagree. Select the greatest original rate, the greatest rate common to the two graphs and the largest separation of the receiving nodes. The first two choices coincide on both islands. All three selections remain in each island's evidence.

| Development seed | Ordinary donors with complete fan | Different first marine node | Still above old cutoff on new graph | Median separation | Greatest separation |
|---|---:|---:|---:|---:|---:|
| 281115 | 14,820 | 113 | 66 | 19.37 m | 52.44 m |
| 321492 | 9,996 | 184 | 113 | 85.75 m | 108.87 m |

Before requiring a complete exposed fan, 125 / 186 ordinary donors show a conflict. These are mostly local changes among shoreline nodes. No eligible separation exceeds 250 m. The deliberately challenging pulse sample retains the original Q. On donor 757458 the annual alternative would carry 0.00772 m³/s, below the 0.008 m³/s mapping cutoff.

| Seed and donor | Input water | Water out, 60 m | Water out, 120 m | Fine grains deposited, 120 m | Main fate of 120 m export |
|---|---:|---:|---:|---:|---|
| 281115 · 191730 | 6.777 m³ | 100% | 100% | 17.43% | Unresolved interface |
| 281115 · 757458 | 0.982 m³ | 100% | 99.96% | 96.91% | Different downstream destinations |
| 321492 · 91505 | 4.921 m³ | 8.05% | 8.05% | 99.60% | Unresolved interface |
| 321492 · 91503 | 4.857 m³ | 21.69% | 0.00161% | 99.14% | Unresolved interface |

The strong counterexample is **281115 donor 757458**. The two first-contact distance intervals overlap at 120 m. The same exported water, about 0.982 m³, has radically different terminal assignments under the two downstream rules.

* After descending to the lower endpoint of each exiting edge, the original graph sends 55.84% of input to the original marine node 763597 and 44.12% to a third node 763626. The remaining minute deliveries are retained in the outlet array. Their main loads of fine suspension are respectively 2.04% and 1.05% of input solids in that class.
* Continuing over the planes instead sends 99.75% of input water and 3.09% of the initial fine load to node 763617, the annual alternative. Another 0.209% of water reaches 763643. The local phase leaves 0.0004055 m³ of water stored and essentially all the sand deposited.

On 321492 the greatest-separation case stores 4.856745 m³ of water. Its two continuations record just 6.27 × 10⁻³⁶ m³ at the original marine node. The other 0.00007815 m³ of outflow reaches an unresolved interface. Such a computed trace cannot establish a physical outlet. All balances, minor deliveries, reentries and uncertainties are in the [281115](evidence/281115-diversion.json) and [321492](evidence/321492-diversion.json) accounts.

## Numerical sensitivity

The first 240 trials test both radii, one, two and four subdivisions along each edge, 1 s and 0.5 s steps, plus three perturbations on the finer 60 m domain. Changes below are maxima of paired absolute differences across the sixteen selections. All percentage entries are percentage points of the relevant input. Bounds on certain export can change both because the flow changes and because finer cells narrow the ambiguous region.

| Paired perturbation | Water out by 120 s | Water out by 360 s | Fine grains settled | Sand settled | Peak jump at 120 s |
|---|---:|---:|---:|---:|---:|
| 60 to 120 m | 58.60 | 91.63 | 45.17 | 2.62 | 0.012 m |
| 1 to 0.5 s | 9.85 | 12.14 | 3.89 | 1.34 | 0.362 m |
| Two to four subdivisions | 21.36 | 12.43 | 20.19 | 9.81 | 0.113 m |
| Remove friction | 45.76 | 10.86 | 33.65 | 2.83 | 0.073 m |
| Quadruple input | 5.71 | 5.82 | 28.42 | 14.81 | 0.494 m |
| Reverse initial edge order | 0.22 | <0.01 | <0.01 | <0.01 | 0.201 m |

Changing the order barely affects the total exports here but can substantially change the instantaneous head jump. The original records measure jumps at the two observation times. Larger jumps between observations can go undetected.

### A finer mesh shrinks the source but changes the hydrograph

The [additional 24 trials](REFINE.md) retain the original physical planes. Each arrow sequence uses four, eight and sixteen divisions of a native edge at steps of 0.5, 0.25 and 0.125 s. Values are rounded here. The complete tables include the intermediate time control at eight divisions and 0.5 s.

| Site | Shift of source centroid (m) | Largest jump at 120 s (m) | Fine grains deposited (%) | Water out by 360 s (%) |
|---|---|---|---|---|
| 281115 draw1 | 1.503 → 0.603 → 0.172 | 0.141 → 0.127 → 0.113 | 40.7 → 53.7 → 67.9 | 100 → 100 → 100 |
| 281115 steepest side | 2.060 → 1.005 → 0.481 | 0.415 → 0.309 → 0.229 | 13.0 → 21.1 → 33.2 | 100 → 100 → 100 |
| 281115 largest product | 2.156 → 0.872 → 0.332 | 0.874 → 0.632 → 0.416 | 8.0 → 11.1 → 14.6 | 100 → 100 → 100 |
| 281115 highest Q | 0.080 → 0.042 → 0.021 | 0.149 → 0.203 → 0.380 | 18.3 → 19.6 → 20.3 | 78.2 → 65.0 → 49.4 |
| 321492 draw1 | 0.826 → 0.093 → 0.034 | 0.153 → 0.080 → 0.043 | 75.7 → 73.7 → 74.9 | 91.6 → 88.3 → 77.0 |
| 321492 steepest side | 1.105 → 0.504 → 0.219 | 0.407 → 0.307 → 0.240 | 39.6 → 59.9 → 76.6 | 100 → 100 → 100 |
| 321492 largest product | 1.621 → 0.420 → 0.030 | 0.391 → 0.298 → 0.308 | 24.3 → 30.4 → 35.9 | 100 → 100 → 99.9 |
| 321492 highest Q | 0.224 → 0.156 → 0.079 | 0.425 → 0.292 → 0.181 | 7.5 → 8.0 → 10.2 | 100 → 100 → 100 |

Six of eight selections reduce both source shift and head jump at every refinement. Seven of eight still exceed the 5 cm jump screen at sixteen divisions. The final change in water already exported by 120 s grows relative to the preceding change in seven selections. The final change in fine deposition grows in four. At eight divisions, changing only the step from 0.5 to 0.25 s can alter final water export by 14.60 percentage points and the instantaneous jump by 0.248 m.

All eight point comparisons retain their 60 m decisions through the paired refinements. In particular, 281115's steepest side now gives 7.76–8.64 m for the plane prediction against 19.86–20.17 m on the edge. At its largest product the original edge wins by 12.44–13.13 m against 17.01–17.70 m. At least 99.2% and 99.9% of the corresponding water inputs now exit beyond the original corridor. Agreement on the better forecast coexists with poor positional accuracy and changes in the timing and fate of the load.

The angular source changes its **physical support** when a triangle is divided. [The inlet experiment](INLET_RESULTS.md) tests whether even the entire input could wet the emitter at a common level, releases connected pools that fit its energy account, and then holds their geometry fixed across meshes.

## What the material and energy ledgers can establish

The primary 264 runs have a largest relative patch discrepancy below 1.23 × 10⁻¹⁰ across the two intervals and three substances. The maximum sum of the unresolved implicit brackets in one run is 8.42 × 10⁻⁹ m³. A bracket is recorded when a root lies below the numerical resolution of the current volume. This bounds uncertainty in the reported exchanges along that trajectory. It cannot bound the effects of perturbed earlier states.

### Small dry-out increments

The initial 240 runs flagged 41 / 19 individual triangle, material and interval ratios above 0.1%. The additional refinements add 25 / 7 and the diversion challenge adds 1 / 0. All 93 occur after shutoff. Ninety involve sand and three involve fine grains. A relative error can reach one after the remaining transferable inventory becomes tiny. The [independent replay](ROUNDING.md) preserves every flag and tests the cause.

A deposit counter originally accumulated across both phases. Subtracting two nearly equal totals can lose the later increment. For instance, in a 281115 refined cell with 6.68 × 10⁻³⁰ m³ sand deposited earlier, a later throughput of 1.82 × 10⁻⁴³ m³ has an apparent 8.00% error. Initialize just the passive recovery deposit account at zero and preserve the earlier deposit separately. The ratio falls to 2.12 × 10⁻¹⁶. The final water, mobile grains and edge transfers reproduce exactly.

Across the 27 replayed scenarios, the largest absolute discrepancy in a flagged cell is 1.57 × 10⁻²⁷ m³. The closed-control cell floors measured before the original pulse tests are 1.22124533 × 10⁻¹⁵ m³ for water, 2.77826807 × 10⁻¹⁹ m³ for fine solids and 1.20278679 × 10⁻¹⁹ m³ for sand. The original flags lie below their respective floors. With separate counters no recovery cell exceeds 0.1% even without a floor. The largest relative residual over those recoveries is below 4 × 10⁻¹⁴. Regrouping the passive deposit totals itself changes the last bits of some final deposits, by at most 4.34 × 10⁻¹⁹ m³.

### A ratio near underflow

The face law imposes d ≥ 2e/3 for available head e. Since d(e − d) decreases on this interval, outgoing momentum per density cannot exceed 4ge²/9 per unit width, or 8/9 of the hydrostatic force. The highest measured ratios were 1.0 / 0.9 on frictionless trials. The [instrumented replay](rounding.py) records the exact arguments at each outlying maximum and independently computes the pressure and momentum with 70 decimal digits. All five anomalous maxima evaluate to 8/9. Each pressure and momentum differs from the independent value by less than half a subnormal step. For example, one calculated pressure divided by density is 7.57 × 10⁻³²³ m⁴/s² at just 1.70 × 10⁻¹⁰⁸ m maximum depth. Pressure and momentum are then represented by only a few steps of the smallest subnormal binary64 number. The reported large ratios remain in the observations. The numerical solver imposes no minimum positive depth.

The forced-pulse checks apply only to the stated surface-water and suspended-solid experiment. The [fixed initial pools](INLET_RESULTS.md) have additional short-time budget failures which are retained separately. Neither run closes formation rock inventories or resolves moving water contact for a viewer.

**Audit records** · [281115 checks](evidence/281115-rounding.json) · [281115 flagged cells](evidence/281115-cells-0.json) · [321492 checks](evidence/321492-rounding.json) · [321492 flagged cells](evidence/321492-cells-0.json)

**Data** · [281115 pulse table](evidence/281115-pulses.csv) · [321492 pulse table](evidence/321492-pulses.csv) · [281115 comparisons](evidence/281115-pulses.json) · [321492 comparisons](evidence/321492-pulses.json) · [281115 nested accounts](evidence/281115-nested.json) · [321492 nested accounts](evidence/321492-nested.json) · [Replay](REPLAY.md)
