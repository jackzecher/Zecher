# Verification record • January 1, 2027

**462 unit tests passed in 37 groups. Two separate physical challenges failed.** The unit tests check software behavior, including rejection of deliberately invalid cases. The physical tests exercise assumptions in the model. The tests do not assign acceptance to a map. See the [unchanged requirements](../../SPEC.md) and [inventory](../coverage/README.md).

## What ran

[Suite report](../suite.json) lists 65 Python files that directly import unittest and 15 separately run drivers. Each directory runs in its own process. The runner rejects skipped tests, unexpected successes, expected failures and an empty result. The first aggregate attempt missed the LANDSO path in the shore tests and bypassed the standalone setup for the sediment observer. This caused a setup error and four name errors. Both groups passed after fixing the runner. No physical assertions changed. A [fresh rebuild](fresh.json) independently repeated these 21 tests. A second pass covered 458 tests. The final run included four new [comparison controls](../twins/test_contrast.py), with no skips or failures.

Start with the original G13 dependencies, a compatible C++ toolchain and a clean work directory under Icefall-G13. The relevant instrumented builds are disposable. Use fresh paths for the first three commands. Preserve any existing build by setting LANDSO and G14_REGOLITH to the appropriate absolute paths and changing those destinations too.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
    mkdir -p runs/g14-fabric runs/g14-regolith
    python -B g14/fabric/build.py runs/g14-fabric/build
    python -B g14/regolith/prepare.py runs/g14-regolith/build
    python -B g14/regolith/instrument.py runs/g14-regolith
    python -B g14/run_checks.py runs/g14-checks

The exact selection is in [the runner](../run_checks.py). It excludes the review branch. The original G13 release tests, population checks and interactive browser validations are separate.

## Separate drivers

The [individual run log](outcomes.txt) records label, exit code and elapsed whole seconds. The outer script continued after failed controls to collect all results. It does not give a combined pass. For this check the compiled V3a engine and interface snapshots were copied to a fresh test directory. The storage probes ran separately after the remesh tests. Full build, source checks and commands are in the [ice experiments](../till/README.md).

| Probe | Result |
|---|---|
| Original glacier flux | **Failed 23 of 40** mass or first-moment controls. [Original measurements](flux-stock.json) |
| Tighter numerical tolerance | 0 of the same 40 failed. [Sensitivity control](flux-tight.json). This does not repair the original run. |
| 120 m to 60 m transfer with sampled ice support | **Failed on both islands** for the archived stage-one samples. No permitted overlap for some stock. [Original failure records](remesh-1-500.json) |
| Stage-two transfer | The [other two samples](remesh-2-2500.json) passed this test. |
| Storage, 500 years at stage one | Both commands completed. [281115](storage-1-500-281115.json) and [321492](storage-1-500-321492.json). This does not demonstrate sustained evacuation. |
| Other ice tests | Archive check, column, contact, pressure, irregular geometry, basal, response and carrier probes completed. Read the [physical failures](../till/FAILURES.md). |
| Comparator, manufactured operators and pond staging | Comparator corruption tests, operator controls and the pond staging smoke test completed. The pond test did not rerun the optional whole release. See [pond review](../numerics/POND-REVIEW.md) and [numerical failures](../numerics/NEGATIVE-RESULTS.md). |
| Formation replay | Tested separately at three viewport sizes. See [browser record](../twins/test.json). |

The [field kit](../fieldkit/README.md) has a separate extraction and link check. The [first stage](../upwind/JOURNEY.md) documents timed-out experiments. Success at any one site, numerical setting or camera position does not establish frequency or physical validity across seeds.
