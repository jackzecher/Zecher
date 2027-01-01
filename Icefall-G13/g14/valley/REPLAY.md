# Reproducing the native-valley experiments

To cross-check the published reductions and the referenced source digests with standard Python alone, run `python g14/valley/check.py` from Icefall-G13. The check reports recorded failures explicitly. It cannot verify the raw mesh without the original inputs.

For the full simulation, use the repository Python environment plus a C++17 compiler named g++. Run from Icefall-G13. Inputs are the G13 development archives and the **original control binaries** before any viewer experiment. They are read-only. In the commands, `release` contains the two seed directories with stage6.npz and `out/controls` contains 281115.bin and 321492.bin. Supply those two directory arguments from the appropriate archive location. Match the complete archive and binary digests in the two network reports. Generation on a different platform can change the ground. The checks of receiver order, coordinates, discharges and knot order are necessary even when the seed matches.

Use an empty runs/g14-valley directory for an independent run. Only that scratch tree is written. Compiled libraries there are locally built intermediates. The .npz patch files and control tables are external to Git. All campaigns use a single CPU thread. A browser, GPU and additional terrain generation are unnecessary with these inputs.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python g14/valley/test_rays.py
python g14/valley/test_water.py
python g14/valley/test_boundaries.py
python g14/valley/test_energy.py
python g14/valley/test_transfer.py
python g14/valley/test_side.py
python g14/valley/test_inlet.py
python g14/valley/test_intervals.py
python g14/valley/test_events.py

python g14/valley/study.py release out/controls
python g14/valley/energy.py release out/controls
python g14/valley/transfer.py release out/controls
python g14/valley/side.py release out/controls
python g14/valley/windows.py release out/controls
python g14/valley/pulses.py
python g14/valley/continuation.py release
python g14/valley/plate.py
python g14/valley/refine.py
python g14/valley/report.py
python g14/valley/inlet.py release out/controls
python g14/valley/release.py
python g14/valley/events.py
python g14/valley/inlet_chart.py
python g14/valley/diversion.py release out/controls
python g14/valley/rounding.py

for file in g14/valley/evidence/*; do
    cmp "$file" "runs/g14-valley/$(basename "$file")"
done
```

The larger commands can be prefixed with `nice`. The byte comparison tests the whole recorded reduction, including embedded input and scratch hashes. Different toolchains, library versions or compression metadata can change a hash. Investigate a mismatch from its earliest source. No run can validate a different mesh just because a visual result looks close. To resume a pulse campaign in the same directory, use unchanged source files and the same inputs. A stopped write between a reference JSON and its associated .npz requires replay in a fresh output location.

## Evidence keys

* **network.json** contains the archive pair, the all-source routing accounts and the fixed original station cohort. The samples are registered in export coordinates, positive east and north, with sea datum at zero. The raw archive coordinate is the displayed coordinate plus the reported origin. Area is horizontal. An original source donor, a nominal radius and an along-path fraction identify a paired section. `lost` means a flagged station ceases to be flagged. `new` counts the reverse transition. A transfer to the first marine vertex ends the surface route. The wash load is an external tagged volume.
* **side.json** traces the line to the lower final bank. A face is classed by all three vertices. Counts by incident interface type can overlap. The recorded width is the full span, while the traced length runs from axis to bank. A dry unconstrained sample requires a complete exposed initial fan, no retained link or boundary capture, and no storage-adjacent face on that side.
* **capacity.json** uses a prescribed total-head ceiling. The paired weights are the original rates at the three stations of each link. The recomputed weights are rate times path length. Weighted shortfall fields measure the share of weighted stations whose discharge cannot fit the bound, not the missing volume of flow. A `1m`, `5m` or `20m` label is an offset on **each** side of the path.
* **transfer.json** measures the next native section under alternative upstream total heads. Station pairs have one shared original donor rate. Any row with no valid upstream area is excluded from the speed and head percentiles and retained in the missing count. The archive condition transfers a control-table head between incompatible geometries.
* **pulses.csv** has one row per numerical case. The division is the number of subintervals along a native edge. `ref` uses the original pulse. `free` removes friction, `surge` quadruples the rate, `reverse` switches initial edge order, and `refine` identifies the later refinements. The two site labels selecting the same physical emitter on 281115 remain separate. A time suffix gives elapsed seconds. The source ends at 120 s. The final observation is at 360 s.
* Water, fine and sand fractions in that table are relative to the corresponding total injected volumes. Fine denotes 20 µm and sand denotes 200 µm. Each material input in cubic metres is 0.0001 times the water input. `beyond_lo` and `beyond_hi` bound export or deposition outside the old nominal corridor. `edge` and `planes` error bounds are in metres per unit exiting volume, averaged by actual export. An empty distance denotes an unavailable prediction. `same` describes coincident first-contact forecasts, independent of whether either forecast was close.
* `shift_m` is the norm of the change in the first moment at injection divided by total input. `origin_dry_share` describes what fraction of the incident fan angle belongs to cells still below the emitter at shutoff. `jump` measures the higher wetted surface above the greater of the other pool and the minimum elevation of the shared edge. An active face has some positive jump on its wetted length. `pressure_ratio` is the largest momentum-rate to pressure-force ratio seen during face solves. Each potential-energy entry in m⁴ is energy divided by water density and g. `face_loss` includes drag. `implicit` is additional energy lost to the discrete exchange. `implicit_share` divides it by total potential release. Blank ratios have zero or negative release.
* The cell and patch errors take the worse of the supply and shutoff phases. `cell_gt_0p1pct` counts individual cell, class and interval comparisons before applying a rounding floor. The root-width sum bounds unresolved per-exchange bracket widths on that discrete trajectory. It is not a bound on cumulative solution error following perturbations. **pulses.json** includes extrema, sensitivity pairs and the CSV hash. The CSV uses ten significant digits, while the JSON summaries use unrounded fields.
* **nested.json** records the interior and annulus ledgers separately. `out` and `back` count gross volumes, including repeated exchanges. `inner_net` also includes direct open exits. Downstream `same` and `other` refer to the donor's original marine node. `interface` marks a boundary lacking a neighboring exposed triangle. `reentry` captures paths returning to a patch edge shared by two internal triangles or to an internal face. A route tracking only the perimeter has not yet reentered. `mouths` provides the actual terminal identifiers for resolved continuations. Substance triples always read water, fine suspension and sand suspension, with deposition ledgers using zero in the water slot.
* **inlet.json** compares minimum wetting volume, potential and available inlet conditions for each predeclared mesh. Initial horizontal shifts are vectors in metres, potential terms in m⁴. The release ledgers use water, fine grains and sand in that order. The settling account restarts at 120 s and earlier deposits are kept separately. Each flag gives triangle, substance index, residual in m³, throughput in m³ and ratio.
* **release.json** keeps the physical source division fixed while the numerical division changes. The six initial errors refer to water and two solids, potential, and east and north first moments. Exported, deposited and retained fractions use the same original input as denominator. Energy entries are in m⁴, time in seconds and distance in metres. The [short-interval review](INTERVALS.md) preserves the fail-fast exception and the original floor checks. A compensated sum is an additional diagnostic only.
* **events.json** replays whole failed trajectories through the last failed sample. The unchanged counts give debit, credit and both simultaneously. The reported residual is initial water minus final stores and exports, summed in exact units before conversion to m³. A shadow balance applies the same transfer amounts to exact stocks without feedback into the pressure law.
* **diversion.json** retains the independent conflict sample and both possible continuations. Its water and sediment accounts follow the same conventions as the main pulses. **rounding.json** indexes the phase-counter replays and their compressed cell records. In each cell file the first index selects the corresponding replay, counting from zero. The original large ratios remain in the published pulse table and cell observations.

## Controls and history of failures

The ray controls include tilted facets, alignment under rotation, a collecting fold, a dry-domain limit, a convergent valley, a conservative split and rejection of a cycle. Further controls check a low bank behind a ridge, a disconnected patch, nested geometry, two-way transfer and a real return to an earlier control volume. The section tests use exact geometries, numerical integration, an independently inverted rate, a submerged pocket and a sheet with zero crest rise.

The first storage build failed on a compiler name conflict. An initial energy observer build used member access where a pointer was required. Neither produced a field result. In the first hydraulic controls, integrating a partially wet face with both free and submerged segments applied the wetted fraction twice. One reference discharge was 1.675581 m³/s against the erroneous 0.900625 m³/s. Use the full edge length when weighting each separate partial interval. A closed, nearly level pool also exhausted the implicit iteration count. Fall back to bisection after twelve derivative steps and retain the feasible bracket width. All initial control failures preceded the physical campaigns. Recheck the stationary lake, dry sill, open side, exact grain decay, rotation and vertical translation, opposing edge orders, pressure bound and independent quadrature before the field inputs.

The first synthetic ridge test in the supplemental bank-side observer had a 3 m transect with only 2 m of ground on its opposite side. It stopped at the open mesh boundary as intended. Extend that synthetic triangle along its own plane for the ridge test and check refusal past the new boundary separately. No island or station geometry changed.

The first disagreement challenge stopped when its summary reader got a NumPy array where the original table reader expected a saved JSON list. Load the saved record by the same path as in the reference aggregation before summarizing. This affected the first table conversion, after the physical pulse. Repeating the challenge from the start reproduced every physical result of the initial pulse exactly.

For a combined test run use `python -m unittest discover -v -s g14/valley -p 'test_*.py'`. The 41 controls test the implementation. This count excludes the physical trials and their retained failures. The measured floor comes from the three componentwise maxima of cell discrepancies on a closed eight-triangle disk with an initial supply interval of 120 s and a second 120 s interval with no input, in both visit orders. The same recorded floors were used for the short fixed-pool checks. Their clocks and larger stocks differ from this control. No new floor was fitted to the short-interval errors.
