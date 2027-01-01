# From an annual water balance to any point on the surface network

January 1, 2027 · Fixed terrain experiment · [Design](PLAN.md) · [Tracing](TRACE.md)

The original discharge routed the soil reservoir back into the same cell. This experiment routes that release under the terrain before it reappears. The stock surface pathways then carry quick runoff and those emergent flows to their first marine receiver. There is no second application of recharge. The surface catchments and underground paths can disagree. A coastal receiver cell is a unit of accounting, often one of many neighboring cells. Its count does not measure the number of estuaries.

## Results on the two development states

| Quantity | 281115 | 321492 |
|---|---:|---:|
| Maximum terrestrial G13 reproduction discrepancy, m³/year | 1.50 × 10⁻⁸ | 3.73 × 10⁻⁹ |
| Surface routing length ≥8 L/s excluding ice, stock → trial, km | 323.33 → 307.84 | 219.33 → 209.08 |
| Gained / lost at that threshold, km | 0.50 / 15.99 | 0.36 / 10.61 |
| Previously mapped length with discharge changing >10%, km | 32.87 | 22.52 |
| Maximum discharge change on those mapped channels, L/s | 15.06 | 27.78 |
| Largest annual first visible link, L/s | 101.945 | 25.519 |
| Of which from ice-covered upstream links, L/s | 101.613 | 25.485 |
| Groundwater released, million m³/year | 118.933 | 77.823 |
| Gross transfers across surface drainage divides, million m³/year | 32.617 | 38.124 |
| Source and destination differ, million m³/year | 8.831 | 9.741 |
| Net volume reassigned, million m³/year | 4.105 | 4.726 |
| Return directly at sea, million m³/year | 5.213 | 5.994 |
| Flux-weighted subsurface path length, m | 274.07 | 316.34 |
| Maximum normalized annual basin error | 3.68 × 10⁻¹⁰ | 2.37 × 10⁻¹⁰ |

The original release routed all fast and slow terms together. The no-transfer control recovered every terrestrial value. The central solves used 1,520 and 1,971 iterations respectively. At 0.1 times and 10 times transmissivity the mapped lengths were 319.95 and 289.71 km on 281115, 216.82 and 199.15 km on 321492. Both upper trials hit the original 5,000 iteration ceiling. Those results remain censored. The separate limit check tightens convergence and extends the ceiling without rewriting them.

## Why the distinction matters

On 281115, node 510681 would look like a torrent starting from nowhere if a viewer hid the upstream ice. A local 0.059 L/s plus 0.273 L/s from small tributaries could not account for it. The upstream ice-covered links supply the other 101.613 L/s. This is an explanation inside the annual water budget. A realistic outlet through or beneath the ice and a hydrograph sustaining that much water still need evidence.

The passive tracer transports each cell's fractions in proportion to local outflows, assuming complete mixing. A water parcel can cross the same divide twice, so the gross exchange overstates the water displaced. Opposite transfers can cancel, so a net difference understates it. Forward source tags and adjoint destination queries test those two accounts independently. The maximum sum of absolute cell discrepancies was under 0.048 m³/year across either island. A close mass balance tests the implementation. It cannot calibrate the hydraulic properties.

The archive identity is the SHA-256 of stage6.npz in each result. The same seed can give different archived terrain across compilers. Preserve the archives and compare states. Output NPZs with full face data are regenerable scratch.

## Run

Use G13 dependencies and single-thread settings, from Icefall-G13 with paired development histories in release.

```sh
python g14/supply/test_route.py
python g14/supply/test_trace.py
for seed in 321492 281115; do
  python g14/supply/route.py release runs/g14-supply "$seed"
  python g14/supply/trace.py release runs/g14-supply "$seed"
  python g14/supply/limit.py release runs/g14-supply "$seed"
done
```

This is a modern still-state experiment. No groundwater result is being counted as an evolved landscape, a seasonal waterfall, a hydraulic contact test or a qualification pass.

### Check on stopping tolerance

The two tenfold-transmissivity sensitivity runs reached the original 5,000-sweep cap. Recomputing with a tighter fixed point and a 30,000-sweep limit took 7,605 sweeps on [281115](evidence/281115-limit.json) and 6,240 on [321492](evidence/321492-limit.json). The absolute shift in direct marine return was below 0.026 m³/year and the shift in gross boundary transfer below 0.102 m³/year. Total visible link count and length were unchanged. Those aggregate comparisons do not rule out individual changes. The atlas uses the central run, independent of these extremes.
