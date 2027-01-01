# Were the mobilized vertices underwater?

**Every one of the 1,882 original V1 bare singleton centres was dry and
draining at the start of the spreading solve.** None was connected to
the sea, flagged as a nearshore zone, ice-covered or even shallowly
ponded on the current bed. The same holds for all 394 covered centres.
The stored G13 mobilities still activated 1,867 bare centres.

I reran G13's priority flood on the exact incoming bed and ice. The
5 cm threshold is inherited from G13's open-water classification. A
positive depth identifies room for water. It cannot guarantee sustained
inundation. On a draining point the rerouted head equals ground height.
As a separate harness check, rerouting the finished terrain with G13's
final 5 m ice convention reproduced every final marine and routing-mode
flag. The closing-call test itself uses the unmodified formation ice.

## Activation and stock limits

Each ordered pair gives 281115 / 321492. The full-domain counts include
ocean and ice. The hill and lowland subsets are defined by the original
final **terrestrial** support, so a vertex can be wet on the incoming
bed and later dry. Wave exposure and head classes can overlap.

| Incoming classification of active vertices | Whole mesh | Below 200 m | 200–600 m |
|---|---:|---:|---:|
| All active | 339,272 / 324,585 | 30,852 / 28,200 | 33,410 / 23,113 |
| Marine | 257,912 / 261,934 | 211 / 110 | 0 / 0 |
| Grounded ice | 87 / 43 | 0 / 0 | 0 / 1 |
| Fresh standing water >5 cm | 754 / 732 | 189 / 291 | 1 / 0 |
| Positive depth ≤5 cm | 49 / 102 | 42 / 88 | 1 / 1 |
| Draining | 80,470 / 61,774 | 30,410 / 27,711 | 33,408 / 23,111 |
| Original wave zone | 260,364 / 264,955 | 1,439 / 1,680 | 0 / 0 |
| Draining or ≤5 cm outside wave zone | 78,230 / 59,156 | 29,374 / 26,488 | 33,409 / 23,112 |

Active means mobility above 0.03 m²/yr, mobility times duration above
5% of cell area and available depth above 0.1 mm. The solver includes
neighbours of these vertices, chooses face mobility from the higher
initial potential and computes transfers from the solved potential.
An included neighbour can send material even if it failed the initial
activation test.

The gross-flow witness in [water.py](water.py) matches the original raw
bed and stock bytes on each island. Of the 1,167 and 715 bare centres,
1,154 and 713 activated, 1,155 and 714 sent material and 1,104 and 686
hit the exact 99.9% stock cap. Those last counts include 1,087 and 673
of the 1,118 and 688 changes from at least 15 cm to at most 3 cm.
At the opposite extreme only 0 and 2 covered centres activated. Their
neighbours can supply them.

The activating head was determined on an earlier surface. Material
removed by a preceding process, including normal creep export, can
make that earlier head look like standing water. On the actual solve
input no fresh standing water exists at the bare centres. This
explains how nominally aquatic transport can dominate the modern
terrestrial appearance.

## Isolated counterfactual

The [registered exclusions](CONTROL.md) hold initial stocks, coefficients
on permitted donors, duration, wave potential, face law, solver and
volume limit fixed. Dry exclusion zeroes mobility outside the supplied
wave zone where current exposed non-marine depth is ≤5 cm. Ice exclusion
also blocks every face incident to the current grounded mask. The
joint run applies both exclusions. This one-sided test neither adds
missing ponds nor updates the mobility on retained wet points.

| Treatment | Hill jumps | Hill singletons | Lowland jumps | Lowland singletons |
|---|---:|---:|---:|---:|
| Original | 125,216 / 88,239 | 1,621 / 1,035 | 44,039 / 38,369 | 1,504 / 1,473 |
| Dry exclusion | 28,541 / 19,191 | 268 / 186 | 8,824 / 4,848 | 45 / 24 |
| Ice exclusion | 125,216 / 88,235 | 1,621 / 1,035 | 44,039 / 38,369 | 1,504 / 1,473 |
| Both | 28,541 / 19,187 | 268 / 186 | 8,824 / 4,848 | 45 / 24 |

Dry exclusion alone leaves only 12 and 1 of the original bare-centre
cohorts at ≤3 cm. Among the original large V1 jump edges, the soil-only
response retains an equally directed ≥0.50 difference on 13,175 and
8,577 edges, compared with 116,623 and 82,368 under the original call.
The disabled process was responsible for most of the isolated pattern.
No V1 vegetation rerun is implied.

On the full domain, integrated net volume removed from losing nodes
falls from 27.657 and 22.186 million m³ to 5.465 and 4.586 million m³
with both exclusions. Ice-only exclusion eliminates 27,167 and 22,222 m³
of absolute covered-bed motion yet has little effect on these hill bands.
Zero mobility on dry points does not prevent all dry movement. An
included point can still receive, and can participate in transport
if a neighbour supplies the face coefficient. Blocking **both** ends
of ice-incident faces prevents that.

All eight calls finish with nonnegative stock, volume residual under
3 × 10⁻¹⁰ m³, interface error under 1.2 × 10⁻¹³ m and solver residual
under the original 8 mm criterion. The isolated creep and repose
controls also close within 2 × 10⁻⁸ m³ and 2 × 10⁻¹² m in the interface.
Solving the matrix and preserving volume were compatible with a large
physical error in the input water classification.

Full native tables are in [281115-water.json](evidence/281115-water.json)
and [321492-water.json](evidence/321492-water.json). These diagnostics
condition on the last incoming bed, which already contains the consequences
of earlier incorrect mobility. A longer run must evaluate both the
formation history and what happens if the old rule is restored on it.

