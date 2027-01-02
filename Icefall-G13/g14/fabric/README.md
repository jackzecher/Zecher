# Shorter fractures raised the crests and cost lowland

January 1, 2027 · [Plan and primary source](PLAN.md) · [Independent topographic review](../terraincheck/README.md) · [Build manifest](evidence/fabric.json)

A survival exponent and a density exponent are different. Changing that convention shortened the upper tail of the fracture distribution and left fewer long zones of weakened rock. After 11 million years the two crests stood 97 and 151 m higher. The cost was 5.73 and 2.60 km² of gentle ground. Both landscapes have more large single-edge descents in the original annual flow field. On 321492 the median discharge of that group falls by more than half. No free jet or persistent large fall has been verified.

| Diagnostic | [281115 G13](evidence/G13-281115.json) | [281115 F1](evidence/F1-281115.json) | [321492 G13](evidence/G13-321492.json) | [321492 F1](evidence/F1-321492.json) |
|---|---:|---:|---:|---:|
| Crest on the native mesh, m | 1,475 | 1,572 | 1,431 | 1,582 |
| Nonmarine area, km² | 159.13 | 158.52 | 108.27 | 110.67 |
| Mean land elevation, m | 258.0 | 294.5 | 263.9 | 288.7 |
| Original lowland screen, % | 37.01 | 33.83 | 31.83 | 29.03 |
| Gentle inventory on 60 m grid, km² | 57.38 | 51.65 | 32.91 | 30.30 |
| Largest such connected patch, km² | 49.76 | 44.88 | 26.20 | 22.69 |
| Majority grass area there on 60 m grid, km² | 0 | 0.0036 | 0 | 0 |
| Nonmarine sediment, million m³ | 272.3 | 303.9 | 179.0 | 210.6 |
| Pond area, km² | 0.39 | 1.24 | 0.31 | 1.06 |
| Five original macro screens passed | 3 | 4 | 5 | 5 |
| Median valley rise at ±240 m, all sections, m | 83.6 | 104.2 | 77.2 | 77.3 |
| Ratio of medians at 240 and 720 m | 0.460 | 0.656 | 0.461 | 0.441 |
| Length at ≥30 L/s, km | 151.0 | 152.3 | 105.5 | 110.4 |
| Links there dropping ≥10 m | 397 | 726 | 510 | 756 |
| Links there dropping ≥30 m | 1 | 21 | 5 | 13 |
| Median supply of the ≥30 m group, L/s | 51.3 | 57.3 | 92.6 | 38.5 |

Some valley shoulders rise more in the changed history. Random transects in the [independent test](../terraincheck/README.md) encounter **fewer** deep valleys in both runs. One test measures shape where streams have formed, the other counts intersections through the entire mountain belt. A favorable screen cannot justify adopting F1. The modeled grass criterion is a proxy for cover. [Succession](../succession/) did not solve the missing lowland grass.

## Inspect the pairs

| Seed | Whole island | Central 5.12 km | Original gentle patch | All 121 dates | Playback check |
|---|---|---|---|---|---|
| 281115 | [Pair](evidence/281115-island.jpg) | [Pair](evidence/281115-Interior.jpg) | [Pair](evidence/281115-Lowlands.jpg) | [Record](evidence/281115-dates.json) | [12 frames](evidence/281115-playback.json) |
| 321492 | [Pair](evidence/321492-island.jpg) | [Pair](evidence/321492-Interior.jpg) | [Pair](evidence/321492-Lowlands.jpg) | [Record](evidence/321492-dates.json) | [12 frames](evidence/321492-playback.json) |

Dates start at −10.5 million years. The first half million years of the evolution precede the first saved image. The animation holds each 80 m observation for eight frames. Time intervals vary. Neither heights nor additional dates are interpolated between observations. The final chapters use the nominal 20 m triangulations in both lights at the same east and north coordinates, including the original lowland site even if it changed character. The smaller display sample spacing introduces no new relief. The profile axis changes across chapters and is shared within a pair. The final history grid was independently reconstructed on the same sample coordinates to within 1 mm. Dynamic sea tint uses elevation relative to datum. A below-datum pocket can be inland. Colors do not identify mature vegetation.

Check the [281115](evidence/281115-before.json) and [321492](evidence/321492-before.json) input comparisons. Unperturbed fields matched before evolution. Both versions completed six stages on identical clocks with 865 steps. The control replicated the archived land and maturity checks. The largest absolute reported rock residual ratio across these four histories was below 2 × 10⁻¹⁰. The F1 build includes five efficiency changes. The speed work has a [separate parity test](../performance/README.md). A repeat of the 281115 control stopped after stage five while testing that build. Keep that comparison provisional pending full parity. Neither binary equivalence across different hosts nor convergence in time follows from this result. See the [portability trial](../portability/README.md) before comparing point locations.

## Reproduction

Start at Icefall-G13 with matching archives in release. Use the project dependencies and one numerical thread, including OPENBLAS_NUM_THREADS and OMP_NUM_THREADS. For rendering, make ffmpeg and ffprobe available. Set ICE_FONTS to the directory containing the four font paths in film.py. The frames-only option omits the video encoder.

    d=runs/g14-fabric
    python -B -m unittest discover -s g14/fabric
    python -B g14/fabric/build.py "$d/build"
    python -B g14/performance/stage.py runs/g14-speed/stock --stock
    for s in 321492 281115; do
      python -B g14/fabric/check.py "$d/build" "$s" > "$d/$s-before.json"
      python -B "$d/build/run.py" "$s" --folder "$PWD/$d/output" --profile standard --stage 6
      python -B g14/fabric/score.py release "$s" "$d/G13-$s" --build runs/g14-speed/stock
      python -B g14/fabric/score.py "$d/output" "$s" "$d/F1-$s" --build "$d/build"
      python -B g14/fabric/film.py release "$d/output" "$d" "$d/films" "$s"
      python -B g14/fabric/verify_movie.py "$d/films" "$s"
    done

The decodes here covered all 1,472 frames in both silent 1,680 × 1,080 H.264 files. Twelve representative stops per movie matched unencoded stills within 1.93 mean channel levels at half resolution. This checks delivery and ordering. It cannot validate a geological mechanism.
