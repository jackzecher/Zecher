# Controls and rejection evidence

These controls probe isolated operators and short, off-schedule continuations of G13 archives. They cannot establish generation performance, feature probabilities, hydrological realism, rendered quality or completion of the acceptance criteria.

## Geometry and flux

| Probe | Observation |
|---|---|
| Frozen, stationary, then exposed | The synthetic store is retained without motion, emerges under prescribed melt and lands exactly once on support loss. A second exposure does not create mass. |
| One 500-year history versus two 250-year histories with the same internal forcing | The maximum depth difference is 1.73 × 10⁻¹⁸ m, approximately roundoff. |
| Bifurcation over 37 directions | Maximum error in the two unequal branches is 3.56 × 10⁻¹⁵ m³. Every reversed donor was blocked. |
| Analytical mixed-reservoir chain | At a theoretical 0.123631 early arrival fraction, 8-year splitting predicts 0.211457 and 0.125-year splitting predicts 0.123677. The error decreases but numerical diffusion is present. |
| Fixed 320 m translation through irregular triangulations in 12 directions | At 160, 80, 40 and 20 m mesh spacing, the largest centroid errors are 11.70, 3.94, 1.34 and 0.49 m. Co-rotating a mesh and its velocity yields an L1 mass difference below 2.52 × 10⁻¹⁵. The finest mesh still adds 8,718 m² to the mean squared plume radius. A small centre error does not imply a sharp front. |
| Unsupported fall against a 150 m glacier | Stock G13 sends 34,236 m³ to the higher ice surface, increasing gravitational potential by the equivalent of 80.04 m of lift. The contact experiment sends none to that surface and dissipates the equivalent of 35.69 m. Lowering the receiver allows 20,940 m³ through. An earlier mantle can prevent this transfer. |
| Compact normal stress on level ice | The central cell thins by 0.431 m and another cell gains 0.211 m. A uniform increment preserves the calving depth. A linear stress gradient gives the same 0.444771 m/year velocity as the equal effective mechanical slope. |

**Native glacier control failed.** Of 40 synthetic glaciers with a total of 534 accepted and 56 rejected substeps, 23 fail the 1 mm horizontal first-moment criterion and 13 of those also fail the 10⁻⁵ mass criterion. The maximum normalized first-moment error is 42.669 mm. The maximum mass fraction error is 3.879 × 10⁻⁵. These are development controls for the observer and ice solver.

A separate build with tighter linear-solver tolerances of 10⁻⁷ and 10⁻¹⁰ has no failures in those 40 trials. The peak errors fall to 1.536 × 10⁻⁷ m and 1.729 × 10⁻¹⁰ of ice volume. The landscape runs retain the original tolerances. Replacing the solver changes numerical trajectories and requires a separate evaluation.

## The support boundary at a mesh change

The active test applies an extra 500 years to the released stage 1 state at 120 m. The second control applies an extra 2,500 years to the separate released stage 2 state at 120 m. These are intentionally short stress tests. The target terrain uses the actual 60 m builder and the target glacier grid has 320 × 320 cells after transfer from 240 × 240.

| Active input | 321492 | 281115 |
|---|---:|---:|
| Surface volume at source, m³ | 3,167,176 | 26,292,540 |
| Area-conservative rock transfer ending over point-sampled bare ground, m³ | 19,573 | 693,668 |
| Carried rock ending over bare ground, m³ | 131.62 | 2,831.36 |
| Surface volume with no eligible overlapping node under strict conditioning, m³ | 0.000630 | 0.047264 |
| Carried volume with no eligible overlapping node, m³ | 0.009262 | 0.049122 |
| Native ice raster volume change from bilinear zoom, m³ | −426,687 | +2,417,132 |
| Native change as a percentage of initial ice volume | −0.219% | +0.688% |
| Joint remap, surface centre movement, m | 5.13 | 2.64 |
| Joint remap, unsupported surface or carried volume, m³ | 0 | 0 |
| Newly exposed surface stock if the old point sampler immediately discards the occupied fraction, m³ | 53,045 | 325,835 |

**Strict point conditioning failed twice.** The small unresolved volumes were sufficient to stop the operator. The additional stage 2 controls passed conditioning. Seed 321492 still had about 0.82 m³ of carried rock. Seed 281115 was dry. A dry transfer supplies no evidence about the response of an active glacier margin.

The alternative [joint transfer](METHOD.md) passes the positive overlap, volume and coverage probes. For both active inputs the largest absolute residual in the active ice volume is below 3 × 10⁻⁸ m³. Every raster cell and every dual area is checked for geometrical closure. Motion of the front after transfer remains unverified. Ice volume per unit total area and thickness over the covered area are different state variables. A solver that immediately discards that distinction will expose a spuriously large mass before a front retreats.

## The 120 m pilot

The pilot uses seed 281115. At stage 1, a 500-year and two 250-year continuations produce the following discrepancies. Native ice elapsed time is 250 years per call. The equal-time runs explicitly set it to the landscape interval.

| Variant | Native P95, m | Native P99, m | Native maximum, m | Equal-time maximum, m | Native outlet shifts over 250 m, km² |
|---|---:|---:|---:|---:|---:|
| G13 | 0.689 | 2.872 | 57.57 | 57.57 | 146.15 |
| Moving | 0.632 | 3.008 | 81.40 | 85.94 | 163.73 |
| Free advection | 0.634 | 2.927 | 117.80 | 122.34 | 163.73 |
| Contact | 0.619 | 3.257 | 81.40 | 85.94 | 155.52 |
| Lagged normal pressure | 0.640 | 3.138 | 73.62 | 77.68 | 163.63 |

All four alternatives reduce the native 95th percentile while increasing the peak error, 99th percentile and area routed to a different outlet over 250 m away. Lagged pressure reduces the peak relative to the moving model while increasing the peak surface load to 57.7 times the nominal local ice weight. The passive approximation is untenable in that regime. The pressure response cannot establish realistic feedback without evolving the load, available heat, debris insulation, effective pressure and incident rockfall mechanics.

Series hashes, controls and full tables are available through [the reproduction procedure](README.md).

## Field plausibility

The active 281115 single-step pilot leaves roughly 26.3 million m³ of surface solid, with nearly 0.210 km² carrying over 50 m under the moving model. The original queue leaves 2.29 million m³ and 0.018 km² in that thickness class. In the two-step history the moving model instead leaves 18.34 million m³ and 0.130 km². Releasing a call-dependent queue and retaining far too much of its initial load are both risks.

[Measurements of the 2002 Black Rapids Glacier rockslides](https://doi.org/10.1002/2016JF003883) estimated three deposit-average thicknesses in the approximate range of 2.8–5.8 m. This is a comparison with a documented shock, without imposing those values as a cap. A modeled local maximum is different from an event-wide mean, solid-equivalent thickness excludes pore space and a moving inventory may contain centuries of earlier failures. Comparing event footprints and their independently dated ages would require event tracers, explicit burial by snow and an energy budget for sub-debris ablation. Only a small pilot margin is examined here. Excessive loading and persistence remain reasons to reject production use.
