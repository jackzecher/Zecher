# G13 control experiments

Run from the source root with the G13 shared library compiled. The optional half-step comparison is inexpensive and affects hydrology alone.

```bash
python validation/physics.py runs/281115/stage6.npz --half
python validation/physics.py runs/321492/stage6.npz --half
```

Every JSON file names its input seed, stage, geological year and archive SHA-256 digest. A report named stage2 describes intermediate terrain 1.2 million years before present. It cannot establish the condition of the final island. Keep successive stage NPZs together for the independent endpoint mass comparison. The archive is read without modification.

## What is exercised

A controlled experiment takes the actual irregular whole-island bed, material field, precipitation pattern and sea level from that checkpoint. Ice, imported debris and pending flow are removed. The production routing operator establishes the full set of tributaries and coastal outlet nodes. Every land cell follows its links to a verified marine terminal. Catchments sharing an outlet node are combined. Each scenario runs the production groundwater and runoff budget, discharge accumulation, channel erosion, connected lake settling and overbank deposition. Ground resistance stays fixed. The experiment deliberately omits uplift, sliding, renewed ice, wind, marine redistribution and bank migration to isolate the channel response.

The null, dry, baseline and wet trials start with empty stores. Rain multipliers are 0, 0.25, 1 and 1.5 over one year. Starting with the wet trial's final aquifer, apply 3× annualized input for a twelfth of a year, stop rainfall for one year, continue zero rainfall for 20 years, then restore baseline rain for one year. The rates are sensitivity tests, without a claim of reproducing a specific historical climate. The groundwater state carries between these latter intervals. Every fluvial intervention starts from the identical surface to isolate the supply response. The high-input case exercises the two representative overbank pulses. A discharge field and annualized pulses cannot reproduce an actual storm hydrograph. The optional 2 × 0.5 versus 1 year experiment checks water only. A convergence result for geological time steps and evolving landforms would require a separate experiment.

## How to read the residuals

The proposed M04 fraction is 0.001 applied to the largest of input, output and absolute storage change, plus a premeasured basin-specific absolute roundoff floor. The water floor uses a separate rainless year with 10 mm of stored groundwater. The fluvial floor uses an empty, isolated river system with no runoff or sediment feed over one year. Each floor remains fixed for all durations, which exposes small differences in numerical error in the longer depletion experiment. The critical basin is selected by largest absolute excess over its allowed error. Dry cells, negligible catchments and all failures remain in the results.

- Water input is effective precipitation. Output is independently evaluated evapotranspiration plus the actual terminal flow. Storage change is the difference between measured aquifer stocks. The independent reservoir check integrates a constant source and exponential recession, with clipping at the same pore capacity.
- Fluvial sediment input is erosion plus any transfer from another catchment. Output is deposition, the terminal load and transfer to other catchments. Overbank sediment can cross a low divide when the water surface is high. A temporary shared library built by the audit records these transfers at the individual settlement operation. No source in the production tree changes. The probe is accepted only if its numerical outputs exactly equal the native fluvial results, including all bed and sediment samples, flood tracers and budgets. The result that excludes transfers is always preserved for comparison. A mismatch leaves the primary balance without any observer credits. The probe requires the release GNU C++ flags and a compiler.
- The historical comparison uses a stricter zero floor for its arithmetic checks. Gross marine deliveries divided between grain classes are checked against separate measured deposits and exports. Historical water balance excludes any unexplained import from its source. Endpoints compare integrated bed, pending solid, debris on ice, accumulated overbank deposition, groundwater and ice inventory against the actual archived transfers between checkpoints. The ice comparison is provisional when node ocean status changes.
- A JSON report is a measurement record. Running the command successfully does not imply the tests passed. Consult each control's basin counts, active-set and sign diagnostics and archive transfer residuals. There is no aggregate M04 pass.

## Intermediate finding for 281115

On the stored stage2 island, all eight water controls close across 553 catchments. Empty stores with no rain or ice give exactly zero runoff and zero deposited overbank sediment. Arithmetic on the stagnant fluvial bed exports 3.29 × 10⁻⁷ m³ with maximum elevation change 2.52 × 10⁻¹² m. The baseline fluvial calculation transfers about 199 m³ across divides, rising to about 362 m³ in the wet test. The observational and native outputs agree numerically in every compared field. Accounting for transfers closes both basin balances. In the 20-year depletion interval, three basin sediment residuals exceed the original absolute floor plus relative tolerance. The largest excess is 5.19 × 10⁻¹² m³. This remains recorded as a failed numerical screen. The one-year and half-year hydrology tests differ by at most 2.22 × 10⁻¹⁶ m in final storage.
