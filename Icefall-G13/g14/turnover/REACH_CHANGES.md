# A bank can move farther than the main riverbed

[Design](T13.md) · [Process recorder](account13.py) · [Checks](record13.py) · [281115](process/account281115.json.gz) · [321492](process/account321492.json.gz) · [Atlas](RIVER_ATLAS.md)

Replaying both islands at 8 and 16 coupled steps per 25,000 years reproduced the SHA-256 and full ledger of the atlas at all **624 updates**. Every vertex had a signed elevation and rock account. Both sums reconstructed the simulated heights within 10⁻⁸ m. This is a measurement of the calculation. Cumulative cuts can exceed the final relief because other processes deliver new material to the same place.

## Where do the two time steps disagree?

At 2.700 Ma, subtract the eight-step ground from the sixteen-step ground at the same mesh vertex. The main river and its basin are those of the eight-step atlas. Values below are differences between cumulative changes since 3.025 Ma, in metres. The rock and ground records include the effect of all twelve stages. These are selected extremes. The median absolute change at inland vertices was 3.51 and 2.66 m.

| Island | Largest change in | Point | Net | Dominant differences |
|---|---|---:|---:|---|
| 281115 | Entire island | 15177 | −201.61 | Bank −171.23, loose slopes −12.04, creep −10.30 |
| | Main basin | 14937 | −132.96 | Slides −102.06, loose slopes −16.86, creep −15.80 |
| | Main river | 13496 | −25.70 | Slides −102.56, channels +38.90, banks +27.58, creep +10.57 |
| 321492 | Entire island | 14979 | −360.70 | Banks −766.75, loose slopes +278.83, creep +135.33 |
| | Main basin | 23270 | −115.46 | Banks −95.85, slides −50.10, creep +23.65, loose slopes +22.98 |
| | Main river | 27606 | +40.54 | Delivery −41.56, spreading +38.94, waves +32.75, channels +9.41 |

Compare at equal times. The difference at 15177 first exceeded 10 m at 2.962500 Ma, then 50 m at 2.715625 Ma. In the latter interval bank attack alone contributed −171.23 m. At 14979 the first 10 m and 50 m crossings coincided at 2.931250 Ma, with −366.70 m from lateral cutting. On the second main river, point 27606 first exceeded 10 m only at the 2.700 Ma discontinuity. Neither extreme inland difference requires the last sea-level jump. See the [bank experiment](T15.md).

## What happened on links that ended uphill?

Hold each update's opening network and discharge fixed through the twelve stages. For each final failing link, identify the last transition above the original 8 cm criterion. The first column gives the fraction of all eligible flow flagged. The other columns divide by flagged flow only. The same water can pass multiple links.

| Seed | Steps | Flagged flow | Channels | Deep slides | Waves | Delivery | Spreading |
|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | 8 | 1.028% | 7.39% | 4.06% | 21.67% | 33.99% | 31.10% |
| | 16 | 0.591% | 11.33% | 4.02% | 24.42% | 13.59% | 45.28% |
| 321492 | 8 | 1.812% | 5.01% | 6.42% | 25.29% | 36.29% | 25.77% |
| | 16 | 0.861% | 5.96% | 5.29% | 22.59% | 20.52% | 44.90% |

Removing the last 25,000 years gives 1.049% and 0.601% for the first seed, 1.822% and 0.859% for the second. The concentration near marine processes survives. A last crossing identifies a time, not the first cause of a change. These results motivated the [plume experiment](T14.md).

## Checks and reproduction

The initial 281115 fine replay was killed with exit 137 before saving any measurements. A clean repeat finished. The first 321492 replay stopped because the recorder observed a second slope-relaxation call inside coastal deposition. It now identifies that call by its caller and records it within delivery. The change has no effect on the prior 281115 histories, whose recorded solver calls in that phase were zero. The original order assertion still applies to the landscape processes. The completed runs retained exact checks of the old ledgers and beds.

Verify the data with the first two lines. To regenerate them, run after [rebuilding the atlas](RIVER_ATLAS.md#rebuild) with the same builds, environment and scratch variable.

```bash
p=g14/turnover
python -B "$p/record13.py" "$p/process"
for seed in 281115 321492
do
  a="$d/island${seed}_8"
  b="$d/island${seed}_16"
  for n in 8 16
  do
    python -B "$p/account13.py" "$d" "$a" "$b" "$d/a13_${seed}_$n" "$seed" "$n"
  done
  python -B "$p/record13.py" "$d/process" "$seed" "$a" "$b" "$d/a13_${seed}_8" "$d/a13_${seed}_16"
done
```

Per-site elevation series use stage order from the names field. The first crossing at each threshold uses successive endpoint differences at the same physical time. The opening channel stage includes incision associated with ice. The dump stage is the separate ice-edge transfer. Large opposite entries are retained even when the net change is small.
