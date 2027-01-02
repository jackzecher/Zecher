# What survives the rest of a terrain update?

1 January 2027 · [Experiment plan](C13.md) · [Joint allocation](SHARING.md) · [Other completed histories](HISTORIES.md)

**C13 remains incomplete.** The channel operator balances its own trial exchanges more closely and reduces the adverse-grade diagnostic at its own exit. By the end of an entire 25,000-year update, that advantage is small and inconsistent. The route agreed at the beginning of a step can lose its downhill slope while the bed is changing. An uphill edge is a warning about the old route. The calculation reroutes on a subsequent step. It cannot show that a real river flowed uphill.

![Differences due to compiler, water-weighted grade and the largest adverse bed difference](journey/timing.png)

## What was actually computed

The time budget for these two trials expired at 18:10:30 UTC. The native and portable runs of 281115 reached 296 and 292 completed dates out of 332, respectively. One channel call in each arm had no completed terrain record and was excluded. Neither program reached its normal binary attestation on exit. The build hash was read from the working binary, and each completed record was checked against its bed array and ledger. No result exists for 321492 under C13. No present-day prediction is available. These runs use the same C12 channel binary inside the two host builds, with C2 hillslope transport. They do not include the later C14 allocation.

Through step 292, 3.7 million years before present, the maximum difference between corresponding C13 elevations reaches 470.76 m at the last paired date and 631.69 m at worst in this interval. The first disagreement above one metre occurs at step 240, just two steps later than C2. Across all completed dates in each arm, the largest normalized rock accounting residual was below 8 × 10⁻¹². That does not protect local relief.

## Compare the same dates

| Treatment | Host build | After channels | End of entire step | After channels, last 30 | End of step, last 30 |
|---|---|---:|---:|---:|---:|
| C2 | Native | 0.09233% | 6.42781% | 0.27605% | 5.28562% |
| C2 | Portable | 0.10099% | 6.44565% | 0.34161% | 5.44042% |
| C2 plus C7 | Native | 0.09958% | 6.47721% | 0.32507% | 5.19856% |
| C2 plus C7 | Portable | 0.10030% | 6.44607% | 0.33206% | 4.89541% |
| C13 | Native | 0.04099% | 6.41033% | 0.06512% | 5.40086% |
| C13 | Portable | 0.04016% | 6.37290% | 0.04601% | 5.00944% |

Each cell averages the recorded per-step shares over 292 or 30 dates. These are edge sums, so water can count repeatedly along a river. The measure includes ordinary inland channel edges whose later downstream bed is more than 8 cm higher. The nearest downstream vertex is the recorded receiver. At the channel exit the [engine](../../engine/land.cpp) adds the input flow weight q, despite a nearby comment about solid transfer. [The caller](../../engine/form.py) floors that weight at 0.001 and the later check uses original Q. Hence the two samples differ in weighting as well as timing. The 100% peak coincides with only 0.259 km² of nonmarine terrain at step 42. It is not a claim about a whole modern island.

The independent unweighted check starts with ordinary nonmarine links that have nonnegative grade. On the 292 common dates, 10,653 of 1,920,821 link observations on the native build and 10,585 of 1,922,590 on the portable build newly reverse within the channel calculation. Of those reversals, 8,189 and 8,205 exceed 8 cm. The worst changes leave the downstream bed **33.91 m higher at step 288** and **84.63 m higher at step 273**, respectively. Even perfect volume accounting would not make those frozen receivers physically valid.

A discriminating follow-up is to store the original receiver, flow, cross section, bed and water level after every process on both sides of the first grade loss. Measure how much is temporary ponding, diversion or operator order. Use a common weight and protect volume when rerouting. Review the [first-event study](../grade/README.md) before trying another fixed subdivision.

## Replay and verification

Use the C2 and F1 installations in [the completed histories](HISTORIES.md) and prepare C12 as in [the allocation experiment](SHARING.md). The experiment below attempts all 332 dates and needs fresh destinations. It does not impose a cutoff to recover a particular output.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    d=runs/g14-finite
    for draw in 0 1
    do
      python -B g14/upwind/journey.py "$d" runs/g14-fabric/build runs/g14-portability "$d/c13/281115-$draw" 281115 "$draw"
    done
    python -B g14/upwind/grade_history.py "$d" runs/g14-fabric/output "$d/c13/report"
    python -B g14/upwind/common_clock.py "$d" "$d/c13/report"

To inspect the archived partial result directly, run

    python -B g14/upwind/grade_history.py g14/upwind/journey
    python -B g14/upwind/common_clock.py g14/upwind/journey
    python -B g14/upwind/trajectory.py /tmp/timing.png

[Raw summaries](journey/281115-stages.json) · [All six aligned series](journey/shared.csv.gz) · [Derived comparison](journey/shared.json) · [No second-island sample](journey/321492-stages.json)

The small archive retains the accepted scalars, hashes and comparisons. Exact continuations require the complete modeled state. A saved elevation alone is insufficient.
