# An independent retreating shoreline

Supplementary control registered after the first seven dry dam histories and before field dispatch. Run it after the original cases if resources permit. Keep the [original accept and reject conditions](PLAN.md), the exact solver and both clocks. This control cannot supply a replacement field result.

There is a direct way to test lateral advance and recession in the same calculation. Let a circular paraboloid of water translate and spread on a horizontal frictionless plane. Measure horizontal coordinates from the initial centre. Let $H=0.1$ m, $L=2$ m, $U=(1,0.5)$ m/s, $r=x-Ut$ and $\kappa=2gH/L^2$. Define

$$
\lambda=\sqrt{1+\kappa t^2},\qquad
h=\frac{H}{\lambda^2}\left(1-\frac{|r|^2}{L^2\lambda^2}\right)_+,\qquad
u=U+\frac{\dot\lambda}{\lambda}r.
$$

This solves the frictionless shallow-water equations in the wet interior. The material coordinate $r/\lambda$ is constant along the stated velocity. Depth scales inversely with the horizontal area, so continuity holds. The material acceleration is $(\ddot\lambda/\lambda)r=\kappa r/\lambda^4=-g\nabla h$. The edge travels with the fluid and has zero pressure. Integration gives total water $W=\pi H L^2/2$, momentum $WU$ and energy per density per gravity $W|U|^2/(2g)+\pi H^2L^2/6$. No boundary power is required.

Start with the sampled nodal depths and the exact translation velocity wherever wet. Use an 8 by 8 m square, initially centred, with reflecting walls, no resistance or supply. The exact solution stays away from the walls through 1 s. Use regular triangulations at 0.5, 0.25 and 0.125 m spacing and both original clocks. Preserve any difference in initial water and energy from sampling. Measure at 0, 0.5 and 1 s. Monitor any numerical contact with a wall.

For each depth $d$ of zero and 1 mm the analytical circle has radius $R_d=L\lambda\sqrt{1-d\lambda^2/H}$. Along $U/|U|$ its trailing and leading limits are $|U|t-R_d$ and $|U|t+R_d$. Compare with extrema over the actual superlevel polygons, their area and the water left behind the exact trailing line. Also compare the water and vector discharge to the reference using nodal plan-area weights. Divide the integrated depth error by $W$ and the discharge error by $W\sqrt{gH}$. These are distinct from the conservative ledger and the independent triangle accounts.

**Falsifier.** If the trailing support fails to retreat even as the exact trailing line moves forward on the finest grid at both clocks, reject the mechanism for that support. Retain the separate 1 mm result and quantify the water in any wake. Positive storage is never deleted, the draining bound removes only a fraction at a time and the kinematic reach on level ground lacks a recession law. Vanishingly thin residual water could therefore leave an expanding positive footprint even when the depth error decreases.
