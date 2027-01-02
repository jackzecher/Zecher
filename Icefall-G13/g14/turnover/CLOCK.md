# Smaller deposits, more grade loss

[T5 design](T5.md) · [Reproduction](BENCH5.md) · [Previous full histories](STAGE4.md) · [Ice correction](ICEBOUND.md)

**Updating the shore through time reduced the largest pulse but raised the warning on both islands.** The result rules out a simple explanation in which the score is driven only by the largest sediment piles. Each T5 trajectory covers 332 intervals from 11 to 2.7 million years ago on the 120 m mesh. Eight evenly timed attacks each have their own sea, exposure, river load and marine delivery. One loose-sediment solve follows them all. The native T4 baseline uses a single inherited attack and the same rule for water at an outlet.

| Seed | Largest pulse T4 → T5, m | Pooled T4 → T5 | T5 excluding date 332 | T5 mean over dates | Highest bed, m |
|---|---:|---:|---:|---:|---:|
| [281115](histories5/dated8water_281115_0.json.gz) | 294 → 134 | 6.336 → 7.241% | 7.219% | 7.608% | 1,686 |
| [321492](histories5/dated8water_321492_0.json.gz) | 328 → 111 | 7.091 → 8.904% | 8.876% | 7.900% | 1,831 |

The original measure follows inland opening links whose final receiver is over 8 cm higher. Pooled values sum opening discharge on flagged links and divide by discharge on all eligible links. The same water can pass several links. Each history evolves from its own preceding bed. The pulse height is the greatest local bed gain during a single delivery, including its local gravity adjustment.

| Seed | River | Lost direct access | Dropped en route | Waves total | Rock cut | Export | Largest relative solid error |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 149.91 | 77.25 | 0.463 | 134.81 | 57.09 | 100.26 | 6.64 × 10⁻¹² |
| 321492 | 118.45 | 57.88 | 0.410 | 137.97 | 59.91 | 87.84 | 2.06 × 10⁻¹² |

Volumes in km³. The second and third volume columns describe portions of the incoming river load. No wave material lost marine access in these runs. Wave excavation includes loose grains that can be picked up repeatedly. The inherited clipping entries still sum to 0.000563 and 0.000194 km³. The largest absolute mouth residuals were 0.0000184 and 0.0000225 m³. Native elapsed times on a shared host were 931 and 867 s.

## Same incoming ground

![Matched changes in rock cut and grade at varying wave intervals](clock.png)

[281115 trials](clock/T5281115.json.gz) · [321492 trials](clock/T5321492.json.gz). Each island contributed 102 matched trials, 6,564 wave turns. The inherited one-turn checks matched the T4 attack, deposition, stores and accounting on all twelve inputs. Exposure matched the original on the ten refresh dates. Date 237 on each island reuses the previous exposure in the inherited code. An additional inherited trajectory matched the first 74 beds on 281115.

* For the five ice-free states per island, the warnings at eight turns were 7.242% and 9.222% under changing level, 3.543% and 4.097% with the final level held fixed. Suppressing deposition on the redirected river extension alone gave 7.134% and 9.125%, with local bed changes up to 38.89 and 35.62 m relative to the dated water rule.
* From 256 to 512 dated turns, summed rock loss fell from 205.47 to 198.18 and 207.48 to 200.69 million m³. The largest local bed differences were still 127.86 and 30.30 m. The integrated absolute differences were 360.75 and 306.07 million m³. At 512 turns summed wave excavation was 868.24 and 873.65 million m³, export 744.32 and 562.03 million m³. No assertion of convergence.
* Date 332 alone includes inland ice and a large sea change. At eight turns changing level gave 458.32 and 256.68 million m³ of rock loss against 1,205.46 and 1,031.49 with a fixed endpoint. The maximum 256 to 512 bed differences were 135.04 and 90.50 m.

Verify or rebuild after the [clock replay](BENCH5.md) with the same shell variables. Omit the last argument of the first command and all arguments after the directory of the second to verify the committed archives instead.

```bash
python -B "$p/pulses5.py" T5 "$d/clock" "$d"
python -B "$p/archive.py" "$d/histories5" "$d" dated8water_281115_0 dated8water_321492_0
python -B "$p/clockplot.py" "$d/clock" "$d/clock.png"
```

The next questions concern the [volume required to overtop bars](T6.md), [supply to ponds](T7.md), and [spreading on a moving shore](T8.md).
