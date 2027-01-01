# C1 · Can an almost flat beach choose two different histories?

1 January 2027 · [R1](../portability/PLAN.md) identified a reproducibility problem before ice reached this island. In F1 seed 281115 stage 1 step 73, native and portable runs have identical receivers and about 15 micrometres peak elevation difference immediately before sediment spreading. Immediately afterwards they differ by 1.47 m. Near a nonuniform sediment boundary, selecting the entire face mobility from the sign of the *opening* potential gives a finite change in conductance even if the slope is arbitrarily small. The solver then applies that mobility to a **different** gradient. A compiler flag can reproduce one history but cannot repair a discontinuous choice of this kind.

## Restricted intervention

Keep the old mesh, area, time interval, wave potential, active set, grain availability multiplier, supply cap, field parameters and all other operators. Replace the lagged direction with the direction of the implicit potential difference. On one undirected edge with conductance factor C = dt × face width / center distance and initial mobilities m, solve for potential y and transfer

    q(i,j) = C × [m_i max(y_i − y_j,0) − m_j max(y_j − y_i,0)]
    A_i (y_i − initial_i) + Σ_j q(i,j) = 0

This is the gradient condition of a strictly convex area-weighted change penalty plus directional squared positive gradients. The gradient is continuous at zero. A linear solve for a frozen sign pattern is only a Newton step. Require a recomputed residual using the final directions and a descent check. [Cancès et al.](https://arxiv.org/abs/1907.08305) discuss upstream mobility in variational finite volumes. The objective here is specific to the G13 mobility and potential. That analogy does not establish its suitability for actual sand. It also does not remove discontinuities in wet area or in the initial cover threshold.

The original downstream availability cap still acts after the potential solve. Measure **both** the pre-cap residual and the actual sediment-constrained change. Check edge conservation, nonnegative final sediment, bedrock invariance and changes in the objective under the cap. Disclose any remaining bias. Do not confuse a solver residual with final physical closure.

## Attempts and rejection criteria

* Analytic 2-node fixtures, reversed edge order, exact plateau, zero sediment, zero mobility, finite sediment, common elevation offset, strong heterogeneity, independent nonlinear solutions on small meshes. A deliberately flat face between unequal mobilities that acquires a slope during the step must have a unique limit from either direction. Test a supply-limited example separately.
* R1 full-stage archived inputs at 9, 50, 73 across all four builds. Replay all without changing their upstream history. Preserve the original and test a tightened lagged linear solve to isolate the role of iteration error. Verify compact and full coverage. Record worst absolute change, number and area of constrained cells, total sediment balance and every failure. Expect at least tenfold reduction of the peak difference at step 73 for each perturbation relative to the paired original. This is a falsification check on a known failure, not an independent accuracy score.
* If successful, evolve standard stages on both development islands in isolated builds. Compare execution cost, timing of first divergence and any changed terrain morphology. Paired histories from the same seed can diverge physically. A failed test, high cost, substantial post-limit imbalance or reliance on artificially imposed directions prevents adoption. Keep the original release, published tests, thresholds, branches and all acceptance data unchanged.
