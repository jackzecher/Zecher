# Clock and transport sensitivities

All trials start from the two archived 30 m inputs and preserve the same 500-year landscape interval. Each row compares the end state at the lower number of calls with the end state at twice that count. Definitions and the native-clock comparison appear in [results](RESULTS.md). Discharge differences are in m³/s, areas are in km² and bed differences are in metres.

## Giving ice and terrain the same elapsed time

The native solve can advance the ice through 400, 500, 800 or 1,600 years in a nominally 500-year landscape interval. In this test all ice histories span 500 years. The driver still refreshes climate and other inputs on its original schedule. Failure draws remain call-dependent.

| Seed | Calls | Model | Mean | P95 | P99 | Peak | A10 | Outlet area | Max Q |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 321492 | 1 → 2 | Stock | 0.08751 | 0.55017 | 1.48361 | 197.18452 | 0.19911 | 22.82008 | 1.73027 |
| 321492 | 1 → 2 | Moving | 0.08602 | 0.55274 | 1.52407 | 37.80252 | 0.20532 | 22.79108 | 1.73531 |
| 321492 | 2 → 4 | Stock | 0.06663 | 0.45938 | 1.43434 | 205.03896 | 0.10710 | 12.40114 | 1.87931 |
| 321492 | 2 → 4 | Moving | 0.06759 | 0.46539 | 1.50054 | 30.00260 | 0.13477 | 12.76616 | 1.87926 |
| 321492 | 4 → 8 | Stock | 0.03999 | 0.18046 | 1.06104 | 45.28842 | 0.05911 | 2.39558 | 1.45340 |
| 321492 | 4 → 8 | Moving | 0.04107 | 0.18084 | 1.12223 | 26.67871 | 0.05659 | 2.05137 | 1.45468 |
| 281115 | 1 → 2 | Stock | 0.08030 | 0.55821 | 1.38109 | 25.43531 | 0.14896 | 10.86108 | 4.88171 |
| 281115 | 1 → 2 | Moving | 0.08046 | 0.56051 | 1.38235 | 25.43526 | 0.14749 | 11.41609 | 4.88157 |
| 281115 | 2 → 4 | Stock | 0.05921 | 0.45388 | 1.33847 | 41.14602 | 0.12835 | 2.16783 | 4.90866 |
| 281115 | 2 → 4 | Moving | 0.05936 | 0.45328 | 1.33089 | 41.14580 | 0.13300 | 2.66729 | 4.90862 |
| 281115 | 4 → 8 | Stock | 0.03323 | 0.16347 | 0.95983 | 17.61855 | 0.07304 | 12.93857 | 1.59236 |
| 281115 | 4 → 8 | Moving | 0.03287 | 0.16475 | 0.96025 | 18.89454 | 0.07320 | 12.93060 | 4.90861 |

The native stock peak on 321492 changes from 197.780 to 197.185 m at the first doubling. At the second it increases from 171.930 to 205.039 m. Equal elapsed time alone leaves the failure at node 237598. Under equal clocks, moving reduces that extreme but worsens P95 and P99 at all three doublings. Its total area over 10 m also increases at the first two doublings.

On 281115 the 25.435 and 41.146 m peaks survive both clock and transport changes. At the finest doubling the peak discharge discrepancy increases from 1.592 to 4.909 m³/s under moving, despite its small reduction in the area-weighted mean bed difference. The two seeds do not identify an acceptable choice of clocks or sediment treatment.


## Which controls remove the peak?

The following pairs compare a single 500-year call with two 250-year calls under the native clock. “Free” allows surface solid to ride the glacier uphill without payment. “Contact” uses the [energy-limited donor and receiver law](METHOD.md). “Loaded” uses the [lagged pressure experiment](CONTROL-RESULTS.md). The pressure applied to the glacier is known at the start of each call. Subsequent changes to the load do not drive that same solve. The last two columns show the peak nominal ratio of surface load to ice weight for the two histories, on supporting ice greater than 5 m. For stock, interpreting the on-ice volume as a surface layer is hypothetical.

| Seed | Control | Mean | P95 | P99 | Peak | A10 | Outlet area | Max Q | Load 1 | Load 2 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 321492 | Stock | 0.08716 | 0.54861 | 1.47135 | 197.77978 | 0.19873 | 22.81820 | 1.72976 | 217.12 | 11.51 |
| 321492 | Moving | 0.08557 | 0.55182 | 1.50729 | 36.01547 | 0.19845 | 22.79176 | 1.73449 | 16.79 | 12.44 |
| 321492 | Contact | 0.08641 | 0.55461 | 1.53581 | 34.79576 | 0.19214 | 22.79431 | 1.73056 | 16.79 | 11.50 |
| 321492 | Free | 0.09039 | 0.55272 | 1.53048 | 42.87450 | 0.26709 | 22.80632 | 1.73433 | 13.50 | 10.10 |
| 321492 | Loaded | 0.09081 | 0.55621 | 1.53150 | 58.09077 | 0.25690 | 22.81409 | 1.73295 | 18.59 | 30.10 |
| 281115 | Stock | 0.08016 | 0.55720 | 1.37763 | 25.43511 | 0.14795 | 12.24654 | 4.88171 | 102.08 | 1.04 |
| 281115 | Moving | 0.08037 | 0.55959 | 1.38200 | 25.43506 | 0.14893 | 12.60414 | 4.88157 | 9.43 | 7.58 |
| 281115 | Contact | 0.08098 | 0.56083 | 1.39412 | 25.43506 | 0.16303 | 12.60761 | 4.88149 | 9.43 | 7.58 |
| 281115 | Free | 0.08038 | 0.55955 | 1.38206 | 25.43506 | 0.15117 | 12.56257 | 4.88157 | 8.74 | 10.99 |
| 281115 | Loaded | 0.08032 | 0.55963 | 1.38263 | 25.43506 | 0.14900 | 11.17749 | 4.88156 | 4.21 | 3.38 |

Contact improves the peak and A10 on 321492 while worsening both P95 and P99. Its A10 and P99 rise on 281115. Lagged load feedback improves the outlet area on 281115 while the 321492 peak and A10 worsen relative to moving, with a large increase in nominal peak loading on the split trajectory. Free advection's unpaid ascent has no consistent advantage. Each moving treatment leaves a 25.435 m discrepancy at node 280493 on 281115. No control establishes an adequate closure.

## Temporal resolution of the graph tracer

Keep the same 1 and 2 calls and adjust only the recorded glacier frame duration or the maximum transport interval. All times in the first two columns of measurements are years. The dimensionless maximum rate-times-interval is the greatest local outgoing rate times the transport interval, including the surface multiplier. CPU seconds sum both advances' histories, excluding the initial model loads. These are short, concurrent development runs on a shared system.

| Seed | Glacier frame | Maximum interval | Mean | P95 | P99 | Peak | A10 | Outlet area | Max Q | Max rate × interval | CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 321492 | 50 | 1 | 0.08557 | 0.55182 | 1.50729 | 36.01547 | 0.19845 | 22.79176 | 1.73449 | 28.99 | 88.99 |
| 321492 | 25 | 1 | 0.08584 | 0.55075 | 1.50910 | 30.09068 | 0.20422 | 22.79176 | 1.73447 | 29.03 | 90.74 |
| 321492 | 50 | 0.25 | 0.08548 | 0.55179 | 1.50709 | 31.04382 | 0.19988 | 22.78201 | 1.73402 | 7.31 | 221.67 |
| 281115 | 50 | 1 | 0.08037 | 0.55959 | 1.38200 | 25.43506 | 0.14893 | 12.60414 | 4.88157 | 44.38 | 114.70 |
| 281115 | 25 | 1 | 0.08031 | 0.55957 | 1.37994 | 25.43506 | 0.14893 | 12.55615 | 4.88160 | 44.40 | 129.66 |
| 281115 | 50 | 0.25 | 0.08037 | 0.55959 | 1.38200 | 25.43506 | 0.14823 | 12.60414 | 4.88157 | 11.14 | 237.25 |

The exponential reservoir update permits positive storage for large local rates and the directed sweeps permit crossings of multiple edges. That says little about time accuracy. Maximum rate-times-interval remains above seven even at the shorter step. On 321492 the peak moves to different nodes in each treatment (237717, 241448 and 241454 respectively), and the two lower peaks coincide with increased A10. On 281115 there is little change in the distribution despite the added cost. No test establishes convergence in the carrier or any change in the original acceptance status.
