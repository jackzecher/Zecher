# What supports ice at the apparent river sources?

1 January 2027. Treatment registration after the first S1 year at 321492 lost all the exposed glacier inventory. G13 stores physical ice on a square 80 m mesh, interpolates thickness to an irregular mesh and assigns ice routing only to a subset. S1 held the latter mask fixed even where the ice has melted. These inventories are different. Reconcile them before attributing any change to climate.

* Evaluate the entire 480 × 480 grid's positive-bed land. Check ice outside that support. Preserve S1 daily forcing and integrate **all** original ice in water equivalent. For comparison with the annual formation code also expose the original lapse, snowfall and degree-day tendency. Keep the topographic surface fixed in the primary treatment. Repeat with heights lowered by actual ablation in the temperature calculation only. No rescaling depths to preserve an apparent source.
* Apply no transfer, G13-like partition of fresh snow alone, then an alternative holding capacity for the accumulated snowpack. Use downhill flow split by gradient as in G13. Audit solid-water storage, transport through the original ice footprint, export to sea and loss of potential energy. Report turnover, peak retention and annual minima. Snow that survives summer is still snow. No conversion into moving ice, re-freezing, sublimation, wind or debris insulation in this experiment. This separates two mechanisms, finite input and gravitational snow supply. It does **not** measure avalanche risk or prove a real glacier would disappear.
* The alternative uses the 25° initiation and 0.05 m water-equivalent minimum from [Bernhardt and Schulz (2010), Fig. 2](https://research-groups.usask.ca/hydrology/documents/CRHM_papers/Bernhardt_Shultz_2010.pdf). Interpolate log normal snow thickness between 3.08, 1.11, 0.45 and 0.15 m at 30, 45, 60 and 75° ([CHM](https://chm.readthedocs.io/en/develop/modules.html)). Convert to plan-area water with slope projection and assumed bulk density 300 kg/m³, bracket with 150 and 450. Keep the floor for 75° and steeper. This is an explicitly different approximation from the original curve. Do not calibrate against remaining ice or outlet flow.
* Evaluate both archives over the same five April–March years as S1, and expose individual grid cells with original thickness ≥1 m including all losses. Repeat the central storage treatment with correlated storms (ρ = 0.25). Keep failures. Volume on this support is a diagnostic only and must never be added to S1 flow.

## Results

Both islands have much less support than a blue ice-fed line on a static map suggests. This is a major sensitivity result. It is **not** a forecast. The snow-thickness experiment uses the same temporal sequence on each island. The 80 m bed is resampled from the final native triangle surface in double precision. The input ice represents the end of an ice update and the bed the end of an outer landscape step. Terrain may therefore have moved after the last ice update. Missing ice motion and geometric coupling matter. The mask discrepancy alone invalidates an interpretation of S1 as the entire glacier water balance.

| Initial volume, m³ water equivalent | 281115 | 321492 |
|---|---:|---:|
| Formation grid | 721,154 | 162,269 |
| Interpolated irregular mesh, all thicknesses | 712,139 | 151,193 |
| Included in S1 under original glacier routing | 626,964 | 55,188 |
| Grid ice outside positive bed | 0 | 0 |

The following figures are original ice water remaining, m³. No snow becomes new glacier ice. The letter D denotes the density of the assumed snow in kg/m³. The regression in the source is schematic. The alternative uses the thickness table and the explicit conversion above. At 75° it jumps to the SWE floor, which is another limitation. Snow at a non-ice site can persist where ice previously melted. There is no mass correction.

| Downhill snow treatment | 281115 year 1 | year 5 | 321492 year 1 | year 5 |
|---|---:|---:|---:|---:|
| None | 344,445 | 0 | 0 | 0 |
| Fresh snow partition as in G13 | 556,236 | 133,996 | 84,512 | 0 |
| Accumulated pack, D 150 | 518,584 | 146,854 | 18,458 | 0 |
| Accumulated pack, D 300 | 451,576 | 54,348 | 0 | 0 |
| Accumulated pack, D 450 | 365,649 | 0 | 0 | 0 |
| D 300 and correlated storm amounts | 383,543 | 32,643 | 0 | 0 |

On 321492, the three original grid cells with at least 1 m of ice receive only 0.75–1.36 m water equivalent per year as direct snowfall in the old climatology. G13's downslope transfer alone lifts those amounts to 8.44–11.09 m. In the five-year transient experiment, moving only the fresh snow adds a net 611,856 m³ to those three cells. At D 300 only 69,468 m³ arrives by transfer. With fresh transfer, 3,530 m³ of old ice still remains at the end of year 4 but is gone in year 5. On 281115 the D 300 result with elevation adjusted during ablation is 54,276 m³ at year 5. Comparing density and release law changes the result much more than that adjustment.

The largest absolute daily water-budget residual among the 24 experiments was below 0.000001 m³. The chain test checks transport loss of potential energy independently of the net mass sum. Tiny negative exports on the order of 10⁻¹¹ m³ are cancellation in the signed ledger. A density sensitivity bracketing survival means the island supply cannot yet be called sustained. The next test needs moving snow and ice surfaces, energy and shading, an independent local constraint on snow redistribution, and a water-conserving remap to runoff.

[281115 evidence](evidence/281115-ice.json) · [321492 evidence](evidence/321492-ice.json)

From Icefall-G13 with the original archives under release, use one CPU thread per numerical library.

    python g14/seasons/test_daily.py
    python g14/seasons/test_snow.py
    python g14/seasons/storm_sequence.py > memory.json
    for s in 321492 281115; do
      python g14/seasons/snow.py release/$s/stage6.npz $s-ice.json
    done
