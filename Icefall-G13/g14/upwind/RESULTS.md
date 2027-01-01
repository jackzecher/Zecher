# Direction alone is insufficient

C1 · January 1, 2027 · [Plan](PLAN.md) · [All 12 trials with original and lagged controls](c1.json)

C1 asks which side of a sediment face is actually higher **after** spreading. A semismooth Newton method assembles the graph on the current sign pattern, solves a correction by preconditioned conjugate gradients and checks descent on the nonlinear potential. Each face has one signed transfer. The multiplier for cover is still lagged and the model still limits exports after the solve.

| F1 281115 step 73 vs native, largest change in bed (m) | Existing G13 operator | Lagged direction, tight solve | C1 current direction |
|---|---:|---:|---:|
| C++ target and contraction | 1.470796 | 1.470926 | 0.000045 |
| Array library dispatch | 1.587270 | 1.587361 | 0.000055 |
| Both | 0.455225 | 0.455100 | 0.000034 |

The tighter solve alone helps at steps 9 and 50. At 73 only the change of direction convention meets the tenfold reduction test in all three cases. This is a diagnostic on fixed inputs. It says nothing about later changes in source fields, terrain or ecology.

**Rejected for adoption.** The old export cap still overrides the result on 1,452 nodes at step 73. Peak difference between the potential prediction and the physically applied bed change is 20.985 m even while pre-cap residual is below 2 × 10⁻⁹ m. The committed residual is the defect in the original equation divided by cell area, with stiffness factors still present. It is not a geometric displacement or a volume of missing sediment. The global account closes even though the local governing equation remains violated. No six-stage run is warranted on this law.

Run after [R1 and the input probes](../portability/RESULTS.md). The tests include 40 densely solved cliques, analytic pair exchanges and a nearly level heterogeneous face. The small-mesh references test the uncapped potential except in the explicit limiter fixture.

    python -B g14/upwind/build.py runs/g14-upwind
    python -B -m unittest discover -s g14/upwind -p test_upwind.py
    python -B g14/upwind/panel.py runs/g14-upwind runs/g14-portability/shore runs/g14-upwind/c1.json
