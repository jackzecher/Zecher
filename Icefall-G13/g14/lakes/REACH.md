# Dry-season supply and downstream pond effects

1 January 2027 · [S6 protocol](S6.md) · [S2 model](../transient/README.md) · [S4](RESPONSE.md) · [S5](ENERGY.md)

A new free 365-day S2 replay matched **all 15,426,725 station-days** at stored float precision and every daily water ledger exactly. The two independent contractions agree at the original budget tolerances. This is repeatability on the same year and mesh. The initial groundwater state is inherited from S1. Lake stage cannot push water back into the aquifer in this experiment.

For the last 335 dates we retain 24,853 and 16,447 ordinary dry-land channel gauges. Of these, 4,531 and 3,216 are downstream of a basin before the next reservoir. Reservoir outlet differences propagate on the native graph and stop at the next reservoir. Each subsequent outlet has already integrated its own inputs. Independent direct propagation checked gauges and terminal changes on five dates per treatment and island. Inside-reservoir and other nonordinary gauges are excluded consistently, including from the reference. Each station represents a point on a graph. Counting successive gauges on the same river does not estimate the number of separate rivers.

| Supply and storage | Gauges ≥30 L/s on all 335 days, 281115 | Same, 321492 | Gauge-days crossing 30 L/s vs S2, both | Largest local Δ across both islands in m³/s |
|---|---:|---:|---:|---:|
| S1, sequential seepage | 1,377 | 250 | 292,532 | 1.0340 |
| S2, simultaneous seepage | 2,017 | 654 | — | — |
| S2, joint groups | 2,017 | 650 | 493 | 0.4050 |
| S2, clipped storage | 2,017 | 650 | 995 | 0.7631 |
| S2, whole boundary ideal rating | 2,017 | 655 | 994 | 1.1646 |
| S2, saddle ideal rating | 2,017 | 655 | 976 | 0.8550 |

Each threshold comparison uses 13,835,500 ordinary gauge-days. The S1 comparison changes the groundwater solution. Comparing storage variations to S2 then isolates the additional response on that supply. Changes in counts can cancel. On 321492, joint groups remove four always-above stations and add none. The saddle adds one and removes none. On 281115, clipped storage changes duration at 268 gauges, shortening it by as much as 19 days. No 8 or 30 L/s threshold straddles the tracked subtraction uncertainty. There are 6,294 and 5,534 negative roundoff values in the difference between total and upstream release. They passed the predeclared numerical bound before clipping and are kept in the zero uncertainty interval.

**Important limitations.** The steady ideal ratings are capacity stress tests. The release head, alternate outlets and actual multidimensional flow remain unresolved. Storage geometry also changes the starting stock. For instance, the initial clipped-storage adjustments are −95,204 and −91,434 m³. The first 30 days are excluded but that is no proof of equilibration. Rainfall, evaporation and material properties have not been field calibrated. Sustained supply alone cannot demonstrate a persistent free fall, valid wet width, hydraulic contact or a safe gameplay channel.

The 1,044 newly steady gauges form 43 connected stretches on the two native graphs. See the [component, annual budget and threshold audit](STRETCHES.md).

## Reproduce

Follow S4 and S2 to make the third-year checkpoint, pre-reservoir contraction, and annual reference. Use the same compiler and process environment as S2. From Icefall-G13 run

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    d=runs/g14-lakes
    for s in 281115 321492
    do
      python -B g14/lakes/coupled.py ../../G13/release runs/g14-supply runs/g14-seasons/primary "$d" "$d/s6" "$s"
      python -B g14/lakes/reach.py ../../G13/release runs/g14-seasons/primary runs/g14-transient/v1 "$d/s6" "$d/combo" "$s"
    done
    python -B -m unittest discover -s g14/lakes
    python -B g14/lakes/duration.py "$d/checked" "$d/combo"

For a fast readback, run `python -B g14/lakes/duration.py g14/lakes/combo` directly. Each duration CSV part opens independently and includes a header. The checker recomputes the uncompressed single-header digest, validates unique vertices, all duration totals and continuous and never-above counts, verifies threshold nesting, and compares both censuses. Coupled JSONs keep per-arm budgets, signed resets, uncertainty, positive and negative crossings, and sea comparisons. Receiver CSVs preserve all three focus basins on days 54 and 268.
