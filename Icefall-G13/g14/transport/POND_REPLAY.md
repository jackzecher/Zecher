# Reproducing the pond checks

## From the published reductions

From the project root use standard Python. The [checker](pond_review.py) reassembles the interval accounts, the critical sections on the incident legs, the three storage ratings, the volume on each collected native triangle, trial coverage and the signed comparisons at each observed instant. Its independent cut tests use all partitions of 240 small directed graphs. It also checks 200 pairs of random sloping profiles against enclosing rectangles. A digest match between the compact states certifies reproducibility of those stored values. Neither a digest nor the reductions alone can recover every fluid state.

    python -B g14/transport/check.py
    python -B g14/transport/pond_review.py

## From the development archives

First reproduce [the ordinary transport study](REPLAY.md), including the conditioned runs, weather series and crossing inventory. Keep the documented one-thread environment. Use the same archive root in place of release. The rating and hydrograph use only those S1 files paired by digest. The experiment uses no viewer or output from another terrain pass.

    set -e
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    python g14/transport/pond.py release
    python g14/transport/pond_geometry.py
    python g14/transport/pond_ordinary.py
    python g14/transport/pond_trace.py
    python g14/transport/pond_witness.py
    python g14/transport/pond_events.py
    python g14/transport/pond_source.py release
    python g14/transport/pond_figures.py
    python g14/transport/pond_review.py

The [flow solver](pond.py) uses the instrumented conditioned kernel. The [one-second replay](pond_trace.py) and [substep replay](pond_events.py) each instrument a fresh copy of the same conditioned build. Registering a cut does not change that code. The [callback](pond_events.inc) records both directions on every face in memory. Python reduces these accounts to the selected faces after the interval completes. The complete per-face water and material totals are compared with the original ledgers before reduction. The compilers use the same strict options as the ordinary study.

## Records

* [Boundary metadata](evidence/pond.json), [complete case summaries](evidence/pond.csv), [balance records](evidence/pond-balances.csv.gz) and [lateral transfers](evidence/pond-terrain.csv.gz) follow the [ordinary conventions](REPLAY.md). The additional head, sill and excess values in the summaries use the original elevation datum. The cap and delivered work use the respective window's local datum. All work is divided by water density and gravity.
* [Inlet sections](evidence/pond-inlet.csv), [wet contacts](evidence/pond-contact.csv.gz), [volume and energy bounds](evidence/pond-paths.csv), [candidate edges](evidence/pond-faces.csv.gz), [bank stations](evidence/pond-stations.csv.gz), [sections](evidence/pond-sections.csv.gz), [inner balances](evidence/pond-perimeter.csv.gz), [inner faces](evidence/pond-perimeter-faces.csv.gz) and [time-step comparisons](evidence/pond-steps.csv) use the same geometry as the registered experiment.
* The [capacity calculation](pond_capacity.py) retains [pond cuts](evidence/pond-capacity.csv) and their [edges](evidence/pond-cuts.csv.gz), and [ordinary cuts](evidence/pond-ordinary.csv) and their [edges](evidence/pond-ordinary-cuts.csv.gz). A one in the wet field restricts the calculation to positive snapshot contact. A one in the remote field excludes native edges touching any inlet vertex. The bound is the sum across the cut. Flow is the independent sum over augmenting paths. Both are in m³/s. The [wet remote witnesses](evidence/pond-witness.csv.gz) use coordinates in metres relative to the original donor. Up and down specify the two sides of the cut. The water and solids refer to 30–120 s.
* [Time replay metadata](evidence/pond-trace.json) and [substep metadata](evidence/pond-events.json) map each case to its numbered compressed CSV. Each row uses one second of transfer ending at the stated instant. In the former, net and bound use the new cut computed each second. The prefix fixed refers to the partition at 120 s used throughout. In the latter, unprefixed quantities follow the positive orientation across that final cut. The prefix back is the reverse. Before, after and both give water volumes with no common wet portion of an internal edge at the indicated stages. Dry water means the receiving pool ends below both of its own edge corners. High requires over 5 cm of separation. Distance and potential are weighted by volume. Advective and jump are signed water volumes. Defect is the summed absolute error in their decomposition. [Four time intervals](evidence/pond-event-intervals.csv.gz) and [individual cut edges](evidence/pond-event-faces.csv.gz) retain the original time windows.
* [Source inventory](evidence/pond-source.csv), [outside links](evidence/pond-links.csv.gz), [possible paths to sea](evidence/pond-routes.csv.gz), [adjoining triangles](evidence/pond-triangles.csv.gz) and [file identifiers](evidence/pond-source.json) implement the [upstream protocol](POND_SOURCE.md). Route records represent topographic opportunities with unlimited spreading at a given head. No alternative water was routed there.
