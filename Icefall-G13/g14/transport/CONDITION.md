# Independent arithmetic replay

Registered during the first matrix after observing failures to bracket the direction of flow. The [original build and choices](CLOCK.md), all successes and all failed cases remain on record. The field controls, sampling, clocks and physical equations are unchanged.

Run an instrumented version of the original on its first failed selection on both days. Record both stores, areas and trial normal speeds at failure. Also run two unit-square triangles with a 1 m initial depth in one and a small or empty stock in the other. Use zero and $10^{-300}$, $10^{-340}$ and $10^{-430}$ m³ to separate representable geometry from nonzero extended-precision inventory. These are numerical probes. No physical interpretation is attached to those scales.

At zero trial transfer the sending side was chosen after calculating two trial velocities. A nearly empty cell can have a small nonzero moving mass while its binary64 wet area rounds to zero. An intermediate velocity divided by that mass can overflow, even when the accepted transfer and receiver velocity are finite. Also the order of two eliminations can change the sign of a residual very near equilibrium.

Use [a symmetric determinant](orientation.inc) to compute the sign before dividing. At $q=0$, let $a=m_l U_l+I/2$, $b=m_r U_r+I/2$ and $\eta$ be the viscosity coefficient used in [the equations](METHOD.md). Then

$$D=m_lm_r+\eta(m_l+m_r),\qquad 2DU=(m_r+2\eta)a+(m_l+2\eta)b.$$

Use the same positive scale for $D$ and $DU$. Evaluate the mass-law numerator using this scaled velocity numerator and the two areas. Divide only the stabilized residual by the common positive denominator. The dry receiver pole has its original analytic limit. When only one side has a transmitting area, orientation follows from the sign of the mass law since the dry side has zero advective cross section. No change is made to storage, bed, wet area, flux law, pressure, work, dose, time or iteration tolerance.

Re-run all synthetic controls and both orientations of the two-cell experiment before field integration. Then apply this formulation to the whole matrix, including every previously successful trial. Conservatively use the original floor and the new independently measured floor in separate balance comparisons. Keep any new failures and compare both builds wherever possible. Never substitute a result from one build for a failure in the other. Only attempt the full additional matrix if one thread, available time and temporary storage permit it.

The [reproduction utility](condition.py) makes a separate working tree containing the exact implementation change, links the read-only valley observations and copies the signed patch inputs. The revised solver identifier is 82e78456a7f3d86ba22ad21545f9d2a59a9bc789e059f29c5cfee2959577ca56.
