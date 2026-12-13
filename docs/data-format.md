# Data format

Every dataset in this project ends up in the same format, whether it comes
from a public dataset, the simulated cell, or (later) the real bench. The
analysis code in `matlab/` only ever reads this format.

Each test run is two files with the same base name:

- `<name>.csv`: the time series
- `<name>.json`: metadata about the run

## Time series columns

| Column | Unit | Meaning |
| --- | --- | --- |
| `time_s` | s | Time since start of the run, starts at 0, strictly increasing |
| `voltage_V` | V | Cell terminal voltage (Klemmenspannung) |
| `current_A` | A | Cell current. **Discharge is positive**, charge is negative |
| `charge_Ah` | Ah | Charge removed since start of the run (positive when discharging) |
| `temp_cell_degC` | °C | Cell surface temperature (empty if not measured) |
| `temp_ambient_degC` | °C | Ambient or chamber temperature (empty if not measured) |

Why discharge positive: it matches the ECM equations used in the plan,
`V_t = OCV(SOC) - I*R0 - V1 - V2` and `dSOC/dt = -I / (3600*Q)`, so a
positive current makes voltage and SOC go down.

## Metadata fields

| Field | Example | Meaning |
| --- | --- | --- |
| `schema_version` | `1` | Bumped if this format changes |
| `cell` | `samsung_inr21700_30t` | Cell identifier |
| `source` | `kollmeyer_mendeley_9xyvy2njj3` | Where the data came from |
| `source_file` | `.../HPPC_25degC.mat` | Original file, relative to the raw folder |
| `test_type` | `hppc` | One of `capacity`, `hppc`, `ocv`, `drive_cycle`, `other` |
| `ambient_temp_degC` | `25` | Nominal test temperature, if known |
| `current_sign_flipped` | `true` | Whether the converter flipped the source's current sign |
| `n_samples` | `123456` | Number of rows |
| `converted_at` | ISO time | When the converter ran |
| `notes` | | Free text, e.g. warnings from the converter |
