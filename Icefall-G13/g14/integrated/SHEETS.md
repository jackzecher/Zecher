# I6 · Rock contacts and work through a column

## Before the two histories

The [directional comparison](BEARINGS.md) finds a deficit in downslope structure on steep ground. Neither overturning trees nor allowing a shallow soil failure on I4 closes it. The native spacing, interpolation and choice of comparison terrain also matter. This experiment asks how much the **persistence of contrasts in the substrate** can change a river and its adjoining slopes. It cannot supply the missing geometry between vertices.

Field context comes from [Marcotte et al. (2005)](https://doi.org/10.1016/j.tecto.2005.07.007) on the layered diorites and orthogneiss of Fiordland and [Daczko et al. (2002)](https://doi.org/10.1029/2001TC001282) on the much broader range in the Caswell assemblage. The first records compositional layers of tens to hundreds of metres. The second includes sedimentary layers far thinner than these meshes. [Perne et al. (2017)](https://doi.org/10.5194/esurf-5-85-2017) and [Mitchell and Yanites (2021)](https://doi.org/10.5194/esurf-9-723-2021) motivate keeping the apparent dip relative to flow and the movement of contacts in view. Real lithologic boundaries cut channels in different orientations. An erodibility contrast need not produce a cliff.

Start with the [I5 lookup below the loose layer](CONTACT.md). Use all the same seeds, meshes, ages, climate, tectonic draws, exposure law, strength scaling, gravity and ice checks. Replace only the shortest of the five **basement** log erodibility components with a stack of coherent units. Leave the broader fields and all sedimentary cover unchanged at the same query. The topology of contacts changes and so does sampling by a vertex. Do not give the engine a map of rivers, a roughness direction from an evaluator or any target count.

* Preserve the four broad correlated fields (100, 200, 400 and 800 m) as a single positive array normalized to unit arithmetic mean. Retain the original five-field array for the overlying strata. Replacing the original 50 m correlation component by a per-unit log factor with standard deviation parameter 0.32 preserves its nominal input amplitude. Center the lognormal for unit expectation. No normalization to the exposed terrain. Local variance, mean and covariance will change. Keep the original independent friction field. Apply the existing inverse square root relationship to cohesive strength.
* Use the inherited regional strike and dip tangent 0.70. With y north, x east and theta measured counterclockwise from east, let u be the signed distance across strike. The vertical coordinate for a sheet is rock elevation minus cumulative uplift, minus 0.70 u, minus the existing warp. A contact rises in the material frame along the positive u axis. Fixed horizontal coordinates and equal uplift of rock and reference leave it unchanged. Retain the original varying orientation for the broader fields. The bands can extend across the island and effects from this idealization need checking.
* Draw independent normal thicknesses uniformly in log space between 20 and 200 m. Multiply by √(1 + 0.70²) to obtain vertical thicknesses. The unit containing the origin is length-biased, with its zero location uniformly distributed through that thickness. Generate finite tails in both directions with an independent PCG64 stream keyed by (island, 20270102, 6). Require complete support, no wrapping. These widths, unbroken contacts, strike, strength law and correlation length are sensitivity assumptions. They have no calibration to either development seed. Older meshes cannot resolve the narrower members horizontally.
* For an exposed crystalline column, make fluvial work additive across **every** unit removed during an advance. A thickness t of sediment consumes t/Ks. Each crystalline slice h consumes h/Kr of its own layer, retaining the slower spatial fields and weathering state from the opening evaluation. When solving the current affine segment with coefficient K, subtract from the total cut the sum of t(1 − K/Kprior) across all previously exhausted portions. This reproduces the [C7 work integral](../upwind/C7.md) for one rock. Recompute the active segment until its inferred depth lies inside the assumed unit. Retain original pass limits, failure counters, budgets and finite-stock clipping. Measure numerical failures to settle and any mismatch in committed work separately. Keep basal crossings from overlying sedimentary rock as a separate diagnostic. Its opening evaluation, glacial wear, slope stability, weathering, wave attack and bank erosion do not integrate strength continuously through a time step.
* Before evolving either island, test the queried materials under equal uplift, changing sediment, reversed dip, shifts along strike, column order and zero contrast. Compare the work function against ordinary integration on random thicknesses, exact boundaries and a large cut. Recover the unchanged single-material solver on zero contrast. Exercise an actual flowing column with two and many layers, upstream sediment, no supply, a closed mass budget and a route without cuts. Before rendering, reapply the original surveys on all stages. Compare each terrain with I5, including the original five regional comparisons, mixed patches, both ranked and both ordinary roughness measures, uphill and pressure warnings, channel supply, directional structure and exposed sheets. Keep signs and magnitudes even if the predicted increase in ordinary downslope structure does not occur. Check marker identity across both banks of the same valley. No band count or height change can by itself establish a visible ledge, support a waterfall or verify any occurrence rate.

## Checks before the histories

[Calibration-independent controls](i6/controls.json) exercise the actual compiled routine. They use synthetic dimensions chosen to force individual contact transitions. The thickness of two metres here is solely a test fixture.

| Case | Cut after one step, m | Contacts crossed |
|---|---:|---:|
| Loose material only | 0.965607 | 0 |
| Just reaches basement | 2.099730 | 0 |
| One contact | 3.971257 | 1 |
| Two contacts | 6.454152 | 2 |
| Multiple contacts | 26.444790 | 12 |
| Same forcing plus incoming sediment | 26.403416 | 12 |

Integrating the length of each overlap independently and solving the scalar work equation by bracketing recovered all six cuts. Every equal-strength result matched the original compiled C7 heights, solid stocks and ledgers bit for bit. The largest absolute work difference over 800 additional artificial cuts was 1.82 × 10⁻¹² in the selected units. The longest crossed 38 boundaries. The outer edge rejects an unsupported depth. On each seed 320 queries in the cover were identical to I5, 320 in crystalline basement changed. The other geological arrays, fault histories and following draws were unchanged. The rock indices survived changes of uplift and overburden and reordered queries.

**Failure retained.** For the no-power test with no incoming sediment the exact-zero check failed. Both C7 and this new operator remove 3.552713678800501 × 10⁻¹⁵ m (the spacing of adjacent doubles at 30 m) and export 3.552713678800501 × 10⁻¹⁴ m³ from 10 m². Repeating with eleven step lengths spanning a factor of 1,024 reproduced the same residual. The reference cut is exactly zero. The control now records this exact comparison separately and continues to the other controls. No cutoff removes it from the production solver. The first nominal loose-only trial also reached 0.09973 m into rock. It is retained above and a shorter advance checks the loose-only case. No simulation input was changed by those two findings.

## Replay

Start after [I5 preparation](CONTACT.md) in the same scratch hierarchy, so the material test can import the reference I5 engine. Use the [single-thread settings](REPLAY.md). The new shared library has a separate symbol and an additional column interface. The older C7 library is retained to run the identical-input control. Use sheets.json for the additional build and driver hashes. The start header inherited from the baseline still includes the C7 library.

```bash
set -e
d=g14/integrated
w="$W/sheetsa"
python -Bu "$d/sheetbuild.py" prepare "$W" "$w"
python -Bu "$d/test_sheets.py" "$w" "$w/control.json"
cmp "$w/control.json" "$d/i6/controls.json"
for s in 321492 281115; do
    python -Bu "$d/sheetbuild.py" run "$w" "$s"
done
```
