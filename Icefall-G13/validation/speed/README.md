# Shore solver replay

Revision B's implicit spreading operator formed two directed coefficients per face using the higher starting bed-plus-potential elevation. When those heights were equal, each row chose its opposite endpoint. A disagreement between endpoint mobilities broke the symmetry required by the conjugate-gradient method. At the 281115 development state just after the 60 m remesh, the old solver reached 900 iterations and its largest independently reconstructed residual was 0.47647 m, above the 0.015 m limit.

In revision C, the two directions use their arithmetic mean **only at exact ties**. This is the symmetric least-squares projection of those ambiguous rates. At equal levels the initial slope vanishes. Using an averaged conductance to permit later motion is a constitutive assumption. Non-tied faces retain the prior higher-endpoint mobility. The same supply limit, residual threshold and cap are retained.

The solver uses modified incomplete LDLᵀ as a preconditioner. Each elimination update without a matching graph edge is lumped into the diagonal inside the preconditioner. With full lumping this preserves the row sums. The actual diffusion system retains the original graph. The solver explicitly recomputes its residual before committing, and rejects a failed step. Its error bound applies to the implicit potential, prior to the separate supply-limited sediment transfer. It does not bound a later change to the island's geography.

## Evidence

Files in `evidence/solver` report these distinct tests.

- `step-profile.txt` records the revision B timing profile across eight consecutive 5,000-year steps of the 60 m stage, after an independent load of a stage 2 checkpoint. CPU profiling and kernel wall time are different measurements.
- `solver-parity.json` tests the first spread after revision B stage 2 at both 120 and 60 m with a 5,000-year step. Only the 60 m case is the regular next stage. Each input is reused for three calls per solver. Internal elevations are copied immediately before committing the transfer. A separate assembly over the original directed edges checks the residual of each solver under its own face law and also checks the old result against the corrected symmetry condition. The old result matches its uninstrumented counterpart to better than 0.000001 m. The two solvers have different face laws, so a small residual in each does not imply the same terrain. These single-step timing ratios are specific to those states and this host.
- `operator-stress.json` tests the two original 120 m and 60 m systems plus additional time-step and mesh-conditioning variants. The 20 m variants uniformly rescale lengths by 1/3 and areas by 1/9 on each 60 m mesh. This keeps the stiffness coefficients while decreasing the mass terms. They are synthetic stress cases. Actual 20 m formation has its own step log.
- `direct-controls.json` compares 12 small irregular test meshes with independent dense direct solutions at spacings from 120 m to 20 m. Each test also requires rejection of a deliberately one-iteration budget without touching the input bed or sediment. These are operator fixtures with artificial tie cases and no accepted geographic claims.
- `shoreface-test.json` tests the independent C++ nearest-shore candidate (`shoreface.hpp`). Its four averaging passes, contour placement, nearest-distance query and bounded potential are checked at all nodes against Python. This optional candidate is separate from the revision C timing and island evidence.

An exploratory large sparse direct solve was stopped for cost before completing. No results rely on it. Full-mesh residual checks and the smaller independent direct solves provide different evidence.

## Reproduce

Use the release root. The legacy source files are under `evidence/early/revisionB`. The optional replay step writes the two revision B histories through stage 2 to a **new** directory. It is unnecessary if the original inputs in `runs` are available. No command here edits a released island or a running solver.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B validation/speed/control.py
# Skip this next line and set OLD=runs if the legacy B checkpoints exist.
python -B validation/speed/from_b.py scratch-B
OLD=scratch-B
python -B validation/profile_steps.py "$OLD/281115/stage2.npz"
python -B validation/speed/sample.py kernel-data --runs "$OLD" --pitch 120 --step 5000
python -B validation/speed/sample.py kernel-data --runs "$OLD" --pitch 60 --step 5000
g++ -std=c++17 -O3 -march=native -ffast-math -fno-finite-math-only -shared -fPIC validation/speed/perf.cpp -o kernel-data/pc.so
python -B validation/speed/system.py kernel-data
python -B validation/speed/stress.py kernel-data --out evidence/solver/operator-stress.json
python -B validation/speed/shoreface_test.py kernel-data
```

The same compiler and arithmetic settings as the production build are recommended. Different compilers and virtual CPUs can alter timing, rounding and tie counts. Keep original evidence separate from a replay. No result here establishes the overall generation-time target.
