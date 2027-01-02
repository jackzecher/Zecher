# The clock can be fixed while the physical answer stays uncertain

January 1, 2027 · [W2 protocol and source equations](W2.md) · [Numerical checks](breaking/summary.json) · [Primary records](breaking/primary.csv.gz) · [Storm and material sensitivity](breaking/forcing.csv.gz)

The event solver tracks the cost of crossing the next face in units of unattenuated travel. It carries unused time across edges and remembers partial advance when a reporting period ends. A separate solver integrates the motion in time and accumulates the energy expended in breaking. The first uses a scalar root in log probability and the second uses bisection. Both solve the same steady, idealized shelf. This is a test of a moving boundary and of the meaning of its offshore conditions.

**The numerical tests pass. The absolute retreat rate remains unconstrained.** At 15 mm/yr initial speed, 5 m significant incident height, 10 s period and a 25,000 year window, W1 would move 375 m at full exposure. In W2 the depth and how we admit waves onto an abrupt shallow shelf matter much more than the time step.

| Depth before tide and surge | Incident power admitted at saturation | Retreat with saturation (m) | Retreat retaining excess until dissipated (m) |
|---|---:|---:|---:|
| 0.6 m | 9.56% | 23.60 | 183.67 |
| 2.0 m | 33.34% | 62.40 | 105.90 |
| 4.0 m | 99.05% | 141.47 | 141.70 |
| 8.0 m | 100% | 292.64 | 292.64 |

At 0.6 m the first approach rejects 90.44% of incident power on entry and dissipates 4.79% of the original incident amount in transit. It does not explain whether the rejected power breaks, reflects or runs up. The second permits a supersaturated wave field to persist while breaking at the maximum probability. It can even invert the ordering between 0.6 and 2 m because the imposed bore dissipation scales with the square of the limiting height. This is a warning about applying the formula outside its domain. Neither boundary treatment is vindicated by the energy ledger. In 74 of 288 matched forcing pairs the second trajectory is over 25% longer. The largest factor is 23.04. These comparisons are parameter sweeps, not geographic probabilities.

Within 1,152 planned base records the largest time subdivision effect is below 1e-12 m, the largest difference between front integrations below 5e-10 m, and the largest normalized energy ledger error below 2.5e-12. 576 forcing records include the base settings. The two tables are not independent experiments. All 11 platform test groups passed. 'initial' is incident variance flux, m³/s per unit crest convention, multiply by density and gravity to obtain W/m. 'fraction' and 'transmitted' are dimensionless flux fractions from the independent solutions. Reporting intervals do not change the physics in this constant-depth fixture. Applying that result to a two-dimensional eroding shelf would require further tests.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    export LANDSO="$PWD/runs/g14-fabric/build/engine/land.so"
    python -B -m unittest discover -s g14/platform
    python -B g14/platform/breaking.py runs/w2
