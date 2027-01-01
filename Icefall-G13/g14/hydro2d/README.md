# Moving water over measured beds

This is an independent flow experiment. The viewer and generator do not call it. [Design and sources](DESIGN.md).

## Equations and boundaries

The conserved variables are water depth and the two volume fluxes per metre of width. Each face has a single mass flux from a two-wave HLL Riemann solver, with an upwind tangential flux. Hydrostatic reconstruction balances the pressure flux over a stepped bed. Reflecting boundaries use the mirrored momentum. Other edges allow outward flow and reflect an attempted inflow. There is no incoming water from the sea or neighbouring tributaries. A separate operator applies Manning friction to momentum using a fixed depth during the update. The diagnostic uses G13's n = 0.043 without fitting resistance to observed outcomes.

At the upstream end use the depth of the nearest contiguous wetted band that intersects the nominal entry section. Use its cross-sectional area to turn the supplied flow rate into the uniform incident velocity for that band. No band means no measured contact, which is a recorded outcome. Momentum flux includes the inlet pressure. Remaining faces are open to exit. This assumes the local reach discharge also applies three metres upstream, even where that crosses a bend or knot. Record such cases separately. The entering velocity and head are diagnostic. In particular, a small inlet area can imply physically unrealistic energy and this must be investigated before interpreting successful transport.

Each run measures a 6 m long patch with half-span of at least three nominal half widths or 3 m on each side, whichever is greater. The bed is the actual browser bed including clasts at a uniform 5 cm footprint. Initial storage is zero. For each of four six-second intervals report the volume through each boundary, storage change, budget residual, downstream passage through the original width projected onto the outlet, depth change, two interior fluxes and head change at the entrance. Exiting through the side can be a return to the river outside this small patch. It is not an island-scale sink. The time limit is an observation horizon, not a convergence test.

## Controls

Run from Icefall-G13. Requires Python, NumPy and a C++17 compiler. The tests compile in runs/g14-hydro.

    python g14/hydro2d/test_flume.py

The initial blocked-outlet test failed on an underflow in the friction step near the dry front. The update now forms the bounded momentum multiplier using the same depth exponent and a scaled Euclidean norm. The nine controls pass. The dry dam-release experiment gives mean absolute depth error plus mean discharge error divided by the initial wave speed of 0.01365, 0.00899 and 0.00567 m at 12.5, 6.25 and 3.125 cm spacing. The analytic test is on a flat bed. It does not validate steep channels. A separate transfer failure came from padded GPU result rows. Extraction now reads exactly one four-float result per requested point.

## Reproduction

Assemble the offline page first as in [the terrain trial](../mesh/README.md). Use the original and the curve treatment separately. The first three sites reproduce highest-discharge failures found independently in each G13 survey. Nine additional sites per island use pseudorandom distances over the entire network. No failures are supplied to the fluid solver. On a fixed viewer vary only the sampling spacing. For doubled lateral span, pass --factor 2 to extract.py and use a new input and output folder.

    for s in 321492 281115; do
      for g in ref curve; do
        html=../standalone/Icefall-G13.html
        if [ "$g" = curve ]; then html=runs/mesh/$s/curve/native.html; fi
        root=runs/g14-hydro
        python g14/hydro2d/extract.py $s "$html" "$root/$g/$s"
        for d in 10 5; do
          python g14/hydro2d/trial.py "$root/$g/$s" "$root/trials/$g/$s/$d" --dx $d
        done
      done
    done

Extracted beds are keyed by SHA-256 of the viewer and a location manifest. Each integration records its code and input hashes. The solver raises an error for loss of positivity beyond roundoff, unbalanced volume, nonfinite values or exhaustion of its step budget. It reports any smaller volume corrections separately.

## Paired results · January 1

The [complete 96 observations](evidence/measurements.csv) include 8 missing inlets (the same two random locations on both floors at both resolutions). The remaining 88 had no volume repairs. The largest residual over a six-second window was 3.55 × 10⁻¹³ of inflow or less. Conservation can hold even when the water goes in the wrong direction.

For each of the 22 working inlets, compare the last six seconds of a 24-second discharge from dry. Original means the G13 interpolated ground. Native samples the triangles on the original curved route. Both include incision and the same clast algorithm. They use the old water surfaces to set **upstream** wetted areas. Incoming discharge is matched but energy need not be. Outflow is an observation over a fixed 6 m reach. It cannot distinguish ultimate escape from return downstream.

| Bed | Grid | >90% downstream, random 16 | >90% downstream, failures 6 | >50% lateral, all 22 | >10% storage increase | >10 points downstream change since preceding window |
|---|---:|---:|---:|---:|---:|---:|
| Original | 10 cm | 6 | 3 | 3 | 3 | 4 |
| Native | 10 cm | 9 | 2 | 1 | 3 | 6 |
| Original | 5 cm | 5 | 3 | 3 | 3 | 4 |
| Native | 5 cm | 9 | 2 | 1 | 2 | 6 |

These are descriptive splits. Of 22 measured pairs, 11 frames crossed at least one reach knot. The median absolute effect on downstream delivery of halving grid spacing was 1.27 percentage points (original) and 1.50 (native). One native case changed by over ten points. Nine cases at 5 cm changed by over ten points when changing the bed. 13 of 22 native inlet Froude numbers exceeded one at 5 cm. The sampled channel and imposed velocities cannot be assumed accurate, particularly on steep steps. See [distributions and both directions of change](evidence/counts.json). Fixing spacing did not remove all bed sensitivity.

### Moving around an obstruction

![Two transient calculations around the same exposed stone](evidence/281115-2.jpg)

The calculation can occupy the flank of a large obstacle even when the displayed section ends at it. At this selected failure, more water is transferred to the downstream edge on native faces but 13.9% of input is still accumulating. Neither result demonstrates a stable route.

### Largest increase at 5 cm

![The last segment curves toward the bank in a cut through the surrounding flat water plane](evidence/321492-3.jpg)

The strong apparent increase here occurs adjacent to standing water. The prescribed dry start and open edges omit back pressure from that water. The interval cannot validate a lake connection.

### Largest decrease at 5 cm, shown at the paired coarser spacing

![A narrow steep chute changes direction when released to the full native bed](evidence/321492-6.jpg)

For site 8197 on 321492, the original inlet at 10 cm has an inferred speed of 11.63 m/s. For a sensitivity control, minimize specific energy H = h + Q²/(2 g A(h)²) over every stage interval of the sampled inlet within the nominal banks, with a single mean velocity. Here h is the absolute water elevation. Include each kink because the width can jump. This is a boundary test even when wet strips are disconnected. It does not prescribe a physically achieved upstream state. See the [HEC-RAS reference manual, chapter 2](https://www.hec.usace.army.mil/software/hec-ras/documentation/hec-ras%205.0%20reference%20manual.pdf#page=36).

The minimum-energy inlet reduces the original speed to 0.606 m/s at this spacing. On the original bed delivery changes only from 99.67% to 99.65%. On native faces the downstream fraction moves from 53.06% to 64.33%, lateral from 41.97% to 34.92%. With the original inlet 10.94% of the stored volume in the native test remains 24 seconds after supply stops. The extreme slope (0.853) puts the hydrostatic approximation at risk. These are falsification tests for the prescribed strip, unsuitable as a jet solution.

### Separate check on the bed

Sampling the same sites after a water-table change (20×24 raster, 5×24 native) revealed [95,600 different heights over 1,357,200 points](evidence/same-domain.json) with maximum 0.1221 mm despite unchanged grain identity. The original shader obtains its bottom by subtracting two numbers to which a water correction has already been added. The extra component in fixedbed.py carries the original bottom separately. This arithmetic experiment is independent of the 96 trials reported above.

Reproduce after the earlier extraction steps. Preserve the exact folder structure. To compare two versions with domain.py place the second extraction under runs/g14-hydro/same, keeping the same bed and seed directories. For the shader control, use fixedbed.py INPUT.html OUTPUT.html on each member before extraction into a separate root.

    python g14/hydro2d/test_energy.py
    root=runs/g14-hydro
    python g14/hydro2d/analyse.py "$root" "$root/primary"
    python g14/hydro2d/plate.py "$root" 321492 3 "$root/321492-3.jpg" --dx 5
    python g14/hydro2d/domain.py "$root" same
    for g in ref curve; do
      for opt in '' '--cut'; do
        python g14/hydro2d/energy.py "$root/$g/321492" "$root/inlet/$g/321492/10" --dx 10 --ids 6 $opt
      done
    done
