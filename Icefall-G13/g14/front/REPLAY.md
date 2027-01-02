# Reproducing the moving shore tests

From Icefall-G13, check public records without a compiler or release archive.

    python -B g14/front/review.py --controls
    python -B g14/front/review.py
    python -B g14/front/energy_check.py

Use standard Python 3.10 or later with assertions enabled. A successful check verifies the numerical record, including observed failures. It does not certify the flow model.

## Inputs and build

For physical reruns, restore the development inputs and the exact mesh archives under runs/g14-transport/pond and runs/g14-transport/conditioned as described in the [shared-depth replay](../join/REPLAY.md) and [transport replay](../transport/REPLAY.md). Preserve the existing public evidence folders. The terrain loader checks each mesh file against its old SHA-256 signature before using it. The same two inlet legs, daily samples, conditional head ceilings and original donor bounds remain in effect. There is no sediment exchange in this trial.

Use a C++17 compiler named g++, Python, NumPy and a little-endian x87 extended type with 63 explicit fraction bits padded to 16 bytes. Plotting requires Matplotlib and Pillow. [The generator](build.py) applies checked replacements to the [previous extended kernel](../join/extended.py). It creates a library in a separate working directory. The emitted code uses the existing [fields](../join/state.hpp) with ReachI and ReachJ appended after MaxFlux on each face. The optional first-update mode exits immediately after recording the first accepted time.

Use fresh output and work directories. From the project root, run these commands sequentially.

    set -e
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    export NUMEXPR_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
    work=runs/g14-front
    out=$work/replay
    mkdir -p "$out"
    python g14/front/suite.py --evidence "$out"
    python g14/front/facets.py --evidence "$out"
    python g14/front/test_front.py -v
    python g14/front/dispatch.py --evidence "$out"
    python g14/front/survey.py --evidence "$out"
    python g14/front/recede.py --evidence "$out"
    python g14/front/microscope.py --evidence "$out"
    python g14/front/corner.py --evidence "$out"
    python g14/front/figures.py --evidence "$out"
    python g14/front/review.py --evidence "$out"
    python g14/front/energy_check.py --evidence "$out"

The independent regression tests use the published source hashes. The main study uses hashes of the newly generated records. If interrupted between cases, use the same dispatch command with the additional flag `--resume`. It requires the same matrix and resumes from the persisted count and elapsed time. It does not permit resumption after a final manifest. The registered limit governs starting a case. A slower host, insufficient space or sensitivity near the dry front can change how far the study gets. Different floating-point libraries may change the history on a fixed grid.

The synthetic disk is a separate control. The final passive observer reads the elapsed field budget and the original peak identities. It demands matching state and step-work hashes for both histories. In the recorded run, the primary field integrations took 2,609.38 elapsed seconds and the two passive replays together took 9.60 s. Peak resident use reported by the control suite was 206,260 KiB, the terrain integrations 49,984 KiB and the survey 68,760 KiB. Local generated code, step summaries and state archives together occupied about 12 MiB. These timings and memory observations are host-dependent.

## Reading the archive

The [matrix](evidence/matrix.json) preserves the original order, sources, inputs, build and control digests. The [manifest](evidence/manifest.json) preserves every listed outcome. The [observer index](evidence/survey.json) records output counts and SHA-256 digests. Each local snapshot contains vertex, triangle, face and interval arrays at 1, 10, 30, 120 and 180 s. Array hashes use the ten value bytes per extended number in C order, omitting uninitialized padding. The work hash uses the same convention for the step trace. Decimal evidence tables use binary64 summaries. A displayed zero can include smaller positive amounts. The solver, contact and budget tests run before this conversion.

* The [controls](evidence/controls.json) include measured floors, reversal, rotation and translation. The [polygon observer](evidence/geometric.json) records maxima from independent affine subdivisions. Closed controls are recorded before calibration, so their raw failure counts use no absolute floor.
* The summary tables use capitalized Admitted and Exported for 180 s totals. Lowercase exported, wet and stored refer to 120 s, and late rates to 30–120 s. The old and fixed prefixes use matching historical moving and fixed-bed records from transport. The join prefix uses the previous shared-depth terrain histories.
* The book tables record integrated quantities for the interval ending at the indicated time. Lengths, volume, discharge, impulse per density and energy per density per gravity use m, m³, m³/s, m⁴/s and m⁴ respectively. The independent largest errors, signed balances, smooth and wall-inclusive pressure counts, head violations and local work all retain their own scales.
* Extremes give the complete water and momentum accounts on four selected triangles per interval, with ties and repetitions preserved. Positive residual is net inward transfer minus storage increase. The three sides list the original face number, boundary condition, inward and outward amounts, signed inward impulse and final wet geometry. The out and store tests identify maximum deficits, possibly zero.
* The step tables aggregate the [work decomposition](../join/ENERGY.md) for all updates and for positive defects. The peak columns preserve the full largest signed step. GeometryNew includes triangles where at least one formerly dry vertex gains water. The arrivals table uses first accepted contact at a nonadjacent exit vertex, with both the decimal depth and its logarithm. Thresholds use connected water at the five observation times and thus answer a different question.
* The cut tables list the limiting edges of both steady head bounds at shutoff. Each record belongs to one linear piece. The fixed and segments tables follow the original pond partition across all five intervals at both clocks whenever available. Motion here is a rate. The [supplementary split](TRIALS.md#where-could-the-physical-triangles-get-the-water) in book uses an integrated amount.
* Native tables sum each group of subdivisions into its original terrain triangle. The 1 mm area and volume observations apply at 120 s only. In the pairs table differences use the second trial minus the first. Compare the storage vectors by L1 distance divided by the larger inventory. Total variation compares separately normalized volumes or boundary exports. Stations retain the three historical cross-sections plus their former donor. Blank entries denote unavailable or undefined measurements.
