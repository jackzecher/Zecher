# Icefall · matched relief viewer

[Prespecified views](PLAN.md) · [What changed in F1](../fabric/README.md) · [Independent angle and film review](../oblique/README.md)

The two standalone HTML files each contain two complete final triangulations. Switch between G13 and F1 with the reticle at a fixed east/north location. Orbit and pan to explore, compare true face normals with interpolated lighting, or inspect the extracted fields. The controls are in the question-mark panel. Loading needs WebGL 2 and a browser with gzip decompression streams. An offline local file is sufficient. Allow memory for **both** meshes.

![281115 F1 basin in the revised offline viewer](evidence/281115-1280-F1-5.jpg)

[Phone overview](evidence/281115-390-overview.jpg) · [321492 steep reach](evidence/321492-1280-G13-4.jpg)

| Island | Original vertices | Experimental vertices | Largest browser interpolation discrepancy over both fields |
|---|---:|---:|---:|
| 281115 | 857,360 | 856,221 | 0.579 mm |
| 321492 | 700,298 | 708,802 | 0.544 mm |

Discrepancies are upper rounded values on 128 sampled control coordinates per variant. Coordinates have millimetre packing, with less than 0.5 mm error on each axis. This is representation fidelity. The smallest nominal pitch is **20 metres**. A smooth normal, false color or a tiny reticle cannot add terrain detail. The probe reports nearby annual discharge, not observed water or a waterfall. The undersea coloring is illustrative. Compare bed height with water and ice inventories before interpreting apparent terrestrial landforms.

## What failed and changed

The first version sampled terrain along the camera ray. Intervening triangular facets could hide the aim point. It could also change range when a steep view forced a higher angle. The revised camera intersects projected triangles along the sightline, checks the endpoints of the clipped segments, and tilts above both surfaces at fixed range. The old mobile preset bar also overflowed at 390 px when the new all-controls test was applied. It is now a two-row grid. The original script and styles remain in replay for comparison.

76 distinct browser checks across two islands and two viewport sizes, including all presets and both histories, completed offline in Chromium 158.0.8127.0 using SwiftShader. Each pair retains east, north, range and pitch when the history changes. The 803 requested poses and their actual angles are recorded in [281115](evidence/281115-sweep.json) and [321492](evidence/321492-sweep.json). These are numeric camera checks, not 803 screenshots. Adjacent pixels can still hit very different ground at grazing angles. The browser run does not establish frame rates or memory safety on a phone.

## Repeat

Generate and score both histories using [the matched runs](../fabric/README.md). The score directory must contain G13-281115/score.json and its three counterparts. Packing checks each source file against the archive hash in its own score. Separate source roots are intentional. Browser checks require Pillow, Playwright and Chromium. Set ICE_CHROMIUM to a compatible executable if it is outside Playwright's browser cache.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    out=runs/relief
    for seed in 281115 321492
    do
      python -B g14/landscape/pack.py "$seed" "$out" --key G13 --root /path/to/G13/release --scores runs/g14-fabric
      python -B g14/landscape/pack.py "$seed" "$out" --key F1 --root runs/g14-fabric/output --scores runs/g14-fabric
      python -B g14/landscape/pack.py "$seed" "$out"
      python -B g14/landscape/verify.py "$out" "$seed"
      python -B g14/landscape/verify.py "$out" "$seed" --mobile
    done

[Release logs](evidence) include source and mesh digests, control samples, camera coordinates and the SHA-256 of each complete checked HTML. The angle factorial in the independent review was captured on the earlier build. The separate verifier checks the revised geometry.
