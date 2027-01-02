# Shorter piles, persistent grade loss

[Matched trials](MOUTHS.md) · [Measurements for every date](histories4) · [Verification](archive.py) · [Next experiment](T5.md)

T4, stage one. At the end of a 25,000-year step, an old river outlet may already have become land. Apply one of three rules to the incoming sediment, then recalculate the wet ground and spread the sediment. Use the same seed, build and opening state as the [T2 control](SHORE.md). At later dates each island evolves from its own previous state. All runs span 11 to 2.7 million years ago.

**Gravity alone eliminates the kilometre-scale excess heights seen after the wet-map change.** Routing the river further over the new ground reduces the pooled warning by 0.12 and 0.31 percentage points relative to gravity alone. The old C2+C7 runs were at 5.06% and 6.21%. No treatment here restores those values. No condition has been removed from the original warning.

| Island and rule | Highest bed, m | Pooled uphill | Omit date 332 | Date mean | Marine export, km³ |
|---|---:|---:|---:|---:|---:|
| 281115 gravity | 1,546 | 6.460% | 6.513% | 7.402% | 123.63 |
| 281115 carry | 1,508 | 6.352% | 6.392% | 7.277% | 124.05 |
| 281115 water | 1,542 | 6.336% | 6.373% | 7.210% | 123.73 |
| 321492 gravity | 1,603 | 7.397% | 7.447% | 7.210% | 114.21 |
| 321492 carry | 1,597 | 7.071% | 7.122% | 6.931% | 114.34 |
| 321492 water | 1,631 | 7.091% | 7.134% | 6.943% | 114.35 |

Native builds. Each maximum is over 332 completed steps. The last step moves sea level from −7.23 to −78.11 m where the sea curve changes formula. Omitting that step changes the pooled results by less than 0.052 percentage points. This is a diagnostic only. The full run includes that date.

## Where the load went

* Gravity leaves sediment at the original receiving cell and permits local slumping of newly stranded material. Carry transmits the entire river parcel if there is surplus water after filling the path. The water experiment allows grains to settle on that path. All three keep the marine coarse and fine settling equations.
* Native water runs deliver 67.842 and 40.530 km³ of river sediment. Of that, 1.266 and 2.133 km³ first reach a disconnected point. Just 0.0117 and 0.0226 km³ settle in the extended reach. The remaining river grains enter the marine operator. Wave grains disconnected at entry total 0.269 and 0.369 km³ and undergo gravity transport. In the packet, “blocked” records the initial condition, before rescue.
* Maximum freshwater remaining in the extended reach at the end of a step is 35,704 and 332,006 m³. The driver transfers the boundary stock to the next step and pays for storage before routing further water. This is a limited column model. It does not solve water levels over an entire basin or apply evaporation there.
* One-call deposits still reach 294 and 328 m before spreading in the two native water runs, including deep offshore cells. A height measured from an initially deep bed is distinct from a tower above sea level.

## What still fails

With the generic x86-64 build the water runs give 6.223% and 7.085% pooled warnings. Pointwise deviations from native first exceed a metre at steps 223 and 286. At the last date they reach 571.76 and 435.23 m. Agreement in a percentage is weak evidence for a reproducible place. No new grid or rotation is tested here.

Across the eight histories the maximum absolute relative solid error in a complete step is below 3.85 × 10⁻¹¹. The largest absolute mouth balance error is below 0.000003 m³. The checker compares atmospheric and boundary water supplies, carried stocks across dates, individual flux accounts, solver residuals, nonnegative stock and original grade checks. This remains a model experiment. The two seeds provide no frequencies for new worlds.

## Replay and interrupted run

After [the development builds](REPLAY.md), use the same thread limits. For a quick check run `python -B g14/turnover/archive.py g14/turnover/histories4`. To regenerate,

```bash
set -eu
u=$(mktemp -d)
p=g14/turnover
names=""
for seed in 281115 321492
do
  for mode in gravity carry water
  do
    draws=0
    if [ "$mode" = water ]; then draws="0 1"; fi
    for draw in $draws
    do
      name="${mode}1_${seed}_$draw"
      python -B "$p/history4.py" "$u/$name" "$seed" "$draw" "$mode" 1 332
      names="$names $name"
    done
  done
done
python -B "$p/archive.py" "$u/archive" "$u" $names
```

The first 321492 carry process was killed (exit 137) after 253 complete dates. A separate run completed all 332. The check reproduced every byte of the stored bed arrays for those 253 dates, the exact transfer and impact records and all ledger entries. The packet records the repeated prefix length. Clean builds omit this field. Complete run times were 305–556 seconds on a shared machine. They exclude the interrupted work.
