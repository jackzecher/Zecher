# Water retained behind a rising bed

1 January 2027 · [Protocol](T3.md) · [Original pulse failures](../grade/README.md) · [All 648 endpoint trials](pulse_data/pulse256.jsonl.gz) · [48 continuous checks](pulse_data/rates.jsonl.gz)

**A rising sill changes downstream water delivery.** All 24 supplied trees reached the end of their prescribed duration. Every one of the 72 internal links entered backwater in the event calculation. At 256 subdivisions, individual trees retained 14,749 to 336,611 m³. The lowest interval discharge relative to the original through-flow on a reach was 0.914. No water source was added. With the same pond geometry but no deduction for storage, the largest excess in the water book was 334,478 m³. That control's own final topography differs, so the amounts need not be identical.

**The original warning still fires.** In each of the three calculations at 256 subdivisions, 58 of 72 inland beds end with the receiver over 8 cm higher. The bed has been submerged. Each accepted surface is level through that pool or falling downstream, and through-flow is positive. An actual channel on another part of the island could divert instead. These trees offer only one possible path to the outlet.

## What converged

Maximum absolute errors across the 24 trees against an independent continuous integration of the same limiting equations. Bed error takes the worst individual reach. Water and export errors use whole-tree totals, with independent maxima in the three columns. Each power-of-two mesh spans the entire imposed duration, from 200 to 25,000 years depending on the fixture.

| Treatment | Parts | Bed (mm) | Water stored (m³) | Sediment exported (m³) |
|---|---:|---:|---:|---:|
| Split at onset | 1 | 151.435 | 13,811.36 | 2,898.95 |
| Split at onset | 16 | 12.361 | 1,127.88 | 197.31 |
| Split at onset | 64 | 3.227 | 294.71 | 49.61 |
| Split at onset | 128 | 1.633 | 149.28 | 24.87 |
| Split at onset | 256 | 0.821 | 75.04 | 12.47 |
| Fixed time grid, storage included | 256 | 0.823 | 75.20 | 12.50 |
| Split at onset, storage ignored | 256 | 85.687 | 2,136.75 | 631.82 |

The storage correction matters much more here than inserting event times in an otherwise coupled endpoint update. With one nominal interval, worst bed error is 161 mm on the fixed clock and 151 mm with events. Even a precisely located zero of the discrete equation is a poor clock for a coarse time step. The largest first-event timing error relative to the pre-existing continuous solution remains 0.493 years through 64 parts and falls to 0.246 years at 256. At that finest spacing the maximum whole-tree volume imbalance across event trials is 1.71 × 10⁻⁷ m³ for water and 1.27 × 10⁻¹⁰ m³ for solids. Water and solids can balance while the answer still has time discretization error.

## Checks and limits

[pond.py](pond.py) solves for the changes of all beds at once. Its Jacobian includes the dependence of downstream flow on the upstream water volume. [pulse.py](pulse.py) locates a new flooded reach by bisection and independently reconstructs the committed volumes at every reach. The event locator sees endpoint sign changes. It cannot exclude an unobserved crossing and reversal inside a trial. The fixed-grid arm applies the same storage equations without event subdivision. The intentionally unbalanced control uses the original flow in the transport law and records the resulting water deficit.

[rates.py](rates.py) separately derives a positive quadratic for deposition in a flooded reach and iterates the instantaneous rate of rise of the controlling sill. It takes no code from the implicit solver. The two adaptive integrations (RK45 and DOP853) differ by at most 5.86 × 10⁻⁹ m in bed height, 0.00047 m³ in storage and 0.00019 m³ in grain export. DOP853 agrees with the earlier first crossing times within 7.56 × 10⁻⁸ years. Both integrations assume these rising pools stay flooded after contact. The check rejects sampled re-emergence or significant negative cover. Neither integration validates natural settling speed, alternate channels or real hydraulic travel time.

The hand-derived two-reach control requires 20 m³ from a 2 cm rise over 1,000 m². Fully supplied, it spills exactly 48 m³/yr and passes 1,048 m³/yr at the outlet. With only 10 m³ available in ten years the full-spill calculation rejects the step. A finite filling phase is still needed there. A first double-precision finite-difference check lost the small dry cross derivative when subtracting large integrated work terms. Rechecking that same 1 µm displacement in 50-digit decimal arithmetic with the original tolerance passed. The 12 new unit tests cover both the geometry and river experiments.

## Reproduce

From Icefall-G13 with NumPy and SciPy, enable assertions. The first two commands read the small packet directly. Fresh output paths are required for regeneration.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
    p=g14/turnover
    python -B -m unittest discover -s "$p"
    python -B "$p/check_pulse.py" "$p/pulse_data"
    d=$(mktemp -d)
    python -B "$p/pulse.py" --maximum 256 > "$d/pulse256.log"
    python -B "$p/rates.py" > "$d/rates.log"
    python -B "$p/check_pulse.py" "$d/results" "$d"

The original input digest and pre-event reference are checked through the unchanged grade panel. Runtime here was roughly 2½ minutes for the 648 small-tree trials and 15 seconds for the two independent integrations on a shared host. Neither is an island formation timing.
