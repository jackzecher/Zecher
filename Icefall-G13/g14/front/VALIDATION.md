# Controls on the moving shoreline

The [original controls](../join/CONTROL.md) precede terrain dispatch. [The build record](evidence/controls.json) identifies all generated source files, the reference kernel, measured absolute floors, rotations and the single-update observer. The calculation uses extended precision for storage, rates, momentum and work, keeping the original binary64 terrain and boundary values. There is no dry-depth cutoff.

## Water at rest and water in motion

All nine [closed trials](evidence/closed.csv) integrate. Seven prescribed stationary states remain unchanged, including the natural ridge and the artificial step. No unauthorized transfer crosses the step. The overtopping control passes 1.18000 m³. Translation of the interior flat layer is exact for the tested update. The largest velocity difference under reversal or rigid rotation is $2.30\times10^{-16}$ m/s.

The conservative vertex water and impulse floors from all closed trials are $5.15\times10^{-19}$ m³ and $7.06\times10^{-18}$ m⁴/s. The independent triangular floors on the smooth stationary terrain are $4.52\times10^{-16}$ m³ and $5.32\times10^{-16}$ m⁴/s. The special vertical barrier blocks transmission in the vertex equations. Its unresolved force on a planar triangle produces a 0.784532 m⁴/s pressure discrepancy. Keep that sensitivity separately when reading terrain impulses. In the closed moving release the largest single-triangle water error is 0.235 m³. This already rules out exact local continuity on those faces.

All [200 stationary geometric cuts](evidence/triangles.csv) reproduce the prescribed depth without velocity. Maximum area and volume errors are $3.55\times10^{-16}$ m² and $7.23\times10^{-16}$ m³. The [additional affine subdivision](facets.py) independently partitions 300 unit-area triangles and checks all wet layers, including split shores and overlapping interior contributions.

An initial [independent observer](evidence/first/facets.py) overcounted the partition for 137 of those 300 samples. A low-edge quadrilateral that reaches the opposite vertex can have two collinear segments on one side. Treating the same affine function twice counted the same sector twice. This produced a [maximum area error of 0.75](evidence/first/geometric.json) even though the full reference polygon has area one. The corrected observer preserves the four-point peak position and collapses only the duplicate boundary plane in this case. The solver stayed identical. All 300 cases were repeated with the original seed and tolerance. Maximum [area, volume, potential and partition errors](evidence/geometric.json) were $4.80\times10^{-16}$ m², $9.23\times10^{-16}$ m³, $1.06\times10^{-15}$ m⁴ and $4.45\times10^{-16}$. No corner received negative weight.

The [first connectivity observer](evidence/first/contact.py) also mistook a closed perimeter wall for an interior link when measuring the synthetic advance. This raised a missing-neighbour error in the partial wet advance test. The graph now connects through internal links only, and all 12 [regressions](test_front.py) pass. Neither change altered the calculation or any control. Both were completed before terrain dispatch.

## Uniform currents and boundary supply

On the [216 incline controls](evidence/sheet.csv.gz) the largest initial mean absolute axial acceleration error divided by $0.1g$ is $8.45\times10^{-14}$. The transverse error is below $2.79\times10^{-15}$ on the same scale. No measured interior depth changes. This validates a fully wet sheet with the tested resistance, acceleration and grid perturbations.

Across the [eight inlet controls](evidence/gate.csv.gz) both clocks match the first analytical supply. The blocked head admits nothing. No trial reports early delivery at the measured exit. The accumulated offer is accounted for by admitted and withheld water. The velocities and measured triangular balances place separate limits on interpretation.

| Delivery | First rate (m³/s) | Admitted in 6 s (m³) | Export at 12 s, 50 ms (m³) | Export at 12 s, 25 ms (m³) |
|---|---:|---:|---:|---:|
| Free | 2.437887 | 14.627323 | 12.129926 | 12.099504 |
| Grant limited | 0.150000 | 0.900000 | 0.162370 | 0.163735 |
| Blocked | 0 | 0 | 0 | 0 |
| Partial | 0.108329 | 0.649974 | 0.111080 | 0.112530 |

Every powered run still has between 56 and 63 failing triangular water balances. At 50 ms the limited and partial deliveries have positive mechanical defects summing to $7.65\times10^{-5}$ and $8.78\times10^{-5}$ m⁴ over the steps that gain energy. The [specific ramp counterexample](RAMP.md) isolates a storage error with no response from the old low lake.

## Dry dam release

Use the [same analytic Ritter fan](../join/VALIDATION.md#a-dam-opening-onto-dry-ground). For a one-metre depth opening onto dry ground, $c=\sqrt{g(1\ \mathrm{m})}$. At 0.6 s the zero-depth front is at $2ct=3.758$ m. The matching position at depth $d=1$ mm is $(2c-3\sqrt{gd})t=3.580$ m. Record the farthest vertex above 1 mm. The depth and longitudinal discharge errors are plan-area-weighted mean absolute differences, with discharge divided by $c$. Their sum is the registered score. Transverse discharge uses the same scaling.

| Grid (m) | Clock (ms) | Depth (m) | Discharge / c (m) | Score (m) | Transverse / c (m) | Front (m) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 50 | 0.023593 | 0.016786 | 0.040379 | 0.003405 | 2.5000 |
| 0.5 | 25 | 0.024056 | 0.016688 | 0.040744 | 0.003419 | 2.5000 |
| 0.25 | 50 | 0.017249 | 0.011351 | 0.028600 | 0.001950 | 2.5000 |
| 0.25 | 25 | 0.016994 | 0.011323 | 0.028316 | 0.001950 | 2.5000 |
| 0.125 | 50 | 0.011954 | 0.007606 | 0.019560 | 0.001076 | 2.5000 |
| 0.125 | 25 | 0.011955 | 0.007523 | 0.019478 | 0.001072 | 2.6250 |
| 0.0625 | 50 | 0.008205 | 0.004883 | 0.013087 | 0.000576 | 2.6875 |
| 0.0625 | 25 | 0.008259 | 0.004916 | 0.013175 | 0.000569 | 2.6875 |

All [eight releases](evidence/dam.csv.gz) completed, including 40,960 triangles and 989 steps on the finest second clock. The largest absolute global volume discrepancy is below $8.68\times10^{-17}$ m³. None of the 26,325,710 internal transfers lost shared support. Both clock sequences reduce the score by about a factor of three. The strongest gain over the [previous solution](../join/evidence/extended/dam.csv.gz) occurs on the finer grids. The earlier 50 ms score was 0.03931 m at 0.5 m spacing and 0.01472 m at 0.0625 m. On the finest mesh the new score is about 11% smaller. But the 1 mm front falls 0.892 m short of its reference, against 0.705 m previously. The advancing front lags even as the integral error decreases.

Across these eight runs 43,101 triangular water and 15,850 triangular impulse tests fail. Their vertex counterparts have zero failures. A stable, rapidly evaluated front would still need a discharge and pressure history consistent with the water it assigns to each physical triangle.

## Repeat the controls

Use the project root, Python 3.10 or newer with NumPy, a C++17 compiler named g++ and little-endian extended precision with 63 explicit fraction bits. The solver generates temporary files in runs/g14-front. Its full control suite can take tens of minutes on one CPU. To verify the public data only, run the first command with the standard library. The remaining commands regenerate the controls into a fresh directory.

    python -B g14/front/review.py --controls
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    out=runs/g14-front/control-replay
    mkdir -p "$out"
    python -B g14/front/suite.py --evidence "$out"
    python -B g14/front/facets.py --evidence "$out"
    python -B g14/front/corner.py --evidence "$out"
    python -B g14/front/review.py --evidence "$out" --controls
    python -B g14/front/test_front.py -v

The [failed observer files](evidence/first) preserve the first geometry results and connectivity logic separately. To inspect the overcount, use a separate fresh directory and the original facets.py there with g14/front on PYTHONPATH. Its last step raises the recorded arithmetic error.
