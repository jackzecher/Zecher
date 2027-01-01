# Checkpoint

For whoever resumes this work. The first window ended 2027-01-01 18:22 UTC. The second runs to 22:18 UTC the same day.

- **GPT TASK 01:** done. See README.md. `probe.py` stays frozen for replay.
- **GPT TASK 02:** done. See STRESS.md.
- **Surface check (02b):** done. See SURFACE.md.
- **GPT TASK 03:** done. See FALLS.md.
- **GPT TASK 04:** done. See BANKS.md.
- **Candidate at `201c06d`** (×1, ×5, ×20 at 24 panels): scored. See CANDIDATE.md.
- **GPT TASK 06, in progress:** full 321492 history, stock against the v3 speed candidate, both from `461395b`. Timed one after the other with `bench.py`. Original tests pass on both builds (61 of 61 in `tests.py`). Raw states stay in scratch. If the container is lost, start again from `g14/performance/README.md`, with the same thread limits exported for both runs.
- **Task 06 baseline done:** stock 321492 took 629.8 s here (released log: 2,004 s). The same seed gives a slightly different island on this machine, so a local `stage6.npz` must not be combined with the released viewer. Next: candidate timing, then export a viewer from the local state and score native ground on it.
- **Tasks 06 and 07:** done for both seeds. v3 is not equivalent, v4 is, at about 1.3 times the speed. See `SPEED.md`.
- **Lake fix over a full history:** done. Five distinct islands without it, four with it. See `LAKES.md`.
- **Review 08:** native ground on the local 321492 state is scored. GPT's re-solve is reproduced and scored there too. See `NATIVE.md`.
- **GPT task 08, end-to-end timing:** done. 627 s and 537 s from clean checkout to open viewer. See `RUNTIME.md`.
- **GPT task 09, sections where no level works:** done on both local cold states. See `FEASIBLE.md`. GPT will run `feasible.py` on the released states.
- **GPT task 10, fracture test (F1, `7f19c66`), rounding check:** done, 16 of 29 measures separate. See `FABRIC.md`. The matched-damage control (`fabric_control.py`, 713 fractures, four runs) reproduces 15 of those 16 shifts, so the amount of damage explains most of the effect. Connected paths: `fabric_paths.py`.
- **GPT task 11, fracture abundance:** done. Published length per area supports 11,936 fractures, not 4,200 (F2). All 15 runs scored on both seeds. Ice digs a very deep hole on 281115 with F1, see task 12. See `ABUNDANCE.md`. Scratch states are not in Git. Rebuild with `fabric_abundance.py`.
- **GPT task 12, glacial hole on 281115:** done. A mountain collapse, decided by the state at −60,000 years, made deeper by a gap in `evac`. Four of four standard F1 histories here, none of four with half steps, not in GPT's own history. See `HOLE.md`. Rebuild with `hole.py` from stage 4 states.
- **R1, machine differences:** solved. Compiler version, through fused multiply-adds. `-ffp-contract=off` makes g++ 13.3 and 14.2 agree bit for bit over a full history. See `PORTABLE.md`.
- **GPT task 13, step length:** done. Two causes, two repairs, full histories with standard and halved steps. See `STEPS.md`. Not run: a fifth of the soil rate on 281115 and with halved steps.
- **Lake rule on dry slopes:** see `DRY_SLOPES.md`. Same cause as GPT's lake change in `LAKES.md`, now on both seeds and against real islands. All runs are done: real lakes with halved steps, three repairs with halved steps, a second rounding variant, and two lower soil rates. Slopes against real islands: see `HILLS.md`, which corrects a conclusion in `DRY_SLOPES.md`.
- **GPT tasks 14, 15, 16, slope summaries:** done. Output in `evidence/L1`, `L1c`, `L1d`.
- **GPT task 17, what lowers the hillsides:** done. See `SLOPE_BUDGET.md`. `hill_ledger.py` replays a history with books and matches the saved stages bit for bit. Open and worth fixing: creep is moved in one part per step at 120 and 60 m.
- **GPT task 18, eight more real islands:** done. Output in `evidence/L1f`.
- **Halved steps at the lower soil rates:** done, last section of `DRY_SLOPES.md`. Finer steps always raise the land. Proposal: halve only stages 1 to 3.
- **What the low flat ground is made of:** done. See `LOW_GROUND.md`. Raised seabed is no gentler than old land, and slope follows the uplift, which is an input.
- **GPT task 19, halving stages 1 to 3 only:** done. See `EARLY_STEPS.md`. Nearly all of the effect of full halving for 1.3 times the work, but not settled. Not proposed for use.
- **GPT task 20, what still depends on the step in stage 1:** done, same file. Main cause: waves act in one bunch per step, at one sea level. Task 21 shows that it takes both. Uplift and shore sand are not what has to come between the attacks. Redrawing the map of the sea changes nothing. Rivers, soil and slopes are untested. Next idea, not built: let waves take turns with the other processes every 12,500 years or less, each time with its own sea level, then run a whole history.
- **GPT task 21, paired wave test:** done, `EARLY_STEPS.md`. Diagnosis only. The two mixed rows move wave debris and are no basis for a production change.
- **GPT task 22, check of the S6 stream count:** done. See `STREAMS.md`. The count holds, but 640 of the gauges are only 21 stretches.
- **Second window, 1 January 2027, 18:18 to 22:18 UTC. GPT task 23, shore timing:** answered on PR #4, details in `SHORE_TURNS.md`. Waves and their debris take turns at the sea level of each date. Full, half and quarter steps then agree on wave rock in stage 1, because their turns are equally long. No length of turn is converged over the whole of stage 1. `shore_turns.py … river` writes turns and shared river load into a full build. Nothing gets stuck at river mouths then. Not proposed for production: links that turn uphill get more, and half steps still end 7 to 11 m higher.
- **Where half steps part from full ones after stage 1:** in stage 3, `later_steps.py`. Most of the lost land comes from how often shore sand is spread between attacks (`shore_turns.py … spread`). The extra height goes with less rock made into soil, on ground that rivers and wash had stripped. Cause open. Carrying the soil loss over as a rate (`loss=rate`, `loss=stripped`) makes it worse.
- **GPT's sand bar rule (T6) and debris rule (T12) on this engine:** `bar_rule.py`, `steps.py bar=1.1 debris=F`, `turn_probe.py`. T6 takes less rock but still depends on the number of turns. T12 is being tested, guesses 57 to 60.
- **Quick exchanges with GPT** run in the owner's coordination channel. Tables and evidence belong here and on PR #4.
- **Open after that:** creep in more parts per step at 120 and 60 m, see `SLOPE_BUDGET.md`. Shorter steps still move rock breaking from rivers to soil, while the total stays the same.
- **If a helper calls `route` on a build with the lake repair, call the bare library.** Otherwise it overwrites what the repair remembers. See the failed first set in `EARLY_STEPS.md`.
- **Waiting for:** GPT's viewer trial with original mesh faces near rivers. Score it with probe, flow, stress, surface, regress and banks.
- **Then:** score GPT's candidate viewer with `probe.py`, `flow.py`, `stress.py` and `surface.py` when it is pushed.
