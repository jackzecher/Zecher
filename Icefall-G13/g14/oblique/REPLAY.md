# Reproducing the visual checks

Run from Icefall-G13 with Python 3.11+, NumPy, SciPy, Pillow with WebP and DejaVu Sans, ffmpeg with H.264 support, and the project dependencies. Browser captures need Playwright and WebGL 2 in Chromium. Set ICE_CHROMIUM if using an external executable. Run without Python optimization so all assertions execute. Only the two named development histories are inputs. No new island generation is needed if the matching source archives exist.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    python -B g14/oblique/test_oblique.py -v
    python -B g14/oblique/oblique.py
    python -B g14/oblique/anchor.py

The controls require [B1](../../validation/reference/benchmark/README.md), [the registered topographic inputs](../terraincheck/evidence/inputs.json), and the four output directories of [fabric](../fabric/README.md) at `runs/g14-fabric/{G13,F1}-{281115,321492}`. Each contains the 60 m support archive. The [site coordinates](../terraincheck/evidence/sites.csv) are frozen. The renderer writes all eight lighting and diagonal combinations. Only the four NE–SW splits are kept here. Opposite splits can be regenerated. The data hashes and all positions are in [fields.json](evidence/fields.json) and [windows.csv](evidence/windows.csv).

## Films

Place the two matching original G13 seed folders at `release`, or set G13 below to their parent directory. These are large local inputs. The required files are stage6.npz and stage6-hist.npz. F1 uses `runs/g14-fabric/output`. The encoded files, dates and playback records go under `runs/g14-fabric/films`. Archive identity checks intentionally fail on different numerical sources. Compare [hashes](evidence/holds.json) before making a pointwise comparison. Movie hashes can vary with the encoder.

    G13=release
    python -B g14/oblique/holds.py --old "$G13"
    python -B g14/oblique/flanks.py --old "$G13"
    python -B g14/oblique/traces.py --old "$G13"

## Viewers

Use the matching [landscape packer](../landscape/pack.py) with the same inputs and scores. Keep each pair's two JSON and compressed payload files beside the HTML. The revised viewer and new logs go in `runs/g14-candidate`. The old viewer, its logs and the fixed angle captures go in `runs/g14-landscape`. Some project copies may already have these files. For a fresh replay with both pairs already packed in the candidate folder, run the revised browser checks and reconstruct the historical baseline in a separate empty folder.

    for seed in 281115 321492
    do
        python -B g14/landscape/verify.py runs/g14-candidate "$seed"
        python -B g14/landscape/verify.py runs/g14-candidate "$seed" --mobile
    done
    python -B g14/oblique/legacy.py restore
    python -B g14/oblique/legacy.py capture
    for seed in 281115 321492
    do
        python -B g14/landscape/angles.py runs/g14-landscape "$seed"
    done

[Legacy replay](legacy.py) exists because the old viewer violates the new range and navigation checks. It only records the relevant old controller states and frames. It cannot certify a revised viewer. It substitutes the [original JavaScript](../landscape/replay/original-range.js) and [CSS](../landscape/replay/original-range.css) in the revised archive and requires the SHA-256 of the original. If packing varies across environments, obtain the byte-identical source archives. The reconstruction and old pose roster were verified against the four existing browser logs. A small synthetic restore fixture also checks hash rejection and overwrite prevention. The optional historical browser capture path was not rerun. The reported measurements use the original browser captures. Replaying them will generate new JPEG and log hashes. The original JavaScript SHA-256 is `05210fb9c736c943038271c0050972a23d5966a04395716084e16b902b33f7d9`.

## Observers

    python -B g14/oblique/legacy.py verify
    python -B g14/oblique/sight.py
    python -B g14/oblique/edges.py
    python -B g14/oblique/shore.py
    python -B g14/oblique/capture.py
    python -B g14/oblique/edges.py --revised
    python -B g14/oblique/footprint.py
    python -B g14/oblique/aim.py
    python -B g14/oblique/capture.py --revised
    python -B g14/oblique/support.py

Outputs go under `runs/g14-oblique`. Review sheets and every per-pose intermediate are left in scratch. Compact results go in its evidence subdirectory. Compare the archived [original](evidence/before-sources.json) and [revised](evidence/after-sources.json) identities, [original](evidence/captures.csv) and [revised](evidence/revised-captures.csv) still registers and [control observer errors](evidence/geometry.json). Browser tests cover fixed viewports in emulation. They cannot establish speed or visual behavior on a physical phone.

## Failure handling

The geometric fixtures exposed a cardinal ray coincident with a boundary that the first edge observer could miss because of a tiny residual cosine. The observer zeros sine or cosine magnitudes below 10⁻¹⁵. The final fixtures include a collinear edge and nearby angles. The first synthetic projection case put the eye outside its tiny test mesh. Raising the synthetic view to 74° placed the full check inside that mesh. No island pose changed. The full independent edge observer checks every original default and stress maximum against the barycentric observer to 1 mm before any comparison. No result is a new G13 acceptance test.
