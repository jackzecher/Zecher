# Two separate clocks affect cliff retreat

1 January 2027 • [Registered W1 experiment](PLAN.md) • [External time-step comparison](https://github.com/jackzecher/Zecher/blob/fae7faef5a1999b88a56003c9c6cfaa8839fee06/Icefall-G13/g14/review/STEPS.md)

**Fail for the current discretization.** During one attack, a newly cut cell inherits the exposure of the cell in front of it. The cliff can travel inland for an entire step with no adjustment for the emerging shelf. Even if the wave map is recalculated frequently, the first two cells of the wet platform never enter the normal wave cap. Both errors grow with the physical length represented by an update or a pixel.

## One shore, four numerical answers

A 25 m high bare test cliff retreats horizontally at 15 mm/yr in the absence of attenuation. Initial open deep water, normal incidence, 25,000 years, prescribed storm height 5 m, water offset 1.5 m, nominal breaking ratio 0.6. Here the wave grid and terrain deliberately have equal spacing, there is no terrain interpolation, and the ray faces the open sea. Distances include fractional toe advance.

| Spacing | One interval | 256 intervals with platform lowering | 256 intervals holding the platform at 0.6 m |
|---:|---:|---:|---:|
| 120 m | 375 m | 371.99 m | 361.28 m |
| 60 m | 375 m | 304.04 m | 192.55 m |
| 40 m | 375 m | 245.69 m | 136.30 m |
| 20 m | 375 m | 160.66 m | 80.06 m |

[All 144 lowering trials](evidence/lower.json) · [144 fixed-depth controls](evidence/fixed.json) · [1,056 rays](evidence/rays.json) · [16 analytical limits](evidence/limit.json). Four test groups passed by detecting the discrepancies, including an independent reconstruction of all 80 selected fixed-depth cases. Both volume balances closed within 1e-14 relative. In 10 of 128 successive time halvings with vertical wear on, retreat *increased* by more than 1e-7 m. Finer space never increased retreat at a common clock on these fixtures. No direction reversals with time when the platform was fixed. Numerical orders of convergence cannot be inferred from nonmonotone, thresholded data.

In the frozen fixture the transmitted fraction after breaking is 0.063504. The earliest sampled depth on the controlling ray sits at distance (2 + phase) times the wave-grid pitch from shore. Thus a shelf 360 m wide can get zero recognition on the 240 m first-stage wave grid. At matched grid spacing the queue sees the full incident forcing until three cells have been cut, rounded up to the next update. In the example at 120 m, that is almost the whole 375 m unattenuated travel. The corresponding planar limit with an immediately applied depth cap would be 23.814 m. Charging the first discrete crossing at full rate before applying the cap bounds the departure from that limit by one spacing. That bound is a check on event timing only. It does not validate abrupt dissipation, especially at small widths.

The vertical-wear path in the queue adds another feedback. As a cell spends more time submerged, lowering increases water depth, allowing more energy to reach shore when the next ray is traced. The fixed-depth control returns this vertical material locally and explicitly tracks that return. No other process, uplift, littoral redistribution, tidal cycle, angular integration or cliff-top failure is present in the planar experiment. Directly translating these numbers to island area would be unsound.

## What the islands constrain

[Stage 6 opening-state probes](evidence/fields.json) use the stored terrain, sea, hydraulic mask, erosion multiplier and exposure in a virtual extra activation. Each node selects the same wet neighbor as the queue. The archived fields have different update times. The sample is conditional on positive access to a wet neighbor and is not length weighted. Isolated model-potential rates cannot measure the historical position of a migrating shoreline.

| Bed | Bare nodes at least 10 m high, cover below 5% | Median rock rate before height or shelter (mm/yr) | Median projected initial speed (mm/yr) |
|---|---:|---:|---:|
| G13 281115 | 875 | 9.43 | 2.48 |
| G13 321492 | 597 | 6.47 | 3.10 |
| F1 281115 | 948 | 9.89 | 2.41 |
| F1 321492 | 600 | 8.33 | 3.33 |

The estimated rock rate is 0.015 m/yr times the erosion multiplier (capped at 9) raised to 1.6. For a link of length L, the code divides speed by L to advance a unitless notch per year. The wave factor is dimensionless and the age of the last exposure calculation can span several time steps. The 0.25 m/yr sediment end member, weathering-dependent rock multiplier and constant fractional vertical cut need independent constraints. Data in the [plan](PLAN.md) describe different lithologies, climates and exposure periods. Neither the 29 mm/yr hard-rock median of a global compilation nor Hawaiian reconstructed attack rates of 17–118 mm/yr are a local target. Wave height, group speed, duration of wetting and resistance have yet to be validated jointly. The stored field does not suffice to recover actual retreat along continuous coastal transects.

## Reproduction

After the [F1 build and histories](../fabric/README.md), use its unchanged fetch and coast13 kernels. The differential experiment starts from the kernel alone. No interpolation was inserted into the control.

    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
    export LANDSO="$PWD/runs/g14-fabric/build/engine/land.so"
    python -B -m unittest discover -s g14/platform
    python -B g14/platform/platform_w1.py "$LANDSO" /path/to/G13/release runs/g14-fabric/output runs/w1

Each release directory must contain both seed subdirectories with stage6.npz. Each JSON entry in the field statistics gives the minimum, 10th percentile, median, 90th percentile and maximum over qualifying nodes.
