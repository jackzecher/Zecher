# Island Skeleton · Evidence by requirement

1 January 2027 · Development observations for [G13](../../RESULTS.md) and the [F1 paired histories](../fabric/README.md) · [Frozen requirements](../../SPEC.md) · [Earlier checklist](../../../docs/Icefall-G13-Checklist.md)

**No new acceptance decision.** The original G13 results preserve failed checks for contact (M05), presentation (M10), convergence (G03) and blind realism (G07). Several different trials studied each problem. Their best outcomes cannot be combined as if they had occurred on one integrated island.

## How to read the records

| File | Use |
|---|---|
| [inventory.json](inventory.json) | Ordered original rows. IDs are strings, 1–168 and A01–A16. The eight scales are 158–165. Each record gives the SPEC line, group, name, criterion, additional measurement text where supplied, original checklist line, expectation, exact G13 class, note and source pointer. |
| [evidence.json](evidence.json) | Join to inventory by ID. Each G14 entry includes the type of evidence, what was observed, what it cannot establish and links. |
| [gates.json](gates.json) | The same note fields alongside general requirements. M01–M11 and G01–G07 use the original identifiers and keep G13 results verbatim. Other handles group the brief, thresholds, sampling rules, original tests and record requirements for lookup. They carry no new authority. |
| [manifest.json](manifest.json) | SHA-256 digests of frozen source text, supplement data and cited excerpts. Paths start at the repository root. Link to the same commit as the supplement to keep line locations meaningful. |

**Read expectation as historical context.** It may be a provisional count, setting or description. The frozen [population rules](../../SPEC.md#L118-L141) supersede planning numbers. The 176 geographic rows require separate evidence for capability and for frequency in the relevant environments. No row here estimates an island probability. An unanswered question, an unavailable observation and a measured zero have different meanings. A sample of tributaries on one island cannot be counted as a sample of independent islands.

[Landscape intent](../../SPEC.md#L25-L33) asks how often usable lowlands, deltas, cliff faces and sustained falls coexist. This requires retaining the islands lacking suitable terrain and reporting eligibility alongside conditional observations. The [sampling examples](../../SPEC.md#L143-L158) describe the chance of detecting an event under assumed odds. They cannot supply its odds. Where a [required definition](../../SPEC.md#L109-L116) is still open, the associated decision remains unverified.

| Kind | Meaning |
|---|---|
| measurement | A directly relevant quantity or check was recorded on the stated support. This includes zero detections and failures. |
| proxy | A measured indicator has other explanations or the site, instrument or scale differs from the question. |
| experiment | A mechanism was probed separately, often on fixed terrain or with deliberately changed assumptions. |
| inspection | A specified view, sequence or map was examined. This can still leave causation, geometry and blind realism open. |
| none | No new direct evidence was identified here. The finding and references are empty. The limitation names the missing observation. No absence in nature or in the simulator is inferred. |

These are editorial descriptions. Where evidence types overlap, read the finding and limitation together. The tags have no rank. Summing them would reward repeated observations of the same terrain. An original G13 “Measured” label remains exactly as supplied even if the particular G14 work did not remeasure it.

Pairs are **G13 → F1, seed 281115 first and 321492 second** unless named otherwise. F1 changed the fracture-length exponent convention and used a revised build. A matched starting state and clock do not establish build equivalence. The separate 281115 baseline build check stopped at stage five in the [F1 report](../fabric/README.md#L37). The histories can diverge spatially. Two counts may concern different sites. Studies of annual flow, transient storage, local hydraulics and succession operate on different clocks and supports. The original wet tests and unseen-island evaluation remain separate.

## Where comparisons can mislead

* **Ground and grass.** R16 uses the [mixed mask](../../validation/measure.py#L278-L287) on 60 m terrain. Row 5 uses a [maturity mask](../../validation/maturity.py#L138-L150) with different averaging of water and sea flags. R17 includes standing water in a mainland comparison. These questions give different areas. In the 60 m maturity screen only F1 281115 has even one grass-majority cell. At 20 m the largest such patch in either F1 run is 0.0100 km². Results for independent vegetation studies remain separate.
* **Rock and water.** G13 and F1 have 1 → 21 and 5 → 13 ordinary edges dropping ≥30 m with annual discharge ≥30 L/s. A terrain edge is an inclined segment. These counts cannot establish a single free jet. See 65, 77, L02 and R04. The [pond transfer audit](../transport/POND_RESULTS.md) also shows why wet connectivity and a closed volume account can coexist with transfers across a dry gap.
* **Shore.** The 80 m shoreline comparison tests a former sea surface 6,800 years earlier against present exposure. It cannot identify which material raised the land. The [delivery diversion](../coast/README.md) supplies a separate G13 test of sediment dependence. No corresponding causal attribution follows for F1.
* **Scale.** A 5 cm cell in a numerical experiment is different from measured 5 cm geology. An ordinary approach can reveal the same unrefined faces from several angles. All eight review scales are retained including the unobserved centimetre view.

## Which clock was measured

TIME keeps the released formation logs, the shared-host F1 elapsed times and the [independent runtime records](runtime.csv) separate. The [review at 0627d61](https://github.com/jackzecher/Zecher/blob/0627d61dd8ce57a48f49b52c60db9be1c8cea167/Icefall-G13/g14/review/RUNTIME.md) timed two fresh unpacked copies of [393973e](https://github.com/jackzecher/Zecher/tree/393973e00eca1353294f0c0f7d5766be7e936ee8/Icefall-G13) using the v4 engine, an original engine build for export and the G13 controls viewer. One run per seed used a pinned core on a quiet 2.10 GHz Xeon with software graphics. The total includes builds, generation, export, checks and one browser opening. Unpacking, dependencies and browser installation were already done. The final states differ from the released ones. These runs cannot isolate a speedup, establish F1 delivery time or certify playability.

The CSV carries archive links and SHA-256 digests of the unmodified JSON responses. To also verify the independent transcription, supply the directory containing those two JSON files at that exact commit as an argument to `transcription.py`. All checks are local.

## Descriptive valley survey

The [original B1 method](../../validation/reference/benchmark/README.md) and [code](../../validation/reference/benchmark/evaluate.py#L96-L175) already produced both cross-section and tributary measurements in [the fabric observer](../fabric/score.py#L93-L100). The supplement transcribes these stored tables for both development pairs. No new site selection or score was introduced.

* [profiles.csv](profiles.csv) preserves P10, median and P90 in metres with sample counts. B1 evaluates the 384 × 384 surface at 60 m after averaging 20 m observations. It includes modeled pond surfaces where selected and clamps negative heights to zero. Its D8 paths follow the raster independently of water supply. The comparison terrain is a surface model including vegetation and infrastructure. The real windows share a mainland region and their boundaries truncate catchments.
* At raw reaches draining 1–5 km² the two endpoint rises are sampled 720 m from the centre normal to a chord through the reach. The chord requires three downstream cells and 180 m upstream. The two endpoint rises are averaged within each section before computing the median. The mean of within-side maxima is a different column. Selected high shoulders in the [relief analysis](../relief/README.md#L19-L32) are a different subset.
* [junctions.csv](junctions.csv) retains all model joins with zero-based north-first row and column. At an unequal junction each of the largest two incoming branches drains ≥0.18 km², the smaller ≤60% of the larger. Follow each for 300 m upstream and subtract the larger-arm rise from the smaller-arm rise. Report all qualifying joins and a separate subset with 1–5 km² total area at the junction. A positive value can arise from a steeper continuous tributary. It does not measure a hanging floor or an airborne drop.
* B1 reports above 60 m and separately above 400 m. Empty subsets stay empty. At the higher cutoff the 321492 histories have one and zero unequal joins respectively. The original B1 arithmetic retains even a one-site median. The [fabric section report](../fabric/score.py#L65-L77) leaves medians blank below ten. Both treatments remain visible. Isolated values do not support distribution estimates.
* [profile_sources.csv](profile_sources.csv) identifies each stage-six file and the survey arrays. Array digests use row-major little-endian float64 bytes before CSV rounding. The elevation digest uses the observer surface before B1 clamps negative heights. It is distinct from the bare bed.

## Audit

Run from Icefall-G13 with Python 3.10 or later. These read-only checks use the standard library. They need the cited repository files.

    python -B g14/coverage/check.py
    python -B g14/coverage/test_check.py
    python -B g14/coverage/transcription.py

The [checker](check.py) compares source digests, exact row and gate data, IDs, ordering and citation ranges. It checks that files named in the old prose pointers exist, without claiming that each function delivers what the prose suggests. It rejects duplicate JSON keys, missing limits and unsupported evidence tags. Digests normalize CRLF to LF. Line ranges are inclusive and omit the final newline. [Mutation tests](test_check.py) exercise these safeguards. The [numeric cross-check](transcription.py) verifies selected paired values against the archived records, including the five original regional bands, and rebuilds every model junction digest and summary from the CSV. It cannot certify the underlying observer, semantic relevance of a citation or any natural frequency.

For a direct check of the compact source arrays, reproduce the four [fabric score runs](../fabric/README.md#L39-L54) first. Their large working files are outside this supplement. Then run the [profile transcription](profiles.py).

    python -B g14/coverage/profiles.py runs/g14-fabric

It cross-checks the archived stage and elevation identities, the G13 and control summaries and all four section summaries at their recorded precision. It compares the three published CSVs byte for byte after newline normalization. The 10⁻⁹ m arithmetic comparison tolerance for alternative percentile implementations has no physical interpretation.

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA. All rights reserved.
The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.
