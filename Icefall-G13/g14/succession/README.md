# V1 · Seasonal root stress and vegetation succession

An opt-in observer on the existing stage-6 islands. The [registered plan](PLAN.md)
states the question, mechanisms and tests. Read the [results](RESULTS.md) before
using these fields. Both islands are development examples. Nothing in the
solver changes G13, generates terrain, reroutes water, sets grass area or
scores a seed. Continued use of the old states leaves the original clean-start
requirement unmet.

## Reproduce from Icefall-G13

Use the G13 Python environment, original stage-6 archives and matching
[annual supply](../supply/README.md) and [primary S1](../seasons/METHOD.md)
runs. These commands assume the two stage-6 folders are in `release`.

```sh
export OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 MKL_NUM_THREADS=1
export OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
work=runs/g14-succession
mkdir -p "$work/maps"
export NUMBA_CACHE_DIR="$PWD/$work/numba-cache"
export MPLCONFIGDIR="$PWD/$work/matplotlib"
python -B g14/succession/test_guilds.py
for seed in 321492 281115; do
    python -B g14/succession/forcing.py release runs/g14-supply runs/g14-seasons/primary "$work" "$seed"
    python -B g14/succession/experiment.py release runs/g14-supply "$work" "$seed"
    python -B g14/succession/experiment.py release runs/g14-supply "$work" "$seed" --mode verify
    python -B g14/succession/clocks.py release runs/g14-supply "$work" "$seed"
    python -B g14/succession/pattern.py release "$work" "$seed"
    python -B g14/succession/maps.py release "$work" "$seed" "$work/maps"
done
python -B g14/succession/assemble.py "$work" g14/succession --verify
```

The final command checks the supplied development table at eight decimal
places, plus deterministic measurements from the clock and mesh audits.
To create fresh summaries, omit `--verify` and use a separate output folder.
For shorter jobs, the experiment can be split into `--mode primary`, then
`--mode controls` with optional `--cases`, and `--mode verify`. All registered
variants and the repeat are required to assemble an evidence record.

### Native export

`runs/g14-succession/SEED/cover.npz` uses the original native node IDs. It carries
the same stage-6 `input_sha256` key, shape and five float32 cover arrays as
the annual atlas. A compact graph must subscript each array with the complete
native ID vector. The paired annual atlas uses a fixed channel area and E1
wind damage. This experiment retains both. Only the ecological states and
their drivers change. The sea and standing-water layers take precedence over
these terrestrial fractions in any display.

| Key | Meaning |
|---|---|
| forest, shrub, grass, wet, bare | Fractions of the whole projected cell, summing to one within float32 precision |
| soil | uint8. One indicates an S1 terrestrial column. All extra fields use zero as a placeholder elsewhere |
| rain | Three-year mean precipitation including snowfall, m/year |
| snow_days | Mean days per year with at least 10 mm SWE after melt |
| grow_days, grow_temp | Days/year without that snow cover above 0.9°C, and mean temperature on those days, °C |
| dry | Mean relative shortfall below the S1 full transpiration threshold on growing days |
| root_wet | Mean forest root fraction below the water table on growing days |
| saturated | Fraction of growing days with water table less than 10 cm deep |
| gw_m | Mean daily water-table depth, m positive down |
| wind_tree | E1 expected additional canopy loss hazard per year |

A growing-day mean is undefined where `grow_days=0`. Such slots contain zero.
The `bare` state includes exposed substrate, unoccupied gaps, channels and
excluded water. The grass guild describes potential non-marsh graminoid
stands. It cannot identify species or actual forage. G13 and the paired
annual observer included other herbs in their grass fractions, so a difference
between methods is partly a difference in interpretation. The causal
comparisons inside V1 keep one guild definition.

## Measured drivers

[forcing.py](forcing.py) verifies the original S1 source and world identities,
starts from its year-2 checkpoint and integrates all 1,095 subsequent days on
the original aquifer and surface networks. No quarterly head interpolation.
Check every archived daily budget, gauge at float32 precision, four seasonal
states per year at recorded precision and every terminal state variable.
The effective S1 aquifer volume is an anomaly below saturation, hence
nonpositive. Snow, ice, pond and plant inventories must remain nonnegative.

For each native soil site count end-of-day states. The soil shortfall is
max(0, 1 − S/(0.7 FC)). S and FC are S1 stored and available water depths.
This is a supply index after that day's evapotranspiration, not additional
uptake, an anoxic duration or a measure of water potential. There is no
capillary transfer from groundwater to this conceptual soil store. Count
snow using the same threshold as S1. [Paulsen and Körner](https://edoc.unibas.ch/entities/publication/6f9f772b-9674-46cd-9520-a1bf3e374a91)
motivate the 0.9°C onset, 94-day season and 6.4°C growing mean for trees.
Here moisture acts as a separate multiplier. This does not reproduce
their full treeline model. Shrub and graminoid thermal scales are hypotheses.

The cumulative root share to depth z metres is Y(z) = 1 − β^(100 z).
The hypoxia proxy for water-table depth d is the average of
max(0, 1 − Y(d)/Y(z)) on growing days, with z the smaller of loose-cover
depth and 1 m. With no substrate the site has no capacity. A control uses
the limit at infinite z. [Jackson et al. (1996)](https://jacksonlab.stanford.edu/publications/belowground-ecology-roots-microbes-and-soils/global-analysis-root-distributions)
supply biome profiles for temperate conifer forest and grassland (β 0.977
and 0.943). The central shrub value 0.965 is an interpolation. The
`growth_forms` sensitivity approximates the grouped coefficients in the
same review using the recorded profiles. The [wet-grassland literature](https://doi.org/10.1007/s13157-023-01708-0)
motivates integrating active-season water-table exposure. It provides no
local oxygen threshold. The model has no capillary fringe, pore oxygen,
perched lenses, species-specific flooding resistance or hummock topography.
A site with an identical mean head can have very different root exposure.

In `uniform_rain` the atmospheric input on each day is distributed evenly
over the S1 soil cells, weighted by their area. This conserves the input to
those columns while removing the local storm-depth gradient. Each comparison
column has the same initial soil and snow stores and S1 constitutive laws.
Check precipitation minus storage changes, runoff, recharge and evaporation
locally on every day. These duplicate fluxes are diagnostic and never supply
a river. The ground saturation series stays fixed, as do the solar demand
and temperature history. This isolates a direct rainfall pathway, not a
second equilibrated island. The snow control changes thermal access alone.
The fixed-head test replaces both root immersion and shallow-water frequency
by the annual atlas values at each site.

## Plant transitions

[domain.py](domain.py) preserves the archived atlas channel footprint from
annual Q and the existing narrow standing-water convention. No terrestrial
plants establish in S1 open water, ice or pond columns, including shallow
ponds where a survey pixel may still pass the 5 cm eligibility rule. The
maximum occupiable horizontal fraction is the non-channel share times
(1 − exp(−sediment/0.09 m)) times the inherited footing sigmoid at grade
1.08 with width 0.15. Unsuitable area remains bare.

[guilds.py](guilds.py) begins with no occupied sites. The same three years
repeat in order for 300 years. This is a conditional persistence experiment
on static terrain. Only the three driver years vary. The old surface history
contributes the most recent modeled slide, burial clock, and a 500-year
memory of overbank exposure. The latter comes from representative flood
pulses, **not** a daily flood-extent solution. An age-zero event is applied
after the final growth year. For burial the plan’s 5 cm minimum is the limiting lower bound.
G13 resets the clock strictly above 5 cm. Older counters are rounded to the nearest
year. The [plan](PLAN.md) gives event, time and arrival scales. Repeated
weather and highly quantized disturbances cannot supply a historic stand age.

| Growth setting | Forest | Shrub | Grass | Wetland |
|---|---:|---:|---:|---:|
| Open growth timescale, years | 40 | 10 | 2 | 2 |
| Background occupancy lifetime, years | 300 | 50 | 20 | 20 |
| Thermal sigmoid midpoint, days | 94 | 70 | 45 | 45 |
| Thermal sigmoid midpoint, °C | 6.4 | 4.7 | 3 | 3 |
| Additional anchoring scale, m | 0.38 | 0.18 | — | — |
| Exponent on soil moisture sufficiency | 3 | 2 | 1 | 1 |
| Incremental loss coefficient on legacy flood duty | 0.21 | 0.65 | 0.80 | 0.10 |

The two logistic thermal envelopes multiply, with widths 15 days and
0.6°C and no growth without active days. Recruitment also needs moisture,
suitable rooting and a source. Each site's mature source is its own plus
its neighbours' horizontal cover, weighted by native cell area and a
20 m Gaussian truncated at the first mesh ring. Open water absorbs seed
rain. For local fraction L, source multiplier is
`(L+b)/(L+b+h) × (1+b+h)/(1+b)`, with background b = 0.025 and
half-saturation h = 0.125. These terms describe colonization opportunity,
not a seed count or a minimum occupancy. Each guild starts from the same
regional source assumption. See the [New Zealand seed-rain study](https://newzealandecology.org/nzje/3611)
for evidence of local attenuation and occasional long-distance dispersal
in a very different forest matrix. The one-ring approximation is resolution
sensitive and does not simulate bird or wind trajectories.

For trees, shrubs and grass, growth decreases with below-water root fraction.
For wetland plants recruitment increases with shallow-water frequency and
overbank exposure, combined as a union assuming independence. Chronic
physiological, salt, flood and [E1 wind](../ecology/README.md) hazards add
to the annual turnover rate. Exact coefficients are visible in `rates`.
They include inherited working assumptions and new estimates without
calibration against either island. In particular no actual swamp forest
guild is distinguished. The pressure on established wetland, grass,
shrub and canopy can be very different from pressure on seedlings.

Every open fraction has four competing arrival hazards. Trees can overgrow
shrubs, grass and wet cover. Shrubs can overgrow grass and wet cover.
Nonwoody guilds must recolonize vacancies. This represents reduced light
after overtopping. The relative tree recruitment advantage within shrub
stands follows the sequence reported by [Wardle (1974)](https://newzealandecology.org/nzje/2727).
A [seedling experiment in retired pasture](https://doi.org/10.1111/1365-2664.14331)
shows both shelter effects and competition, with substantial establishment
losses. Neither study fixes the displacement ratios used here. The two
nonwoody states are not residual fractions.

A competing hazard r out of a state with total outgoing rate H receives
the fraction r/H × (1 − exp(−H Δt)) of its area. Mortality contributes
a vacancy. No area can move twice in one substep. Update synchronously
and reject negative or excess cover. The shorter step permits an additional
transition and seed response inside a year. It does not refine the underlying
daily hydrology or formation mesh.

## Interpretation safeguards

[survey.py](survey.py) first reproduces the original G13 grass observer.
It applies the inherited 20 m and 60 m masks, projections, majority cutoff
and adjacency without adjustment. Extra tests report 4-neighbour areas,
strict interior, 9 shifted 60 m origins, a higher concentration threshold,
relief context and years of consecutive majority. The last 3 and last 30
require the mask to hold at **each** annual sample, projected separately
before intersecting. The calm terrain diagnostic considers ground whose
surrounding 11 × 11 block at 60 m rises at most 100 m above its centre.
The terrain comparison uses 2–200 m and no water mask. The first observer
uses the strict end points of the G13 grass audit. B1 includes both end
points. [The separate audit](clocks.py) reports the inclusive B1 mask
as well as the number of changed cells. The terrain figure uses the
inclusive mask. Neither comparison supplies plant inputs. `--mode verify` generates
the primary again with the survey absent and checks each exported field.
[The mesh audit](PATTERN.md) was added after viewing the results. It checks for
isolated nodes and large jumps before the raster projection.

The marked sites and all 24 individual observations per island are selected
before using any V1 cover. Whole-island and fixed-band draws are independent
of the ranked view. The latter targets the strongest measured example and
cannot establish prevalence. Neither thermal nor ecological parameters are
field-calibrated for the generated settings. Three synthetic seasons and
two development worlds cannot establish real population frequencies.
