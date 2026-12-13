# Cell test bench

Personal project: an automated test bench for single Li-ion cells.
It measures capacity, internal resistance (HPPC pulse tests) and the OCV-SOC curve,
fits an equivalent-circuit model (Ersatzschaltbildmodell / ECM) to the data, and
estimates state of charge with an extended Kalman filter (EKF).

The software comes first, on public datasets and a simulated cell. The real
instruments plug in later behind the same interface.

## How the pieces fit

```
public datasets ─┐
simulated cell ──┼─> Python converter / logger ─> common data format ─> MATLAB analysis
real bench later ┘                                (docs/data-format.md)  (OCV, HPPC, ECM, EKF)
```

- `python/ctb/`: data handling and (later) instrument automation, in Python.
- `matlab/`: modelling and estimation, in MATLAB (also runs in GNU Octave).
- `docs/data-format.md`: the one format everything is converted to.
  Current is **discharge-positive** everywhere.

## Status

| Step | What | State |
| --- | --- | --- |
| S1 | Data pipeline: converter, data format, quick-look plots | in progress |
| S2 | OCV-SOC and HPPC analysis | not started |
| S3 | ECM identification (1RC vs 2RC) | not started |
| S4 | EKF SOC estimation | not started |
| S5 | Simulated bench (SimCell, test sequencer, safety supervisor) | not started |
| S6 | Korad SCPI drivers | not started |

## Getting started

```
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                       # converter tests, use synthetic data
```

Then get the data (see `data/README.md`), convert it, and in MATLAB from the repo root:

```matlab
addpath matlab
overviewAll                  % one PNG per run in results/overview/
run = ctb.loadRun('data/processed/samsung_inr21700_30t/<subfolder>/<file>');
ctb.plotRun(run);
```

## Safety

When hardware arrives: single low-voltage cells only, fused, in a fire-safe container,
never charging unattended. The software safety checks are a test of the logic, not a
replacement for the hardware cut-off.
