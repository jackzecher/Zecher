# I5 · Follow the actual substrate

## Before the matched surveys and the two histories

The erosion code calls the rock model with the **top of the loose layer**. The viewer already calls it at the base of that layer. In a structural reference frame these differ by exactly the sediment thickness. Even if a thick alluvial apron screens the underlying rock from wear, its thickness should never move the buried material from one rock unit to another. The earlier C7 work law for excavating loose material is a different issue.

Freeze I5 as the I4 archive and operator sequence with one change. For geology at the start of each physical advance, query elevation minus the thickness of sediment before transforming into the rock frame. Keep the overlying column in place. Only the rock lookup changes. Use the same mesh, date sequence, initial conditions, random draws, climate, primary seeds, end time, C7, pond protection, T17, marine delivery and I4 glacial pressure checks. Do not supply the model with output statistics. Each new island starts from 11 Ma with the same initial rock. Local effects can propagate and amplify. No positive change in relief or any particular count is assumed.

* Check the source change in a fresh disposable engine and parse the actual lookup call. Show that adding loose sediment and raising the surface by exactly its thickness preserves the queried rock, including the dipping layer adjustment. Check equal uplift of rock and material frame, removal of cover, a synthetic lithological crossing, no cover and nonnegative stock. Use an independent classification by the four cover contacts and compare underlying erodibility, cohesion and friction. Keep real-model mixed basement distinct from sedimentary cover.
* Evaluate both queries from the same ending I4 states first, isolating the direct difference. Keep at least the whole domain, nonmarine and open non-ice, nonpond land, and rock with less than 5 cm of loose material separately. Report projected areas with changed stratigraphic category, >10% strength or erodibility difference, worst changes and directions. A changed value at a buried contact is not proof of changed erosion.
* Evolve both I5 histories. Retain all stages and original checks independently. Repeat the same directional, native fine and summit observers. Do not call differences at distant geological dates a clean estimate of the visual contribution of a single rock band. During one time step the model continues to approximate changing strength by one opening evaluation. Coarse contact sampling, material exposure partway through an interval and rock damage still require tests. A strength correction is insufficient to demonstrate a visible outcrop or establish prevalence.

## Direct comparison at the same I4 coordinates

The input test holds every topographic value fixed. [281115](i5/281115-query.json) and [321492](i5/321492-query.json) both pass the synthetic material and shift checks. Use the entire nonmarine mesh first, including standing water. A change of unit means a crossing between basement, basal sandstone, limestone, mudstone or upper sandstone.

| Projected area in km² | 281115 | 321492 |
|---|---:|---:|
| Nonmarine | 160.208 | 111.018 |
| Nonmarine with changed unit | 0.072 | 0.590 |
| Nonmarine crossing into basement | 0.059 | 0.125 |
| Nonmarine with erodibility change over 10% | 4.850 | 2.442 |
| Nonmarine with cohesion change over 10% | 3.725 | 2.045 |
| Nonmarine with friction factor change over 10% | 0.760 | 0.095 |
| Dry ice-free land with erodibility change over 10% | 3.628 | 2.310 |
| Of this last area, with ≥1 m sediment | 3.614 | 2.310 |

At a representative *extreme* on 281115 (vertex 435317), the queried erodibility increases from 0.420 to 6.489 even though both positions are in basement. The upper surface is 246.06 m above the rock. On 321492 at 452048 it falls from 68.71 to 11.24 across a cover contact. Every vertex without sediment returns identical factors. No dry site with <5 cm of sediment changes unit or any of the three factors by over 10%. This suggests a buried material error with little direct effect on bare summits. The largest area of changed units lies offshore. The tests say nothing yet about whether the derived histories will agree on the same ridges, channels or coast.

## Reproduction

After preparing [I4](TREATMENTS.md), start from the same original F1 and C7 build. Preserve the I4 receipt in contact.json. Only the isolated copy of form.py changes. The old receipt inside the copied workspace identifies the precursor. Use contact.py for this treatment, which checks the updated file and original operator identities separately.

```bash
d=g14/integrated
w="$W/contact"
python -B "$d/contact.py" prepare "$W" "$w"
for s in 321492 281115; do
    python -Bu "$d/contact.py" survey "$w" "$s" "$w/$s-query.json"
    cmp "$w/$s-query.json" "$d/i5/$s-query.json"
done
for s in 321492 281115; do
    python -Bu "$d/contact.py" run "$w" "$s"
done
```
