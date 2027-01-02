# Replaying the transport tests

From Icefall-G13, check the archived reductions and kernel identifiers with standard Python alone.

    python -B g14/transport/check.py
    python -B g14/transport/review.py

The checker includes both numerical builds and retains failed cases. It verifies identities on the published interval tables. It cannot inspect cell fields from a digest alone.

## Full simulation

Use the original development archives, matching original control binaries, Python with NumPy and SciPy, and a C++17 compiler available as g++. Extended precision is required for the inventory accounts. The local library is built with optimization, strict floating point semantics and contraction disabled. Use a platform where NumPy long double and C++ long double match and have at least 63 stored fraction bits. Matplotlib and Pillow generate the figures.

1. Follow the [native valley reproduction](../valley/REPLAY.md) through the study and triangular window extraction, matching the committed network identifiers. The [inlet records](../valley/INLET_RESULTS.md) in the repository define the four reference inventories. Matching the integer seed alone is insufficient.
2. Use the [S1 primary series](../seasons/METHOD.md), including the ordinary hydrology and first two years of spin-up. Preserve the full five-year sequence. The selected [weather indices](../seasons/REFINEMENT.md) are zero-based 54 and 268 in the third year. Day 54 starts the longest dry spell. Day 268 has the greatest single-day weather total. Neither selection used discharge at a patch.
3. Begin with an empty runs/g14-transport. Supply the actual archive and binary directory arguments in place of release and out/controls. The structure under release is one directory per seed containing stage6.npz. The control directory holds 281115.bin and 321492.bin.

The example places all regenerated evidence in the local experiment directory. No formation or viewer file is overwritten.

    set -e
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    python g14/transport/patches.py release out/controls
    python g14/transport/test_transport.py
    python g14/transport/controls.py
    python g14/transport/field.py
    python g14/transport/condition.py diagnose
    python g14/transport/condition.py controls
    python g14/transport/condition.py field
    mkdir -p runs/g14-transport/summary
    python g14/transport/report.py --evidence runs/g14-transport/summary
    python g14/transport/verify.py --evidence runs/g14-transport/summary
    python g14/transport/survey.py out/controls --evidence runs/g14-transport/summary
    python g14/transport/entry.py --evidence runs/g14-transport/summary
    python g14/transport/nested.py --evidence runs/g14-transport/summary
    python g14/transport/contributors.py release --evidence runs/g14-transport/summary
    python g14/transport/connectivity.py --evidence runs/g14-transport/summary
    python g14/transport/paths.py --evidence runs/g14-transport/summary
    python g14/transport/fall.py --evidence runs/g14-transport/summary
    python g14/transport/sheet.py --evidence runs/g14-transport/summary
    python g14/transport/pathways.py --evidence runs/g14-transport/summary
    python g14/transport/figures.py --evidence runs/g14-transport/summary

An interrupted field run can resume with the same field command and the --resume option. Original and conditioned runs have separate immutable source manifests. The conditioned build is prepared in an isolated directory with a link to read the original valley data. It changes only the arithmetic of the zero-transfer direction calculation, as specified in [the conditioning protocol](CONDITION.md). The two builds must keep their complete independent case lists.

## What is preserved

* The input reports contain archive, binary, site and series digests. They give every external donor, the complete incident legs, the measured funding, the omitted tributary counts and any unavailable crossing. Their annual aggregates and the daily discharges are in m³/s. The solver reads no observer line or nominal bank position.
* Each successful case makes a local JSON interval record and a compressed snapshot archive. Snapshots include every observation's triangle state, columns, edge ledgers, signed cell errors and scales, and all step-by-step water and solid export volumes with delivered water. The state contains separate *changes* in two bed stocks at each of three corners. Arrays are converted to binary64 only after the primary extended-precision audit. [The shared enumerations](stores.hpp) specify column order. The public manifests include the digests and the failed case names. A different compiler or platform can change last-bit observations and the evolution of a drying front.
* The public summary CSVs give one row per planned trial. Times are seconds. Lengths are metres. Volumes are m³ of water or equivalent solid. Concentrations are volume ratios. The input quantity designated funded is an inventory for the pools and 120 seconds of the daily mean otherwise. Passage times refer to this full quantity. A blank numerical cell means an undefined quantity or missing trajectory. It never stands for a zero measurement.
* The compressed interval CSVs can be read with Python gzip.open in text mode. Balances gives signed patch discrepancies, the largest cell discrepancy by component, throughput scales and all failure counts. Work retains hydraulic and material energy terms, impulses evaluated through the momentum balances, and the numerical solve counters. Terrain gives actual wet area, cut and fill subareas, maximum surface and bed steps, exterior support bounds and all three lateral control volumes. Material balances and work are local to an interval. Spatial transfers and terrain change are cumulative from the beginning of a run.
* The replay table subtracts each original result from its arithmetic replay wherever both finished. The floors table applies both sets of closed-control floors to the second build. Verification independently integrates storage and pressure moments by whole triangles and dry complements, bed potential by edge midpoint quadrature, and checks the cumulative source history. The two stricter energy comparisons use actual changes, work and loss magnitudes without including pre-existing stationary energy in the scale. They are supplementary to the registered checks.

## Comparing different meshes

The changes and uncertainty tables use the arithmetic replay for all successful trials. Compare subdivisions by summing the children back to the same native triangles and the exits back to their native perimeter edges. No interpolation or alignment to a preferred route is used.

* Exit total variation is half the sum of absolute differences in the normalized water allocation over all native exit edges, remaining patch storage and withheld supply. The result lies between zero and one. Its denominator is funded water. The water difference at 120 s is the summed absolute stored-water difference per native triangle divided by the same amount.
* Bed difference is the sum over native triangles of the absolute difference in signed solid-volume changes. This is sensitive to relocation. Cut and fill totals integrate the two signs separately on the original calculation mesh.
* For daily trials compare the primary and fixed-bed runs. For an initial pool compare mobile and fixed cases on the finest designated mesh at the shorter step. For each quantity also compute the largest pairwise difference among the mobile numerical variations. For daily trials these are primary, native, refined, shorter step and reversed order. For a pool they include all designated meshes and both clocks. An incomplete comparison or a signal inside that measured range cannot establish a robust bed effect. The envelope is a sensitivity test, without a statistical confidence interpretation.
* The larger window repeats inlet selection independently. A different contributing tributary or aperture can change the experiment itself. The alternative aperture rule and the two efficiency variants are kept separate from the numerical spread.

## Additional observers

The two builds and the earlier storage comparison remain independent of the following observations on the conditioned trajectories. Their protocols indicate when they were added. No observation changes a registered outcome.

* [Tributaries](TRIBUTARIES.md) checks **all** entering arcs, including ice and other ineligible gauges, in [crossings](evidence/crossings.csv.gz). [Source shares](evidence/source-shares.csv) compares the measured daily terms with the observed interior rate. Exposed totals include the selected source.
* [Entry](ENTRY.md) uses cumulative gross lowering and peak delivery head to bound the possible displacement of inflow during the entire delivery. The [entry table](evidence/entry.csv) reports distances in metres, volumes in m³ and mass shares beyond four radii.
* [Nested windows](NESTED.md) uses signed crossings in both directions on every original subedge. The [raw table](evidence/perimeter-faces.csv.gz) and [inner accounts](evidence/perimeter.csv) retain cumulative water and both grain volumes. Positive and negative parts refer to the net transfer on each distinct edge.
* [Sections](SURVEY.md) gives the construction of the [station file](evidence/stations.csv.gz) and two tables with one record per side. All gaps are signed and measured in metres. The original endpoint test compares the worst gap to 0.05 m. A field containing open also requires the intervening crest to be at or below the datum to within $10^{-9}$ m. Actual comparisons require wet contact at the original axis.
* [Connectivity](CONNECTIVITY.md) distinguishes water present at one instant from past transport. In the [component file](evidence/connectivity.csv.gz), `groups` counts connected wet regions. `source` and `largest` refer to fractions of stored water, and `reaches` and `remote` count connected non-inlet subedges, with or without adjacent native edges. The second algorithm used in the [plates](pathways.py) cross-checks component counts and source-volume shares on the three mesh levels. The thickness of each red rim scales with the square root of that subedge's fraction of exterior discharge between 30 and 120 s.
* [Path lower bounds](PATHS.md) are evaluated separately for each possible exit, with the [case summaries](evidence/paths.csv) and the path-faces chunks retaining signed margins. The thresholds use the actual post-erosion edge heights. Exterior edge indices refer to the mesh returned by [the original patch loader](patches.py). A field ending in out reports volume from 30 to 120 s on those edges.
* [Transfer events](FALL.md) instruments the existing conditioned kernel using [the callbacks](fall.inc) and compares every regenerated archive digest to the original. The [record](evidence/fall.json) retains two controls and all statuses. In the [interval table](evidence/fall.csv.gz), pair, block and source distinguish individual faces, simultaneous groups and admission. Total counts all water. Water, fine and coarse accumulate transfers into a cell whose entire receiving edge is above its final water. Potential is the summed lower bound on gravitational drop in m⁴. Distance sums m³ times the minimum transverse relocation. Fast counts transferred volume whose minimum distance exceeds the reference speed times one step. Above, max_volume, max_momentum and max_kinetic instead concern state refreshes with an actual speed above the reference. Speed2, at_volume and at_ke refer to the fastest refresh. A positive extended-precision inventory can round to zero in the binary64 CSV.
* [Inclined current](SHEET.md) tests a manufactured plane independently of all sites. The [control file](evidence/sheet.csv.gz) preserves each spacing, depth, clock and friction choice. Acceleration is the change of integrated longitudinal momentum divided by the original water volume and elapsed time. Force errors are normalized by the expected gravitational force. Redistribution is the absolute change of water per cell summed and normalized by initial volume and the distance traveled in grid units. Drop is lost potential per unit water volume, in metres. The pressure ratio compares the exact uniform-depth pressure integral with that implied by horizontal storage.

The public [observer checks](review.py) use only the Python standard library. The two independent matrix checks always read the published evidence directory. To compare a fresh run with the archive, keep the two directories separate. The compressed CSVs use a fixed zero gzip timestamp. A different compiler, math library, long-double format or graphics stack can affect exact digests.
