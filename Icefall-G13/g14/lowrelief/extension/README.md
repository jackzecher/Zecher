# More gentle acreage, less room inside it

**L1d · 1 January 2027.** Three simulation changes together restored the gentle area lost on 281115 when the false lake rule was removed. But the lowland as a whole expanded. The proportion of that lowland below 8° actually **fell**, and broad gentle interiors shrank from 30.57 to 22.29 km². On 321492 the gentle area and broad interiors both fell. Reducing soil production to a fifth of the model rate did not restore the width of the plains on either island.

This is a comparison of two development histories on the review team's host. It cannot set a natural frequency, identify the missing erosion mechanism or select a soil rate. [The observation plan](../TRIPLE.md) precedes these comparisons. We already knew the unscaled aggregate results and the [prior matches](../README.md). The accounting at the end is exploratory.

## What happened to the plains?

[All areas](area.csv) in km² on the 60 m grid. This first table excludes a pond flag at the centre and uses strict 0–200 m bounds. Gentle means below 8°. A broad interior centre has more than 240 m clearance to every disqualifying centre. A large connected component can include narrow corridors which contribute no broad interior.

| History | Gentle 281115 | Broad 281115 | Gentle 321492 | Broad 321492 |
|---|---:|---:|---:|---:|
| Standard | 57.78 | 30.57 | 34.61 | 11.88 |
| Standard, alternate rounding | 57.64 | 28.80 | 35.23 | 12.40 |
| Water required at routing | 48.32 | 17.02 | 28.79 | 6.62 |
| Three changes, rate ×1 | 64.14 | 22.29 | 29.87 | 5.83 |
| Rate ×0.5 | 59.84 | 24.33 | 30.82 | 6.52 |
| Rate ×0.2 | 43.83 | 11.06 | 28.11 | 5.49 |
| Rate ×1, half time steps | 57.62 | 18.72 | 28.72 | 5.99 |
| Rate ×1, alternate rounding | 66.39 | 26.28 | 29.66 | 6.50 |

* On 281115 the area of low ground grows from 93.77 to 113.51 km² between standard and all three at ×1. The largest gentle patch grows from 48.99 to 54.97 km² even as broad interiors contract. At ×1 the default 865-step and 1,730-step histories differ by 6.52 km² of gentle ground (10.2% of the former). Comparing with the midpoint of the two 865-step builds gives 11.7%. The rounding change alone adds 3.99 km² of broad interior, larger than the 2.04 km² difference between ×1 and ×0.5.
* On 321492 the ×0.5 run has slightly more gentle area than ×1. Its largest gentle patch shrinks from 22.91 to 15.49 km². At ×0.2 it is just 10.52 km². Similar total areas can leave very different landscapes.
* The independent inclusive 2–200 m convention, with no pond exclusion, also gives less broad interior for every three-change run than standard. Low slope alone supplies no evidence of grassland, fertility or dryness.

## Where the prediction failed

The [whole-island study](https://github.com/jackzecher/Zecher/blob/33066de13ab1fc6eedf922b51d23ca40ed60fc23/Icefall-G13/g14/review/DRY_SLOPES.md) reports steeper islands overall at lower production. Our prediction was that reducing the rate from ×1 to ×0.2 would also increase the share at or above 20° and decrease the share below 8° within each matched lowland. **That prediction failed.**

![Slope differences against each matched reference in two simulations at soil production multipliers one, one half and one fifth](curves.png)

* On 281115 the steep share rises in all seven comparisons, but the gentle share rises slightly in the Stewart and Mull matches. At ×0.5 the gentle share is higher than either endpoint in every match.
* On 321492 both predictions reverse against Stewart, Auckland, Great Barrier, Arran, Mull and Skye. Flinders has the predicted directions at minimum one, but only 8% overlap. Requiring 50 centres per setting reverses even its gentle result. The steep share peaks at ×0.5 in all seven matches at minimum one.
* Changing step length on 281115 raises the steep share by 3.7–4.5 percentage points across these settings. This is comparable to the effect of reducing the rate to ×0.2 in several settings. The two lower rates have neither a rounding repeat nor a shorter-step trial. The unscaled controls cannot establish their convergence. Step changes in this engine can change stochastic histories as well as integration accuracy.

Every column compares a separate distribution over terrain settings. At each seed we align the analogue and **all eight model histories** by elevation and surrounding fractions above 200 m and below 2 m. We use inclusive 2–200 m, no water flag, and the minimum mass shared across the nine fields in each setting. Thus the comparison populations differ from [L1c](../ISLANDS.md). Even the standard and water rows must be recomputed. We cannot compare the percentages above to the seven islands' overall slope distributions.

## Two examples fixed in advance

The [slope profiles](slopes.csv) include all seven grade classes. Gap is total variation, half the sum of absolute differences of those fractions, reported here in points. The paired gap columns show the pooled value and the average of separate setting gaps. [Plane RMS](plane.csv) measures departure from a plane across 300 m squares around 4–12° centres, in metres. It also matches centre slope class and uses a different sample. Every arm and reference is retained at both minimum counts.

| Matched field or history | Below 8° | At least 20° | Pooled gap | Within settings | Plane RMS |
|---|---:|---:|---:|---:|---:|
| Mull · 281115 | 49.6% | 10.1% | | | 3.90 |
| Standard | 54.8% | 13.9% | 13.1 | 27.6 | 3.22 |
| Water required | 45.6% | 30.4% | 24.1 | 34.1 | 5.95 |
| Three changes ×1 | 44.0% | 26.3% | 16.3 | 30.0 | 5.02 |
| ×0.5 | 48.0% | 29.6% | 24.1 | 35.0 | 5.05 |
| ×0.2 | 44.4% | 30.3% | 23.2 | 33.6 | 6.51 |
| Stewart · 321492 | 29.6% | 15.3% | | | 6.02 |
| Standard | 39.9% | 18.5% | 13.5 | 31.9 | 3.62 |
| Water required | 30.3% | 39.8% | 28.0 | 40.2 | 7.97 |
| Three changes ×1 | 29.7% | 43.0% | 30.3 | 43.6 | 6.83 |
| ×0.5 | 31.8% | 45.0% | 34.5 | 46.0 | 7.18 |
| ×0.2 | 32.1% | 40.9% | 31.4 | 39.6 | 8.01 |

At Stewart the ×1 gentle fraction nearly matches, yet the steep share is almost triple the observation. Both grade gaps exceed those of the water-only change. Plane RMS is closer, although the sign of the residual difference switches under the 50-centre minimum (5.40 versus 5.80 m). Original overlap is 48.6% at Mull and 30.1% at Stewart for slopes, versus 25.2% and 16.3% for the plane analysis. At minimum 50 the latter drops to 16.6% and 8.4%. The observed terrain includes vegetation and edited water. All seven islands have lower measured summits than our local G13 pair. Neither grade nor plane differences isolate a specific process.

## How the population changes the answer

This [additional breakdown](ACCOUNTING.md) uses each pair of histories alone. It retains all low ground under the inclusive convention, including the small edge remainder. It requires no choice of reference island. The [exact identities](accounting.csv) use the same slope bins and present-day surroundings. They describe differences between distributions and cannot track an individual slope or attribute causes.

* On 281115, standard to three changes at ×1, gentle ground grows from 56.94 to 63.17 km², while the gentle share drops from 61.36% to 56.21%. Of the net +6.24 km², the larger lowland contributes +11.52, changed gentle share within the shared mass contributes −8.72, and the remaining difference in terrain composition contributes +3.44.
* On 321492, ×1 to ×0.2, the steep share rises from 27.68% to 30.13%, even though the steep area falls by 0.072 km². Low ground shrinks by 5.65 km². Within shared settings the contribution is −0.29 percentage points. The remaining composition contributes +2.74. Matching by elevation alone yields a positive within-setting contribution of +2.68. Including the surroundings changes the sign. Because the model changes those surroundings, neither comparison can replace the unweighted totals.

## Evidence and reproduction

The [review team's provenance](https://github.com/jackzecher/Zecher/blob/33066de13ab1fc6eedf922b51d23ca40ed60fc23/Icefall-G13/g14/review/evidence/L1d/README.md) identifies the three changes as splitting coastal steps, allowing soil formation during transport and restricting lake transport at routing. The last retains the prior behaviour beneath ice. These are separate stock-rock histories. The [original L1 standard](https://github.com/jackzecher/Zecher/blob/f57cb0cb1edb97ea8281fe5e6a3af617e5f69612/Icefall-G13/g14/review/evidence/L1/README.md) uses the default build on 281115 and AVX2 on 321492. The review's whole-island table uses a median across builds for its stock column. This comparison uses one specified standard plus its separate rounding control.

[Input hashes](records.csv) · [Ten archived records](trials.json.gz) · [Roles and surface digests](roles.csv) · [Differences against ×1](contrasts.csv) · [Original observations and reference limits](../README.md)

All ten input files matched their GitHub blob IDs. The observer and projection digests, reported step counts and published stage-hash prefixes agree. The six quoted dry areas reproduce to one decimal. An independent arithmetic implementation recomputes all 504 matched grade and plane rows from the returned aggregates using rational weights, including the two minimum settings. It checks sample counts, overlap, all bins, both discrepancies and residual means at the output precision. The review-host meshes and code execution were outside this verification. Compilers and other host effects may contribute.

From Icefall-G13, using the [L1 environment and files](../README.md). The replay needs a fresh directory. Omit the figure switch for the numerical comparison alone. No model is generated.

    python -B g14/lowrelief/extension/test_contrast.py
    python -B g14/lowrelief/extension/replay_trial.py runs/three-repair-check --figure

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
