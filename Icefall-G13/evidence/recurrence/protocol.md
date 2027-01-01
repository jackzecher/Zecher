# Sensitivity to splitting a geological time step

The test uses each revision C development island at year −22,000. For each replicate, a fresh instance loads the same stage 5 checkpoint into isolated memory and writes engine log files only to a temporary directory. The original file is hashed before and after the test. All runs use one thread. The test fixes the 30 m mesh and compares identical coordinates. The engine's usual next stage remeshes to 20 m. Fixing the mesh here isolates sensitivity to how the interval is advanced.

From the release root, run

```sh
python -B validation/recurrence.py 321492 281115
```

Each state advances 500 years from the same baseline on three separate loads. The test compares field digests including their shape and dtype, receiver identities, annual discharge, sediment, ice, geological surface, grid, climate and relevant numerical ledgers. Then a fourth load advances two 250-year steps. The engine refreshes its water paths on each final bed. The receiver audit traces each path to the last nonmarine node. The resulting files contain the unrounded measurements and six largest height changes at least 500 m apart. Positions are in simulation metres. Blue-water classes in the tables use the sea level of the model year. Present-day zero is a separate reference plane.

For the temporal comparison, the main masks are all nodes that are nonmarine in both outcomes, those above present sea level, and those carrying at least 0.02 m³/s in either outcome on common nonmarine terrain. This discharge is a visibility proxy, including ice or pond-covered links. Each area equals the sum of native control volumes in plan view. The elevation percentiles describe individual nodes. Changing one receiver can shift an entire upstream basin's assigned outlet. A displaced outlet can reflect local movement of the coastline or a change to the river. The 1 m and 10 m relief bins and the 250 m and 1 km outlet-distance bins are descriptive. None is an acceptance threshold.

The split does more than reduce numerical integration time. It also changes the phases of the ice, coastal, runoff and slope operators. Both starts have an odd step counter. Consequently the first 250-year increment applies the full 500-year coastal diffusion interval and the next increment skips it. The 500-year branch applies the same duration at the full endpoint. Ice adjustment is bounded per call. Event seeds depend on step number. A second call creates a second event opportunity. Water and sediment respond to the intermediate land surface. Those effects are part of this sensitivity result, and it cannot be attributed to a single mechanism by inspection. A true convergence study would control the forcing history and event times across refinements.

A repeatable isolated restart does not clear G02. Three complete independent histories must reproduce. G03 also needs finer spatial resolution, rotation, additional temporal refinements and registered bounds. No location-based correction, re-selection or parameter change is made here.
## Measured sensitivity

All 53 compared records matched bit-for-bit in the three restarts of each development seed. The split interval produced large localized changes despite modest median differences. These results cover the full common nonmarine footprint at −21,500 years, including land now submerged.

| Quantity | 281115 | 321492 |
|---|---:|---:|
| Common nonmarine area in km² | 375.62 | 316.15 |
| Median absolute bed difference in m | 0.00158 | 0.00102 |
| 95th percentile in m | 0.557 | 0.549 |
| Maximum absolute difference in m | 25.44 | 197.78 |
| Area exceeding 1 m in km² | 4.83 | 4.37 |
| Changed receiver by area | 1.99% | 2.16% |
| Area assigned to an outlet displaced over 250 m in km² | 12.25 | 22.82 |
| Area assigned to an outlet displaced over 1 km in km² | 1.85 | 0.16 |

At node 280493 on island 281115, the 25.44 m change corresponds closely to a 25.45 m difference in cumulative landslide cutting. The neighboring nodes contained no queued supraglacial transfer. At node 237598 on island 321492, the entire 197.78 m bed change is loose cover. It corresponds to a local volume difference of approximately 208,375 m³. Its immediate neighbors held 904,179 m³ of queued supraglacial transfer before either branch began. This provides a mechanism worth testing. Without tracing transfers across intermediate states it cannot establish where that particular sediment came from.

The largest single-node discharge difference on 281115 is 4.88 m³/s near the shoreline. The selected node drains to the same outlet in both histories. The high-flow path shifted onto it. On 321492 the highest-discharge outlet changes rank and location. A change of rank alone does not imply abrupt capture of the entire river. Basin discharge, headwater identity, contact points and event timing need separate tracking.

## Stocks before the test

Run `python -B validation/recurrence.py 321492 281115 --stocks` to inspect the archived state, using each sensitivity report to locate the greatest common-land change and its immediate neighborhood.

| Transfer account at −22,000 years | 281115 | 321492 |
|---|---:|---:|
| Debris queued on ice in m³ | 299,955 | 12,670,420 |
| Largest queued ice transfer at one node in m³ | 137,413 | 2,786,231 |
| Largest ice queue divided by its node area in m | 226.92 | 3,968.66 |
| Other pending transfers in m³ | 7,105,483 | 12,093,437 |
| Largest pending transfer at one node in m³ | 216,097 | 1,280,558 |
| Largest pending transfer divided by its node area in m | 365.32 | 1,851.61 |

These quantities are deferred transport accounts integrated over an interval. They have volume-equivalent depths, separate from the height of any modeled rubble or the thickness of the glacier. Exceptionally concentrated queues can make one coarse transfer dominate the next step. A controlled alternative should track when debris arrives and leaves, account for every transfer once, and test whether the localized differences decrease across repeated temporal refinements.
