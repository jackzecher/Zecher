# Changing the order of tributaries changed a bed by 34 cm

1 January 2027 · [mixed clock experiment](C11.md) · [joint allocation](C12.md) · [prior residual checks](CONTACT.md)

These tests rerun two recorded 37,881-vertex inputs to step 237 of 281115. They differ slightly due to floating point and different prior evolution. Both have the same receiver edges. No elevation target, decorative feature or hand-selected local adjustment enters the new model.

## Reproduce the defect

C11 changes the floodplain elevation seen by the routing operator. It compares the inherited mixture of already-cut and uncut elevations with simultaneous starting, halfway and terminal beds. The floodplain still allocates space sequentially. Three starting guesses are tried on the native topological order. Two more calls change only the order of the same graph. Repeat all five at 1, 25, 250, 2,500 and 25,000 years for each geometry and clock. These are operators under fixed initial conditions, not a simulation of identical total duration.

* 190 of 200 solutions closed. All 10 terminal-bed cases at 25,000 years failed within 64 iterations. We omit those pairs from surface comparisons but keep every failure in [trials](bank/c11/trials.csv).
* Using the second recorded order made no difference in 38 comparisons. Grouping by depth from the outlet and reversing identifiers within each level changed **all 38** by more than a micrometre. The largest change was 0.34030 m. Even holding the entire surface at starting elevations left up to 0.05038 m on the first 25,000-year case. Consistent time alone cannot fix this.
* Two perturbed starts on the mixed clock returned a different fixed point from the full and relaxed updates. See [pairs](bank/c11/pairs.csv) and the [two switching contributions](bank/c11/sources.csv).

## Experiment with joint access to a finite floodplain

For each pulse, C12 proposes feasible paths on the common starting bed, excluding submerged and glaciated receivers. Distance and head loss are separate constraints. A candidate is discarded only when another way to the same cell is no longer and loses no more head. Friction is monotone in loss for a fixed intervening bed, so continuing the discarded route cannot help. At each site the highest residual head sets its geometric capacity. Proposals are funded by upstream-conservative reservations, then rationed together by head ceiling. Accepted water sets the distance-weighted delivery kernel. The two events share a second ceiling on settled sediment. Sediment age resets on aggregate deposit, and overbank memory retains its inherited maximum fractional inundation response. The affine downstream column receives only transmitted solids via C10.

* All 70 calls converged in at most 37 outer iterations. All ten disabled-spill controls were byte-identical to C9. The largest transmitted-volume error was 1.52×10⁻⁵ m³ and 9.44×10⁻¹⁰ m when divided by cell area. The worst total solid imbalance was 1.79×10⁻⁷ m³. The maximum excess over a water reservation or nested ceiling was 1.88×10⁻¹² m³ in the working precision. Minimum cover was zero.
* Of 40 altered traversals, **zero exceeded 1 µm**. The maximum was 2.85×10⁻¹⁴ m or less. These include reversed neighbor lists as well as legal reach reordering. Across the 20 perturbed or relaxed starts the maximum was 4.23×10⁻¹² m or less. The first capture had 6,508 claims and 1,509 sites with multiple claims counting both pulses. Transfer was active.
* **There is a cost.** The changed law moved one bed by 0.900 m against C11's initial-bed control. The first 25,000-year comparison lost 84,493 m³ of lateral deposition and gained 84,031 m³ of export. The prior discharge-weighted grade warning still fires. A symmetric allocator can also leave feasible capacity unused when low requests saturate. Independent tests found rounding-order differences even where they are insignificant at this scale. No whole-history, fluid or natural-landscape acceptance is implied.

Open the [terminal calls](bank/c12/runs.csv), [all 644 iterations](bank/c12/trace.csv.gz) and [pairwise differences](bank/c12/pairs.csv). For a full reproduction, prepare the C10 captures and builds as in [CONTACT](CONTACT.md), then use one thread per process.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    d=runs/g14-finite
    b=runs/g14-fabric/build
    python -B g14/upwind/clock.py "$d" "$b"
    python -B g14/upwind/joint.py "$d" "$b"

Each C12 reach uses its modeled source pulse. The calculation still has no time-resolved pressure, no bidirectional backwater, no explicit transport through intervening flooded polygons and no redistribution of rejected reservations to farther downstream bids. Partial occupancy does not guarantee an accessible water surface. A terminal solid check does not protect downhill geometry between updates.
