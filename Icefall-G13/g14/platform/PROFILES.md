# Which waves reach the cliff?

1 January 2027 · [W3 protocol](W3.md) · [Full quantiles, direct integrations and signed errors](profile/summary.json) · [W2 equations and sources](W2.md)

A steep shore still has a shallow zone. Averaging the last 240 metres into one depth can lose it almost entirely. The result depends on how abruptly the incoming waves encounter that zone. This is a material uncertainty in the cliff retreat model and therefore in the accommodation space for coastal sediment.

I followed every eligible W1 seaward link from its interpolated sea crossing over the original triangles. Of 3,020 paths, **1,655** reached 50 m water depth within 2.4 km without first meeting land at a sample. No bracketing, mesh exit or empty path failures occurred. Open paths make up a conditional sample. A headland may be counted several times and a protected bay may never enter the calculation. An intervening sliver less than 2.5 m wide could be missed.

| Terrain | Open | Land obstruction | Too shallow | Saturated power | Surplus power | Median paired excess |
|---|---:|---:|---:|---:|---:|---:|
| G13 281115 | 482 | 258 | 135 | 4.1% | 15.0% | 10.64 pp |
| G13 321492 | 345 | 193 | 59 | 4.6% | 5.6% | 0.28 pp |
| F1 281115 | 506 | 311 | 131 | 4.4% | 25.2% | 21.50 pp |
| F1 321492 | 322 | 224 | 54 | 4.3% | 5.6% | 0.45 pp |

The power columns give medians at 2.5 m integration spacing. In the saturation calculation, the local breaking bound excludes excess as soon as it enters each strip. The other calculation dissipates that excess over a finite distance. These are alternatives for unresolved physics. Neither predicts how much energy is reflected. The last column takes the median of the differences, in percentage points, over the same profiles. Reported powers describe wave flux at the mean sea datum under the W2 offset. They cannot be converted directly to metres of erosion.

## The wave grid misses the shallow toe

Median change in transmitted fraction from coarsening depth strips over the **same** profile, in percentage points. Positive values mean a greater flux came through. The first number in each pair is saturation and the second is surplus.

| Terrain | 60 m | 120 m | 240 m |
|---|---:|---:|---:|
| G13 281115 | +0.4 / +1.8 | +1.9 / +8.3 | +16.6 / +28.3 |
| G13 321492 | +0.5 / +1.3 | +1.4 / +5.9 | +7.9 / +18.6 |
| F1 281115 | +0.6 / +1.9 | +3.4 / +9.4 | +29.7 / +26.3 |
| F1 321492 | +0.4 / +1.1 | +1.1 / +5.3 | +4.9 / +22.1 |

The two islands respond quite differently to the entry rule. A fixed reduction in wave attack across the entire island would miss this geometry dependence. The unresolved profile and boundary condition remain reasons to withhold a change to production physics.

## Numerical checks

The integration starts at the first sampled 50 m crossing and works shoreward. Within each strip, depth is the trapezoidal average of every 2.5 m subinterval, plus the W2 offset. The final shoreward strip can be shorter. For the local power ratio B the loss over distance is proportional to Qb. Tabulating the integral of 1/Qb permits rapid inversion as depth varies. Above B = 1 the surplus loss rate is constant. Below 0.025, Qb is smaller than 5 × 10⁻¹⁸ and further loss is treated as zero. No path is added to the terrain.

All 23,170 transmissions met the positivity, gain and budget checks. A separate integration using the full dispersion root, log bisection and DOP853 on every fine strip on the first five open profiles in each case and rule (40 checks) differed in transmitted fraction by at most 4.44 × 10⁻⁹. That measures numerical agreement only. The original spatial support is still that of the native terrain. Wave direction, ebb, tide history, diffraction, sediment movement and actual cliff failure require additional work.

From Icefall-G13 after the F1 and G13 runs, using the original shared library and one thread:

    export LANDSO="$PWD/runs/g14-fabric/build/engine/land.so"
    python -Bm unittest discover -s g14/platform -p 'test*.py'
    python -B g14/platform/rays.py /path/to/G13/release runs/g14-fabric/output runs/w3
    python -B g14/platform/transect.py runs/w3 runs/w3/out
    python -B g14/platform/pack.py runs/w3/out runs/w3/profile

In [the profile directory](profile), index each trace by the zero-based row of its rays file after the header. Negative counts −1 through −4 mean missing bracket, leaving the terrain, blocked by land and too shallow respectively. The two companion files record the fractions transmitted, excluded at transitions and dissipated during travel. All transmitted quantiles, comparison counts, discrepancies and budgets are in the JSON.
