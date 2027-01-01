# What it costs to clear an emerged sandbar

[T6 design](T6.md) · [ice separation](ICEBOUND.md) · [T5 control](CLOCK.md) · [T1 reference](TRACE.md)

Both 332-step histories cut less rock than T5. Both put more material into their largest delivery pulse, and both still lose downhill grade more often than T1. There is no basis to promote this rule from these histories. Each trial starts on the same island as its controls and then evolves independently. The eight marine turns in a land step each span 3,125 years.

| Seed | Pooled T1 → T5 → T6 | T6 excluding steps with ice | Mean across steps | Largest delivery rise, m | Highest bed, m |
|---|---:|---:|---:|---:|---:|
| [281115](histories6/bar8_281115_0.json.gz) | 5.06 → 7.24 → 6.365% | 6.365% | 6.880% | 159.31 at 332 | 1,711.81 |
| [321492](histories6/bar8_321492_0.json.gz) | 6.21 → 8.90 → 7.350% | 7.329% | 6.524% | 125.59 at 199 | 1,730.00 |

The original warning counts discharge on opening inland links whose receiver ends more than 8 cm higher. Pool the numerator and denominator separately. Flow can be counted on several links. Only 5.59% and 7.98% of the flagged discharge had a marine endpoint in the closing flood. A transient inundation can have ended by that time.

| Seed | River input | Lost direct access | Dropped during extension | Wave excavation | Rock component | Export | Peak relative solid error |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 165.14 | 107.10 | 0.396 | 91.61 | 44.75 | 90.27 | 1.12 × 10⁻¹¹ |
| 321492 | 137.86 | 89.32 | 0.399 | 86.09 | 41.89 | 77.44 | 1.49 × 10⁻¹² |

Volumes are km³. Lost access and extension deposition are subsets of the river input. Wave debris always had direct access. The first and second histories retained at most 2.291 and 2.463 million m³ of water at outlets. The largest absolute delivery imbalances were below 0.000021 m³. Inherited clipping totaled 0.000247 and 0.000195 km³. Neither solid balance nor water balance establishes the correct location for the material.

## What the bar operator actually did

| Seed | Attempts | Opened | Sum of attempted areas, km² | Exposed stock, km³ | Removed, km³ | Mean time used, yr | Legacy estimate, yr |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 1,509,104 | 685,848 | 22,677 | 63.52 | 27.85 | 1,854 | 1,519 |
| 321492 | 1,419,950 | 656,540 | 20,589 | 61.12 | 27.90 | 1,848 | 1,524 |

Each attack can count the same cell again. Divide summed area × time by summed attempted area. The legacy estimate uses the old waiting law on the same encountered bars, capped by the time still available. It cannot predict the states the old law would reach. Only 4,778 and 4,301 attempts involved at most a centimetre of emergence.

The ice guard ran on all eight attacks at step 332 for both seeds and also step 265 on 321492. These are evolved states. The original matched tests have a different ice history. No contact occurred under the guard. Earlier jobs exited with status 137 at 251, 241 and 81 completed steps. The cause is undetermined. All recorded beds, ledgers and process records matched the corresponding completed prefixes exactly. An additional restart at 80 reproduced step 81 on 281115. The four intermediate checkpoints per island include water stock.

## Repeat

After [preparing the build](BENCH5.md), use a fresh destination for each run. The compressed records include a bed digest at each step. Runtime and archive metadata can vary. To check the published records alone run the last line.

```bash
for seed in 281115 321492
do
  name=bar8_${seed}_0
  python -B "$p/segments.py" "$d/$name" "$seed" bar 8 332
  python -B "$p/check6.py" "$d/histories6" "$name" "$d/$name"
done
python -B "$p/check6.py" "$p/histories6"
```
