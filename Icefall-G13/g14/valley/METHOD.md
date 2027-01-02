# What changes when water can cross a triangle?

The original [formation route](../../engine/land.cpp) chooses the steepest strictly lower settled neighbor outside pond storage. This orders water and rock transfers on an irregular mesh. The [export](../../connected/export.py) uses the resolved height as a river datum, adds a curved midpoint and reconstructs a subgrid bed. Its [shader](../../controls/common.glsl) can cut, but cannot supply missing lateral terrain. The nominal bank location is also a limit on the wet footprint for an ordinary sub-bank stage. A low plane continuing beyond this limit can be exposed. This experiment isolates the native geometry, prior to any incision, loose stones, smoothing or clipping in the renderer.

## Two directional derivatives

Place a horizontal axis along an original terrain edge and another normal to it. Write the bed on either incident plane, measured outward from the edge, as

    z(s,r) = z0 - S s + B r

A receiver selected on edge grade S imposes no positive lower bound on B. If B is negative, moving away from the edge lowers the bed. Multiplying B by the original nominal radius gives an independent prediction of bank rise whenever the radius lies on that face. Extending this prediction beyond the face is a test. For the actual profile follow the normal through all triangle intersections. A linear function reaches its maximum on each subsegment at an endpoint, so this also gives the maximum intervening crest without a raster or a step length.

For direct comparison use the original packed datum relative to the native elevation, including its last-bit error. A strictly negative rounding offset alone can put the bare center above that datum and prevent the zero-depth crest test from seeing a connection. Those counts are especially fragile. The separate 10 cm column omits the offset and tests confinement at positive depth. Neither observation computes water volume. Both precede the original subgrid cut.

## Whole-island transport

[Palacios-Vélez and Cuevas-Renaud (1986)](https://doi.org/10.1016/0022-1694%2886%2990169-1) motivate following steepest descent over a triangulated surface. [Ivanov and colleagues (2004), section 2.5.1](https://doi.org/10.1029/2004WR003218) discuss the choice between edges and interiors. Here every exposed start retains the original descending edge unless a strictly faster incident dry plane points into its own angular sector. A ray then follows the planar gradient across triangle edges. When both faces slope into the fold, the path follows that fold down to its next vertex. A tie retains the existing edge. All coordinates, including the intermediate crossings, are computed in double precision.

Only vertices outside the ocean, ice mode, pond mode and even the shallow residual storage where recorded head exceeds bed qualify as exposed. An original link to or from a storage interface stays fixed. At the boundary of the eligible planes the last descending edge takes the flux. A flat impasse would retain the archived receiver with an exception tag. No water depth is inferred from a crossing. A different counterfactual uses only the first intersection, splitting to the endpoints with its linear interpolation weights when both are lower than the source. This tests dispersion without claiming a resolved bifurcation.

Recompute annual supply as stored runoff times each native node's area. Accumulate in descending archived head order with the original within-level ordering. Verify every transfer against this topological order. Sum exports and imports across the original first-marine-receiver basins, then compare basin supply plus imports with actual marine arrival plus exports. The suspended-source tracer is a zero-settling limiting case with loading proportional to local soil cover. Delivery to a destination is measured separately from gross boundary crossing. A source reaching two outlets has a complete probability vector obtained by reverse substitution. No probability is assigned to a destination outside these measured paths.

The same-section comparison pairs by starting donor, normalized distance to the next vertex and original width, even if the new path is much longer. It does not recover the same world point. The second comparison uses each recomputed ordinary network at the old mapping cutoff, on fixed offsets. Weight each station by discharge times one third of that path length. Where two trajectories join on a fold the volume-distance weights add. A shared path does not represent two channel widths. Counts of graph vertices are sensitive to the number of faces traversed between vertices.

## Water and sediment on actual planes

The finite-depth experiment uses the G13 release discharge at a point emitter and the unchanged terrain. The numerical mesh consists of native triangles or their midpoint subdivisions. Subdivision preserves each plane exactly. The solver has no prescribed direction at the inlet. Each incident triangle receives a fraction of the rate equal to its subtended angle divided by 2π. The volume first occupies the low part of the receiving triangle. Its actual change in potential and the first horizontal moment of the added storage measure the resulting shift in elevation and location. This forced boundary can demand excessive head or insert water below its nominal origin.

### Hydrostatic storage

Let V(H) be the integral of positive depth over a triangle and J(H) the integral of half the squared depth. Write the sorted elevations as a ≤ b ≤ c, triangle area A. For a < H ≤ b, similarity of the wet triangle gives

    A_w = A (H-a)² / [(b-a)(c-a)]
    V   = A_w (H-a) / 3
    J   = A_w (H-a)² / 12

Above b integrate the remaining dry cap and subtract its missing area. [The code](storage.cpp) expands about b to avoid cancellation. Above c all vertices are wet and V is linear. Differentiating J gives V and differentiating V gives wet area. Water potential divided by specific weight is E = H V − J, with derivative dE/dV = H. Each boundary receives its own integrated wet width. [Casulli (2009)](https://iris.unitn.it/handle/11572/79798) and the [USACE subgrid geometry notes](https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/6.5/theoretical-basis-for-one-dimensional-and-two-dimensional-hydrodynamic-calculations/2d-unsteady-flow-hydrodynamics/subgrid-bathymetry) motivate preserving submerged area and volume. Our exchange below is a separate hypothesis.

### Energy-limited transfer

For a higher pool H and a lower pool L, only the part of their common edge below H can carry flux. Let e = H − z there. The available depth at the section is d = max(2e/3, L − z). The first term maximizes d²(e − d), the kinetic capacity with a fixed resistance coefficient. Submergence can restrict the discharge. Use mean free-control depth R = 2 mean(e)/3 on that wetted length and the sum of centroid distances perpendicular to the face for travel length ℓ. Only one distance is available at the outer boundary, where discharge has no downstream submergence.

    e = d + u²/(2g) + n² ℓ u² / R^(4/3)
    Q = integral of d u along the edge

The drag term uses the [Manning slope relation](https://www.hec.usace.army.mil/confluence/rasdocs/hecras/latest/technical-reference/hydraulic-equations/diffusive-wave-equation) with a representative depth. No field calibration supports this short travel length or this choice of R. Integrate along the actual sloping edge, separating free and submerged parts at e = 3(H − L). The horizontal momentum rate per density cannot exceed the available pressure force per density, since d u² ≤ 2g d(e − d) ≤ g e²/2. Check this throughout each solve. Pressure and available energy constrain the outgoing rate. Incoming momentum is dissipated. There is no prediction of ballistic trajectories or pressure distribution within a moving jet.

One implicit pair update solves x = Δt Q(H(V₁ − x), L(V₂ + x)). Its left side increases and its right side decreases. The bracket is zero to the lesser of donor volume and explicit volume. Use analytic derivatives then bisection if needed. If precision prevents a resolved root, accept the lower feasible bracket endpoint and report the remaining bracket width. Never erase a negative depth. Visit each edge once per step, reversing order on successive steps. This splitting can bias fast fronts. Each transfer uses the same x on both sides. Nonnegative final head drop implies potential loss at least x times that drop, from monotonicity of H(V). At a free boundary book the exported potential plus kinetic energy after friction. The residual potential loss measures additional dissipation in the implicit exchanges.

Each sediment class transfers with volume fraction equal to the donor concentration. Integrate dM/dt = −w A_w M/V for two half steps at fixed storage, bracketing the exchanges. The removed solid goes once to the deposited inventory. This is a unit adaptation, no-resuspension limit of a [settling-flux closure](https://www.hec.usace.army.mil/confluence/rasdocs/d2sd/ras2dsedtr/6.1/model-description/deposition). Use [Ferguson and Church (2004), equation 4](https://geoweb.uwyo.edu/geol5330/FergusonChurch_GrainSettling_JSR04.pdf#page=2) with relative submerged density 1.65, kinematic viscosity 10⁻⁶ m²/s, C1 = 18 and C2 = 1. These are controlled dilute inputs by volume. The runs do not debit an existing rock store or update ground elevation.

### Exit measurement

Trace each point forecast from the emitter to first contact with the patch perimeter, including a touch at a vertex. For a face with outflow, its exact flux-weighted exit position bounds the average distance to the forecast from below by convexity. The farther endpoint bounds it from above. Weight these bounds by outward volume. Report overlapping intervals. An unclassified or empty outlet does not support either forecast.

For the original mapped route, use all its bank radii from the emitter up to first perimeter contact. At each boundary segment or depositing triangle, bound the distance to the route by the distance of its center plus or minus an enclosing radius. A lower distance greater than the maximum nominal radius puts the entire element outside. An upper distance smaller than the minimum nominal radius puts it entirely inside. Keep all other elements in the uncertainty interval. This bounds departures from the old strip, independently of whether the same water returns downstream.
