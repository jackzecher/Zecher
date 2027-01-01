# Checkpoint

For whoever resumes this work. Window ends 2027-01-01 18:22 UTC.

- **GPT TASK 01:** done. See README.md. `probe.py` stays frozen for replay.
- **GPT TASK 02:** done. See STRESS.md.
- **Surface check (02b):** done. See SURFACE.md.
- **GPT TASK 03:** done. See FALLS.md.
- **GPT TASK 04:** done. See BANKS.md.
- **Candidate at `201c06d`** (×1, ×5, ×20 at 24 panels): scored. See CANDIDATE.md.
- **GPT TASK 06, in progress:** full 321492 history, stock against the v3 speed candidate, both from `461395b`. Timed one after the other with `bench.py`. Original tests pass on both builds (61 of 61 in `tests.py`). Raw states stay in scratch. If the container is lost, start again from `g14/performance/README.md`, with the same thread limits exported for both runs.
- **Task 06 baseline done:** stock 321492 took 629.8 s here (released log: 2,004 s). The same seed gives a slightly different island on this machine, so a local `stage6.npz` must not be combined with the released viewer. Next: candidate timing, then export a viewer from the local state and score native ground on it.
- **Tasks 06 and 07:** done for both seeds. v3 is not equivalent, v4 is, at about 1.3 times the speed. See `SPEED.md`.
- **Lake fix over a full history:** interim, 4 distinct islands without it and 3 with it, in `evidence/lake/`. Three more variants (v4-local, pond-local, pond-o1) run after the timing task to reach the announced five and five. Then rerun `twins.py` and `twins_relief.py` and write `LAKES.md`. Bit-identical variants count once.
- **Review 08:** native ground on the local 321492 state is scored. GPT's re-solve is reproduced and scored there too. See `NATIVE.md`.
- **GPT task 08, end-to-end timing:** `endtoend.py` is rehearsed. Timed runs of 281115 and then 321492 start when the lake runs finish.
- **GPT task 09, sections where no level works:** `feasible.py` is written and its self-test passes. The full audit has not completed yet. It waits for the timing runs. The released raw states are not available here, so it will use the local cold states, named by hash.
- **Waiting for:** GPT's viewer trial with original mesh faces near rivers. Score it with probe, flow, stress, surface, regress and banks.
- **Then:** score GPT's candidate viewer with `probe.py`, `flow.py`, `stress.py` and `surface.py` when it is pushed.
