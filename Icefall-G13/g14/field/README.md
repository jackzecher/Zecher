# Steep rivers need a channel that can carry their flow

Independent diagnostic, January 1, 2027. The two G13 development islands remain unchanged. No held-out seeds were used.

**The bank geometry and resistance law must be tested together.** The nominal G13 cross sections reproduce a constant Manning coefficient accurately. That coefficient predicts excessive speeds in steep field examples. Substituting Ferguson's grain resistance while keeping the same banks creates the opposite problem. Most test sections then lack capacity at mean flow, and two different G13 estimates of the stone size give very different answers.

The experiment separates field measurements, original viewer tables and hypothetical normal-flow solutions. The [protocol](PLAN.md) distinguishes the initial questions from follow-up controls.

## Transit across a reach

Comiti et al. measured velocities by tracing salt through reaches of the Rio Cordon, a snowmelt-influenced Alpine stream with little large wood. Their 44 flow and velocity pairs span 10 partly overlapping reaches 16.1–76.4 m long, 8–21% slopes and 0.08–1.86 m³/s. Reach Froude numbers were 0.15–0.96 even though individual chutes appeared supercritical. Their [photographs and profiles](https://www.umt.edu/wilcox/documents/publications/comiti-etal2007-jhydrol.pdf#page=6) show the short drops and pools in reach 4 and much less distinct pools in cascade 5. They support testing how the apparent regime changes with the observation length. A hard local speed limit would erase real behavior.

I used the G13 reference thalweg grade and the same discharge interval. Each retained window has maximum discharge at most 1.10 times its minimum. Each end of every native link must have ordinary river mode and lie outside the ocean. Windows stop at chain boundaries and exclude connections to pond, ocean and ice vertices. Short leftovers are discarded. These controls do not detect all backwater or exclude actual falls.

| 40 m measurement | 281115 | 321492 |
|---|---:|---:|
| Packed river length | 324.13 km | 219.89 km |
| Eligible ordinary links | 312.21 km | 210.04 km |
| Eligible length in whole 40 m windows before slope and flow filtering | 92.8% | 93.2% |
| Windows after slope and flow filtering | 559 | 494 |
| Median horizontal transit speed | 0.554 m/s | 0.612 m/s |
| Median reach Froude number | 0.485 | 0.530 |
| Local length with Fr > 1 within these windows | 49.5% | 50.1% |
| Reach Fr > 1 using unadjusted normal sections | 99.8% | 98.8% |
| Reach Fr > 1 using the released control areas | 20.4% | 21.9% |
| Same control areas with half the estimated wet width | 7.3% | 8.7% |
| Same control areas with full bank width | 24.3% | 27.3% |
| Released control areas, window origin shifted 20 m | 21.1% | 25.3% |
| Released control areas, select by water surface grade | 20.2% | 21.9% |

To isolate measurement length, I selected 260 and 234 qualifying 80 m reaches once. Dividing each into shorter samples retained exactly the same river length. Summed travel times closed to within 5 × 10⁻¹⁶ relative error. The shorter samples inherit their parent reach's eligibility. The 80 m support is slightly longer than the longest Cordon reach.

| Fraction of windows with Fr > 1 on identical river length | 281115 | 321492 |
|---|---:|---:|
| 20 m | 33.2% | 34.8% |
| 40 m | 20.0% | 20.7% |
| 80 m | 8.8% | 13.7% |

A transit estimate uses U = L / ∫ (A/Q) dx over plan length. Area A is linear between control stations up to 1 m apart, with donor Q held to the next knot. The integral includes partial end intervals. For unit discharge q = mean Q / mean W, Fr = √(U³ / (g q)), following [Comiti et al. (2007), Eq. 7](https://doi.org/10.1016/j.jhydrol.2007.03.021). The wide-channel apparent Darcy friction factor 8S/Fr² has medians 4.35 and 3.68. This treats average grade as energy loss, an approximation that fails at accelerations, jumps and free jets.

The viewer supplies area and stage, but only a bank width. W uses the parabolic wet-width estimate in [the G13 capacity calculation](../../controls/capacity.py), capped at bank width. The unadjusted comparison uses the nominal wetted area and width at the same stations. The local fraction samples midpoints weighted by segment length. The tabulated area can span isolated pockets. This diagnostic tests the stored speed law and estimates transit without dispersion or dead zones. The field study used a tracer peak sampled every five seconds. Neither a reconstructed Froude number nor a positive area demonstrates a connected path through the rendered rocks.

## Which resistance laws fit actual velocities?

I transcribed 29 rounded observations at ten previously specified reaches in [USDA RMRS-GTR-323, Appendix A](https://www.fs.usda.gov/rm/pubs/rmrs_gtr323.pdf) and paired them with the reach profile panels. There are three flows per reach except RC-5, which reports two. The Colorado group includes Fool Creek and East Saint Louis Creek. Step-forming wood matters in some Colorado streams. The Rio Cordon group includes a run, step pools and cascades. The comparison holds the reported Q, slope and wet width fixed, approximates hydraulic radius by mean depth d = q/U and uses SI units. Each observation receives equal weight.

| Velocity model | Median predicted / observed in Colorado, 15 | Rio Cordon, 14 | All, 29 | RMSE, m/s | Within factor two | Predicted Fr > 1 |
|---|---:|---:|---:|---:|---:|---:|
| Manning n = 0.043 | 2.28 | 2.96 | 2.41 | 0.856 | 5 | 28 |
| Ferguson variable power | 1.29 | 1.05 | 1.22 | 0.191 | 29 | 0 |
| Yochum roughness layer | 0.92 | 0.91 | 0.92 | 0.178 | 29 | 0 |
| Comiti empirical reference | 1.30 | 0.95 | 1.16 | 0.220 | 28 | 2 |

- [Ferguson (2007), Eq. 20 and Table 3](https://doi.org/10.1029/2006WR005422) combines shallow roughness-layer and deep-flow resistance. For x = R/D84 the law gives U/√(gRS) = 6.5 × 2.5 x / √(6.5² + 2.5² x^(5/3)). The [solver](resistance.py) brackets the implicit solution between physical asymptotes. The paper samples relative submergence from about 0.1 to over 30. The recorded flags at 0.1 and 30 indicate scrutiny, with no clipping.
- [Yochum et al. (2012), Eqs. 8–9](https://doi.org/10.1016/j.jhydrol.2011.12.031) give U/√(gdS) = d/σz, using detrended thalweg roughness. This shallow-flow approximation has no deep-flow crossover. Its field basis includes the Fraser and Cordon data. It cannot predict resistance from a smooth straight line where σz vanishes.
- Comiti's Eq. 11 gives U/√(gD84) = 0.92 [q/√(gD84³)]^0.66. The five Table 2 groups comprise 175 observations. The pooled fit adds two East Saint Louis points for 177. The law lacks an explicit slope response. It serves only as an empirical comparison.

These are correlated examples with calibration overlap. **There is also a field-data discrepancy.** For RC-1b high flow, Appendix A gives U = 1.61 m/s, Q = 1.62 m³/s, W = 5.4 m. Comiti's Eq. 7 gives Fr = 1.19 from those numbers. The [USDA profile on printed page 39](https://research.fs.usda.gov/download/treesearch/46250.pdf#page=43) reports 0.92, while the earlier paper reports a maximum speed near 1.4 m/s. The calculation retains the tabulated observation and records the discrepancy. A reach-averaging difference or a data error remains unresolved. The field table cannot establish a universal threshold.

## Bank capacity and sensitivity

G13 has two proxies. [Formation](../../engine/form.py) uses catchment-mean slope for a grain scale entering channel initiation. I recomputed that estimate on the final routing graph in reverse receiver order. This estimates the final-state rule, without recovering earlier transport history. [Export](../../connected/export.py) derives a surface proxy from spatially expanded discharge and slope, with a 0.6 m cap on the river contribution. The viewer samples a quantized 20 m log-size texture bilinearly. The audit reconstructs that sampling at the packed channel axis. Each 40 m value is the length-weighted geometric mean. Neither field measures surface D84.

| 40 m slope and flow subset | 281115 | 321492 |
|---|---:|---:|
| Median formation D50 proxy | 0.115 m | 0.170 m |
| Median exported D50 proxy | 0.570 m | 0.570 m |
| Windows where proxies disagree by more than a factor two | 87.5% | 64.2% |
| Export proxy within Cordon D50 range 0.12–0.29 m | 0 | 0 |
| Formation proxy within that range | 191 | 158 |
| Formation proxy within range and wet width 1.9–5.8 m | 163 | 149 |

The width range is the envelope of the selected USDA Cordon rows. The D84/D50 scenarios are 2.172, 2.486 and 3.286, the minimum, median and maximum of the ten ratios in Comiti Table 1, with full precision used in code. They are illustrative. The comparisons below retain all 559 and 494 windows, including extrapolations.

| Fixed wet width, 40 m | 281115 | 321492 |
|---|---:|---:|
| Median Ferguson U from formation grain, median ratio | 0.546 m/s | 0.465 m/s |
| Median Ferguson U from exported grain, median ratio | 0.288 m/s | 0.288 m/s |
| Median Yochum U from nominal thalweg | 0.504 m/s | 0.506 m/s |
| Area demand exceeds nominal bank area, Ferguson formation | 44.2% | 62.8% |
| Area demand exceeds nominal bank area, Ferguson export | 100% | 99.6% |
| Area demand exceeds nominal bank area, Yochum | 56.2% | 55.5% |

These compare required area Q/U with average bank area. The separate fixed-parabola test in the evidence lets width change with depth, using the mean bank geometry in each window. With the median ratio and formation proxy only 144 and 77 windows carry Q below the bank. With the exported proxy none do. Actual link geometry varies within those windows.

The nominal thalweg comes from routed elevation minus normal depth. Though sampled every metre for detrending, the median 40 m profile contains only two internal native knots. The [USDA RC-1b profile](https://research.fs.usda.gov/download/treesearch/46250.pdf#page=43) contains three boulder steps in about 16 m. Interpolating G13 cannot recover that information. Halving and doubling σz changes median estimated velocity from 0.665 to 0.382 m/s and 0.668 to 0.384 m/s respectively. Agreement of a median with observed values could be accidental.

### Follow-up at actual native nodes

I matched all 26,560 packed donor links to the two saved meshes within 1.4 mm and verified their receivers and discharges. Here the sample uses individual ordinary donor grades of 8–21% and Q of 0.08–1.86 m³/s. This measures local capacity and has different support from the field comparison.

Using the exact [skewed parabolic perimeter](../../connected/sections.py), I first checked the original banks. I then solved new bank depth H at event Q + 3 Qfast and mean-flow depth h at Q with the same bank width, slope and dimensionless skew. This isolates geometry demand. Re-solving Manning reproduced both nominal depths within 9 × 10⁻⁸ relative error. The Ferguson alternatives below use the median grain ratio.

| Native donors | 281115 | 321492 |
|---|---:|---:|
| Eligible donors | 1,042 | 887 |
| Original banks unable to carry mean Q with formation grain | 854 | 765 |
| Original banks unable to carry mean Q with exported grain | 1,042 | 887 |
| Median H / original H with formation grain | 1.99 | 2.22 |
| Median H / original H with exported grain | 3.85 | 3.84 |
| Median change in h with formation grain | +0.131 m | +0.177 m |
| Median change in h with exported grain | +0.332 m | +0.335 m |

At the high ratio, the exported proxy implies D84 greater than the new wet width on 142 and 89 of these links. No bank was deepened in the maps. Doing so on the strength of a normal-depth calculation would bypass sediment accounting. Applying an effective reach resistance alongside fully resolved clasts and steps also risks counting the same drag twice.

## What could support actual sediment predictions?

The two proxies leave source material, sorting and residence history underdetermined. A defensible next experiment would conserve solid volume by size class in the mobile bed surface and stored substrate. Supply should carry lithology and initial size distributions from erosion, slope failures and glacial deposits. Track selective transport, burial, remobilization and attrition, retaining the resulting fine material in the budget. [Wilcock and Crowe](https://doi.org/10.1061/%28ASCE%290733-9429%282003%29129%3A2%28120%29) illustrate surface-based transport for mixed sand and gravel, with a [published correction](https://doi.org/10.1061/JHEND8.HYENG-14261). [NetworkSedimentTransporter](https://doi.org/10.21105/joss.02341) provides a river network example. Steep boulder torrents, ice, bedrock and wave-worked shores need their own evidence.

Estimate roundness separately from diameter. [Abrasion experiments](https://doi.org/10.1371/journal.pone.0088657) show how edges can round well before axes shrink. Export along native river links and use separate land surface data with material, coverage, uncertainty and spatial support. Do not average opposing banks, ice or neighboring channels into the stream. Keep exposed bedrock and unknown material explicit. Compare independent pebble counts, longitudinal surveys, reach transit and sediment budgets before testing a coupled production law. G13 cannot resolve individual clast positions or infer unique shapes from D50.

## Reproduction

From Icefall-G13 with the repository Python dependencies installed, run the following. The scripts read the packed file directly without a browser.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 MKL_NUM_THREADS=1
python g14/field/test_field.py
python g14/field/audit.py --html ../demo/Icefall-G13.html
```

If your checkout builds the HTML into a standalone directory, pass that file with `--html`. Outputs go to `runs/g14-field`. The public demo alone includes all packed chains, including those crossing stored water, and cannot reconstruct the formation proxy. It yields 573 and 499 eligible 40 m windows, with Fr > 1 in 19.4% and 21.6%. The main analysis additionally uses both original full states. Set the native root to the directory containing `281115/stage6.npz` and `321492/stage6.npz`.

```sh
python g14/field/audit.py --html ../demo/Icefall-G13.html --native-root release
```

Twelve small controls passed. The native diagnostic took 27.7 and 20.5 wall seconds on a busy host, with a process peak under 300 MiB. These timings exclude generation. The raw archives are outside Git. SHA-256 fingerprints identify each archive and each embedded binary. Floating-point reductions and regenerated archive metadata may differ between environments.

[Field residuals](evidence/field.json) · [281115 demo](evidence/281115-demo.json) · [321492 demo](evidence/321492-demo.json) · [281115 native](evidence/281115-native.json) · [321492 native](evidence/321492-native.json)

The evidence stores percentile triples in 10th, 50th, 90th order. The `S08_21_Q` rows use the stated steep slope and flow filters. The wider `S02_21` sample covers the pooled slope range without a discharge filter. `d50` denotes the exported texture and `supply` the formation proxy. Neither held-out realism, render contact, waterfall supply, free flight nor any acceptance checklist item is established here.
