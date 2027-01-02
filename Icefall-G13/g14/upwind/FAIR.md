# Equal access to residual capacity

1 January 2027 • [C14 design](C14.md) • [Independent exact checks](../nested/README.md) • [C12 controls](SHARING.md)

In a nested set of floodplain claims, each lower head encounters no more available space than a higher one. Giving every claim the same fraction until limited, freezing the binding group and continuing on the remaining space recovers feasible volume that the initial proportional ceiling test missed. The native version merges blocks in one pass after sorting by head. The independent implementation works with exact rational numbers and a different progressive filling algorithm. See [the independent experiment](../nested/README.md) for the witnesses, ties, aggregate gains, one-ULP discrepancies and proof limits. Feasibility for these constraints is a statement about accounting. It does not imply that a finite flow can actually reach every assigned recipient.

## Coupled comparison

Replace only the allocation at a given recipient in C12. Use it once per pulse for water, then once more on the resulting volumes to limit simultaneous solid storage. Repeat all the traversal, starting fraction, damping and disabled-spill controls. The first comparison in each block of [pairs](bank/c14/pairs.csv) now uses **C12** as the reference, unlike C12's comparison against C11.

* 70 of 70 solves closed in 37 iterations or fewer. All ten disabled controls repeated exactly. Forty traversal comparisons have maximum bed difference 2.85×10⁻¹⁴ m or less. No alternate start or damping comparison exceeded 4.23×10⁻¹² m. At termination the largest cell residual is 1.52×10⁻⁵ m³, largest equivalent thickness error 9.44×10⁻¹⁰ m, and largest absolute global error 1.64×10⁻⁷ m³. Small floating point overshoots of capacity remain, up to 1.88×10⁻¹² m³.
* For capture 0 at 25,000 years, two-event diagnostic water admission rises from 11,703,004 to 11,706,556 m³. Lateral accumulation rises from 4,243,640 to 4,255,222 m³ of solids over the geological interval. Terminal export drops by 11,361 m³. The water quantity is the event reservation diagnostic, not 25,000 years of total river water. Ratios between these two quantities are not sediment concentrations.
* The maximum coupled bed change is **0.07672 m** at vertex 26533. The 8 cm adverse-drop diagnostic still registers positive reversed flow at the longest duration. No conclusion about evolving ice, channel width or downstream grade follows from the isolated balance.

From the same working directory after the C12 runs, execute

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python -B g14/upwind/joint.py runs/g14-finite runs/g14-fabric/build --fair
    python -B g14/nested/verify.py

[All attempted iterations](bank/c14/trace.csv.gz) and [terminal results](bank/c14/runs.csv) are separate. The longer C13 experiment remains on the original C12 method. Do not attribute C13 terrain changes to C14.
