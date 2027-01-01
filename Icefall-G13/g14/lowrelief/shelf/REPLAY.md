# Reproducing L1g

Run these commands from the repository's Icefall-G13 directory. Use Python 3.11 or later. The compact checks use the standard library.

```sh
d=g14/lowrelief/shelf
python -B "$d/verify.py"
python -B "$d/check_exposure.py"
python -B "$d/check_peaks.py"
python -B "$d/test_packet.py"
```

The first check reports the failed wear diagnostic on G13 281115. It verifies that the packet withholds the affected estimates, that the local and full-domain ledger identities hold, and that the areas, sample dates and overlaps agree with the earlier archives. The next checks reconstruct the separation into land with and without water or ice contact, then check the selected extreme locations and print the differences in local endpoint heights. The final command checks that deliberate errors are detected. These checks cannot verify numeric outcomes against native archives that are absent.

Synthetic grid, triangle and water tests require g++ with C++17, NumPy and SciPy. Use a **fresh output directory** with each invocation.

```sh
python -B "$d/run.py" runs/g14-lowrelief-check --tests-only
```

For the full measurement supply the matching G13 and F1 native archives from [the fracture experiment](../../fabric/README.md), plus its four support packs. This repository's compact evidence omits the large archives. A many-million-year run produced on a different host may diverge. The extraction rejects differences in SHA-256. Do not edit the manifest to accept new histories. Pillow and DejaVu Sans are also needed for the three figures.

```sh
python -B "$d/run.py" runs/g14-lowrelief-recheck \
    --g13 release --f1 runs/g14-fabric/output --support runs/g14-fabric
```

The first two input folders must each contain 281115 and 321492 subdirectories with `stage5.npz`, `stage6.npz` and `stage6-hist.npz`. The third needs one `support.npz` under each of `G13-281115`, `G13-321492`, `F1-281115` and `F1-321492`. The runner compiles a measurement library, limits numerical workers to one thread, handles one archive at a time and leaves the compact files in the new output's evidence directory. The engine's projection routine is used only to reconstruct the change of mesh. There is no landscape evolution or alteration to the prior archives.

Chronology of the analysis

1. [Initial measurement plan](PLAN.md)
2. [Highstand sensitivity and remap tolerance](FOLLOWUP.md)
3. [Rerouting and stock tails](RESIDUALS.md)
4. [Extreme point histories](PEAKS.md)
5. [Present-day contact exclusion](EXPOSURE.md)
6. [Methods, variable definitions and limitations](METHODS.md)
