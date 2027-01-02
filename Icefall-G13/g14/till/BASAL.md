# Where can a failed wedge go under a glacier?

This is an additional mechanistic test requested after tracing G13’s unusually thick single-cell inventory. It uses the actual failed rock, local strength and overburden immediately before a native failure. It never advances the production simulation or changes which slides G13 triggered. The [ice-response experiment](RESPONSE.md) addresses the later motion of already recorded inventories separately.

## Trace the event before interpreting it

1. Replay one 500-year advance on each 30 m stage-5 checkpoint. Run an instrumented copy of the slide operator on copies of all its writable arguments. Then run the original code and require equality of the two outputs for every element of all six buffers. Compare the endpoint state signature to the corresponding uninstrumented recurrence run. An instrumentation build that changes a field is invalid.
2. Record every first impact at an ice-covered site in the native code. Select the largest failure by pre-cut volume at a toe with G13 ice thicker than 5 m. If none occurred, select the largest dry-toe event as a control. Freeze the full terrain and strength fields, the rupture depth at every original source and the existing solid inventories before cutting. Hash source indices, depths, elevations, ice heights and plan areas. Matching source hashes establish whether two move laws saw the same event.
3. For the original model, `onice` is **stored solid volume per unit plan area**. It enters an inventory term in the ledger and an input to the next call. G13 does not add this thickness to the free surface, solve a rock-pile height or assign an actual gravitational potential. An implied elevation or work deficit asks what would be needed *if* this were interpreted as a local compact pile on the ice. Porosity would increase its bulk volume. No cumulative traffic is used in that calculation.
4. For the moving model, trace the same layer through each accepted carrier transfer and each dry relaxation. `provenance.py` adds independent labels to the existing amounts. One tracks all pre-existing surface mass. The other tracks the largest initial cell by volume. The labels overlap and cannot be added. Each uses the same pulse and stream fractions as its host, with complete mixing in each dispatched parcel and in each gravity donor. A capacity-limited parcel retains its rejected fraction. Lost support and calving retire the tracer from the tracked layer. No tag is introduced by abrasion or by later failure. Reconstruct every tagged node's balance after each operation. Labels accompany the material until first deposition, with no claim about its provenance after river or bed reworking.

## Does a glaciated wedge fail at all?

The native model already applies an ice-weight correction to the elevation used in its Culmann screen, `bed + 0.34 × H`. It counts ruptures below that effective surface as failed material. Its runout then starts **the entire wedge at the toe**, regardless of the elevations, connectivity and support of the source cells. Any runout fraction that reaches G13 ice thicker than 5 m goes directly to a local `onice` inventory. Failure initiation, hydraulic confinement, release geometry and the storage of the result are distinct questions.

On the frozen failed footprint, fit a straight virtual rupture plane, anchored at the toe, toward the volume-weighted source centroid. Weight the fit by cut volume and record the RMS height error. This is an independent limit-equilibrium screen, conditional on the observed footprint. With \(A_i\) horizontal cell area, \(d_i\) cut depth, \(\theta\) plane dip, \(p_i\) supported load in rock-equivalent metres, \(c_i\) cohesion, \(\mu_i\) friction and \(\lambda\) the fraction of load still carried by the grain skeleton, compute

\[
 F_S={\sum_i A_i\{c_i/(\rho_r g\cos\theta) + \mu_i(d_i+\lambda p_i)\cos\theta\}
       \over \sum_i A_i d_i\sin\theta}.
\]

The diagnostic compares driving and resisting force for uniform displacement of this one block. It includes no basal traction from ice flow or horizontal buttress force. The load \(p_i=0.34H_i+C_i+D_i\) uses the same density ratio as G13, embedded solids \(C_i\) and prior cover \(D_i\). The three normal-load cases \(\lambda=0,0.5,1\) span no effective surcharge, partial transmission and full transmission. Water pressure is not known, so none is preferred by fitting the result.

Evaluate intact source strength, a shallow estimate using G13’s depth-dependent strength rule at the actual cut depth, and a cohesionless till end member. Both rock estimates use the observed local strength and orientation terms. For loose sediment, [Tulaczyk, Kamb and Engelhardt (2000)](https://doi.org/10.1029/1999JB900329) measured an internal friction angle of 24° and near-zero apparent cohesion on West Antarctic till. This provides a material contrast, not a calibration for broken island bedrock. [Alpine field measurements](https://doi.org/10.1029/2021JF006484) and [hydromechanical simulations](https://doi.org/10.1029/2019JF005494) caution against treating ice as a permanent rigid buttress or assigning a unique basal water pressure merely from ice thickness.

A factor below one indicates an unstable plane under the specified assumptions. A factor above one does not exclude other surfaces, transient shaking, different pore pressures, block toppling or joint failure. This screen never rewrites G13 history.

## If the identical mass fails, where does it move?

The second test deliberately assumes release of *every* recorded source volume, including material a particular strength model would hold. Subtract the cut locally and initialize the same mass as mobile material \(s_i=d_i\) resting on the newly exposed solid. Initially the elevation, rock volume and overburden are unchanged. No material starts by being lifted to the ice surface or collected at the toe.

For a neighbouring transfer \(v\) with spacing \(L\), let \(D\) be the solid surface drop plus \(p_i-p_j\), \(Q=A_i^{-1}+A_j^{-1}\). Require

\[
  (D-\mu L-Qv)(s_i-v/A_i) \ge \mu L\lambda p_i .
\]

Solve for the largest admissible volume up to the available source. This is the endpoint Coulomb condition for a horizontal transfer with load supported through the mobile layer. Geometry and space restrictions may reduce that amount further. Stop when no admissible drop exceeds the preregistered dry-relaxation tolerance of 1 mm. Repeat every case with inverted traversal order and for the two material friction values, \(\tan 24^\circ\) and the original dry scree coefficient 0.68.

| Case | Allowed motion |
|---|---|
| `roof` | A receiver beneath any modelled ice can fill only space vacated below its original bed elevation. Material may advance into an exposed dry opening. Its solid surface must descend throughout the transfer. |
| `lifting` | The covering column may translate vertically as the solid bed moves. Its weight enters the work budget. The solid surface must still descend throughout the transfer. |
| `head` | Translate the covering column and allow a geometric ascent only if the overburden releases enough energy. Count such traffic and its work explicitly. |

The first case is a kinematic bound on new accommodation. The other two are highly compliant end members. No mode creates an artificial minimum thickness of open space. All transport is basal and along adjacent edges. Neither roof contact nor piston motion determines an actual cavity shape or ice stress tensor.

Each transfer dissipates \(v(D-Qv/2)\) in rock-unit-weight units of m⁴. Record the rock and covering-column contributions separately. A rising deposit paid for by descending overburden differs physically from an uncompensated uphill jump. Reject any transfer that gains total gravitational energy. Reconstruct every node's initial and final mass plus separate incoming and outgoing volume. Require closure to \(10^{-8}\) m³ plus \(10^{-10}\) of local throughput, and require domain-wide work closure to \(10^{-5}\) m⁴ plus \(10^{-10}\) of the total absolute terms. Check explicit controls for an arrested wedge, free space, neighbour evacuation, a sealed barrier and a paid uphill motion.

The registered events remain extreme tests. Neither a pinned wedge nor an easy-to-lift piston captures the time-dependent opening and collapse of cavities, pressure diffusion, grain dilation, substrate entrainment, longitudinal stress, basal drag, fracture or the erosion of a buried failed mass. A credible integrated model needs these interactions or justified reduced closures.
