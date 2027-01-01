# The same gentle fraction can hide very different plains

**L1e · 1 January 2027.** Around gentle points, are there many small interruptions or a broad uninterrupted surface? The answer changes with the island and the comparison population. This [exploratory follow-up](PLAN.md) uses native 60 m gridded surfaces from the G13 and F1 histories and the four B1 windows only. The review summaries lack the grids required here. Those histories' matched widths remain unknown.

The [whole-frame counts](../evidence/area.csv) put Haast first. On 281115 the ordering reverses after matching the centre slope bin, elevation and surrounding terrain. A gentle centre is more likely to have an unbroken 240 m radius in the models than in those parts of Haast. This contradicts the prediction. The fraction of individual gentle cells in the disk is much closer. The simulated plains at these locations contain fewer internal grade breaks.

| 281115 matched to Haast | Complete disk | Crosses elevation limit | Interrupted only by slope | Mean gentle coverage |
|---|---:|---:|---:|---:|
| Haast | 46.7% | 12.4% | 40.9% | 89.4% |
| G13 | 70.3% | 14.6% | 15.2% | 92.9% |
| F1 | 71.4% | 15.7% | 13.0% | 92.6% |

The first three categories partition all centres aside from rounding. A disk includes 49 sampled centres. Any height outside 2–200 m puts the disk in the second category, even with simultaneous slope interruptions. If all heights qualify, any slope at or above 8° puts it in the third. The final column averages the fraction of all 49 cells meeting both tests.

## All matched settings

Intact disks as a percentage of gentle centres. Use [L1 parent settings](../PLAN.md) plus the centre's slope bin. All results below use one common weight vector across the model pair and that field, minimum one centre per setting. The shared mass is the sum of minimum setting shares before normalisation. Small values indicate that the answers apply to a thin overlap.

| Seed | Field | Shared | Field intact | G13 intact | F1 intact |
|---|---|---:|---:|---:|---:|
| 281115 | Haast | 25.6% | 46.7% | 70.3% | 71.4% |
| | Milford | 5.8% | 1.8% | 24.7% | 22.5% |
| | Doubtful | 6.7% | 0.0% | 7.3% | 4.6% |
| 321492 | Haast | 5.4% | 26.8% | 28.9% | 23.7% |
| | Milford | 8.0% | <0.01% | 29.4% | 24.7% |
| | Doubtful | 10.6% | 0.0% | 17.3% | 20.9% |

Clinton contributes no lowland centres. At 321492 versus Haast the G13 and F1 estimates straddle the observation. Requiring 50 centres per setting leaves only five settings and both models fall below the observation (21.9% and 14.5% against 27.2%). For the rugged windows this sensitivity leaves at most two settings, and none for 321492 against Doubtful. Even at minimum one, the probability of leaving the elevation band within a disk differs sharply. Local relief and exposure to the coast remain poorly matched. No prevalence estimate for natural islands follows.

On the stronger 281115–Haast comparison the excess persists with the 50-centre requirement, at 120 and 360 m independently, and when restricted to rolling ground between 4 and 8° at the centre. The latter gives 44.3% and 47.7% against 23.3%. These are correlated observations of one region.

## What a vertical mismatch could explain

Hold measured heights' eligibility and the chosen centres fixed. If the additive reference error within a disk and its gradient neighbours spans at most 4 m, the 281115–Haast intact rate lies within **18.7–65.9%**, below both model estimates even at the upper end. This is a conditional calculation. The surface model includes vegetation and edited water. Real shifts could exceed that range or change the chosen comparison population. See the [measurement caveats](../UNCERTAINTY.md).

The linked-difference check in [the plan](PLAN.md) limits how often independently plausible gradient errors can be reconciled across a patch. Its extra constraint barely matters here. It reduces the upper end above from 65.92% to 65.90%. Even the largest further reduction under 4 m across every radius, centre band and minimum is below 0.17 percentage points. An upper bound need not be attainable. A smooth elevation model can erase narrow drainage lines, and one threshold crossing can remove many overlapping disks. No treatment of the lake, soil or cliff processes follows from this diagnostic.

## Reproduce

[All rows](breadth.csv) use fractions. The min, max and chain columns respectively give the sufficient lower bound, independent upper bound and path-constrained upper bound, indexed by the assumed vertical range in metres. A blank value has no support or no applicable perturbation. [Per-setting aggregates](disks.json.gz) store counts in the order of STAT in [width.py](width.py). The fourth sum counts centres over all disks, divided by disk size before aggregation.

From Icefall-G13, use the [same environment](../README.md). The first replay uses the aggregates. The second requires the original [fabric inputs](../../fabric/README.md). Both check all centre counts against L1 and the original 240 m unweighted interiors for the four simulated surfaces. Supply new output directories.

    python -B g14/lowrelief/breadth/test_width.py
    python -B g14/lowrelief/breadth/width.py runs/breadth-replay
    python -B g14/lowrelief/breadth/width.py runs/breadth-raw --fabric runs/g14-fabric
    cmp runs/breadth-raw/breadth.csv g14/lowrelief/breadth/breadth.csv

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
