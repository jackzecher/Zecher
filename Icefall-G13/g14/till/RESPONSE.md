# What happens to a rock load on ice?

This is an isolated disturbance experiment on saved states. The primary recurrence diagnostic remains separate. The question is whether an ice margin can accommodate, move and release the actual rock mass implied by the original and the finite-travel models without creating mass or driving a layer uphill for free.

## What is observed

The raw field `onice` stores the solid volume present per unit of plan area. It is different from an edge throughput. In G13, a landscape advance consumes the previous stock and creates an empty on-ice field. The failure kernel excavates a wedge defined by an effective bed that includes a pressure-buttressing term. It routes the entire wedge to a toe and then along the bare bed. The first ice contact terminates routing and retains the received volume at one node. The conversion to depth divides by this node's area. Old unresolved excess at the snout, which uses a different future-load field, does not contribute to this quantity.

`trace.py` recompiles read-only instrumented versions of that failure path and the two moving-store operators. Every ice impact records the source event, toe, cut volume, elevations of the contributing source layers, amount excavated beneath ice, receiver, previous impacts, received volume and the hypothetical top elevation of a compact surface pile. Every selected transport and gravity ledger contains arrivals, departures, initial and terminal amounts. Selection happens after the computation. The script verifies that the instrumented 500-year run exactly matches the full state hash of the uninstrumented run after final routing. The short mechanical response below has no effect on the diagnostic histories.

## Components and energy

Take the actual saved terrain at the end of the single advance. No additional rockfall is imposed. All mesh cells are included, with a closed outer boundary. The short experiment includes no new glacial wear, fluvial erosion, runoff, atmospheric accumulation or calving. It can test motion of the existing load under a specified retreat forcing. It cannot predict the next century of that glacier or serve as a validated replacement for the landscape ice solver.

Let \(H\) denote ice volume per area, \(C\) a uniformly mixed volume of solid inclusions per area and \(D\) loose rock on the surface. The mobile layer thickness is \(L=H+C\). The mantle is measured in equivalent solid metres with no porosity model. Let \(b\) include the fixed bed and newly grounded deposit. Let \(r=1/0.34\) be the inherited rock-to-ice density ratio and \(m=H+rC\) the mixed load. With original bed \(b_0\), gravitational energy per area in units of ice density times gravity is

\[
 E=\tfrac12 r(b^2-b_0^2)+m(b+L/2)+rD(b+L+D/2).
\]

The three derivatives are

\[
 P_H=b+\tfrac12(L+m)+rD, \qquad
 P_C=r(b+L/2)+m/2+rD, \qquad
 P_D=r(b+L+D).
\]

These derivatives let the compressed ice respond to the rock above it. A rock parcel can move uphill only if another constituent supplies the work. Surface rock also moves independently when the total exposed slope exceeds the previous dry-repose threshold.

## Dissipative edge motion

For a donor and receiver, use a horizontal face length \(w\), centre distance \(d\), surface chord \(s=\sqrt{d^2+\Delta(b+L+D)^2}\), and fraction \(f\) of the ice face open above the receiving bed. This fraction is one for lower beds, zero for a bed above the entire ice column, and linear between. A basal plug moves all exposed ice. A shear element at fractional depth \(x\) below the surface moves the exposed fraction \(x\) and its overlying mantle. The direction vector for that mode is \(v=(xfH,xfC,D)\). Use \(x=1\) in the plug mode.

With donor minus receiver potential jumps, define \(F=v\cdot\Delta P\). Motion occurs only when \(F>0\). The driving stress in equivalent ice head is \(F/s\). Effective mobility is \(G_s/(fm+rD)\) for the plug and \(5G_d fL\,w_x\) for each shear mode. Integrate the latter with three-point Gauss quadrature in \(x\), with weights \(w_x\). For clean, unobstructed ice on a uniform one-dimensional slope, the instantaneous depth-mean speed reduces to the stock cubic expression \((G_sH^2+G_dH^4)\sin^3\theta\). Since the integration of the fourth power over unit depth is 1/5, the coefficient 5 is required. This is a finite-volume approximation to a shallow shearing layer. In two dimensions independent edge directions do not yield a fully objective nonlinear stress tensor.

For the amount of plan area \(X\) moved by one mode, the energy decrease for the two cells is exactly \(FX-QX^2/2\), where

\[
 Q=(A_i^{-1}+A_j^{-1})[(v_H+rv_C)(v_H+v_C)+rv_D(2v_H+2v_C+v_D)].
\]

The transfer law uses \(dX/dt=w k[(F-QX)/s]^3\), with mobility \(k\). The algorithm integrates this equation analytically for a frozen ray and caps transfer only by available donor area. It updates both cells immediately. Subsequent modes use the new pressure and stress. Active edges and vertical mode order reverse on alternate substeps. Independent reversals and timestep refinement test the effects of this splitting. A separate passive experiment uses the same tracer motion with the rock terms absent from the ice driving force. Both experiments record true gravitational energy, including uncompensated gains in the passive case.

## Heat and support

The energy probe and the thermal probe are different. For the thermal case, local clean-ice ablation \(a\) is the negative part of G13's end-state net mass balance at the local ice elevation. Climate remains fixed. There is no fresh snow redistribution or accumulation during this specified retreat trial. Surface insulation reduces this rate to \(a/(1+D/h_*)\). [Anderson and Anderson (2016), Fig. 3](https://doi.org/10.5194/tc-10-1105-2016) report a mean characteristic length of 0.066 m from fifteen observed melt curves. The principal tests use that value. The independent ablation controls check the curve against a closed-form energy integral. Extrapolation to mantles tens of metres thick is uncertain. Exposed ice cliffs, thermal storage, pore space, ponds and crevasse effects are unresolved.

A melt amount \(q\) brings \((C/H)q\) of mixed sediment to the surface. Over one thermal substep, the mantle thickens and the clean-ice forcing stays fixed. Solve

\[
 (1+D/h_*)q + \frac{C}{2Hh_*}q^2=a\,\Delta t
\]

for the nonnegative root up to the available ice. The thermal ledger accounts for the change of gravitational potential accompanying melt and emergence. It does not solve a complete internal heat budget. Loose material undergoes dissipative repose and grounds when support reaches zero. Only the reporting diagnostic retains the old 5 m threshold for comparing nominal stress ratios. The motion law does not delete or bury a layer just because it crosses the old threshold.

## Rejection criteria

1. For every node check ice, mixed solid, surface solid and new grounded deposit separately. Include advective and gravity arrivals, corresponding dispatches, melt and emergence. Reject imbalance above 10⁻⁸ m³ plus 10⁻¹⁰ of the larger local throughput. Reconstruct these accounts independently in Python and also check aggregate rock and ice volumes.
2. The coupled response cannot have positive uncompensated work in any mechanical transfer. The domain energy difference must match the sum of gravitational losses and thermal exchange. Explicitly record any work deficit in the passive control.
3. A level glacier with uniform mantle must remain stationary in the absence of thermal forcing. A clean slope must recover the analytical speed. A dry wall above the ice face blocks the ice. Opposed surface and basal gradients must distinguish the coupled and passive responses. Analytical insulated melt and complete disappearance of support test the exposure path without any ice motion. A new interval cannot ground the same material twice.
4. Refine integration and reverse traversal order. Lack of convergence, rapid unresolved changes, unrealistic residual inventories or unbounded dynamic speeds prevent accepting the approximation, even if all conservation controls pass.

The full-Stokes treatment in [Shugar et al. (2012)](https://doi.org/10.1029/2011JF002011) includes longitudinal stress coupling. The [observed response to mine-related loads](https://doi.org/10.1002/2015JF003504) further illustrates how substantial loading can alter a glacier. This small experiment lacks the required nonlocal stress solution, basal pore-pressure evolution, fracture or uplift of thick rock masses, and transient debris rheology. A steep individual column can be far outside the assumptions of the shallow-ice law. A low numerical residual is not a validation of the physics.
