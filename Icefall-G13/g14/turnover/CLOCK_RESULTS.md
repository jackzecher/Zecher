# Why a river mouth moves between geological updates

[Integrated atlas](RIVER_ATLAS.md) · [T6 coast](BARS.md) · [T8 coupled motion](MOTION.md) · [T10 contact duration](T10.md)

## Wave timing on the same ground

The [first](clock/T6281115.json.gz) and [second](clock/T6321492.json.gz) records contain 126 matched treatments and 8,526 attacks each. All 252 sets of initial river load, water input and eligible discharge matched [T5](BENCH5.md) exactly. These runs change the marine calculation and let the loose material spread at the end. Each row below pools five separate ice-free intervals per island. Volumes are millions of cubic metres of wave-cut rock. The warning uses the original discharge weights on the original channel links, after spreading.

| Wave turns and law | 281115 rock | Warning | 321492 rock | Warning |
|---|---:|---:|---:|---:|
| 8 original T5 | 450.55 | 7.242% | 453.82 | 9.222% |
| 8 T6 | 396.08 | 8.044% | 414.19 | 9.174% |
| 32 T6 | 234.18 | 8.270% | 235.94 | 7.934% |
| 128 T6, 0.55 m band | 173.78 | 8.902% | 185.98 | 8.305% |
| 128 T6, 1.10 m band | 179.59 | 9.446% | 188.98 | 7.681% |
| 128 T6, 2.20 m band | 192.64 | 8.530% | 201.36 | 6.888% |
| 256 T6 | 167.57 | 8.717% | 181.21 | 7.985% |
| 512 T6 | 163.59 | 8.648% | 177.37 | 7.522% |

T6 uses a 1.10 m attack band unless marked. The last doubling changes rock release by only about 2% but changes individual elevations by up to 123.04 and 41.71 m. A bar law that reduces erosion can increase warnings.

Keep step 332 separate. It includes ice and an abrupt change to −78.11 m at the last instant. Holding that level for all eight turns gives 1,809.85 and 1,528.08 million m³. Sampling the dated curve gives 448.42 and 239.08. With 512 dated turns these fall to 44.15 and 16.30. Local differences from 256 turns still reach 126.95 and 54.90 m.

## Repeated transfer while rivers wait

The T8 [first history](motion/moving8_281115_0.json.gz) and [second history](motion/moving8_321492_0.json.gz) advance 332 intervals. The coast, river delivery and loose layer interact eight times while the channel network is held. Waves use the T5 attack. T8 is not the T6 bar treatment above. These histories fail to protect the river grade.

| Measure | 281115 | 321492 |
|---|---:|---:|
| Pooled uphill fraction | 10.078% | 11.554% |
| Same before step 332 | 10.101% | 11.553% |
| Wave-cut rock, km³ | 62.305 | 68.349 |
| Total wave release, km³ | 126.374 | 133.603 |
| Total inland supply, km³ | 145.685 | 111.921 |
| River supply at newly dry entries, km³ | 65.077 | 48.095 |
| Export, km³ | 96.374 | 84.694 |
| Peak single transfer deposit, m | 176.06 | 103.51 |
| Max relative whole-step material residual | 1.01 × 10⁻¹¹ | 2.92 × 10⁻¹² |

A dry entry requires transfer or storage. It need not lose the incoming material. The interrupted histories stopped with exit 137 at steps 198 and 217. A first restart on the second seed also died at startup. [Restarting from 160](resume8.py) recovered both histories. All 38 and 57 overlapping updates reproduced their terrain and ledgers. The original partial files lack the two build tags written at a clean exit. The recovered runs checked the column build separately.

## Following the moving waterline

[T10 design](T10.md) · [First seed](outlets/gate281115.json.gz) · [Second seed](outlets/gate321492.json.gz)

Freeze the actual ground. Integrate the time that water reaches each first marine point as sea level crosses passes. Compare against repeated right-endpoint samples. The figures give the minimum fraction that must change destination, by volume, on the five primary dates. The passive tracer uses the measured total river load and assigns a common concentration within each original basin. This calculation estimates arrival only. Settling and channel storage are absent.

| Samples | Water 281115 | Water 321492 | Tracer 281115 | Tracer 321492 |
|---|---:|---:|---:|---:|
| 1 | 87.123% | 87.219% | 84.282% | 81.872% |
| 8 | 39.262% | 37.416% | 41.407% | 38.071% |
| 512 | 0.794% | 0.722% | 0.863% | 0.745% |
| 4096 | 0.099% | 0.089% | 0.107% | 0.092% |

All twelve source states represented the full load. Both drainage forests satisfied the monotone connection test. There were 232 independent flood comparisons. The largest relative mass residual was below 1.56 × 10⁻¹⁴ and the largest normalized discrepancy with explicit packet routing was below 5.20 × 10⁻¹⁶. Step 332 alone displaced over 99.98% at one sample on both islands. The sea jumps at the last instant. The jump has zero duration in the event integral.

The [atlas](RIVER_ATLAS.md) advances the inland processes too. Eight steps are useful for seeing a changing landscape. The delivery calculation still needs a finer representation of exposure within the steps.

## Reproduction

With the [single-thread environment](REPLAY.md), verify the stored results first.

```bash
p=g14/turnover
python -B "$p/pulses5.py" T6 "$p/clock"
python -B "$p/record8.py" history "$p/motion"
python -B "$p/record10.py" "$p/outlets"
```

For new measurements use the inputs and compiled bar law from [the clock replay](BENCH5.md), [T7 capture](WATER.md), [T8](MOTION.md) and [T9](RIVERS.md). Use new output paths in the same scratch tree.

```bash
dates="150 237 288 73 320 332"
for seed in 281115 321492
do
  python -B "$p/bench6.py" bench "$d" "$seed" "$d/bar" 1.1 32 $dates > "$d/t6a$seed.log"
  python -B "$p/bench6.py" bench "$d" "$seed" "$d/bar" 1.1 -128 $dates > "$d/t6b$seed.log"
  python -B "$p/bench6.py" bench "$d" "$seed" "$d/bar" 1.1 -512 $dates > "$d/t6c$seed.log"
  python -B "$p/bench6.py" bench "$d" "$seed" "$d/bar" .55 128 $dates > "$d/t6low$seed.log"
  python -B "$p/bench6.py" bench "$d" "$seed" "$d/bar" 2.2 128 $dates > "$d/t6high$seed.log"
  dir="$d/moving8_${seed}_0"
  python -B "$p/segments.py" "$dir" "$seed" moving 8 332
  python -B "$p/record8.py" history "$d/motion" "$dir" "$seed" 332
  python -B "$p/outlets10.py" "$d" "$seed" > "$d/gate$seed.log"
done
python -B "$p/pulses5.py" T6 "$d/clock" "$d"
python -B "$p/record10.py" "$d/outlets" "$d"
```
