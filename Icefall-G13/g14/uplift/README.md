# U1 • The source of the relief

The [question](PLAN.md) arose from an independent [low-ground analysis](https://github.com/jackzecher/Zecher/blob/e68b3dd/Icefall-G13/g14/review/LOW_GROUND.md). On the original G13 islands, rock beneath today's mountains has been rising roughly twice as fast as rock beneath the lowlands over the past 124,750 years. That contrast is built into the displacement field. It is **not** independently established by observing the relief created by that same field.

![Present relief, uplift rate and former shore on both islands](shore.jpg)

| From the 124,750-year snapshot to today | 281115 | 321492 |
|---|---:|---:|
| Median rate below present 2–60 m ground, mm/yr | 0.107 | 0.123 |
| Median below present 200–600 m ground, mm/yr | 0.221 | 0.248 |
| Coast at the start, median and maximum, mm/yr | 0.140 / 0.367 | 0.136 / 0.192 |
| Coast now, median and maximum over that same interval, mm/yr | 0.121 / 0.324 | 0.123 / 0.183 |
| Former crossings now below zero elevation | 5 of 1,152 | 30 of 1,000 |
| Present terrain within 2 m of displaced former shore | 253 | 327 |
| Median residual relative to displacement alone | −3.62 m | −2.39 m |

Take the last interglacial surface closest in time to 125 ka. Sea level then in the model was +4.08 m. Trace every horizontal and vertical crossing of the four-connected ocean on the 80 m archive. Integrate the prescribed vertical rate at that crossing, then compare the displaced surface with today's bed sampled at the same position. The residual combines erosion, deposition, remeshing and interpolation. Shore samples weight grid crossings, not independent sites or uniform shoreline length. Cells compared by present elevation are unweighted equal-area grid cells, not the native vertices of the three-repair run. The graph is independent of the map's visual style.

**Timing matters.** At 130 ka the model's sea was −23.57 m and at 119.5 ka it was −5.42 m. At the first date 1,081 of 1,088 and 1,132 of 1,132 crossings now lie below zero. At the later date it is 846 of 1,064 and 811 of 938. The model's own curve is a strong assumption. One cannot treat a shoreline traced at an arbitrary date as an exposed marine terrace. A first draft counted tiny negative interpolation errors at the present-day identity control. Its negative count is now null. All present-day samples match the control's elevation to within the stated band.

## Field scale

The [Kongahu Fault study](https://doi.org/10.1080/03014223.1994.9517472) reports spatially varying terrace-derived uplift of 0.27–0.42 mm/yr near the Mokihinui River. An [exposure-dated southwest Fiordland marine terrace](https://www.sciencedirect.com/science/article/pii/S0016703703008433) gives 0.52 ± 0.08 mm/yr for a last-interglacial shoreline. The first G13 island reaches the lower of these regional ranges locally, while the second never reaches it on the sampled former shore. Neither former coastline reaches 0.44 mm/yr. These are two observations from particular settings, no universal island threshold. The younger source terms, subsidence, tapered reverse-fault blocks and their individual time histories in world.py have not been calibrated against matched uplift profiles. The coastal observations do not measure the mountain-to-plain ratio. There is no isostatic adjustment inferred from those terrace heights here.

## Separate numerical error from landscape feedback

[history.py](history.py) integrates each prescribed ramp and exponential decay analytically between changes of slope, including a possible intersection of short rising and falling ramps. It provides a replacement mean rate without changing a fault's amplitude or position. Against quadrature and partitions, [three tests](test_history.py) passed. At fixed locations across the 25.6 km window, splitting this analytic integral into the two schedules gave peak cumulative discrepancies below 2 × 10⁻¹³ m against the whole interval. That checks only source integration.

| Direct vertical displacement over 11 Myr, peak absolute difference | 281115 | 321492 |
|---|---:|---:|
| Standard midpoint schedule (865 advances) vs analytic | 0.0893 m | 0.2099 m |
| Halving stages 1–3 (1,547 advances) vs analytic | 0.0250 m | 0.0050 m |
| Standard vs halving stages 1–3 | 0.0643 m | 0.2094 m |

The [paired early-step experiment](https://github.com/jackzecher/Zecher/blob/b2302322cda9b68d6bbe35186040a8f88a5d33ba/Icefall-G13/g14/review/EARLY_STEPS.md) finds changes of several metres in the mean elevation of emergent land. Direct quadrature error alone is much smaller here. These fixed-position calculations exclude the evolving shoreline, changing sample membership, grid transfer and landscape feedback. They do not bound amplification by those processes. Neither the land area nor the terrain realism is validated by improving this integral.

## Reproduction

From Icefall-G13, point RELEASE at the two standard archives. Uses NumPy, SciPy and Pillow with DejaVu fonts.

```sh
python -B g14/uplift/test_history.py
for seed in 281115 321492
do
  python -B g14/uplift/coast.py "$RELEASE" runs/g14-uplift "$seed"
done
python -B g14/uplift/plate.py runs/g14-uplift runs/g14-uplift/shore.jpg
```

[281115 measurements](281115.json) · [321492 measurements](321492.json) · [original forcing](../../engine/world.py) · [release schedule](../../run.py)

