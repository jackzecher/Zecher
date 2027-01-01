# Working on Island Skeleton

Use this guidance for both Claude and Codex. The owner decides when to resume development. Repository setup alone leaves the simulation paused.

## Read first

1. Read [SPEC.md](Icefall-G13/SPEC.md) for the scientific requirements and original tests. The handoff continues the existing G13 project, which inherited G12. Record the original clean-start requirement as unmet. No particular model or platform is required to read or review this repository.
2. Read [RESULTS.md](Icefall-G13/RESULTS.md) and [the checklist](docs/Icefall-G13-Checklist.md). The provisional ranges are research hypotheses. Never use them as quotas, placement rules, seed selectors or score adjustments.
3. Read [the build and test instructions](Icefall-G13/README.md). Run project commands from Icefall-G13. The final viewer uses controls, and its measurements are in evidence/controls. Earlier reports describe other reconstructions.

## Collaboration

When asked to implement a change, branch from the current `origin/island-skeleton` on a separate topic branch, for example `claude/river-contact` or `codex/river-contact-review`. Review outstanding changes before editing shared code. Keep the baseline reproducible. Target pull requests at `island-skeleton`. Leave `main` and the NatureWalk branches alone. This is a public branch, so keep credentials, personal information and private links out of commits. Include the hypothesis, failing example, test commands, seed and scale, runtime, before-and-after evidence and any regressions. Keep large raw states outside ordinary Git. There is no live deployment step in this repository.

## Scientific priorities

- Separate generation, observation and display. Preserve physical units and mass accounting. Diagnose the underlying process before altering the model.
- Preserve mature lowlands and cliffs. Examine grassland connectivity, sediment-built deltas, channel continuity, and sustained waterfall supply and free flight. Do not carve a desired outcome into a particular location.
- Compare matched scales with real elevation data and photographs. Include unremarkable and randomly sampled places. Keep development seeds separate from held-out evaluation.
- Report capability and population frequency separately. Preserve negative findings and distinguish absent features from absent detectors. A rendered detail has no demonstrated formation history unless there is independent supporting evidence.
- Record formation time separately from export, review and development. The per-island target is about 15 minutes. Preserve the tests when optimizing.
