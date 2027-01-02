# R1 observation protocol

Start with [PLAN.md](PLAN.md), the [field context](READING.md), and
[V1's map test](../succession/PATTERN.md). This is an external observation
driver. It leaves the original solver, the release archives and all
intermediate formation decisions unchanged.

## Reproduction

Use a new scratch path from the G13 source root. Linux with the existing
G13 NumPy, SciPy and C++17/OpenMP toolchain is required. Plates use Pillow
and DejaVu Sans. The V1 archives come from [the V1 driver](../succession/README.md).
V1 is only used for the retrospective choice of native graph edges and
vertices. Formation uses no V1 fields.

```bash
python -B g14/regolith/run.py ../../G13/release runs/g14-succession runs/g14-regolith-repeat
```

The launcher uses one numerical thread. Each expensive command waits for
about 1.7 million KiB to be available. Set aside up to 140 MB of scratch
for a serial pair. The release and V1 inputs are read in place. The
formation worker uses a 1.04 GB **virtual** address limit, including shared
libraries. The resident target is under 900 MB. A different host, library
layout, compiler or CPU may require a different virtual limit. The
observer build uses
[the isolated performance staging utility](../performance/stage.py)
with shore, grid, edges, slides and drift enabled. The alternative solver
that previously diverged remains disabled. The current test concerns
these specific source revisions, two islands and one final formation
stage. Equality of that stage cannot establish equality through earlier
formation.

* `prepare.py` copies and instruments a fresh build. It adds callbacks in
  `advance`, frees expired locals and skips updates of selected cumulative
  output fields. It leaves all solid, ice, water and climate operations
  active. `replay.py` reconstructs the 30 m to 20 m remap with the original
  conservative integration and archived final geometry. It retains the
  physical fields read by the next advance. The remap is run in a separate
  process, written losslessly and removed after the first two advances.
* The projected geology drops inactive faults and grids after projection.
  Layer attributes are regenerated from their defining fields in each
  advance. Passive outputs that never affect a physical decision reuse
  private space across disjoint kernels. In particular no reconstructed
  cumulative scar or flood histories are exported. Wave and wind forcing
  arrays are packed losslessly after dunes and unpacked after repose on
  the next call. This is a memory optimization for the observation run.
* After each interval compare every column of the 46-column physical
  ledger with the archived record. Independently reroute the final bed
  and compare bytes, dtype and shape of 25 fields including bed, mobile
  stock, groundwater, snow and ice memories, pending debris, dune state,
  runoff, discharge, water surface, receiver graph, marine mask, mode
  and climate. The release file digest and V1 native indices must match.
  No conclusion about an individual archived vertex follows from a
  divergent replay.
* `audit.py` samples the fixed final cohorts through all 52 advances.
  It reconstructs the analytic weathering increment inside `creep` in
  NumPy for the time series. The C++ and NumPy math libraries can differ
  in the last bits of `exp` and `log1p`. `timeline.py` preserves every
  nonzero accumulated transition and selected snapshots of the mean depth,
  mean substrate response, thin, thick and zero counts. The last step
  preserves entries to each class. The group named `barer_ring` counts
  neighbours of barer centres, including multiplicity. The edge groups
  count ends, so a vertex contributes once per qualifying edge.
* `instrument.py` extracts separate copies of the two native C++ kernels
  and adds gross transfer counters. `terminal.py` runs both the original
  and the instrumented copies on the retained terminal inputs. It checks
  the raw output hashes of the original isolated calls against the
  integrated calls. The instrumented copies are checked against the
  originals separately. `test_terminal.py` tests a two-vertex depletion,
  several destinations, production exclusion, supply capping, and full
  ring logic before the island replay.
* `inventory.py` counts same-stage depth contrasts on the contemporary
  graph. Heights are relative to that stage's sea level. Terrestrial
  support is exactly marine flag zero and routing mode zero. Counts are
  per undirected edge or native vertex. Areas use each vertex's one-third
  share of its incident triangle areas. The modern inventory is checked
  against the previous V1 soil-only counts. Terminal operator tables use
  **fixed** modern support and heights even for intermediate stocks.
* `terrain.py` fits an unweighted plane to the entire neighbour ring of
  each interior point. Grade is the tangent magnitude of that fit. Local
  relief is the centre height minus the fitted intercept at the centre,
  positive at bumps. Patches use edge connectivity within the indicated
  elevation band. Area in small components depends on both resolution
  and clipping at band boundaries. `maps.py` draws the corresponding
  barycentric areas from triangle edge midpoints and centroids. Each row
  uses one original V1 area draw or the lowest native ID in one singleton
  cohort. Triangle grades in the plates are direct three-point grades.

## What can change the stock?

1. Uplift moves rock and cover together. The first routing pass runs on
   that bed with the current ice. Channel incision, subglacial erosion
   and overbank deposition share the fluvial update. Ice-margin dump,
   lateral cutting, debris chutes and shallow slips then operate in turn.
   A change at `river` alone does not distinguish the embedded sources.
2. For a mobile depth H, a positive bare-rock potential P and duration
   dt the new mobile depth before creep is
   H + 0.45 log(1 + P dt exp(−H / 0.45) / 0.45), in metres. No surface
   height changes at conversion. On a downhill edge of grade g, width w,
   local diffusivity D and substep h, the demand is D g w h divided by
   1 − min(g / 0.95, 0.97)². If a vertex would send more than half its
   mobile volume, one common factor limits all these exports in that
   substep. Deposits cannot leave again until the next substep.
3. Deep failures follow. Repose then moves loose stock down the steepest
   excess grade, starting high and reactivating neighbours. Dry limiting
   grade is 0.68 plus a term up to 0.22 times exp(−H / 1.5), with the
   original formation vegetation and ice factors. Below sea level the
   limiting grade is 0.12. Dry stock at or below 2 cm is skipped. Dry
   excess must pass a height tolerance of 2 cm plus 0.002 times edge
   length. The transfer toward the angle limit can consume the whole
   donor. An exposed node can refill and move again in the same call.
4. Shore erosion, mouths, drift and dunes precede implicit spreading.
   Mobilities for inland lakes depend on water head and the updated bed.
   The G13 head was computed **before** erosion and includes ice. See the
   independent [pond and ice review](../numerics/POND-REVIEW.md).
   Present-day mode alone cannot classify all earlier mobilities.

For pure transport the volume residual is the area integral of the mobile
depth change, excluding production. The exposed rock contact check is
max |Δsurface − Δstock|. The potential change is the sum of area times
surface displacement times mean initial and final height, in m⁴. It is
proportional to gravitational work for constant bulk density. It is a
signed diagnostic, with a negative value for a downhill redistribution.
The shore potential can do work. Gross material sent counts repeated
relays while net incision and fill per column cancel those relays.
Neither quantity is a catchment denudation rate.

## Reproduce the controls and verify

Read [CONTROL.md](CONTROL.md) first. On the completed scratch directory
from the preceding commands run

```bash
python -B g14/regolith/controls.py ../../G13/release runs/g14-succession runs/g14-regolith-repeat
python -B g14/regolith/verify.py runs/g14-regolith-repeat
```

`controls.py` checks the two original replay records and original operator
digests before recycling the four large scratch inputs to creep and
repose. Their compact checks and the original spreading inputs remain.
Run those isolated operators before the controls if repeating them
manually. The paired experiment makes a second disposable build,
checking the C++ sources against the first. The Python change goes
through `g14/numerics/pond_stage.py` on the exact checked optimized
form source **before** observation hooks are attached. The base C++
spreading solver remains the one supplied in G13. Both paths use the
same conservative remap and the same 20 m geometry.

`follow.py` retains the original head-based coefficients on the
corrected trajectory's final incoming call. The shadow calculation
reads the original mode and head, applies the same swash condition and
does not feed back into any live field. The fresh coefficients, stock,
ice, wave zone and both heads reach a private compressed archive.
`follow_check.py` independently replays this call with and without
the correction and checks the fresh result against the terminal bytes.
The old-law result on this new history is a single-call counterfactual.

For each complete trajectory, `verify.py` checks source identities,
terminal input digests, ledger agreement where a historical reference
exists, consistency of summaries, relative volume and interface
residuals, closure of classification counts and the separate face
block. `--dest` can collect the compact reports in a **new** directory.
No solver reads those reports for a decision. Figures in the text are
rounded. Raw floating-point and count values are retained in JSON.

## Execution history and limits

* The first builder attempt matched an unaligned drift-call anchor
  incorrectly. Two startup attempts failed before the first completed
  advance due to a mistyped local release (`ex` instead of `ex_`)
  and an early release of the vegetation factor still needed by chutes.
  Both were corrected in the observation wrapper. A later control-flow
  anchor for packing also matched two sites and was replaced with an
  unambiguous match. None of these assembly or startup failures supplied
  a result.
* An initial 281115 worker with a 995,000,000-byte **virtual** ceiling
  stopped with an allocation failure after 36 matching advances. Earlier
  release of regenerated geology fields and collection of transient
  objects extended the next attempt to 48 matching advances. It also
  hit an allocation failure. Their last reported peak resident sizes
  were 791,120 and 780,836 KiB. Both trials were discarded and restarted
  from the original archive. No failed worker's state entered a completed
  history. Both full replays use packed forcing arrays and a 1,040,000,000
  byte address ceiling, allowing for nonresident library mappings.
* The completed reference continuation workers peaked at 754,184 and
  630,080 KiB resident, with 1,753 and 1,225 CPU seconds excluding
  remapping, compilation and standalone diagnostics. Separate remaps
  peaked at 601,776 and 499,432 KiB. The largest full-stage solid
  residuals in absolute proportion of release throughput were
  4.68 × 10⁻¹¹ and 1.81 × 10⁻¹⁰. Five small observer and mechanical
  checks passed. This is local reproducibility evidence for this
  experiment. It does not revise any G13 acceptance gate.

