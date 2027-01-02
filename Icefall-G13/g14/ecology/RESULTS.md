# Development results · 1 January 2027

## E1 · Exposure changes the woody community

**Neither island demonstrates an extensive lowland meadow.** Both original
states reproduced the published 20 m and 60 m patch counts, total and largest
areas, 60 m peak, grass equivalent and cover fractions. Adding zero hazard
gave bitwise-identical cover on all native sites. All seven E1 controls
passed. The storm trial yields the following 60 m comparisons.

| Seed | Treatment | Eligible km² | Forest | Shrub | Wetland | Grass | Grass equivalent km² | Largest majority patch km² |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 281115 | G13 | 57.3840 | 45.57% | 12.18% | 27.21% | 11.79% | 6.7627 | 0 |
| 281115 | E1 | 57.3840 | 34.89% | 20.55% | 27.42% | 13.89% | 7.9715 | 0.0036 |
| 321492 | G13 | 32.9076 | 49.16% | 12.01% | 23.80% | 10.64% | 3.5002 | 0 |
| 321492 | E1 | 32.9076 | 31.77% | 25.60% | 24.14% | 14.09% | 4.6353 | 0 |

Of the newly available canopy space on gentle lowlands, about 78% goes to
scrub on each island. On native ground with modeled tree hazard ≥0.05/year,
scrub takes 44.1% and 41.8% of the weighted area. Grass takes 19.1% and
19.8%. At water depths of 14 to 42 cm below the ground, grass averages
49.6% and 49.9%. The neighboring saturated or better-drained sites dilute
this narrow niche. The single majority cell for 281115 at 60 m has no
interior and peaks at 51.11% cover. The largest 20 m patch on either island
is 0.0040 km².

### Sensitivity

Entries are grass-equivalent km² and largest majority patch km² at 60 m.
Each row changes just the indicated assumption relative to E1. These sensitivities
do not establish confidence limits.

| Treatment | 281115 equivalent | 281115 patch | 321492 equivalent | 321492 patch |
|---|---:|---:|---:|---:|
| Reference | 7.9715 | 0.0036 | 4.6353 | 0 |
| No scrub damage | 7.9138 | 0.0036 | 4.5878 | 0 |
| Damage onset −10% | 9.5800 | 0.0072 | 6.0855 | 0.0144 |
| Damage onset +10% | 7.2209 | 0 | 3.8949 | 0 |
| Quarter injury | 7.3872 | 0 | 4.0500 | 0 |
| South West Cape | 8.5254 | 0.0036 | 5.2132 | 0.0144 |
| Half adjustment length | 7.5493 | 0.0036 | 4.2003 | 0 |
| Double adjustment length | 8.2948 | 0.0036 | 4.9747 | 0 |
| Reversed wind | 7.6578 | 0.0036 | 4.7955 | 0 |
| Single ray per sector | 7.9635 | 0.0036 | 4.6258 | 0 |
| 120 m exposure | 7.9848 | 0.0036 | 4.6606 | 0 |
| Seven rays per sector | 7.9714 | 0.0036 | 4.6352 | 0 |

**Visual inspection.** The deterministic 4.02 km windows with the most
gentle land have abundant sharply alternating wet and dry cells, including
fan-like streaks flanking smoother channel corridors. This effect survives
storm damage. Both storm maps have an intense coast-following rim, a broad
dark interior and some narrow directional shadows. West-facing headlands
differ from lee sites. The strong relation to shoreline distance and weak
interior hazard need an independent wind check. Observed scrub and tussock
transitions in [Campbell Island photographs](https://doi.org/10.3390/f10110998)
span coherent stands. These results provide no such broad lowland grass
transition. That cooler analogue cannot establish a required area.

The full E1 sweep took 297 and 320 elapsed seconds under shared CPU load,
including state loading, compilation, sensitivities and compressed map
fields. The combined process peaked at 874,000 KiB resident memory. This is
an offline measurement and excludes island generation and PNG plotting.

## E2 · A shared water table changes the spatial pattern

### Numerical checks

The first 1-D synthetic test exposed a fixture error. It supplied
4.6875 m³/year on eight intervals because the recharge in the terminal
half-cell was missing. The analytical test expected 5.0 m³/year. Adding
that boundary's local recharge directly at the prescribed-head outlet
restored the analytical source. The numerical solver and the 5.0 m³/year
criterion did not change. All six original groundwater controls subsequently passed.

| Continuous benchmark | Coarse | Intermediate | Fine |
|---|---:|---:|---:|
| 1-D maximum head error in mm at 8, 16, 32 intervals | 8.08 | 4.12 | 2.08 |
| Triangular mesh, eastward, maximum error in mm at 6, 12, 24 intervals | 12.20 | 6.29 | 3.33 |
| Triangular mesh, northward, maximum error in mm at 6, 12, 24 intervals | 12.56 | 6.29 | 3.25 |

The 2-D runs use jittered interior vertices with the same 0.02 cotangent
weight floor as G13. Reducing that floor to 1e−12 gave maximum errors of
2.87 and 2.86 mm on the fine meshes. The slight bias justifies checking
the geometry on actual remeshed islands. This prescribed smooth profile
cannot stand in for a second native resolution on the actual islands.

Across all six native hydraulic solves, absolute residual divided by supply
stayed below 4.30e−10 and the largest local normalized residual below 1e−9.
The original depth was independently reconstructed to within 3.49e−12 m.
The two central solves took 87 and 67 seconds under contention. The 321492
case at double transmissivity used 4,855 of 5,000 sweeps. The solver rejects
insufficient closure even at the iteration limit.

### Groundwater partition

The annual slow input comes from the G13 cumulative discharge less cumulative
quick discharge, differenced over its original drainage graph. The ledger
counts terminal returns once. Internal edge traffic moves the same water
many times. None of these amounts is additional river supply.

| Seed | Annual slow input, million m³ | Seepage on land | Sea | Pond or ice | Channel |
|---|---:|---:|---:|---:|---:|
| 281115 | 118.933 | 80.14% | 4.17% | 2.52% | 13.17% |
| 321492 | 77.823 | 76.12% | 7.32% | 3.30% | 13.26% |

The high proportion escaping as land seepage deserves scrutiny. This is
a steady wet-climate potential with no local return flow reinfiltration,
seasonal variation or iteration with the routed stream boundary locations.


### Effect on grass cover

**The principal spatial effect came from allowing hydraulic exchange.**
The registered central E2 case retains the G13 plant equations and all
transmissivity coefficients. It includes no additional wind mortality.
The lowland mask covers the same area throughout. Entries are km² across
the full 23.04 km square. Equivalent area integrates fractional cover.
Majority area counts eligible cells with at least 50% grass. Largest
patches use eight neighbours, except in the last column.

| Seed | Treatment | Equivalent at 60 m | Total majority at 60 m | Largest at 20 m | Largest at 60 m | Four-way largest at 60 m |
|---|---|---:|---:|---:|---:|---:|
| 281115 | G13 | 6.7627 | 0 | 0.0040 | 0 | 0 |
| 281115 | **E2** | 10.9736 | 1.1448 | 0.2928 | 0.2340 | 0.2340 |
| 281115 | E2 + wind | 12.0868 | 1.3284 | 0.2964 | 0.2340 | 0.2340 |
| 281115 | Half transmissivity | 11.4982 | 2.7144 | 0.1756 | 0.0504 | 0.0468 |
| 281115 | Half + wind | 12.1929 | 2.9232 | 0.1928 | 0.0504 | 0.0504 |
| 281115 | Double transmissivity | 6.1344 | 0.1080 | 0.0376 | 0.0216 | 0.0180 |
| 281115 | Double + wind | 7.5894 | 0.1548 | 0.0468 | 0.0252 | 0.0216 |
| 321492 | G13 | 3.5002 | 0 | 0.0024 | 0 | 0 |
| 321492 | **E2** | 5.6676 | 0.4572 | 0.2144 | 0.0720 | 0.0540 |
| 321492 | E2 + wind | 6.7158 | 0.6012 | 0.2200 | 0.0756 | 0.0612 |
| 321492 | Half transmissivity | 6.3974 | 1.3680 | 0.1304 | 0.1080 | 0.0900 |
| 321492 | Half + wind | 7.0159 | 1.6128 | 0.1444 | 0.1152 | 0.1116 |
| 321492 | Double transmissivity | 3.4005 | 0.0900 | 0.0296 | 0.0108 | 0.0108 |
| 321492 | Double + wind | 4.7723 | 0.1692 | 0.0344 | 0.0180 | 0.0180 |

On 281115, the share of adjacent mesh contacts with water-table depth
jumps greater than 28 cm falls from 61.64% to 17.67%. The corresponding
change on 321492 is 65.41% to 21.43%. A neighbour of a native majority-grass site is
also majority grass in 39.83% and 37.59% of weighted contacts, up from
14.01% and 12.66%. Each contributing native site is weighted by its measured lowland
area, divided equally among adjacent contributing sites. The 14–42 cm
depth band occupies 26.04% and 22.92% of the gentle lowlands under E2,
up from 14.38% and 12.40%. These are diagnostic bins. No depth band is
painted onto the map.

The central cases retain 36.70% and 40.46% forest, 18.05% and 17.14% shrub,
22.88% and 20.78% wetland, 19.12% and 17.22% grass, with the remainder
bare. At half transmissivity, wetlands expand to 47.76% and 41.61%.
On 281115 total majority area more than doubles at that setting while
the largest 60 m patch shrinks by 78%. At double transmissivity, forest
covers roughly 60% on both islands and grass equivalent is below G13.
The parameter sensitivity prevents a robust prediction of meadow area.

### Scale and robustness

Each row below compares nine aggregation origins around the central
E2 case. Ranges refer to km² with a common one-block margin. The core is
the largest four-way patch after removing cells with any non-majority
or ineligible neighbour, including diagonals.

| Seed | Eight-way largest | Four-way largest | Four-way core | Largest at 60% grass |
|---|---:|---:|---:|---:|
| 281115 | 0.2268–0.2412 | 0.2016–0.2376 | 0.0180–0.0360 | 0 |
| 321492 | 0.0684–0.1728 | 0.0540–0.0792 | 0 | 0 |

G13 has at most one majority cell on 281115 under any offset and none
on 321492. The central E2 peak is only 57.42% and 57.54%. Adding the
central E1 wind term still produces zero cells at 60% across all offsets.
The broader 281115 feature survives cardinal adjacency. The 321492
result is sensitive to diagonal contacts and has no surviving core.
The original grid remains the basis for the table above.

### Visual inspection of the strongest openings

![Seed 281115, 60 m comparison and connected components](281115-aquifer.jpg)

At 281115 the centre with greatest clearance is 1.89 km east and 7.23 km
south of the origin. The 20 m map shows a curved band of mixed herbs
between shallower and deeper water tables. The 60 m aggregate retains
the thicker end. The centre is 170 m from the nearest outside cell centre.
Of 128 majority patches in the full window, the largest accounts for 20.4%
of total majority area.

![Seed 321492, 60 m comparison and connected components](321492-aquifer.jpg)

At 321492, 4.11 km east and 2.25 km south, the opening skirts wetter
hollows in thin looping strips. The 20 m view exposes narrow connections
between lobes. Several are lost at 60 m. The largest of 52 patches accounts
for 15.7% of majority area. Maximum centre clearance is only 85 m. In both
examples the herb boundary still tracks a narrow range of depth very closely.
These plots are model-derived cover diagnostics, with no survey evidence for
actual species composition.

### Where the water came from

The independent annual replay matched the recovered slow supply within
2.87×10⁻⁸ and 6.86×10⁻⁹ m³/year per mesh site. Repeating the central
hydraulic solve from in-memory fields exactly reproduced the 60 m patch
statistics. Counting mobile nodes centred within each largest opening
gave 691 nodes occupying 0.23622 km² and 213 occupying 0.07276 km². No
fixed drains were in these particular footprints. All rates below are
m³/year, rounded after accounting.

| Seed | Local slow source | Gross inflow | Gross outflow | Seepage there | Unique upstream contribution | Unique total |
|---|---:|---:|---:|---:|---:|---:|
| 281115 | 185,100 | 36,876 | 221,976 | 0 | 18,480 | 203,580 |
| 321492 | 57,232 | 59,849 | 117,081 | 0 | 33,063 | 90,295 |

Gross outflow balances local source plus gross inflow to within
0.00011 m³/year. Water that leaves the patch and returns increases
both gross fluxes. The first-hit calculation counts each source only
once. About 9.1% and 36.6% of unique supply originates off the patch.
Both openings lie above groundwater moving through the patch. The
diagnosis labels no surface seepage there.

| Seed | Weighted atmospheric input | Evapotranspiration | Quick runoff | Storage change | Slow supply |
|---|---:|---:|---:|---:|---:|
| 281115 | 605,193.11 | 142,245.29 | 259,402.33 | −34.85 | 203,580.34 |
| 321492 | 271,931.88 | 62,008.59 | 119,628.67 | −0.32 | 90,294.93 |

Storage declines slightly in this annual replay. Source weights describe
the amount of slow supply reaching the opening. Applying them to all
budget terms provides an accounting identity. Quick runoff and evaporation
do not flow through the modeled aquifer.

### Decision

E2 strengthens the case for investigating subsurface exchange before
changing plant coefficients. There is still no demonstration of expansive,
accessible lowland grass, realistic geographic frequency, annual persistence
or independent out-of-sample performance. The inherited grass potential
includes non-grass herbs. These experiments establish no pass for item
166, A03 or A04. The original G13 release remains unchanged.

The E2 sweep took 375 and 272 seconds per island under contention, peaking
at 873,160 KiB. This includes three hydraulic solves per island, repeated
wind forcing, paired cover measurements and saved fields. There is no
end-to-end timing of terrain generation with this aquifer.

All 18 isolated controls passed in the combined test run. These include
four in-memory checks covering immutable inputs, storage release, exclusion
of duplicated inflow and invalid calls. The [38-row comparison](development.csv)
captures both development states and all registered variants to six
decimal places. This summary was regenerated from the original run files.
Only the central aquifer result was independently recalculated for the
source analysis.
