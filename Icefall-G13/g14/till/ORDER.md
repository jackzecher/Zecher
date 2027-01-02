# Does the late bed update move the glacier?

This test isolates a specific ordering error identified by [the mass trace](BASAL.md). The late G13 scree operator receives mineral-bed elevations and loose sediment. Ice excludes the root-strength correction locally. The operator never receives the ice thickness or mobile rock load, so it cannot charge work against raising these layers. A second ice solve does not occur after mineral redistribution.

See the [two-seed results](ORDER-RESULTS.md) and [inventory trace](INVENTORY.md).

## Paired experiment

Start each treatment at the identical 30 m stage-5 archive and advance exactly 500 landscape years. Use the existing native glacier clock, forcing schedule, event hazard and stance on root strength for both release and moving histories. Execute **one** 60-sweep mineral relaxation in each arm.

| Treatment | Position of the mineral operator |
|---|---|
| `late` | In its native position after failure and, where present, final relaxation of the rock mantle. This control must reproduce the complete reference state signature. |
| `first` | After uplift and current rainfall computation, immediately before the glacier solve. |
| `immediate` | Immediately after the glacier solve, before hydrology, sediment transport and new failure. |
| `swap` | Only in the moving model. Immediately before the final mantle relaxation and after the same release stage as `late`. |

The controlled pair is `first` versus `immediate`. They use the *same* frozen root mask computed from the prior ice state, same pre-erosion vegetation and identical inputs to the mineral operator. The mineral update has to produce bit-identical bed, sediment, total moved rock and rock-only work for both. Require the glacier to see exactly the before- or after-repose bed, respectively. Compare the resulting ice, discharge and bed at the end of the full landscape step. In these two cases only the ordering of these adjacent operations changes. A change later in the step can involve other feedbacks.

The broader comparison against `late` also changes when newly deposited rock becomes eligible to move. Its original vegetation and support masks differ from the prior state. Measure and report the resulting discrepancy separately. The `swap` comparison holds the inputs at the start of the final two relaxation operations fixed. The earlier depositional history still affects the result.

## Work and storage

The mineral-bed shadow operator records each donor, receiver and volume along with their pre-transfer elevations. The array of support heights in rock-equivalent metres is

\[
 p_i=0.34 H_i+C_i+D_i ,
\]

using the same solid and ice density ratio as the earlier tests. \(C\) and \(D\) denote the embedded and surface inventories, respectively. For each transfer \(v\) from \(i\) to \(j\), compute

\[
  W_r=v(z_i-z_j)-\tfrac12 v^2(1/A_i+1/A_j),\qquad
  W_p=v(p_i-p_j).
\]

\(W_r\) is rock potential lost by the transfer. \(W_p\) is work released when the supported columns translate with the underlying bed. If \((W_r+W_p)<0\), accumulate its absolute value as an unfunded move in this local interpretation. Adjacent operations that release work are not treated as a source of energy for those transfers. The diagnostic tests individual transfers and the sum of potential changes. It does not infer total energy creation by the whole landscape if the sum over the full domain decreases.

The reference algorithm does not change \(H\), \(C\) or \(D\) during the mineral operator. Translating the columns at fixed thickness is the interpretation of an unmodified height field relative to the changed bed. For G13 stock, the altitude of the surface inventory is hypothetical. None of these calculations supplies a stress solver, ice deformation time, support-pressure response, basal hydrology or sediment shear rheology.

Preserve the original states. Run the instrumented copy on shadow buffers and compare all bed and loose-sediment values to the corresponding unmodified operator before reporting. Use the same local and aggregate mass bounds as the other experiments. Measure the work change independently from the complete before and after states and report the unaccounted melt in the inherited water budget. Failure of a treatment to match its control or to balance its ledger invalidates its causal comparison.
