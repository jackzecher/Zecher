# Reproduce the coincidence test

Run from the Icefall project root containing `g14`, using Python with assertions enabled. This study reads only existing development data. It does not compile or run a terrain generator, hydrology solver, renderer or browser.

## Check the public evidence

The first three commands use only the Python standard library. The tests additionally use NumPy. No original full-size states are required.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -B g14/lakes/duration.py g14/lakes/combo
python -B g14/coincidence/audit.py
python -B g14/coincidence/windows.py
python -B g14/coincidence/test_coincidence.py -v
```

* [The audit](audit.py) verifies source and table hashes, the original S6 census, the station join, daily gap and joint-day calculations, prior study identifiers, normal-flow sections, reconstructed head, and witnesses on the stored planes. It recomputes [counts.json](evidence/counts.json) and compares it with the saved result.
* [The window check](windows.py) verifies the [second energy bound](evidence/head.json). It independently samples 64 subdivisions along each triangle side in four native windows. The [figures](draw.py) can be redrawn in any folder containing a copy of the evidence by passing its path with `--folder`.
* Eight [tests](test_coincidence.py) cover the analytic plane solution, all six vertex permutations, level contacts at a corner and on a side, 800 arbitrary faces, an edge cut by a circle, interrupted paths, calendar boundaries and the full compact audit.

These checks can verify whether the listed planes admit the stated results. Only a full mesh scan can check for omitted terrain outside the four retained windows. The compact daily evidence preserves the qualifying dates at selected stations and the least supplied day on each budgeted approach. It omits the full gauge histories.

## Recompute on the complete inputs

The tested environment used CPython 3.12.16, NumPy 2.3.5 and SciPy 1.17.0 on Linux. Use the original G13 20 m release archives under `release/281115/stage6.npz` and `release/321492/stage6.npz`, or set `A` to the parent of those two seed directories. The same seed alone does not establish the same mesh. The [281115 manifest](evidence/281115.json) and [321492 manifest](evidence/321492.json) include exact source hashes.

The large inputs are outside the public packet. Follow the [S6 instructions](../lakes/REACH.md#reproduce) first. For each seed the survey reads `runs/g14-seasons/primary/SEED/sites.npz`, `runs/g14-seasons/primary/SEED/q-2.npy`, `runs/g14-lakes/s6/SEED-graph.npz` and `runs/g14-lakes/s6/SEED-stations.npy`. The source joins also require the checked-in S6 duration files, the two native field reports and the native escarpment and section input files.

```sh
set -e
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMBA_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
A=release
D=g14/coincidence
mkdir -p runs/g14-coincidence
out=$(mktemp -d runs/g14-coincidence/replay-XXXXXX)
python -B "$D/survey.py" "$A" runs "$out"
python -B "$D/windows.py" --release "$A" --folder "$out"
python -B "$D/draw.py" --folder "$out"
python -B "$D/audit.py" --folder "$out" --write
diff -qr "$D/evidence" "$out"
```

Use a fresh directory for every recomputation. On the original files a fresh run matched **all 37 evidence files byte for byte**. It took 87.7 s on a shared host with peak child memory of 271 MiB. Compressed bytes, floating point reductions or source archives can vary across builds. A different digest requires investigation before claiming identical inputs.

## Files and units

The split CSV parts are individually gzip compressed with headers. Each starts with the seed and ends with a zero-based part index. An empty field means unavailable or inapplicable. Units are metres, seconds and cubic metres per second unless otherwise specified. Days use indices 30 through 364, inclusive. Durations and gaps count daily means, without wrapping the year.

| File group | Rows | Contents |
|---|---:|---|
| origin | 41,300 | Every ordinary S6 gauge, outgoing loss, net loss at 40 m, greatest loss observed up to 40 m, field and annual membership, neighboring status. |
| bounds | 2,707 | Union of all six persistent sets and the controls. Includes each selected branch, its least flow, fixed section, head, geometric minimum, disk maxima and face IDs. |
| facets | 7,907 | Triangle coordinates relative to the origin, for the minimizing head, nearest contour if within 60 m and both disk extrema. A shared face is stored once per origin. |
| events | 38 | Selected stations, independent roles, donor, receiver, exact matching dates by count and neighboring exclusions. |
| stations | 87 | Unique control or adjacent vertices including exclusions, mean native discharge, surface sediment thickness, daily summaries and threshold calendars. |

Origin losses are rounded to 0.1 mm except near 30 m, where extra digits protect the classification. Search decisions use the full input precision. In the bounds records, `head` is minimum required head and `energy` is conditional available head. `dx`, `dy` and `rise` describe the optimizing horizontal displacement and release elevation above the bed. A blank `radius` records no 30 m contour within 60 m. Neighbor status `ordinary` means present and eligible in S6. Status `reservoir` means inside a grouped reservoir. A missing source never contributes a measured zero.

Each hexadecimal mask encodes the 335 observations in date order, most significant bit first within a byte, followed by one zero padding bit. A one denotes at least 30 L/s. The first day of the first longest gap is retained. The [281115 windows](evidence/281115-windows.json.gz) and [321492 windows](evidence/321492-windows.json.gz) include relative XYZ vertices, original triangle IDs and the incoming donor and downstream path. All heights and positions refer to the unchanged source state.
