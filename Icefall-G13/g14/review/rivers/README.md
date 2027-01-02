# River and waterfall test: code (work in progress)

Review-only code. It changes a private copy of the frozen I5 build, never the shared engine. Results are not in yet: nothing here is a claim.

**Question.** What do the riverbed, stream and waterfall items on the feature list need in order to form by themselves when points are 5 m or 2 m apart, and how often do they form beside 36 real 1.92 km squares picked at random?

**What is here**

| File | What it does |
|---|---|
| `mkriver.py SRC DST` | copies a finer-points build made by `../coast/mkbuild.py` and adds the river rules |
| `river.py`, `river.inc`, `river2.inc` | the rules, each switched on by one letter |
| `arm.py` | one run of the last 22,000 years with finer points inside one square |
| `riverfeat.py`, `tab.py` | counts 52 list items the same way on our ground and on real ground |
| `budget.py`, `same.py`, `shape.py`, `who.py` | which process raised or lowered the ground, what differs between two runs, roughness by scale |
| `test_*.py` | checks of each rule against the published formula or a case with a known answer |
| `bed/` | a separate flood model for gravel bars, pools and islands, with its checks |
| `real/` | how the 36 real squares were picked |

Paths come from two environment variables, `COAST_WORK` (a folder outside the repository) and `PY` (the Python to use).
