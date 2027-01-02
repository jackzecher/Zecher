# Independent review of C7

1 January 2027. This checks [the C7 proposal](../upwind/C7.md) on two manufactured drainage networks, two deposition controls, a supply reversal and two active channels from the selected C6 failure. The fixed-route result is conditional. No accepted model, terrain history or threshold was changed.

**C7 repairs the detachment discontinuity.** The inherited iteration can still report success on an inconsistent rock label. A separate 25,000-year time step can give the wrong exposed layer on the selected two-channel example even when the algebra is solved accurately. Both effects survive a mass-balance check.

## Constitutive interpretation and dimensions

Let `h⁰` and `h` be initial and final bed elevations, `d = h⁰ − h` the net cut, `s` initial mobile thickness, `T` the interval, `A` plan area, and `L` receiver distance. Take a fixed routing tree, a prescribed outlet, one material volume convention, and ordinary reaches with positive coefficients. Before clipping or lateral redistribution the proposed equations are

    B = Kt q
    P = q^m (1 − exp(−q/qc)) / L
    Q = external supply + Σ donor Q + A d / T
    C(d) = min(d,s) / Ks + max(d−s,0) / Kr
    R = C(d)/T + Q/B − P (h − h_receiver) = 0

`q` and `qc` are water discharges in m³/yr, `Q` is total sediment volume per year. The code imposes additional small-flow safeguards. In powers of length and time the three terms in `R` have units `L^(3m) time^(−m)`. Therefore `Ks` and `Kr` require `L^(1−3m) time^(m−1)` and `Kt` requires `L^(−3m) time^m`. For `m=0.5` these are `m^(-1/2) yr^(-1/2)` and `m^(-3/2) yr^(1/2)` respectively. The term called power here is a scaled constitutive quantity. Its units differ from watts. Using area in place of discharge or seconds in place of years requires corresponding coefficient changes.

For `d>s`, `C(d) = (d − s(1−Kr/Ks))/Kr`. The offset is a length and can be negative for `Kr>Ks`. It is an algebraic intercept. On both sides of the interface the cost reaches `s/Ks`. The inherited offset `s` instead makes this term vanish on entering rock. C7 keeps the inherited signed extension to deposition. For monotone incision the cost is the integral of the layer-specific detachment term along the moving bed. Using the final slope to represent the whole interval remains an approximation.

[The unit control](units.py) prescribes 0.15 m of cover and 0.05 m of rock at `Kr=2 Ks`. This deliberately exercises a negative intercept. In draw 0, 309 of 16,644 ordinary reaches had `Kr>Ks`, all covered and none with reported net cut exceeding the initial cover on the original step. The maximum ratio was 2.974.

For `k` new units per year multiply `T` by `k`, divide all rates by `k`, multiply both erodibilities by `k^(m−1)` and `Kt` by `k^m`. With no overbank flow at 200,000 m³/yr, both binaries reproduce the 0.20 m cut with either year or second inputs. The intentional negative control at 8,000 m³/yr converts to less than the unchanged binary's hard-coded `q≤0.001` guard, giving zero cut. The year-based engine requires all numerical guards to use the same units. An initial assertion of exactly zero clipping also failed on that negative control. The [recorded clip](evidence/units0.json) is 6.4 × 10⁻¹¹ m³ in one build, equivalent to a single roundoff-scale height increment.

There is a useful uniqueness result for the unconstrained fixed tree. Given a trial height `h` at a node, each donor supplies a continuous nonincreasing flux as its receiver rises. For a leaf there are no donors. The local term `A(h⁰−h)/T` makes total outgoing `Q(h)` strictly decreasing. Hence `R(h)` decreases continuously from positive to negative infinity, with exactly one root. Increasing receiver height increases this root by at most the same amount, since `C` is strictly increasing in cut. Thus solved outgoing flux is nonincreasing in receiver height. Induction from leaves proves uniqueness on the whole tree. This argument permits signed flux and has no spill or clipping. It provides no bound on the number of active-set sweeps.

One narrow implication concerns cycles. Write `x=d−s`. With exact sign choices and unrestricted simultaneous switching, every update solves `(M+diag(k_prev))x=b` with `k=1/(TK)>0`. The fixed matrix `M` contains slope and transport, while `b` is independent of labels. If distinct states `x` and `y` alternated, subtraction would give `(M+diag(k*)) (x−y)=0`. Equal signs use the same coefficient. For opposite signs `k*=(k(y)x−k(x)y)/(x−y)` is a convex combination component by component. Every such positive diagonal gives a nonsingular matrix by the same tree argument. This excludes a distinct two-cycle under these assumptions. It does not exclude longer cycles, tolerance effects or failure at a finite pass cap.

## A false positive for convergence

[counterexample.py](counterexample.py) fixes seven reaches and a marine outlet. Reaches 0 through 5 form a line and reach 6 enters reach 5. All final grades are positive, all outgoing loads are positive, and there is no clipping or overbank loss. The cover vector deliberately stages consecutive changes of the active layer. `construction()` documents the stress design. No frequency of occurrence in a real catchment follows from it.

[The original negative control](evidence/negative.json) contains all pass decisions predicted by a simultaneous dense solve and the results of both C7 shared libraries. Enumerating all 128 label combinations gives one admissible solution, with rock exposed at 0 through 5 only. At pass index 6 the tributary should return to loose. The inherited `pass<6` condition suppresses the change and the code reports zero outstanding changes. The two builds predict 0.174467 mm of tributary cover. The oracle gives 0.426011 mm. Allowing the reversal in the dense solve recovers that solution at index 7.

With `Q` accumulated independently from cuts, the largest signed residual is +0.00218084 at the tributary. Divide `R` by `P + (1/K_actual + A/B)/T`, using the layer selected by the actual cut, to express the defect as a local depth with neighbours and incoming load held fixed. Here the result is +0.252008 mm. The global maximum difference from the consistent solution is 0.251544 mm. Absolute volume errors stay below 3 × 10⁻¹¹ m³. The two depth measures need not coincide.

For this fixture require both the maximum absolute normalized residual and the maximum cut difference from the oracle below 10⁻¹⁰ m. These are regression tolerances for small, well-conditioned examples. On a general solve check the final labels against the actual tentative cuts before committing heights, with a scale-aware tie tolerance. Count reversed labels in every pass. Reject an exhausted loop even when the volume ledger closes. Audit clipping, overbank changes, adverse gradients, negative flux and residuals after redistribution separately. Applying the unmodified equation to the final redistributed surface would conflate different operators.

[bounds.py](bounds.py) adds a chain of 12 reaches plus ocean. Its construction changes one label per sweep. Both C7 builds return 12 with one outstanding change, correctly rejected by the original external check. The dense solution requires a thirteenth solve to confirm the last layer. The maximum discrepancy at the cap is 3.90 μm. The case distinguishes a genuine exhausted budget from the false success above. See [the three manufactured controls](evidence/bounds.json).

## Removing the freeze still permits a three-cycle

[cycle.py](cycle.py) gives a three-reach line with a single outlet. This is a deliberately severe numerical test. Local `Kr/Ks` ratios are 1/70, 2.8 and 1/70. The area and loose-erodibility contrasts are 25 and 70, respectively. The last low-flow threshold is unusually high. These inputs do not represent an island sample. The construction chooses the diagonal costs, transport and slope coefficients, then computes positive initial elevation drops to produce the specified forcing. All three initial covers are 30 mm.

[Enumerating all eight combinations](evidence/cycle.json) gives a single valid mask 2 with bit `i` indicating rock on reach `i`. Its cuts are 28.727, 35.963 and 24.139 mm. Unrestricted simultaneous label changes from all loose give 0 → 6 → 3 → 0 indefinitely. Every switching margin on this cycle exceeds 10 μm. All eight candidate solutions have positive cuts, final slopes and loads. The original C7 implementations instead freeze a reversal, finish at index 8 with mask 7 and report zero changes. Volume closes exactly in both runs but the maximum discrepancy from the oracle is 5.072 mm. A longer iteration cap alone does not resolve this example.

A possible safeguard is to follow the solution as forcing varies along a straight path from the known zero-cut solution to the target. For a fixed label combination, the solution is affine in the path parameter. Its valid parameter range is an interval. In the absence of ties and grazing contacts, switching at the first interface avoids revisiting previous regions. Here the first crossing occurs on reach 1 at a path fraction of 0.85023, leading directly to mask 2. This argument concerns a mathematical continuation variable, with no interpretation as elapsed geological time. Bare starts, ties, supply constraints, roundoff and exhausted paths require separate checks.

## A controlled time-step reversal

[timing.py](timing.py) extracts 10115 → 10120 → 10118 from the selected C6 call at step 237. Only the first two are active. They have no omitted upstream donors or external supply, and their discharges are below the spill threshold. The last point becomes a prescribed outlet. We compare holding it at its initial height with a linear fall of 0.462994 m to its recorded draw-0 end height. Neither path is asserted to be the true coupled solution.

A first attempt to reproduce the full legacy target cut by imposing its receiver end height **failed**. Enumerating all four labels explains why. The old rule admits both 2.316458 m and 2.572863 m of target cut at the same outlet height. The isolated compiled replay selects the first and the original coupled call selected the second. C7 admits a single 2.318649 m answer. At fixed initial outlet height the old alternatives are 2.198138 m and 2.548219 m. The C7 answer is 2.200330 m.

To separate time integration from label errors, integrate the same constitutive law between cover crossings. On each smooth interval the cuts satisfy

    (diag(1/K) + diag(1/B) U diag(A)) ḋ
        = diag(P) [initial drops − (I−Rcv) d + prescribed outlet fall(t)]

`U` accumulates upstream releases and `Rcv` selects the downstream cut. Discharge and all coefficients stay fixed during each interval. Appending time and a constant to the state gives a linear system. Matrix exponentials propagate it and 48 bisections locate the next crossing. A norm bound over 16 subdivisions of each interval checks strictly positive incision rates, subject to rounding. Thus the benchmark contains no reburial, supply shock or changed routing.

The initial cover at 10120 is 2.323786 m. Positive values in the table are surviving cover, negative values are rock cut. All entries are in millimetres from [the draw-0 fixture and results](evidence/timing0.json).

| Prescribed receiving height | One C7 step | Two steps | 64 steps | Continuous reference | Target crosses at |
|---|---:|---:|---:|---:|---:|
| Fixed | +123.456 | −3.560 | −30.310 | −31.207 | 22,781 yr |
| Linear fall | +5.136 | −21.601 | −42.406 | −43.137 | 22,130 yr |

The compiled substeps agree with separate dense enumeration. Each terminates before index 6 with positive grades, zero clip and spill, and absolute volume error below 10⁻¹¹ m³. A single implicit end slope misses exposure in both controls. Two steps recover the sign with substantial remaining error. The two prescribed paths test sensitivity to the outlet assumption. They cannot bound the island solution. A full integration study would have to couple the receiving reach as well.

## Additional physical limits

* **Deposition.** With 2 m³/yr incoming, one reach deposits 0.388 m and exports 1.720 m³/yr. That is 4.04 times the load `BP(h−h_receiver)` at zero net erosion on the resulting slope. This is possible under a finite adjustment law. It precludes interpreting negative `d/Ks` as positive detachment expenditure. As a sensitivity, the transport-limited deposition choice `1/Kdep=0` gives 1.415 m of deposition. This alternative was not applied to terrain.
* **Adverse slope.** In the two-reach supply test the unconstrained upstream load is negative. The native clip removes a 4.013 m³ supply deficit. The upstream drop changes from +0.010 m to −1.001 m while total volume closes. This is an inherited fixed-routing limitation. The reported adverse fraction is weighted by water discharge on eligible inland edges.
* **Supply order.** [order.py](order.py) integrates one continuously evolving reach with the same 25,000-year mean external supply of 4 m³/yr. In a constant-supply phase the bed decays exponentially toward `U/(PB)` with time constant `(1/K+A/B)/P`, switching at exhaustion. With 0 followed by 8 m³/yr in two equal intervals it erodes 3.347 mm of rock, then ends aggraded with 0.524 m of cover. Reversing the order leaves 0.339 m of cover and no rock cut. Constant supply leaves 0.370 m of cover and no rock cut. No net-cut rule with the mean forcing alone can distinguish those histories.
* **Scale.** There is no resolved variation in channel width, fractional bed exposure, armour, grain-size sorting or compaction in the column cost. Sediment thickness and rock removal share the same geometric volume convention. A closed volume ledger alone cannot establish mineral mass conservation across a porosity change.

## Reproduction

Run from the Icefall-G13 directory with Python, NumPy and SciPy. The first two commands need neither terrain archives nor compiled objects.

```sh
python -B g14/column_audit/verify.py
python -B g14/column_audit/order.py
```

`verify.py` re-enumerates labels, recomputes reference residuals and checks the small captured inputs against the recorded C7 substeps. It intentionally requires that the recorded original failures remain detectable. To compare binaries invoke the fixtures directly, using the C7 shared objects or additional compatible `fluvial13` builds. The file arguments to `counterexample.py` are optional. The native timing replay additionally needs the archived capture and original engine.

```sh
python -B g14/column_audit/counterexample.py runs/g14-finite/c7/column0.so runs/g14-finite/c7/column1.so
python -B g14/column_audit/cycle.py runs/g14-finite/c7/column0.so runs/g14-finite/c7/column1.so
python -B g14/column_audit/bounds.py runs/g14-finite/c7/column0.so runs/g14-finite/c7/column1.so
python -B g14/column_audit/units.py runs/g14-finite/c7/column0.so runs/g14-finite/c7/column1.so --capture runs/g14-finite/c6/capture0.npz
python -B g14/column_audit/timing.py runs/g14-finite/c6/capture0.npz runs/g14-fabric/build/engine/land.so runs/g14-finite/c7/column0.so runs/g14-finite/c7/column1.so
```

Original engine source SHA-256 `fe3c7882b44604bbc913caf7a3e4d0a2c433269ddc43a89507517dc3362ba773`. The single offset substitution in [column.py](../upwind/column.py) produced C7 source `1d8124c5d540a91e909b62bd70e651dc1de0ba0900e5b7162dc2408dca69237d`. The negative controls preserve both C7 library hashes. The original engine library used for timing was `90799e0b38a5eeb15bf1feda35056018755a13a82d901ba9677b07e01a4042e0`.

## Physical references

* [Hergarten (2020), equations 12, 13 and 40](https://doi.org/10.5194/esurf-8-841-2020) treats total sediment flux, discrete area balance and shared stream power with drainage area. Substitution of discharge and the low-flow factor here require their own coefficients.
* [Hergarten (2021), section 2](https://doi.org/10.1029/2021JF006218) distinguishes bed erodibility under alluvial cover and discusses the transport-limited deposition idealization.
* [Shobe, Tucker and Barnhart (2017), SPACE](https://doi.org/10.5194/gmd-10-4577-2017) resolve interacting alluvium and bedrock through cover-dependent entrainment and separate sediment dynamics. It offers a physically different comparison. These references do not validate C7 empirically.

