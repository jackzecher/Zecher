# Can an uncut section carry the archived rate?

The [native bank comparison](README.md) measures an elevation difference at an endpoint. A section with no such difference can still have nowhere to hold a flowing layer. These two tests ask what head the geometry would require before incision, and how the answer changes if the previous measured section supplies head.

## An upper bound at a prescribed total head

Follow [the first energy protocol](ENERGY.md). Walk a line perpendicular to the route across every intersected native plane. On each side take the highest bed between the axis and the specified offset, including the axis itself. The lower of these two crests is C. In the first test set the ceiling on **total** head E equal to C.

At a lateral position x with bed z, a hydrostatic strip with depth d and downstream speed u must satisfy

    z + d + u²/(2g) ≤ E

For z below E, maximizing (d u)² gives d = 2(E − z)/3. Thus the maximum flow per unit width is √(8g/27) (E − z)^(3/2). Dry positions contribute zero. This optimistic calculation allows each strip to choose its own depth and speed with zero friction. Integrate the wetted part of each linear segment exactly. For length L and available heads a and b at the wet ends, the integral divided by √(8g/27) is

    (2 L/5) (a^(5/2) − b^(5/2)) / (a − b)

At a = b the result is L a^(3/2). [The implementation](energy.cpp) factors the powers to handle nearly equal ends. The first integral counts every wetted strip, even a depression behind an intervening ridge. The second stops at the first point with z ≥ E moving out from the axis. If the axis itself is at the ceiling the connected result is zero.

Invert the first integral by bracketing total head between the lowest bed and the highest bed plus the head required over a flat section of the same full width. The maximum relative mismatch in the recovered nominal rate is less than 9 × 10⁻¹². [Controls](test_energy.py) exercise equal elevations, disconnected pockets, rotation, a triangular channel and independent integration.

| Original rate and radius | 281115 edge | 281115 planes | 321492 edge | 321492 planes |
|---|---:|---:|---:|---:|
| Stations | 45,735 | 45,735 | 30,744 | 30,744 |
| Median crest rise above axis | 19.4 mm | 21.8 mm | 15.4 mm | 19.2 mm |
| No crest rise above 1 nm | 13,366 | 11,706 | 10,626 | 9,330 |
| Insufficient even on all strips | 41,191 | 41,820 | 27,258 | 27,812 |
| Insufficient on axis-connected strips | 42,099 | 41,855 | 28,047 | 27,833 |
| Enough only with disconnected strips | 908 | 35 | 789 | 21 |
| Median connected bound as share of Q | 4.9% | 5.9% | 3.3% | 4.6% |
| Median all-strip head required above C | 49.4 mm | 48.6 mm | 49.7 mm | 49.4 mm |

Crossing faces reduces the connected failure count by 244 / 214, with zero newly failing stations on this measure at the original width. Counting all strips reverses the sign. A displaced axis can leave fewer disconnected pockets to count as available conveyance. Both alternatives fail the sufficiency test.

At the quarter station of 281115 donor 119965 the radius is 7.313 m. The bed rises just 14.3 mm to the lower crest. Even the all-strip bound passes only 0.00864 m³/s of the archived 4.398 m³/s. Its required head exceeds C by 0.446 m. On 321492 donor 430764 a 3.584 m radius and 4.84 mm rise allow 0.000824 m³/s against 0.981 m³/s, with a 0.282 m excess. The two routes coincide on these severe sections.

### Does lateral extent change that inference?

Each arrow runs from edge to planes. The counts use the same original donor and rate, paired by path fraction. The percentages use each graph's recomputed supply and mapping cutoff, weighting by discharge times length. They describe the *share of stations by weight* failing the connected test. A very small shortfall counts as a failure, so these percentages cannot be interpreted as missing discharge.

| Offset each side | 281115 count | 281115 weighted | 321492 count | 321492 weighted |
|---|---:|---:|---:|---:|
| 1 m | 38,151 → 37,623 | 98.14 → 98.41% | 25,131 → 24,680 | 95.36 → 96.01% |
| 5 m | 19,547 → 17,561 | 67.91 → 69.06% | 13,646 → 12,090 | 51.31 → 53.49% |
| 20 m | 11,252 → 5,193 | 8.85 → 6.59% | 8,766 → 4,291 | 15.47 → 11.36% |

The 20 m comparison improves both counts and weighted shares, with 555 / 488 newly failing paired stations. Smaller offsets improve paired counts while worsening the recomputed weighted share. A favorable count under fixed demand is therefore a weak test of the rerouted network.

## Carry head from the preceding section

Total head can exceed a lateral crest while the water surface stays below it. The earlier ceiling alone cannot prove that a reach spills. Follow [the second energy protocol](TRANSFER.md). Keep Q constant between the quarter and midpoint and between the midpoint and three-quarter stations on each original donor. Repeat along the downhill path fractions at the original radii and Q. Do not assume losses along either path.

For upstream bed at the axis B and trial stage H, integrate the submerged interval connected to the axis to get area A(H). The incoming head for a uniform speed is

    E = H + (Q/A(H))² / (2g)

Use H = B plus 5, 10 or 20 cm, then half and all the measured rise from B to C. A fixed-depth assumption can exceed its own crest. Keep that as a flagged sensitivity case and exclude it from the count contained at both stations. A rise of at most 1 nm supplies no usable area to the crest-based trials. A separate input uses the water level and area interpolated from the original curved and incised G13 control tables. This imposes a head from an incompatible channel as a stress test.

At the next station repeat both strip integrals at E. Also find the maximum for a single horizontal surface h ≤ min(C, E), using its own center-connected area and one uniform speed.

    Q_max = sup A(h) √(2g(E − h))

Between consecutive profile elevations the wetted endpoints stay on fixed segments, so A is at most quadratic in h. Examine both one-sided limits and the local maximum from 2 A′(h)(E − h) = A(h). Opening a pocket behind a ridge can cause a jump in A. The supremum includes limits that might require an arbitrarily small positive excess over that ridge. [Tests](test_transfer.py) compare this [piecewise solution](transfer.cpp) with prismatic controls, a disconnected trough and independent numerical maximization on 36 irregular profiles.

### What changes with the upstream condition?

There are 30,490 / 20,496 possible transfers. These rows count every pair whose upstream assumption has positive area, even those with an overtopped upstream stage. Each arrow compares original edges to descent across planes. The last column includes only cases whose upstream stage is within the native banks *and* whose downstream uniform-flow bound accommodates Q.

| Seed | Upstream stage | Missing area | Above upstream crest | Single-stage target fails | Possible at both |
|---|---|---:|---:|---:|---:|
| 281115 | 5 cm | 0 → 0 | 21,009 → 20,953 | 16,131 → 14,923 | 9,478 → 9,533 |
| 281115 | 10 cm | 0 → 0 | 24,819 → 24,785 | 17,188 → 15,977 | 5,669 → 5,703 |
| 281115 | 20 cm | 0 → 0 | 27,763 → 27,749 | 17,371 → 16,148 | 2,723 → 2,736 |
| 281115 | Half rise to C | 8,911 → 8,761 | 0 → 0 | 6 → 14 | 21,573 → 21,715 |
| 281115 | At C | 8,911 → 8,761 | 0 → 0 | 79 → 91 | 21,500 → 21,638 |
| 321492 | 5 cm | 0 → 0 | 14,541 → 14,484 | 11,451 → 10,445 | 5,955 → 6,012 |
| 321492 | 10 cm | 0 → 0 | 17,106 → 17,076 | 11,969 → 10,959 | 3,390 → 3,420 |
| 321492 | 20 cm | 0 → 0 | 18,930 → 18,919 | 11,975 → 10,957 | 1,566 → 1,577 |
| 321492 | Half rise to C | 7,084 → 6,960 | 0 → 0 | 0 → 7 | 13,412 → 13,529 |
| 321492 | At C | 7,084 → 6,960 | 0 → 0 | 50 → 57 | 13,362 → 13,479 |

At 10 cm only 8 / 22 original targets exceed even the all-strip bound under the assumed incoming head. Enforcing a single contained surface reveals thousands more failures. At C the opposite caveat dominates. Where the upstream area is available, the target very often has enough calculated energy. Among pairs valid on both routes the contained outcome at C never changes. The differences in counts come from new calculable areas.

**An assumed speed can supply arbitrary head to the equation.** At C, the median original upstream speed is 2.18 / 2.09 m/s but the 99th percentile is 168 / 156 m/s. On 281115, donor 602417 has just 1.72 µm rise to the lower crest. Passing 0.0104 m³/s through 2.86 × 10⁻⁷ m² would require 36,294 m/s. Donor 300655 on 321492 needs 88,065 m/s to carry 0.267 m³/s. Each next section then passes the calculation. No upstream supply of such energy has been demonstrated. Even the 5 cm assumption, which frequently exceeds the upstream crest, requires speeds up to 401 / 199 m/s.

### A head measured on the reconstructed controls

The original G13 tables yield median speeds of 0.480 / 0.459 m/s and maxima of 4.67 / 4.04 m/s. Transfer that total head to the next **uncut** station as a different boundary condition. Its upstream surface lies at or below the uncut bed on 11,204 / 7,802 edge pairs. This disallows interpreting the source as an existing native pool. It still tests how much a measured change of incoming head affects the answer.

| Target failures under reconstructed upstream head | 281115 edge | 281115 planes | 321492 edge | 321492 planes |
|---|---:|---:|---:|---:|
| All strips | 4,397 | 4,289 | 1,470 | 1,422 |
| Connected strips | 4,397 | 4,289 | 1,470 | 1,422 |
| Contained horizontal surface | 20,309 | 18,989 | 12,952 | 11,880 |

On donor 86881 of 281115 the upstream controlled area is 10.03 m² for 4.404 m³/s. Its head is 0.596 m above sea level. Applied at the next uncut station this permits at most 0.246 m³/s across all strips or 0.228 m³/s with one contained surface. Donor 193528 of 321492 has Q = 1.129 m³/s, but permits at most 0.788 or 0.357 m³/s respectively.

The local crest ceiling and the lossless upstream transfer bound different questions. The second can be very generous when the assumed source is thin. Neither proves that an actual channel carries a rate through successive stations. A successful alternative must explain its upstream depth and available energy, the route of any overflow and what happens to the other materials.

**Data** · [281115 crest ceiling](evidence/281115-capacity.json) · [321492 crest ceiling](evidence/321492-capacity.json) · [281115 upstream head](evidence/281115-transfer.json) · [321492 upstream head](evidence/321492-transfer.json)
