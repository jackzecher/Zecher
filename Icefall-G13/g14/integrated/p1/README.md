# P1 · Reproduce the six preassigned evaluations

See [the sampling plan frozen before these draws](https://github.com/jackzecher/Zecher/blob/7b4cceb569da0ea6b76d5c161f648f55614ad749/Icefall-G13/g14/integrated/PILOT.md) and the [external table audit](../REFERENCE.md). The [lock](lock.json) binds the exact I5 shared objects, source identities, environment, stage plan and observations. It excludes edits to the simulator from this test. This trial does not replace either fixed regression series. No development island enters any interval. Use the original [I5 single-thread build](../CONTACT.md) on the same software platform. Recompile from source and check hashes before running. A mismatch is a replication problem to report. The six IDs are strictly for the evaluation here.

[Draw](../draw.py) uses the unmodified history class, recorder, operators and six closing surveys of I5. It only changes how long intermediate files are retained. Preserve the 865-step trace, hashes of all stage archives, the last authoritative triangulation, dates, durations and observer reports. Every stage still calls the original checkpoint routine including its closing hydrology. The program importing formation has no access to the observer outputs through its API. [Observation](../observe_draw.py) reads the saved mesh in separate processes. The original entry points for the two development seeds have not changed.

## Measurement checks before running

Using the same I5 development inputs through separate analysis paths reproduced the original measured values for both seeds. This included the native peaks and cols, terrain patches, paired paths, full exposure areas, slope bands and fine-detail grids, annual habitat cover, basin areas, closing discharge and all 24 randomly chosen locations per island. The old aquifer solves were read back. Neither development island was generated again for this check. The earlier defect coordinates do not carry to a new draw. The [five control groups](../test_frequencies.py) check logical exclusions, missing worlds, zero denominators, endpoint probabilities against binomial tails, coverage on a 1,001-point grid and the rejection of unrelated seeds. The grid is a numerical check of exact limits, without claims about the adequacy of six islands.

```bash
set -eu
d=g14/integrated
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
check="$W/pilot-check"
mkdir "$check"
ln -s "$W/contact/primary" "$check/primary"
ln -s "$W/contact/supply" "$check/supply"
for s in 281115 321492; do
    for k in state grid paired summits fine habitat valleys; do
        python -Bu "$d/observe_draw.py" "$check" "$s" "$k"
    done
done
python -B "$d/test_frequencies.py" "$check"
```

## Formation and observations

Target new output folders. Use absolute paths. Run formation one world at a time. Completed states may be measured while the next preassigned draw proceeds. Record failures independently, including an unsuccessful secondary groundwater sensitivity even if the primary solution converged. The original annual module uses the extended 30,000 iteration cap and 10⁻¹⁰ tolerance. Groundwater and projected habitat are annual diagnostics. There is no seasonal series for these estimates.

```bash
set -eu
d=g14/integrated
w="$W/p1"
python -B "$d/draw.py" prepare "$W/contact" "$w"
mkdir "$w/results" "$w/logs"
for s in 67522974 987628098 479094126 443250569 926909753 339434402; do
    if ! python -Bu "$d/draw.py" run "$w" "$s" >"$w/logs/$s.txt" 2>&1; then
        echo "Formation failed for $s" >&2
        continue
    fi
    for k in state grid paired summits fine annual habitat valleys; do
        python -Bu "$d/observe_draw.py" "$w" "$s" "$k" >"$w/logs/$s-$k.txt" 2>&1 ||
            echo "Observation failed for $s $k" >&2
    done
    python -B "$d/pilot_packet.py" "$w" "$s" "$w/results/$s.json"
done
python -B "$d/frequencies.py" "$w/results" "$w/results/summary.json"
```

[The packet](../pilot_packet.py) connects each observer to the input hash and retains the relevant raw counts. Receiver paths can be reconstructed from the source and destination IDs. The full raster supports and original paths remain in the simulation directory. Timings in stage metadata affect packet digests. Compare physical and observation digests, counts, connectivity and unrounded results separately. A changed machine or build can change measurements and is a separate replicate.

## Interpret a row

The allowed states of each observation are 0 for no setting, 1 for the setting without the event and 2 for the event with its setting. A single-element list gives a measurement. A longer list records all outcomes still possible. No completed result can make another draw eligible. A clipped raster leaves whole-world raster conclusions unresolved. Native mesh measurements use the full mesh. For the river questions use the 8 L/s annual mobile survey except the catchment areas, which follow every terminal terrestrial link. The grass observer uses its distinct 60 m gentle-ground definition and eight-neighbor connectivity. A possible setting without an observed outcome remains in its own uncertainty calculation.

[The estimator](../frequencies.py) enumerates every allowed completion of each question. A finished but unobserved state and a wholly missing simulation are both unknown for that measurement. Count each draw once for overall presence, once for the setting and once if eligible for conditional presence. Report counts, the fraction among known cases, logical limits across all completions, marginal exact binomial intervals and a conservative simultaneous envelope at 95% across all 30 questions. Undefined conditional fractions are flagged separately. Endpoints use equal tail probabilities of 0.025 and 0.025/30 respectively. These intervals concern random draws of this generator under one fixed setting. Detection errors and model errors are separate. No cutoff from this document changes [the original acceptance rules](../../../SPEC.md).
