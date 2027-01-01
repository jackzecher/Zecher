# Repeating the shared-edge experiment

For an audit of the public tables only, start in Icefall-G13. Use standard Python 3.10 or newer with assertions enabled.

    python -B g14/join/review.py

The checker validates provenance, matched populations, control results, interval identities, the old cut, pressure-test failures, the numerical stops and the additional ramp and work measurements. It cannot reconstruct fields from a digest.

## Simulation inputs

Regenerate the same development archives, control binaries, S1 daily series and native triangular windows as in [transport replay](../transport/REPLAY.md), including the separate [pond experiment](../transport/POND_RESULTS.md). Keep the original matched evidence directory in place. The default mesh roots are runs/g14-transport/conditioned and runs/g14-transport/pond. The field loader verifies the original mesh file SHA-256 signatures. The older moving-bed measurements are read only in the observer.

The original field conditions are zero initial water and no sediment motion. The ordinary supply uses the same upstream gauge selected before this calculation. The reservoir alternative uses the same previously registered outlet, dual length $L$, sill and head ceiling $z_s+[Q/(1.6L)]^{2/3}$ in SI units. These are conditional boundary experiments. They do not establish that the reservoir could attain that inferred head without another escape path. Neither the daily mean nor the 120 s offered pulse is an observed hydrograph.

Use a C++17 compiler available as g++, Python with NumPy, and compatible x87 extended precision with 63 stored fraction bits in 16 bytes on a little-endian machine. The plots also need Matplotlib and Pillow. Temporary local products include the compiled libraries, generated arithmetic variants and compact snapshots under runs/g14-join. Runtime and peak memory are local observations. Different compilers, math libraries or processors can alter roundoff and the development of near-dry fronts.

## Commands

This sequence writes the regenerated evidence to an empty scratch subdirectory. Use a fresh directory when repeating. The source tree stays untouched. The original binary64 failure probe reproduces its diagnostic in the local experiment directory when invoked separately. It is unnecessary for the trajectory calculation.

    set -e
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    work=runs/g14-join
    out=$work/replay
    mkdir -p "$out/extended"
    python g14/join/test_join.py
    python g14/join/controls.py --evidence "$out"
    python g14/join/extended.py --evidence "$out/extended"
    python g14/join/shore.py --evidence "$out"
    python g14/join/single.py --evidence "$out"
    python g14/join/field.py --evidence "$out"
    python g14/join/breakdown.py --evidence "$out"
    python g14/join/reconcile.py --evidence "$out"
    python g14/join/scales.py --evidence "$out"
    python g14/join/donors.py --evidence "$out"
    python g14/join/energy.py --evidence "$out"
    python g14/join/figures.py --evidence "$out"

The elapsed integration start limit in the [plan](PLAN.md) includes the failed-prefix and positive-energy replays. Their scripts require the preceding local timing ledgers. A slower machine may exhaust the budget before completing the same records. The work observer will not accept a differing snapshot.

## File guide

* [Controls](evidence/controls.json) identify the original source and floors. The [extended replay](evidence/extended/controls.json) identifies the second build. The inputs and all numerical source hashes are in the [matrix](evidence/matrix.json). The [manifest](evidence/manifest.json) retains outcomes for every case, including absent sources. [Stopped prefixes](evidence/stops.json) give the failing quantities as strings to preserve small exponents.
* Each local snapshot contains node, triangle, edge and summary arrays for all five times. [state.hpp](state.hpp) gives the column order. Digests use the sequence of the ten meaningful bytes of each extended value, in that array order and C order within each array. No uninitialized padding or file timestamps enter the digest.
* [Interval tables 1](evidence/intervals-01.csv.gz), [2](evidence/intervals-02.csv.gz) and [3](evidence/intervals-03.csv.gz) include signed errors, scales, integrated transfers and impulses, pressure, geometry, dimensions of the nonlinear solve and mechanical work. Times are seconds. Lengths, volumes, rates, momentum per density and energy per density per gravity use m, m³, m³/s, m⁴/s and m⁴. Time-integrated volumes refer to the interval ending at the indicated time. The summary's capitalized Admitted and Exported cover 180 s. Lowercase exported covers 120 s and late rates cover 30–120 s.
* [Trial summaries](evidence/summary.csv.gz) use the prefixes old and fixed for matching historical moving and fixed-ground outputs. [Thresholds](evidence/thresholds.csv.gz) report strictly positive contact and contact deeper than 1 mm. [Donor records](evidence/donors.csv.gz) preserve the measured station data and flag incomplete banks. [Cut edges](evidence/cuts-01.csv.gz) preserve both head assumptions. The [fixed cut](evidence/partition.csv) uses the old geometry even when that cut no longer minimizes capacity.
* [Native aggregates](evidence/aggregates.csv.gz) record the total wet polygon area, the area and stored volume deeper than 1 mm and water residuals after merging subdivisions. The [comparisons](evidence/comparisons.csv.gz) use the second value minus the first for changes. Normalized storage disagreement is the sum of absolute differences divided by the larger inventory. Total variation distances compare independently normalized arrays after summing children into original cells or perimeter edges. Blank cells mean undefined or unavailable.
* The public CSV format uses ordinary decimal output for readable summaries. Values outside binary64 range may print as zero. Contact, exposure tests, maximum-flow capacities and ledger checks are calculated before table conversion. Logarithms and selected extended decimal strings distinguish tiny states in the numerical failure and arrival tables.
