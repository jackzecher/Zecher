# When the fixed downstream route first loses grade

1 January 2027. **All 24 imposed pulse trees encounter a zero bed drop before the first 1/64 step ends.** Refining the proposed interval reduces the size of the overshoot. By 64 subdivisions no edge exceeds the inherited 8 cm adverse-drop diagnostic, yet all 24 trees still encounter the barrier.

The [per-tree tables](PULSES.md) give initial water discharges, initial sediment loads, affected edges, event times and solid ledgers. The [plan](PLAN.md) specified this follow-up on the complete pulse group of the [independent C9 panel](../column_oracle/README.md). The original one-call results were already known. These are manufactured supply stresses, with no implication for how often this occurs on an island.

## Proposed endpoints and the first event

Both C9 builds used the same prescribed water discharges, sediment input rates, geometry, materials, receivers and terminal level. Only bed height and mobile cover advance between accepted substeps. Consider each ordinary edge to another ordinary reach. Its drop is upstream bed height minus receiving bed height. Each trial starts downhill. Stop if any proposed drop is zero or negative.

| Subdivisions of original duration | Trees stopped | Nonpositive edges | Edges below −80 mm | Trees below −80 mm | Largest reversal |
|---:|---:|---:|---:|---:|---:|
| 1 | 24 | 65 | 58 | 24 | 5.419 m |
| 2 | 24 | 62 | 58 | 24 | 2.715 m |
| 4 | 24 | 58 | 53 | 22 | 1.353 m |
| 8 | 24 | 58 | 47 | 21 | 0.669 m |
| 16 | 24 | 56 | 24 | 12 | 0.326 m |
| 32 | 24 | 52 | 12 | 6 | 0.158 m |
| 64 | 24 | 43 | 0 | 0 | 0.077 m |

Counts describe the first **rejected proposals** over 72 inland edges. The historical code reports a water-discharge-weighted diagnostic for drops below −80 mm. The table counts edges and trees meeting that same threshold. No failed proposal was committed. We make no prediction of how many of its other adverse edges would actually form after routing changes.

Starting from the last accepted state, bracket the first observed loss within the proposed interval by 40 duration bisections. Every probe restarts from that state. Record the last positive and first nonpositive endpoints. All first losses concern a donor entering the station receiving the imposed pulse. These edges initially drop by only 1.217–17.279 mm. The downstream bed initially rises faster than the donor in every case.

The two builds agree on all first edge identifiers and timing brackets. Bisection of the original proposal places the events between 0.1040 and 190.3166 years. Their continuous counterparts occur between 0.1040 and 189.8240 years, or 0.0520–1.1428% of the prescribed duration. No complete substep is accepted in the original-duration series. Even the narrowest time bracket there still solves for a single implicit end-slope step from the initial state.

## Convergence of event time

To allow multiple accepted advances before the barrier, use a second horizon equal to twice the original one-call upper time bracket, capped at the original duration. No cap was active. All 24 events remain inside that shorter interval. At 64 subdivisions each tree accepts 31 full advances before the final bracket.

| Subdivisions of shorter horizon | Accepted whole steps per tree | Largest timing error | Largest relative error |
|---:|---:|---:|---:|
| 1 | 0 | 0.492581 yr | 0.25949% |
| 2 | 0 | 0.492581 yr | 0.25949% |
| 4 | 1 | 0.246074 yr | 0.12963% |
| 8 | 3 | 0.122984 yr | 0.06479% |
| 16 | 7 | 0.061480 yr | 0.03239% |
| 32 | 15 | 0.030738 yr | 0.01619% |
| 64 | 31 | 0.015370 yr | 0.00810% |

Timing errors compare bracket midpoints with the continuous solution. The first two rows repeat the same initial-state root to bisection accuracy. Thereafter halving the step approximately halves the maximum error. All estimates are late. The tiny bisection width measures how closely the discrete endpoint equation was solved, while the difference from the continuous reference measures time integration error.

For example, `r04` starts with a 9.452 mm drop on edge 2 → 3. The water discharges are 31,534 and 164,178 m³/yr, respectively. The initial load delivered by the donor is 0.0000884 m³/yr. The receiving station receives an imposed external 4.8644 m³/yr in addition to its tributaries and exports 4.1023 m³/yr initially. Its bed rises. The continuous barrier time is 189.8240 years. The original and short-horizon 64-subdivision estimates are 190.3166 and 189.8394 years.

## Independent continuous check

[continuous.py](continuous.py) derives the smooth pre-event dynamics directly. Write `d` for cumulative cut, `v` for its rate, `G` for the current bed drop, `A` for plan area, `I` for the imposed sediment rate plus upstream loads, and `F` for outgoing sediment volume per year. In each reach use

    P = sqrt(q) [1 − exp(−q/qc)] / length
    B = Kt q
    v = (P G − I/B) / (1/K + A/B)
    F = I + A v = (I/K + A P G) / (1/K + A/B)

Positive bed drops and nonnegative inputs give positive export. The zero-export constraint cannot take effect before this event. A bare incising reach uses rock erodibility. Cover and aggradation use the loose coefficient. With unchanged material branches these relations give `v = a + M d` and `v̇ = M v`.

The calculation starts independently of the native brackets. Use 1.05 times the earliest positive constant-rate prediction as a trial horizon `H`. Over normalized time `u=t/H` expand `v` through degree 23. For `x=H ‖M‖∞`, the omitted rate terms are bounded by `‖a‖∞ exp(x) x^24 / 24!`. Across all trees `x≤0.005608`. Bounds on the signed polynomial coefficients verify that no initially covered cell runs out before the barrier. The largest conservative depletion bound is under 0.050% of initial stock. Bare stations retain their initial material branch. For an unsupplied bare leaf the sign follows the grade directly.

For each edge either the entire bounded drop remains positive or the grade decreases strictly. Bisect any crossing on the latter set and select the earliest. The mathematical extension past the first root is used only to bound that root. The test does not evolve an adverse reach. Repeating the calculation at 64 and 84 significant digits gives the same event identifiers and floating-point event times. The analytical series bound excludes arithmetic roundoff. This is a high-precision numerical check without formal interval certification.

## Conservation and use

The cumulative solid ledger uses the lower, still-downhill bracket endpoint. It includes exports and external inputs only over accepted time. The residual is total bed-volume change plus outlet export minus external supply. Absolute residuals stay below 8.51 × 10⁻¹² m³ overall. Each isolated native trial, including rejected and intermediate probes, closes within 3.10 × 10⁻¹¹ m³. The maximum cover or normalized complementarity defect is below 1.57 × 10⁻¹³ m. A balanced ledger does not guarantee that the assumed downstream path remains valid.

An adaptive update could monitor bed drops together with the rates of differential deposition or incision. Use the estimated time to zero drop to limit the next trial, monitor all edges for earlier changes, roll back failed trials, and account for time and sediment only once on the accepted prefix. Contact calls for re-evaluating the routing and hydraulic assumptions before spending the remaining interval. The calculations here stop at contact.

A locally adverse bed alone does not establish that water must reverse direction. The [US Army Corps of Engineers river hydraulics manual, chapter 2 and figure 2-5](https://www.publications.usace.army.mil/portals/76/publications/engineermanuals/em_1110-2-1416.pdf#page=17) describes water-surface profiles over adverse beds. C9 uses the bed drop in its driving term. A model of the subsequent flow would need additional hydraulic or routing information. No rerouting, impoundment, floodplain evolution or island update was assumed.

## Reproduction

Run from Icefall-G13 with Python 3.12. The offline check uses the standard library and the [frozen C9 fixtures](../column_oracle/evidence/fixtures.json). It recomputes the continuous results and checks the recorded native brackets, original one-step oracle, ledgers, case tables and agreement between builds.

```sh
(cd g14/grade && sha256sum -c SHA256SUMS)
python -B g14/grade/verify.py
```

[grade.py](grade.py) also supports native reproduction with the two original libraries. Supply an existing empty output directory. The commands below use `OUT` for that directory. Archived evidence is never overwritten. A compatible rebuild with a different checksum is identified separately.

```sh
python -B g14/grade/grade.py runs/g14-finite/c9/active0.so "$OUT"
python -B g14/grade/grade.py runs/g14-finite/c9/active1.so "$OUT"
```

The [continuous results](evidence/continuous.json) include initial rates and fluxes. The [original](evidence/active0-original.json) and [shorter](evidence/active0-prefix.json) series archive build 0. Corresponding [original](evidence/active1-original.json) and [shorter](evidence/active1-prefix.json) files archive build 1. Each record includes all fixed discharges, external rates, proposed failures, accepted solid budgets and bracket endpoints. There were 15,144 native calls per build including probes.

