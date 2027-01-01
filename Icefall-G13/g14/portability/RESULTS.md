# A floating-point change became a metre of sediment

1 January 2027 · [Plan](PLAN.md) · [Run the probe](README.md) · [Independent compiler experiment](https://github.com/jackzecher/Zecher/blob/8e7bc2e581ce6022794d7a84e5035aebde54d4dc/Icefall-G13/g14/review/PORTABLE.md)

For F1 on development seed 281115, the native build exactly replays the first-stage bed record. Standard time, 332 steps of 25,000 years, single numerical thread. The native first-stage bed hash on this host begins b73b4021677813bf. [Compiler settings, sources and arrays](evidence/full0.json).

| Change vs native | First differing bed | First over 1 mm | Over 1 m | Over 10 m | Final mean absolute difference, m | Final maximum, m |
|---|---:|---:|---:|---:|---:|---:|
| [C++ target and contraction](evidence/difference-1.json) | 6 | 50 | 73 | 81 | 15.975 | 627.06 |
| [Array library dispatch](evidence/difference-2.json) | 0 | 73 | 73 | 81 | 14.947 | 523.15 |
| [Both](evidence/difference-3.json) | 0 | 73 | 74 | 81 | 15.436 | 597.19 |

These are equal-node point comparisons on a verified common mesh, **not** 627 m of missing mass. The final state is still 2.7 million years before present. [Run 1](evidence/full1.json) ended at the same bed as the independent contraction-off run on the other host, 49aea8e4f0091f07. [Run 2](evidence/full2.json) and [run 3](evidence/full3.json) restrict NumPy CPU features and OpenBLAS dispatch together. The independent trial separates them and attributes a difference at initialization to NumPy. A fixed toolchain helps repeatability. It cannot repair amplification in a physical operator.

## Which operator separates the runs?

[Observe the bed before and after every major operator](evidence/operators.json) at steps 9, 50, 73 and 81 and require the replays to match the complete respective saved bed trajectories through 81. The choice of steps is diagnostic, made after the R1 trace. Step 73 is the first metre-scale discrepancy for two settings. For run 1 all receivers still agree, including coastal nodes. Immediately before shore spreading the maximum difference is 0.00001545 m. After spreading it is 1.470796 m at vertex 22137. At 81 the channels already take different routes and the signal is no longer isolated.

The [144 grouped substitutions](evidence/interactions.json) cross bed, available sediment, model mobility and wave potential at each of three steps in each of three perturbations. Each one begins with saved inputs, invokes only the original native spreading operator and discards its output after measurement. Every original replay with its own binary is also required to reproduce the archived output exactly. No hybrid becomes a map. At 73, substituting the bed alone recreates the 1.47 m difference while changing only potential, cover or mobility gives a peak below 0.00003 m in run 1. On the 22139–22143 face the gradient sign flips between two near-ties about 3.55 × 10⁻¹⁵ m apart from zero. This switches the coefficient from 23.194 to 0.284 before the implicit step. Eighteen active faces change side or tie status. This example identifies a mechanism. It does not assign the full effect to one edge.

The first millimetre at step 50 has no such sign change. Initial indicators, linear tolerance and post-solve supply limits require separate controls. See the [C1 test](../upwind/PLAN.md). No change to the original six-stage controls.

## Repeat

Use the four invocations from README with --keep --steps 332 and folders full0 through full3 under the same root, preserving the indicated settings. Rerun with the same F1 build. The observer checks the source and binary identity and uses source locations for that version of the isolated build only.

    p=runs/g14-portability
    for n in 0 1 2 3; do
      if test "$n" -gt 0; then
        python -B g14/portability/compare.py "$p/full0" "$p/full$n" > "$p/difference-$n.json"
      fi
      python -B g14/portability/locate.py runs/g14-fabric/build "$p" "$p/focus" "$n"
      python -B g14/portability/shore_probe.py runs/g14-fabric/build "$p" "$p/shore" "$n"
    done
    python -B g14/portability/interaction.py runs/g14-fabric/build "$p" "$p/shore" > "$p/interactions.json"
