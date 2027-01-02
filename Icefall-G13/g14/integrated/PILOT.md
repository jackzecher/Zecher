# How often does the same physics produce these features on new islands?

## Prospective population pilot P1

Freeze **I5** as it exists in [cffacbf](https://github.com/jackzecher/Zecher/tree/cffacbfdf8b284a805c4ccafae7c103de1abeaff/Icefall-G13/g14/integrated). This is the first complete protocol with the corrected [rock contact](CONTACT.md). Its continuous basement remains simpler than the separate [sheet experiment](SHEETS.md). Choose this version before any sheet history is finished. Leave every generator parameter and the original tests alone. Retain every trial. No evaluation result may be used to develop the simulator. Only 281115 and 321492 are development seeds. Neither enters this estimate. Neither of the two reserved 12-island regression series is opened.

**Population.** One independently drawn physical realization under the default I5 geology, changing climate history and sea level, fixed climate multiplier 1, 11 million years and all 865 steps. Horizontal coordinates are metres on the original domain. The unit is one attempted world. Answer for this narrowly specified generator setting, without averaging over unknown climate prevalence. Six trials fit a serial run and allow this analysis to find common outcomes. Six cannot establish a realistic rate, especially for rare events. Separate neighboring cells, channels and repeated years never increase the sample size.

Draw once by the first six integers of `numpy.random.Generator(numpy.random.PCG64([20270102,5,1])).integers(1000000,1000000000,6)`. The three inputs denote UTC date, version and pilot number. The range excludes all reserved and development draws. Run in this order, with no screening, early success stop, reroll, feedback or replacement.

| Order | Seed |
|---:|---:|
| 1 | 67522974 |
| 2 | 987628098 |
| 3 | 479094126 |
| 4 | 443250569 |
| 5 | 926909753 |
| 6 | 339434402 |

Save the step record and file identities at each survey. The authoritative archive is the final mesh. Storage may be compressed and intermediate state arrays may be transient. Resolve missing evidence by replaying the same immutable data if time allows. If the owner's deadline, a numerical failure, clipping, storage or a missing observation prevents interpretation, keep that trial in the roster as unknown for affected outcomes and record why. A physical absence is a zero when observable. Test the observer on development data. Never modify the terrain because a measurement fails.

## Measurements specified before generation

Use the original [summit](PROMINENCE.md), [paired raster](PAIRING.md), [valley](VALLEYS.md) and [habitat](i2/README.md) observers. Lock two primary comparisons and eight secondary questions. Detailed measurements accompany the binary summaries. Proposed size cutoffs define observations for this pilot only. Full inventory evidence rules still apply.

| Item | Presence on a draw | Setting conditioning the same presence |
|---|---|---|
| 4, primary | At least two ≥150 m prominence peaks at least 50 m apart in elevation on the largest nonmarine piece by native area | Its highest terrain reaches 150 m |
| 167, primary proxy | Both original mixed tests, a connected gentle area ≥1 km² and a steep patch ≥3 cells on the 60 m grid | A qualifying steep patch |
| 5, proxy | Gentle patch meets the same lowland test | Any gentle cell |
| 19, proxy | Steep patch meets the same steep test | Any steep cell |
| 10 | At least two terminal terrestrial catchments of ≥1 km², as measured at the last land vertices | At least one such catchment |
| 11 | Length per area greater in the wetter than drier precipitation quarter at 8 L/s annual mobile supply | Both quarters measurable with some mapped length between them |
| 16 | At least one eligible major col with two paths descending 50 m to separate ≥8 L/s streams before interruption | An exposed two-arm major col with exposed ring |
| 25, proxy | Exposed deep failure area on the last step and separately earlier in the last 2,000 years, both positive | Either age present on exposed land |
| 166, proxy | At least one hectare in a connected lowland patch with ≥50% modeled grass at 60 m | At least one hectare of habitat-survey lowland |
| 166 + 167, joint proxy | Hectare grass result and original mixed result on the same map | Original mixed result present |

Where the setting is absent, count a known impossible event as absent for the whole map and omit it from the conditional denominator. For measured direction in row 11, no length in either sector is a non-occurrence, missing sector data are unknown. Keep the two different raster conventions for gentle ground separate. Report largest patches, the grass measurement also at 20 m, summit spans and counts, 60 m versus native summits, all five regional screens, drainage areas, junction exposure, paired col counts, and occurrence of a 1 km² gentle patch on a 1,000–2,000 m high largest piece using 60 m peaks. Show the same question restricted to largest-piece areas of 75–250 km². The last two comparisons are descriptive context for an external review. If any nonmarine land crosses the 60 m survey boundary, label the corresponding whole-island raster conclusions unresolved and retain the window values. Use the converged annual mobile solution at multiplier one and central wind scenario. Failure of a separate transmissivity sensitivity must be retained without discarding a finished baseline. No substantial waterfall, grassland continuity through time, actual cliff, delta or frequency of those phenomena follows from these proxies.

## Uncertainty and interpretation

Display the observations as counts and proportions with two-sided exact binomial 95% limits per question, treating simulator draws as independent. Also provide simultaneous conservative limits using Bonferroni across all 30 proportions (ten overall, ten setting, ten conditional). For unknowns give all-trial minimum and maximum proportions and the envelope of intervals over logically possible completions. A conditional denominator of zero is unavailable. Report abundance within each individual map and keep local denominators distinct. Include failures and results that disagree with the development pair. No inferential claims for secondary subdivisions.

These are generator estimates. No equivalence margin is justified or frozen. The Scottish roster is lower and the larger real-island review lacks full matching. No demonstration of G05 or G06, change to the original rules, acceptance of annual supply as perennial supply, or inference of a frequency from the development pair. The [full assessment](../../SPEC.md#population-tests) still requires appropriate reference coverage, validated detection, power, approved margins and intervals for differences.
