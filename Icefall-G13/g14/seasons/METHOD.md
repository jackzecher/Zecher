# From a weather sequence to the sea

[Registered questions](PLAN.md) · [Weather audit](evidence/weather.json) · [Annual control](../supply/README.md)

This is a response experiment on the two old histories. The aquifer is mobile and the snow, freshwater stores and remaining ice change each day. The solid surface, ice geometry, outlet network, dividing ridges and width of each spill are fixed. No weather or threshold is chosen from river outcomes.

## Forcing

* Regional analogues are the [NIWA Southland climatology](https://niwa.co.nz/sites/default/files/Southland_Climate_WEB.pdf) tables 6, 9, 10, 11 and 12 and [WMO 2118](https://worldweather.wmo.int/en/city.html?cityId=2118) normals. The 1981–2010 daily minimum and maximum temperatures determine a smooth annual anomaly and an intraday range. Preserve G13's 10.3°C coastal mean and 6.2 K/km lapse rate. A Gaussian anomaly with assumed lag-one correlation 0.6 accounts for the remaining variance of the G13 4.6°C scale. It is independent of storm arrival, an acknowledged weakness. Compute positive degree days by integrating the daily sinusoid rather than applying a second random daily temperature perturbation.
* The first-order occurrence chain and wet-day gamma family follow the approach of [Richardson (1981)](https://doi.org/10.1029/WR017i001p00182). Monthly marginal probabilities use the individually rounded station wet days. For adjacent-day occurrence correlation parameter φ the dry-to-wet probability today is p(today) − φ p(yesterday). From wet, add φ. Solve for the long-spell frequency with the full 365-day transition sequence, including months which straddle a dry spell. Wet amount is 1 mm plus a gamma variate. Account for occurrence covariance before estimating a common shape from relative monthly decile spans. This mixes a long-record spread with modern normals. It collapses precipitation under 1 mm into dry days.
* Divide the analogue's event depths by the sum of its published monthly means. The expected annual field **on the island** remains the original terrain-driven precipitation, to floating-point roundoff. Split the original five storm directions into independent orographic fields with the same background moisture. Multiply all directions by the same local factor to retain their archived annual mean, then interpolate. Save the distribution of these factors. This holds the original spatial mean fixed for comparison. It does not validate the storm physics or subgrid precipitation.
* The first 2,000 synthetic station years reproduce 184.41 wet days/year and 0.3815 long dry spells/year. These helped determine the parameters. An independent check fails in the upper tail. The simulated median and 95th percentile of annual maximum daily totals are 369 and 602 mm. The published two- and twenty-year **rolling 24-hour** levels are 326.5 and 489.9 mm. A fixed-day maximum would ordinarily be lower, so the overestimate warrants investigation. No station depth is copied directly into an island. Keep S1 intact with all 5 years. Seed and sequence length jointly determine the draw.
* The next weather test will evaluate positively correlated amounts during persistent storms. Estimate event variability from the monthly spread with the new covariance. Check the entire 2–50 year 24/48/72-hour surface and the monthly distribution, never optimize against generated river length or desired waterfall power.

## Storage and exchanges

1. Rain-snow transition is linear across a 2 K band centered at the legacy 1.3°C. Snow receives the first available heat, then ice. The inherited water-equivalent degree-day factors (4.5 and 7.2 mm/K/day) and density ratio 0.9 are held fixed. Ice thinner than the 5 m formation mode boundary is outside this accounting. There is no replenishment by glacier motion or avalanching. Report finite stock drawdown.
2. Use a [conceptual HBV-style soil bucket](https://www.smhi.se/download/18.18f5a56618fc9f08e832c5ef/1717804233132/RH_4%20The%20HBV%20model%20%E2%80%93%20its%20structure%20and%20applications..pdf). Integrate dS/dP = 1 − (S/FC)² analytically. Evapotranspiration reaches the projected rate at 70% capacity. The assumed holding depth is 15 mm plus 150 mm/m of loose cover to 1 m. Partition released water with the original cover response and a climatological precipitation denominator. Potential evaporation uses G13 elevation and soil dependence with seasonal solar and temperature weighting at 46.7°S. No rooting storage or root uptake over standing water or glacier ice. No sublimation calculation.
3. Start from the distributed equilibrium. Each aquifer cell stores a volume anomaly about saturation. Specific yield varies with the same loose-cover fraction from .02 to .20, a sensitivity assumption consistent with the contrast between fractured and coarse material, not local measurements. See [USGS on drainable porosity](https://water.usgs.gov/ogw/gwrp/methods/wtf/estimating_sy.html). Route the surface excess from recharge to seepage. Relax each adjacent pair toward equal head over the step, freezing the upstream transmissivity for that pair. The difference of heads decays exponentially with harmonic conductance times summed inverse storage areas. A receiver that reaches saturation sheds further inflow. Ocean and standing heads only receive. Reverse the sweep each substep. Splitting errors near saturation and highly conductive flats could be substantial, even when total volume is conserved. Summing absolute cross-divide flow can count water repeatedly.
4. Accumulate surface flow in the native topological order, stopping at first marine receivers. Pool connected, equal-stage pond nodes on each outgoing route. Storage below spill uses integrated native prism volume and constant plan area for evaporation. Above spill, use a backward-Euler broad-crested rating with assumed SI coefficient 1.6 and the width of the actual dual face at the outlet. Multiple outlets and internal relief remain approximations. The fixed sill head for aquifer drainage does not track pond stage. No separate within-day river travel delay or groundwater loss from streambeds is modeled. Daily Q is a mean over one day, even where there was no water for part of that day.

## Reproduce

Use the two G13 archives corresponding to the annual experiment. From Icefall-G13 with one numerical thread per library, run the [supply comparison](../supply/README.md) before the following commands.

    python -B g14/seasons/test_daily.py
    python -B g14/seasons/weather.py
    for s in 321492 281115; do
      python -B g14/seasons/run.py release runs/g14-supply runs/g14-seasons/primary "$s"
    done

Use separate destinations for changed settings. Ten controls check hydrostatic rest, paired direction, drainage, storage, root and temperature limits, a two-outlet graph and the weather marginal law. The first survey uses only the last three April–March years. All five are persisted. Days and years share meteorology and evolving storage and cannot be counted as independent islands. The observed station maximum comparison is a failure of the first weather specification, regardless of favorable river outcomes.

## Storm persistence test

[Raw 2,000-year comparisons](evidence/memory.json) and [the snow-transport experiment](ICE.md) retain both seasons and failed tests. The wet-day sequence and temperatures are identical within each pairing. Within wet spells this test models consecutive standardized gamma amounts by retaining a beta-distributed proportion of the previous amount and adding a gamma innovation. See the [beta–gamma autoregressive construction](https://www.tandfonline.com/doi/abs/10.1080/15326348908807096). For shape a, retention has shapes ρa and (1−ρ)a, innovation shape is (1−ρ)a. New spells draw the full marginal independently. Common ranks come from S1. Within each month the lag-k covariance of excess amounts has the factor ρ^k times the probability that all k+1 days were wet. Account for that when estimating monthly spread.

Mean absolute relative deviation across five return periods, 2–50 years, against Southland Table 11 at Milford Sound. Model blocks are daily, not subdaily sliding windows. Disagreement is a diagnostic. Joint uncertainty and observational period mismatch prevent a formal gauge test.

| Wet-day memory ρ | One day | Two days | Three days | Monthly relative decile RMSE |
|---|---:|---:|---:|---:|
| S1, 0 | 21.42% | 7.26% | 2.65% | 0.064 |
| 0.25 | 6.32% | 8.38% | 8.71% | 0.071 |
| 0.50 | 27.85% | 7.77% | 3.11% | 0.067 |
| 0.75 | 45.98% | 25.42% | 13.15% | 0.071 |

The apparent one-day gain at 0.25 comes with worse two- and three-day estimates and a lower 24-hour two-year estimate of 292 mm, compared with 326.5 mm in the reference and 369 mm in S1. We keep S1 in the primary trial and 0.25 only as a weather sensitivity. There is no new calibration against the river outcomes.
