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
