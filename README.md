# Relay Trucking Lane Simulation: Dallas to Chicago

[![tests](https://github.com/Haripranay22/relay-trucking-simulation/actions/workflows/tests.yml/badge.svg)](https://github.com/Haripranay22/relay-trucking-simulation/actions/workflows/tests.yml)

A discrete-event simulation comparing **relay trucking** with **point-to-point long-haul** on the Dallas–Chicago lane. The relay nodes are Chouteau OK, Rolla MO and Pontiac IL.

## Model
- 4 segments (285 / 265 / 295 / 100 mi) at 55 mph, with hours-of-service-style rules: 11 h driving, then 10 h rest.
- 336 synthetic loads (12 per day each way, for 14 days) with random ready times.
- **Point-to-point:** one driver runs the full lane, takes the required rest stops, and spends nights away from home.
- **Relay:** home-based drivers work both ends of each segment. A driver hauls a trailer across the segment, waits up to 3 h for an opposing trailer to haul home (a loaded backhaul), and otherwise drives home empty (a bobtail). Trailer handoffs take 15–30 min.

## Results (seed 7, 48 drivers)
| Metric | Point-to-point | Relay |
|---|---|---|
| Avg transit time | 27.2 h | 23.0 h (−15%) |
| Trailer moving share | 63% | 76% |
| Driver nights away per trip | 3 | 0 |
| Empty-mile share | n/a | 6.8% |
| Longest driver shift | n/a | 13.7 h |

## Staffing sweep (`sweep.py`)
![Staffing sweep: avg relay transit and empty-mile share by total drivers](docs/staffing_sweep.png)

| Drivers | Avg transit h | Avg trailer dwell h | Empty-mile share |
|---|---|---|---|
| 24 | 159.6 | 141.0 | 4.1% |
| 32 | 84.4 | 65.7 | 5.0% |
| 40 | 37.8 | 19.2 | 5.1% |
| 48 | 23.0 | 4.3 | 6.8% |
| 56 | 20.5 | 1.8 | 10.6% |
| 64 | 19.6 | 0.9 | 13.3% |

Below about 48 drivers, trailers pile up at nodes. Above 48, dwell keeps falling, but more drivers return home empty. 48 drivers is the balance point.

## Run
```
pip install -r requirements.txt
python relay_sim.py    # writes load_results.csv, summary.csv, relay_sim.db (SQLite, git-ignored)
python sweep.py        # writes staffing_sweep.csv
python plot_sweep.py   # writes docs/staffing_sweep.png from staffing_sweep.csv
pytest -q              # runs the test suite (also runs in GitHub Actions)
```
`sweep.run_sweep(drivers_per_end=..., seeds=...)` returns one row per seed and staffing level, for multi-seed checks.

## Tests
`tests/test_sim.py` checks that all 336 loads complete at 48 drivers, relay average transit beats point-to-point, empty-mile share rises with staffing, results are deterministic for seed 7, and the committed `staffing_sweep.csv` matches what the code produces.

All data is synthetic and the mileages are approximate.
