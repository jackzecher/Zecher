# Numerical experiments still failing the development goal

**Historical verdict.** G13 G03 remains a **failed diagnostic**, as recorded in the original results. The experimental records use UNVERIFIED for the full acceptance suite, which has not been rerun on these variants. None supersedes that recorded failure.

**No change here establishes convergence.** The only candidate for a longer controlled test from this work is the separate [pond and ice change](POND-REVIEW.md). Its consequences remain mixed. The transport, chronology and slope variants below remain isolated experiments. See [README.md](README.md) for operator definitions, provenance, timing and reproduction.

## A reproducible failure without a landslide or a moving ice front

[queue_counterexample.py](queue_counterexample.py) calls two native G13 kernels with a frozen supply pulse. There are three nodes, representing sea, bare margin and glacier. The margin starts at zero elevation, has area 2 m², and sits below a 20 m ice surface. An existing 100 m³ of material enters the unmodified ice-transfer routine in the first call. No material is created after that. At this margin the old height-based room admits 40 m³ and defers 60 m³. The code lacks a travel time for that rejected load.

The exposed margin flows directly to the sea. The isolated two-node fluvial adapter uses the original solver, with no lateral spill or other bed processes. At its discharge floor of 0.001 m³/y the power coefficient is zero. Taking both sediment coefficients as one for this manufactured case, the solver equation for a pulse V reduces to a rise V / (2 + 0.001) m. With the next call the pending 60 m³ therefore raises the bed **29.985 m**. One call of 500 years ends before that release. Two release it after 250 years, four after 125, and eight after 62.5. Only the numerical call boundary sets the delay.

| Calls over 500 years | Margin height, m | Deposited, m³ | Waiting, m³ | Exported, m³ |
|---:|---:|---:|---:|---:|
| 1 | 20.000 | 40.000 | 60.000 | 0 |
| 2 | 49.985 | 99.970 | 0 | 0.030 |
| 4 | 49.985 | 99.970 | 0 | 0.030 |
| 8 | 49.985 | 99.970 | 0 | 0.030 |

The [12 recorded cases](queue-counterexample.json) repeated each plan at 10, 100 and 1,000 m ice-link lengths with zero net volume discrepancy at reported precision. Changing length did not change the result. With one descending neighbour the G13 `dump` routine moves all stock, even for a long link and a short interval. In the multi-link expression the slope times link length also removes the explicit link length from the weighting. This intentionally extreme unit case isolates the transfer schedule. Its centimetre-scale numerical accuracy and physical units make no prediction about the true height of an island moraine.

## Other failures

- Restoring dry repose each call reduced the 321492 peak to 62.91 m while increasing P95, P99, mean error and both area thresholds on that seed. A different release history can resemble a numerical improvement when only the maximum is inspected.
- Switching only the stochastic mass-failure processes to calendar clocks reduced that seed's peak to 106.44 m while worsening every other comparison tracked in `larger_than_g13`. These clocks reproduce coupled first triggers for fixed hazards. A causal sequence of changing hazards remains unresolved.
- Putting all initial and subsequent terrestrial queues directly into a static friction-limited store, the `stock` experiment, raised area over 10 m from 0.199 to 0.415 km² on 321492. On 281115 the maximum increased from 25.44 to 31.04 m. This end member ignores entrainment and sorting.
- Passive backward-Euler transfer without a surface-level constraint could move enough material into a small receiving cell to increase gravitational potential. In the unit case a 7 m² donor with 10 m of stock stands 1 m above a 1 m² empty receiver. At Courant number 10⁸ the old transfer gained 2,030 m⁴ of potential divided by specific weight. The coupled free-surface restriction dissipated 52.9375 m⁴. This mechanically preferable sign alone cannot validate transport or establish convergence.

[Measurements of a proglacial forefield](https://doi.org/10.1029/2023GL106082) show that local bedload transport can differ from the export signal at the glacier and that suspended load behaves differently. A defensible next experiment would distinguish grounded stores, transported sediment and waterborne load. Transfer should depend on current flow, available grain sizes, bed exposure and finite residence time. Its conservative operator must first converge on simple storage, changing support, bedload and export controls. A single extra smoothing pass or clipping the queue to a hand-chosen height would leave this cause unresolved.

## Isolating the constrained transfer law

Compare `core`, `transit` and `energy` with unchanged failure draws, head refresh, ice shield and elapsed-time corrections held in common. On 321492 the peak falls from 67.11 to 42.14 and then 31.63 m. Corresponding areas over 10 m are 0.217, 0.263 and 0.187 km². On 281115 the peak stays around 25.41 m while area over 10 m rises from 0.095 to 0.098 and 0.097 km². The three tests differ only in how debris is handled, but the head and elapsed-time corrections already change the comparison with G13. The 31.63 m peak cannot be assigned entirely to the new transfer rule.

Across those two `energy` trials the maximum bulk energy cross-check discrepancy was 1.88 × 10⁻⁶ m⁴ and maximum debris volume residual was below 3.73 × 10⁻⁹ m³. Yet the largest advection Courant number exceeded 22,000. On 321492 the largest pre-gravity store was equivalent to 3,969 m in a cell. Even after gravity the maximum settled thickness was 124.65 m. Conservative arithmetic and a dissipative gravity projection do not establish fast avalanche runout, correct residence time, or an acceptable debris distribution.

## All first-split comparisons

Same frozen stage 5 inputs. One 500-year call is compared to two calls of 250 years. Bed differences use the absolute value over common nonmarine nodes. The mean is area weighted. The last column reports the area with assigned outlet locations more than 250 m apart. The machine record retains discharge, shoreline, receiver and other regressions for each tested pair. For the original G13 and combined `steady` refinement sequence see [README.md](README.md).

### 281115

| Variant | P95, m | P99, m | Peak, m | Mean, m | Over 10 m, km² | Outlet shift, km² |
|---|---:|---:|---:|---:|---:|---:|
| `g13` | 0.557 | 1.378 | 25.44 | 0.0802 | 0.148 | 12.247 |
| `repose` | 0.576 | 1.403 | 25.41 | 0.0810 | 0.150 | 12.183 |
| `cadence` | 0.761 | 1.813 | 25.41 | 0.0939 | 0.109 | 13.421 |
| `shield` | 0.525 | 1.204 | 25.43 | 0.0731 | 0.134 | 12.601 |
| `fresh` | 0.109 | 0.509 | 25.43 | 0.0335 | 0.141 | 12.553 |
| `clock` | 0.554 | 1.344 | 21.40 | 0.0780 | 0.121 | 12.360 |
| `debris` | 0.557 | 1.380 | 25.44 | 0.0803 | 0.148 | 12.057 |
| `trial` | 0.752 | 1.773 | 21.40 | 0.0913 | 0.086 | 13.414 |
| `steady` | 0.710 | 1.610 | 21.40 | 0.0840 | 0.070 | 13.374 |
| `refreshed` | 0.089 | 0.368 | 21.54 | 0.0242 | 0.077 | 13.267 |
| `stock` | 0.114 | 0.743 | 31.04 | 0.0368 | 0.122 | 13.632 |
| `core` | 0.091 | 0.402 | 25.41 | 0.0262 | 0.095 | 13.276 |
| `transit` | 0.091 | 0.408 | 25.41 | 0.0263 | 0.098 | 13.280 |
| `energy` | 0.090 | 0.395 | 25.41 | 0.0260 | 0.097 | 13.273 |
| `coreclock` | 0.090 | 0.365 | 21.54 | 0.0240 | 0.075 | 13.263 |
| `energyclock` | 0.089 | 0.358 | 21.54 | 0.0238 | 0.077 | 13.261 |

### 321492

| Variant | P95, m | P99, m | Peak, m | Mean, m | Over 10 m, km² | Outlet shift, km² |
|---|---:|---:|---:|---:|---:|---:|
| `g13` | 0.549 | 1.471 | 197.78 | 0.0872 | 0.199 | 22.818 |
| `repose` | 0.571 | 1.531 | 62.91 | 0.0884 | 0.220 | 22.825 |
| `cadence` | 0.769 | 2.021 | 64.80 | 0.1050 | 0.215 | 1.742 |
| `shield` | 0.524 | 1.299 | 193.33 | 0.0817 | 0.187 | 22.758 |
| `fresh` | 0.113 | 0.602 | 193.35 | 0.0450 | 0.190 | 22.172 |
| `clock` | 0.574 | 1.814 | 106.44 | 0.0988 | 0.355 | 22.826 |
| `debris` | 0.547 | 1.485 | 60.83 | 0.0865 | 0.210 | 22.781 |
| `trial` | 0.802 | 2.385 | 44.05 | 0.1204 | 0.404 | 1.790 |
| `steady` | 0.749 | 2.055 | 42.32 | 0.1121 | 0.382 | 1.739 |
| `refreshed` | 0.097 | 0.700 | 42.28 | 0.0541 | 0.369 | 1.231 |
| `stock` | 0.123 | 1.234 | 42.28 | 0.0697 | 0.415 | 12.571 |
| `core` | 0.095 | 0.512 | 67.11 | 0.0412 | 0.217 | 1.235 |
| `transit` | 0.093 | 0.499 | 42.14 | 0.0431 | 0.263 | 1.219 |
| `energy` | 0.092 | 0.444 | 31.63 | 0.0369 | 0.187 | 1.235 |
| `coreclock` | 0.099 | 0.755 | 54.38 | 0.0512 | 0.339 | 1.252 |
| `energyclock` | 0.096 | 0.615 | 42.05 | 0.0480 | 0.283 | 1.256 |
