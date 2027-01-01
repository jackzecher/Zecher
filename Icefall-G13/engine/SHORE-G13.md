# Connected coastal sediment transport in Icefall G13

The production call from `form.py` uses `mouths13` and `coast13` in `shore.hpp`. The older `mouths` and `coast` routines in `land.cpp` are retained for historical comparison. Compile the shared library first, then run `python test_shore13.py` from the engine directory. The tests read the compiled routines and use generated fixtures.

## Receiving water

Each step takes the volume of sediment actually delivered to shoreline nodes by the river and retreat routines. The coarse fraction is an assumed input. Class masses are conserved independently through this transport operation. They rejoin a common loose-material stock afterward. There is no stored grain-size stratigraphy.

At a representative productive tide 0.5 m above mean sea level, the wet graph excludes dry barriers and grounded ice. A multi-source shortest-path solve from the open boundary sums link length times mean hydraulic resistance, approximated by depth to the power −2/3 with a 3 cm lower bound and 30 m upper mixing depth. Each reachable receiver has a smaller resistance distance to open water. Paths can pass through a wet sill into deeper water. Sediment arriving somewhere cut off by a preceding process stays at the delivery node, counted in a separate diagnostic. Large retained volumes here need inspection.

The pass through this graph splits sediment between wet faces according to face width, flow depth, travel gradient and incoming direction. The river jet starts in the direction of the discharge-weighted donor links. Directional persistence decays with travel. Both classes settle from a mixed column with fractional capture of the form

    1 − exp(−settling_velocity × length / (effective_speed × mixed_depth × stirring_factor))

The nominal speeds are 0.027 m/s for the coarse class and 0.00036 m/s for fines. The energy adjustment near a disturbed bed suppresses fines capture more strongly than coarse capture. Settlement stops when the local high-water column fills. Remaining material travels onward. Flux leaving the open boundary is counted as export. This replaces the imposed cone and the plan-view Gaussian spread. No deposit radius, slope, outlet count, seed or desired feature count enters this routine.

The eight-element budget in cubic metres is export, coarse deposited, fine deposited, input, isolated deposition (a subset), coarse exported, fine exported, and the closure residual. Check each class separately. The same class split at each landscape step is a simplification since erosion and mixing do not carry class identity between calls.

## Shore retreat and dunes

Cliff attack uses a time-ordered queue. A retreating front consumes only the time needed to expose its next face and can propagate through as many cells as the interval permits. The fractional notch remaining at the end persists. Further changes to orientation and exposure of an already active face wait until the next call. This is a first-arrival approximation. Wave attenuation is supplied by the exposure field. The flat soft-coast benchmark checks elapsed distance including the fractional notch for three pitches and three step sizes.

Treat dune thickness as a subset of total mobile cover. Clipping an infeasible dune label prevents wind from lifting material after underlying cover has been exhausted. It cannot identify the composition of sand remaining after mixed erosion and deposition. True provenance requires layer-specific subtraction and transfer through every operator.

## Interpretation

These operators are reduced-complexity hypotheses. They approximate preferred ebb paths on a frozen surface during each landscape interval. They do not solve the backwater profile, tidal reversal, storm surge, short-term channel switching or fully coupled water momentum. The tradeoff is one upstream graph solve and one downstream sediment pass per interval. The representative tide, settling speeds, exposure factors and jet decay lengths require independent regional calibration and sensitivity testing. Passing the numerical fixtures does not establish convincing deltas, tidal creeks, or correct sandy shoreline frequency.

For comparison, [Liang, Voller and Paola (2015)](https://doi.org/10.5194/esurf-3-67-2015) specifically demonstrate channel dynamics with evolving flow, water surface, bed and size-dependent transport. Their model is a comparison point for these missing processes. It is not the implementation here.
