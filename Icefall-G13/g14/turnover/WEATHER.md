# Temperature, rainfall and a second refinement of the river clock

[Protocol](T9.md) · [Earlier results](RIVERS.md) · [Cold control](TEMPERATURE.md) · [Numerical archives](chronicles)

The original routes lose **more** downhill grade as the active network improves. On the five earlier restarts, both effects survive an additional halving of the time step. The cold index matters locally but does not account for the full difference between a time-varying sea and its fixed endpoint.

## Same six starts on each island

These are independent 25 kyr windows. Pool edge discharge over the five ice-free windows. Original holds the T1 receivers and discharge, last uses the final update’s opening route, and pooled uses every update’s own opening route. Each score counts a closing rise above 8 cm. A unit of runoff can cross several links. River load and wave rock sum volumes across the five windows in km³. Levels and cold either follow the dated curve or stay fixed at the final value. Held rain preserves the first update's rainfall after its scheduled refresh, if any.

| Island | Steps | Sea / cold | Rain | Original | Last | Pooled | River load | Wave rock |
|---|---:|---|---|---:|---:|---:|---:|---:|
|281115|8|dated / dated|normal|17.44%|1.37%|1.19%|2.250|0.613|
| |16|dated / dated|normal|19.24%|1.25%|0.86%|2.444|0.562|
| |16|fixed / fixed|normal|11.06%|1.21%|1.21%|2.435|0.723|
| |8|fixed / fixed|normal|11.10%|1.48%|1.96%|2.257|0.784|
| |8|fixed / dated|normal|11.07%|1.56%|1.95%|2.261|0.785|
| |8|dated / dated|held|16.06%|1.22%|1.23%|2.265|0.609|
| |8|fixed / fixed|held|11.07%|1.64%|1.95%|2.268|0.789|
| |8|fixed / dated|held|11.69%|1.98%|1.86%|2.271|0.784|
|321492|8|dated / dated|normal|16.23%|1.75%|2.11%|1.254|0.630|
| |16|dated / dated|normal|18.87%|1.28%|1.37%|1.294|0.572|
| |16|fixed / fixed|normal|10.41%|1.45%|1.61%|1.312|0.804|
| |8|fixed / fixed|normal|10.53%|2.74%|2.38%|1.268|0.840|
| |8|fixed / dated|normal|9.63%|3.23%|2.66%|1.275|0.828|
| |8|dated / dated|held|16.17%|2.01%|2.09%|1.257|0.630|
| |8|fixed / fixed|held|10.03%|2.46%|2.46%|1.272|0.828|
| |8|fixed / dated|held|10.71%|4.52%|2.66%|1.281|0.830|

At sixteen dated steps, 83.76% and 87.11% of original flagged weight had a marine endpoint at least once on sampled opening or closing maps. Only 28.71% and 19.85% of eligible original weight kept the same inland receiver at every opening. Their contributions to the flagged weight were 0.017% and about 0.001%. The five-window runoff totals at eight and sixteen were 37,361 and 37,148 km³ on 281115, then 23,897 and 23,679 km³ on 321492. Changing the step also changes event draws and weather timing. Holding rainfall does not freeze runoff, water stores or ice.

## Ice and the terminal jump

At step 332 alone, sixteen dated steps give 20.68% and 18.87% on the original routes while the last active scores are 0.153% and 0.147%. The corresponding fixed cases give 14.55% and 13.95% original. At eight steps on normal rainfall, holding sea and cold gives 12.55% and 13.63% original. Restoring only the changing cold index gives 14.92% and 13.47%. With rain held the same switch gives 11.38% → 13.94% and 11.70% → 13.02%. The largest local absolute changes on that last pair are 202.23 and 134.78 m. These are selected extremes, not typical changes. The [boundary experiment](BOUNDARY_RESULTS.md) separates the last discontinuity.

## Checks and recovery

The four additional groups contain 72 trial records covering 768 complete advances. Each original warning count and weighted sum was recomputed from the saved bed and a separate opening capture. The maximum relative whole-step solid discrepancy was below 4.04 × 10⁻¹¹ and the relative watershed residual below 1.20 × 10⁻¹⁴. Inherited clipping remains nonzero, totalling 143,483 and 72,621 m³ across these comparison trials. The totals add mutually exclusive treatments and are not estimates of island loss.

The first thermal harness tried to use an in-memory dated record absent from a fixed-only run and stopped before saving a case. Packing now compares against both archived controls with their exact terrain hashes. The held-rain second seed restarted after termination before output. The first seed's 16-step run stopped after seven cases. The continuation repeated the dated case at step 288 with identical terrain hash and ledger, excluding wall time. An interrupted restart had no output. Each final table counts the repeated case once.

## Reproduce

Start from the same T1 captures, displays and middle controls as [T9](RIVERS.md#reproduce-this-comparison). For a fresh numerical run, keep the earlier raw controls in the same scratch folder. For archive-only verification use the committed chronicles directory in the verification commands and omit the last scratch argument.

```bash
p=g14/turnover
for g in rain late
do
  for s in 281115 321492
  do
    python -B "$p/bench9.py" "$d" "$s" "$g" > "$d/d9$g$s.log"
  done
  python -B "$p/record9.py" "$d/chronicles" "$g" "$d"
done
for g in thermal thermalheld
do
  for s in 281115 321492
  do
    python -B "$p/temperature9.py" run "$d" "$g" "$s" > "$d/d9$g$s.log"
  done
  python -B "$p/temperature9.py" verify "$d/chronicles" "$g" "$d"
done
for g in middle rain thermal thermalheld late
do
  python -B "$p/tally9.py" "$d/chronicles" "$g"
done
```

Tally each group separately because the thermal groups reuse a fixed clock with a different cold function. For local extremes inspect vs_fixed and vs_dated in the corresponding thermal records.
