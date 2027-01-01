# Independent finite-supply check for C9

1 January 2027. **Both C9 binaries met the declared tolerances on every supplied case.** The original C7 control closed its volume ledger while missing up to 53.28 mm of cut on a forced deposition example. Under a deliberately exhausted C9 budget every rejected payload matched its original bytes. These are small numerical tests of [the proposed C9 closure](../upwind/C9.md). They use no terrain archive and establish no whole-history or field accuracy.

## Primary comparison

The [observation plan](PLAN.md) preceded native comparisons. The 75 trees include 72 pseudorandom branched systems and three manufactured controls. Each tree was evaluated twice, once with its original indexing and datum and once with reversed storage identifiers and a 512.375 m vertical shift. This pairing checks sensitivity to representation. It provides 75 distinct physical configurations. All initial drops are strictly positive. Ordinary channels drain to one prescribed outlet. There is no ice, lake, spill or floodplain transport.

| Compiled call | Passed calls | Failed calls | Greatest cut error | Greatest normalized complementarity defect |
|---|---:|---:|---:|---:|
| [C7 build 0](evidence/column0.json) | 86 | 64 | 53.278 mm | 53.278 mm |
| [C7 build 1](evidence/column1.json) | 86 | 64 | 53.278 mm | 53.278 mm |
| [C9 build 0](evidence/active0.json) | 150 | 0 | 5.63 × 10⁻¹⁴ m | 1.17 × 10⁻¹³ m |
| [C9 build 1](evidence/active1.json) | 150 | 0 | 5.63 × 10⁻¹⁴ m | 1.17 × 10⁻¹³ m |

Of the 295 reaches, 58 exposed rock, 180 used the mobile-cover law, and 57 exhausted available sediment at zero outflux. Of the 57 constrained reaches, 22 deposited incoming material and 35 received effectively none. At least one constrained reach had an upstream donor in nine trees. Both original binaries missed every one of the 32 trees requiring a zero-export constraint and passed every other tree. The worst cut error occurred on `r49`. On `r43` the exported volume differed from the oracle by 1,453 m³. The maximum domain imbalance of the two C7 builds was below 1.70 × 10⁻⁹ m³. Clipping to available sediment after solving for elevations balances volumes but leaves the adjoining slopes inconsistent with that changed deposition.

The analytic control cuts 0.15 m of loose cover and 0.08 m of rock. The empty headwater has zero export and an aggrading downstream reach. The supplied confluence control named `fed` retains positive export throughout. It is a useful unconstrained deposition control. No input was discarded or regenerated after comparison.

## Independent reference

[reference.py](reference.py) solves directly for every sediment outflux `F`, in m³/yr. Its only inputs are the [archived trees](evidence/fixtures.json). The reference assembles all fluxes in one simultaneous system, independently of the engine’s upstream and downstream sweeps. For plan area `A`, external sediment supply `U`, interval `T`, initial elevation `z`, initial cover `s`, water discharge `q` and receiving node `r`, use

    d_i(F) = (T / A_i) [ F_i − U_i − Σ direct donors F_j ]
    h_i = z_i − d_i
    P_i = sqrt(q_i) (1 − exp(−q_i/qc_i)) / length_i
    B_i = Kt q_i
    R_i = [min(d_i,s_i)/Ks_i + max(d_i−s_i,0)/Kr_i] / T
          + F_i / B_i − P_i (h_i − h_r)
    F_i ≥ 0,   R_i ≥ 0,   F_i R_i = 0

Positive cut means erosion. The prescribed outlet cut is zero. Reach labels select linear equations in the simultaneous flux vector.

* **L** uses `R=0` with loose material, allowing deposition.
* **R** uses `R=0` with rock entered after paying for the loose cover.
* **Z** imposes `F=0`, so all incoming material settles locally and `R≥0` is required.

The oracle enumerates all `3^n` assignments, solves each dense system by pivoted elimination in Python decimal arithmetic, then evaluates signs, flux balance and the actual piecewise law. All 8,517 assignments in the primary comparison were examined. Each tree had exactly one admissible assignment. The [reference results](evidence/reference.json) were computed with 60 significant digits. Eight trees were recomputed at 90 digits. The reported decimal defects measure residuals before conversion to the stored floating-point cuts and loads. This is high-precision numerical evidence, without interval certification.

**Why the constrained ordinary tree has a unique solution.** Prescribe the local height `h`. At a leaf the output `Q(h)=U+A(z−h)/T` decreases strictly with `h`. For a non-leaf add the solved donor outputs. Each is nonincreasing in its receiving height by induction. Hence `Q(h)` still decreases strictly and has one zero `h_cap`. The signed residual at this node also decreases strictly, with an unconstrained root that increases with receiving height. The solution is the lower of that root and `h_cap`. It satisfies both inequalities and gives a nonincreasing delivered load as the receiver rises. This completes the induction. It assumes positive coefficients, fixed ordinary receivers and prescribed terminal stage. It gives no finite sweep budget or guarantee for other operators.

**Independent post-call checks.** [native.py](native.py) accumulates loads directly from returned height changes. Define the depth equivalents `u=FT/A` and `v=R/[P+(1/K_actual+A/B)/T]`. The complementarity defect is `|min(u,v)|`. The separate supply shortfall is `max(0,−u)`. The cut, cover, shortfall and complementarity limits are all 2 × 10⁻⁹ m. Export and domain imbalance use 10⁻⁷ m³ plus 5 × 10⁻¹² times gross handled volume. The gross calculation sums absolute bed transfers, external sources and outlet export. The two volume checks detect different failures. The external export check compares against the solved reference, while domain closure compares against the actual returned bed changes. A reporting field named `ledger4` records the slot at index 4 without assuming equal limiter semantics across versions.

## Continuation and rejection

The first panel required few sweeps. A [separately designed supplement](CHALLENGE.md) stresses the manufactured three-cycle, a pair of exactly or nearly tied tributaries, and a second flow path with an empty headwater and forced deposition. These 13 extra trees contribute 2,943 distinct label systems. Their extreme coefficient contrasts exercise solver behavior. They provide no prevalence estimate.

Both C9 libraries passed all 26 [supplemental calls](evidence/challenge.json) apiece. Return values reached 9 and 10 on hard cases. Across the pair the maximum cut error was 6.56 × 10⁻¹⁴ m or less and the maximum normalized defect was below 6.61 × 10⁻¹³ m. The C7 build 0 control passed four of these calls and failed 22. The two larger twin perturbations, ±10⁻⁴ m, removed the C7 failure in both indexings.

The [one-pass build](evidence/abort.json) completed 30 primary calls accurately. It returned −1 for the other 120 and for all 26 supplemental calls. Every rejected call preserved all supplied arrays byte for byte. We repeated those 146 cases with distinct nonzero sentinels in the export vector, ledger, history, age, frequency and flood ledger. Every repeat again returned −1 with identical input and output bytes. This tests observable state at return. A byte comparison cannot reveal transient writes that were fully restored.

## What remains unresolved

**A finite sediment supply still permits an adverse end slope.** The primary dataset contains 91 such reaches in 41 trees. Of those, 57 exhaust their load and 34 have positive interval export. On `r30` reach 1 a drop of +0.0093 m becomes −5.194 m while the mean load is +0.00607 m³/yr. This comparison is between an interval mean and an end state. It cannot tell when transport occurred or when the flow route would have moved. For 27 reaches with positive interval export, the final adverse drop exceeds 0.08 m.

The imposed pulses were chosen to stress supply and routing. Their rates and frequencies carry no inference about island-wide incidence. C9 retains the signed deposition law, fixed discharges, fixed routes and the end-slope quadrature. The [C7 time integration examples](../column_audit/README.md) demonstrate why a fully converged step can still predict the wrong exposed layer.

## Reproduction

Python 3.12.16 and its standard library were used. Run from Icefall-G13. The first two commands require no compiled library. Keep Python assertions enabled.

```sh
(cd g14/column_oracle && sha256sum -c SHA256SUMS)
python -B g14/column_oracle/verify.py
```

[verify.py](verify.py) recomputes the decimal references, checks the archived inputs, compares the independent balances, reclassifies the recorded errors, and verifies the negative controls and reported rejection records. Native observations require compatible compiled libraries. The recorded library checksums identify the tested binaries. [cases.py](cases.py) and [challenge.py](challenge.py) provide the input generators. The frozen arrays preserve the exact binary64 inputs if a platform's elementary functions differ.

```sh
python -B g14/column_oracle/reference.py
python -B g14/column_oracle/compare.py runs/g14-finite/c9/active0.so
python -B g14/column_oracle/compare.py runs/g14-finite/c9/active1.so
python -B g14/column_oracle/compare.py runs/g14-finite/c7/column0.so
python -B g14/column_oracle/compare.py runs/g14-finite/c7/column1.so
python -B g14/column_oracle/challenge.py runs/g14-finite/c9/active0.so runs/g14-finite/c9/active1.so runs/g14-finite/c7/column0.so
python -B g14/column_oracle/abort.py runs/g14-finite/c9/abort.so
```

Use `--case r49` with [compare.py](compare.py) or `--case twin1` with [challenge.py](challenge.py) to print one tree's inputs, reference and observed native values for both representations.

