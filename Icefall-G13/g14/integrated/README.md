# Island Skeleton · Integrated development

For the latest development builds, start with [I7 results](i7/RESULTS.md) and [replay](i7/REPLAY.md). The [six-island pilot](p1/RESULTS.md) and its [30 estimates](p1/TABLES.md) use frozen I5 physics, separate from development.

See the [earlier feature list for both development islands](OBSERVATIONS.md) and [what was actually measured](FEATURES.md). All 176 geographic observations and eight inspection scales keep their original identifiers. No population rates are certified.

Use the [interactive soil map guide](SOIL_MAP.md) to compare two physical responses on the same I4 island. The [five-year water check](CARRY.md), [summit sample](PROMINENCE.md), [distance between terrain types](PAIRING.md), [saddles and valley drainage](VALLEYS.md) and [directional terrain test](BEARINGS.md) separate the measurements from their limits.

## Follow the experiments

Each experiment runs the same two development seeds from fresh geology through the present. The report below describes the original I1 checkpoint. The changes are cumulative. The first four still fail the original 2 m terrain comparison.

1. [I1 initial survey and replay](REPLAY.md) and [site corrections](REVIEW.md)
2. [I2 recomputed water and protected grounded ice](i2/README.md)
3. [I3 gravity settling at disconnected river mouths](i3/README.md)
4. [I4 restricted ice wear](i4/README.md) and [the independent alternative route test](RIMS.md)
5. [I5 material lookup at the buried rock surface](CONTACT.md)
6. [I6 incision through multiple layers](i6/README.md)
7. [I7 closing material from cumulative work](i7/README.md) and [the dry limit](DRY.md)

The [field camera](FIELD.md) visits the same ground at eye height. The [water year experiment](WATER_YEAR.md) compares daily flow after full and empty lake starts, with a separate [leakage check](LEAKAGE.md). The [wind survey](THROW.md) moves existing soil, retests the ordinary patches and routes water before and after on matching triangulations. [Repeatability](REPEAT.md) starts each island from fresh geology.

## How much gentle ground is connected?

Use the same original 60 m mask throughout this comparison. The figures are total area and the largest connected part of it, both in km². They use the archived mixed terrain test. The separate 20 m raster is more sensitive to short slopes.

| Run | 281115 total | 281115 largest | 321492 total | 321492 largest |
| --- | ---: | ---: | ---: | ---: |
| I1 | 54.44 | 46.48 | 31.59 | 24.09 |
| I2 | 45.37 | 38.73 | 26.32 | 19.02 |
| I3 | 43.51 | 37.06 | 26.41 | 9.89 |
| I4 | 43.57 | 36.80 | 26.96 | 19.93 |

On 321492 the largest connected gentle area halves from I2 to I3 while total gentle ground increases by 0.10 km². The 20 m largest areas are 17.65 and 17.95 km². The large 60 m change is specific to component connectivity at this sampling scale. Single differences between histories cannot isolate the effect of the last code change from numerical and trajectory sensitivity.

## Two complete formation histories

**I1 is an inspectable development checkpoint.** The two runs grew islands from 11 million years before present, continued through 865 coupled updates and built the watershed and habitat survey on the actual final triangles. One island fails two regional comparisons. A glacial depression, ponded routes, and large changes of grade during formation still require investigation. Release remains blocked.

[Rebuild the two offline maps](REPLAY.md) · [Prospective protocol](PROTOCOL.md) · [Corrections after review](REVIEW.md) · [Original requirements](../../SPEC.md) · [Unchanged prior failures](../../RESULTS.md)

## Explore

Each HTML opens locally in a current browser with WebGL 2 and gzip support. Click a point to see rock, deposition, uplift, past ice and present water supply. Select **River** to follow the dominant upstream branch and every downstream receiver to the first ocean vertex. The gold trace continues below the blue line display threshold. Choose **Basins** for surface drainage areas. Groundwater can cross those divides.

**Formation** shows 35 recorded dates on the central 25.6 km square. Use the slider to step through time. Sea level and dates are irregular. The historical observations sample the evolving bed and ice on an 80 m grid. Contemporary terrain uses all native faces, including the offshore frame. Nominal spacing reaches 20 m. The ground is never vertically exaggerated. At close range the geometry is visibly faceted. The blue planes mark potential spill levels. Actual storage and water depth are unresolved in this view.

## What formed

| Measured quantity | [281115](i1/281115.json) | [321492](i1/321492.json) |
|---|---:|---:|
| Nonmarine area, km² | 159.88 | 111.67 |
| Summit, m | 1,486 | 1,587 |
| Largest connected gentle patch, km² | 46.48 | 24.09 |
| Largest connected steep patch, 60 m cells | 109 | 480 |
| Regional screens passed | 3 / 5 | 5 / 5 |
| Largest annual outlet, m³/s | 4.787 | 1.790 |
| Its surface basin, km² | 34.62 | 9.00 |
| Length at ≥30 L/s with mobile groundwater, km | 359.74 | 238.58 |
| Majority grass on eligible low ground, km² | 0.738 | 0.709 |
| Combined stage time including saves, seconds | 934.6 | 760.8 |

The regional failures on 281115 are median slope of 26.04° against a lower limit of 26.45° and median local range of 730.2 m against 759.6 m. Both original mixed-relief screens pass on each development island. A steep patch does not prove an undercut cliff. The annual habitat calculation groups herbaceous covers and has separate storm exposure. It cannot establish seasonal persistence. The larger run exceeded fifteen minutes before map assembly. Shared-host timings do not establish performance on user hardware.

## What the dry survey misses

| Diagnostic on inherited flow | 281115 | 321492 |
|---|---:|---:|
| Last update, opening dry links uphill by >8 cm after terrain changed | 628 | 614 |
| Fraction of eligible opening flow weight | 1.256% | 1.132% |
| Mean per update since 2.7 Ma | 4.284% | 4.006% |
| Rerouted dry links with rise >8 cm | 0 | 0 |
| Rerouted dry links with rise >1 µm | 440 | 148 |
| All interior links carrying ≥30 L/s | 8,861 | 6,137 |
| Those links with rise >8 cm including ponds and ice | 327 | 94 |
| Of those, touching a pond only / ice only | 327 / 0 | 90 / 4 |
| Greatest such bed rise, m | 67.01 | 3.77 |
| Share of ≥30 L/s nodes assigned to ponds | 13.02% | 6.64% |

The dry survey zero follows from the spill surface and its 5 cm pond threshold. The route can go across a submerged sill while the bed rises beneath the lake. The opening diagnostic measures disruption of former routes. Neither count proves a repaired river or water running uphill.

Within 1.5 km of (21500, 17300) m on 281115, minimum rock elevation changes from −6.1 m at 60 ka to −558.5 m at 22 ka and −606.6 m at present. The deepest present rock is beneath 648.7 m of loose material. The deepest potential pond in that neighborhood is 135.0 m. The minima can be at different vertices. Their history needs a sediment-evacuation test.

## Checks and failures

* The first-stage restart on 281115 reproduced all three second-stage archives byte for byte after 150 further updates. All twelve stage surveys agree with independent rim connectivity. The annual weather, soil and storage reconstruction misses saved local runoff by at most 1.0 × 10⁻¹⁰ m³ per cell in one year. Inflating all supplies and routed discharges tenfold passes the simple continuity calculation and fails the independent weather check on both islands.
* The maximum recorded whole-step solid residual divided by the largest of absolute input, export and storage change was 4.69 × 10⁻¹¹ and 2.07 × 10⁻¹⁰. Clipping diagnostics total 1.32 and 0.99 million m³ of repeated corrections. Global closure cannot establish local sediment support or glacial work.
* At 5,000 iterations the original groundwater run failed conservation on the first 321492 control and on the tenfold-transmissivity control of 281115. At the tighter tolerance, reference and mobile solves completed on both. The latter took 5,289 and 7,251 iterations. The 321492 tenfold sensitivity still reached the 30,000 ceiling. It is excluded from the map. The map uses the factor-one mobile solution on both islands.
* The initial site registration mixed coordinate systems. After correction, all 12 earlier viewer locations agreed with their archived survey to float32 precision. The 24 preselected area and environment samples and eight diagnostic points per island were unchanged. The greatest offset from a prior coordinate to a new mesh vertex is 11.56 m. [281115 sites](i1/281115-sites.json) · [321492 sites](i1/321492-sites.json)
* These experiments reuse the existing engine. Clean-start, repeatability across builds, convergence, full inventory, both held-out series, original fine screening, sustained free falls, all eight physical inspection scales, blind review and device performance remain unresolved. No fall is verified by the displayed discharge.

The regional assessment uses the original Copernicus reference windows. Attribution and qualifications are in the [comparison protocol](../../SPEC.md#conditions-and-sources).
