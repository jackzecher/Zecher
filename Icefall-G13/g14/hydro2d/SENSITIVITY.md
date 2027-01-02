# Which way does the water go?

1 January 2027. An important correction to interpreting the small-box experiment. At one steep site, moving the side boundaries outward doubles apparent downstream delivery. Almost all the recovered water travels outside the channel suggested by the visualization.

## Same stream, same discharge, same 5 cm samples

Seed 321492, site 6, 15.9 L/s, near a steep bed transition. In each pair the right-hand hydrodynamic image follows the native triangles. Look at the **lower right**. The raster suppresses the side route. The nominal water strip on the native mesh ends much too close to the obstacle to represent the predicted wet area.

![Six-metre reach and original width](sensitivity/321492-6-single.jpg)

![Identical reach and twice the lateral span](sensitivity/321492-6-double.jpg)

The last six seconds on the triangular floor gave 54.98% at the downstream edge and 44.48% at the sides. Doubling the lateral extent gave 98.05% and 0%. Both calculations put only **10.6%** through the original channel band at the downstream edge. This changes the diagnosis from possible water loss to a mismatch between the assumed and calculated paths. A bend, future re-incision, a neighbouring tributary, a standing pool, or a different approach momentum could change that diagnosis. At 85.3% grade hydrostatic shallow water itself is questionable.

## All original sites

Two seeds, two surfaces, two sample spacings, three selected failures and nine random pairs per island. None deleted. Counts at 5 cm include all 22 measurable inlets per bed. Two failed to meet the original inlet definition. The test at critical flow can start independently at these two locations, so its denominator is 24. Its inlet is a boundary condition, not proof of source contact.

| Condition | Raster above 90% downstream | Triangles above 90% downstream | Raster above 10% lateral | Triangles above 10% lateral |
|---|---:|---:|---:|---:|
| G13 resistance 0.043 | 8 | 11 | 8 | 5 |
| 0.030 | 10 | 12 | 7 | 5 |
| 0.020 | 11 | 12 | 7 | 5 |
| Double width, 0.043 | 14 | 15 | 0 | 0 |
| Minimum specific energy, 0.043 | 8 | 10 | 7 | 5 |

Only four raster and six native cases carry over 90% through the nominal downstream band at the original resistance. Doubling width leaves both counts unchanged. Five of the 22 measurable pairs on each bed change total downstream fraction by more than ten points at 5 cm when the boundary moves. The largest changes exceed 85 points. Differences do not justify an automatic adjustment to resistance, segment direction or width.

The original inlet cut off after 24 s left a median of 8.19% of accumulated storage on the raster and 8.56% on the native bed after another 24 s. Eight and six exceeded 10%. The minimum-energy inlet raised these counts to nine and eight over 24 measurable sites. No such run retained over half the stored volume. All 192 cutoff records include the original missing entries. Maximum reported relative volume error among the 184 integrations was 3.55 × 10⁻¹³ or less, with no volume corrections. These are short, dry-start releases.

## Geometry controls

The common part of the wide grid has exactly the same bed, display depth and leading obstacle at 1,357,200 positions. Every paired inlet array in the width experiment matches with zero padding. The [independent shader change](fixedbed.py) also removed every earlier discrepancy in height over 1,357,200 comparisons despite changed display depths at 281,361 samples. This establishes an invariant for the sampled controls only. The modified shader did not supply the hydrodynamic observations above.

## Repeat

Use the input assembly and two bed families from [the primary study](README.md). Use the same narrow source folders, paired with wide extraction with --factor 2 under wide. For the arithmetic controls, stage both sets of matched pages under a separate fixed root as described in that study.

    d=runs/g14-hydro
    for g in ref curve; do
      for s in 321492 281115; do
        for h in 10 5; do
          for n in 030 020; do
            python g14/hydro2d/trial.py "$d/$g/$s" "$d/rough-$n/$g/$s/$h" --dx $h --rough 0.$n
          done
          python g14/hydro2d/trial.py "$d/wide/$g/$s" "$d/broad/$g/$s/$h" --dx $h
          for flag in '' '--cut'; do
            python g14/hydro2d/energy.py "$d/$g/$s" "$d/inlet/$g/$s/$h" --dx $h $flag
          done
        done
      done
    done
    python g14/hydro2d/analyse.py "$d" "$d/comparison" --sensitivity
    for k in inlet width; do python g14/hydro2d/checks.py "$d" "$d/comparison" "$k"; done
    python g14/hydro2d/domain.py "$d" wide
    python g14/hydro2d/domain.py "$d/fixed" same
    python g14/hydro2d/plate.py "$d" 321492 6 "$d/double.jpg" --wide

Raw [resistance](sensitivity/measurements.csv), [width](sensitivity/width.csv) and [cutoff](sensitivity/inlet.csv) tables include paired site, seed, position, hash and status. The two JPEGs here are reduced for transport. No hydrodynamic state is resized in the analyses.
