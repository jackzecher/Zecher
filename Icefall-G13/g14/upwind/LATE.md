# Two different sources of numerical change

January 1, 2027 • [C3](C3.md) • [C4](C4.md) • [C5](C5.md)

## The spreading solve moves soil on dry hills

Replay the last 400-year cover transfer on the original terrain of each island. Cohorts and height bands stay fixed at G13. The two entries in each cell are 281115 / 321492. Jumps count hill edges at 200–600 m where the absolute difference in exp(−thickness/0.09 m) is at least 0.5. No new vegetation is fitted here. Thin centres have at most 3 cm of loose cover among the 1,167 / 715 originally identified bare singletons. Gross movement is the area-weighted sum of absolute stock changes on the **whole** domain, so a simple transfer counts at both ends.

| Last operation | Hill jumps | Thin centres | Gross movement (million m³) |
|---|---:|---:|---:|
| No transfer yet |28,541 / 19,187|12 / 1|0 / 0|
| Original |125,216 / 88,239|1,147 / 702|55.31 / 44.37|
| C2, one step |83,905 / 59,321|217 / 130|51.14 / 41.15|
| C2, two steps |105,623 / 75,489|465 / 342|54.88 / 44.14|
| C2, four steps |112,812 / 80,394|647 / 445|56.44 / 45.45|
| C2, four steps with frozen footprint |113,914 / 81,290|656 / 460|56.83 / 45.71|
| Original with dry and grounded-ice restriction |28,541 / 19,187|12 / 1|10.93 / 9.17|
| C2 with same restriction, one step |28,541 / 19,187|12 / 1|10.59 / 8.87|
| C2 with same restriction, four steps |28,541 / 19,187|12 / 1|11.26 / 9.45|

The apparent C2 improvement with one step shrinks under subdivision. Restricting mobility to exclude dry donors outside the shoreline and grounded ice prevents the additional hill jumps even with the original solver. This is a one-sided exclusion experiment. It neither grants actual water to every possible wet cell nor measures how hills should evolve over geological time. See [the independent diagnosis](../regolith/WATER.md). The largest difference against a single C2 step in the four-step dynamic runs was 12.97 / 3.30 m without the restriction, 1.39 / 1.73 m with it. The ocean is included.

All 52 nonlinear solves returned. Maximum local residual 1.30 × 10⁻⁹ m, absolute net volume error 3.48 × 10⁻¹⁰ m³ or less, maximum rock error 2.28 × 10⁻¹³ m or less. Small residuals cannot prove time convergence. [All arms, cohorts, supports and calls](late/).

## An independent failure on the 120 m mesh

C5 replays the two F1 compiler histories with C2, matching each recorded end bed at every step through 245. At 237 there is a 1.456 mm maximum bed difference entering fluvial transport. Immediately after fluvial transport the difference at vertex 10120 is 0.25621 m. All receivers and flow modes still agree. At 238 one receiver changes. The peak becomes 0.489 m after the river call, 0.735 m after the mouth call, and 1.715 m after spreading. By 240 the coast call takes the maximum from 6.01 to 27.71 m. At 245, 1,865 receivers differ and maximum bed separation reaches 155.07 m. These maxima may move. This is an attribution of when differences appear, not a demonstration that any one process is solely responsible. [Every observed call](late/second.json) · [C6 input isolation](C6.md).

## Repeat from Icefall-G13

Build the accelerator and histories per [C2](FINITE.md). Produce both original stage-six captures and the matched V1 cohorts per [regolith](../regolith/). The directory argument for the capture contains SEED/spread.npz and SEED/replay.json.

    d=runs/g14-finite
    for s in 281115 321492
    do
      python g14/upwind/inland.py /path/to/G13/release runs/g14-succession runs/g14-regolith "$d/acc.so" "$d/$s-inland.json" "$s"
      python g14/upwind/pair.py /path/to/G13/release runs/g14-succession runs/g14-regolith "$d/acc.so" "$d/$s-cross.json" "$s"
    done
    for n in 0 1
    do
      python g14/upwind/second.py runs/g14-fabric/build runs/g14-portability "$d/acc.so" "$d" "$d" "$n"
    done

The numerical hooks use F1 line numbers and the archived interface. Verify these against that version before applying to any other code. C5 locations are diagnostic, never part of the generator.
