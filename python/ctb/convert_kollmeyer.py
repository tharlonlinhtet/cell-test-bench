"""Convert Kollmeyer/McMaster battery datasets (.mat files with a `meas` struct)
into the project data format.

Datasets this is meant for (download by hand, see data/README.md):
  - Samsung INR21700-30T  https://data.mendeley.com/datasets/9xyvy2njj3
  - Panasonic 18650PF     https://data.mendeley.com/datasets/wykht8y7tg
  - LG 18650HG2           https://data.mendeley.com/datasets/b5mj79w5w9

Assumed source layout (from the Panasonic 18650PF dataset; check against the
Samsung files when you first download them): each .mat file holds a struct
`meas` with vector fields such as Time [s], Voltage [V], Current [A],
Ah [Ah], Battery_Temp_degC, Chamber_Temp_degC. Discharge current is negative
in the source, so it is flipped to match our convention (discharge positive).

Usage:
    python -m ctb.convert_kollmeyer RAW_DIR OUT_DIR --cell samsung_inr21700_30t \
        --source kollmeyer_mendeley_9xyvy2njj3
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io

from .schema import write_run

# Our column -> candidate field names in the source struct (first match wins).
FIELD_MAP = {
    "time_s": ["Time", "time", "Time_s"],
    "voltage_V": ["Voltage", "voltage", "Voltage_V"],
    "current_A": ["Current", "current", "Current_A"],
    "charge_Ah": ["Ah", "ah", "Capacity_Ah"],
    "temp_cell_degC": ["Battery_Temp_degC", "Temperature", "Battery_Temp"],
    "temp_ambient_degC": ["Chamber_Temp_degC", "Chamber_Temp", "Ambient_Temp_degC"],
}

TEST_TYPE_PATTERNS = [
    ("hppc", r"hppc|pulse"),
    ("ocv", r"c20|ocv"),
    ("drive_cycle", r"udds|us06|hwfet|la92|nn|mixed|cycle"),
    ("capacity", r"cap|dis"),
]


def guess_test_type(name: str) -> str:
    low = name.lower()
    for test_type, pattern in TEST_TYPE_PATTERNS:
        if re.search(pattern, low):
            return test_type
    return "other"


def guess_ambient_temp(path: Path) -> float | None:
    """Find e.g. '25degC', 'n10degC' or '-10degC' in the file or folder names."""
    for part in reversed(path.parts):
        m = re.search(r"(n|-)?(\d+)\s*deg\s*c", part.lower())
        if m:
            value = float(m.group(2))
            return -value if m.group(1) else value
    return None


def _load_meas(mat_path: Path) -> dict[str, np.ndarray]:
    mat = scipy.io.loadmat(mat_path, squeeze_me=True, struct_as_record=False)
    if "meas" not in mat:
        keys = [k for k in mat if not k.startswith("__")]
        raise KeyError(f"{mat_path.name}: no 'meas' struct (found {keys})")
    meas = mat["meas"]
    return {name: np.atleast_1d(np.asarray(getattr(meas, name), dtype=float))
            for name in meas._fieldnames
            if np.asarray(getattr(meas, name)).dtype.kind in "fiu"}


def current_sign_looks_right(df: pd.DataFrame) -> bool:
    """With discharge positive, a current step up must pull the voltage down,
    so changes in I and V should be negatively correlated (I*R0 drop)."""
    di = np.diff(df["current_A"].to_numpy())
    dv = np.diff(df["voltage_V"].to_numpy())
    steps = np.abs(di) > 0.2 * np.max(np.abs(di)) if np.any(di) else np.zeros_like(di, bool)
    if steps.sum() < 3:
        return True  # nothing to judge (e.g. constant-current test)
    return float(np.corrcoef(di[steps], dv[steps])[0, 1]) < 0


def convert_file(mat_path: Path, cell: str, source: str, raw_root: Path,
                 flip_current: bool = True) -> tuple[pd.DataFrame, dict]:
    fields = _load_meas(mat_path)
    notes = []
    data = {}
    for col, candidates in FIELD_MAP.items():
        found = next((c for c in candidates if c in fields), None)
        if found is not None:
            data[col] = fields[found]
        elif col in ("time_s", "voltage_V", "current_A"):
            raise KeyError(f"{mat_path.name}: no field for {col} (tried {candidates}, "
                           f"have {sorted(fields)})")
        else:
            notes.append(f"no {col} in source")
    df = pd.DataFrame(data)

    # Drop samples where time does not increase (duplicated log lines etc.).
    t = df["time_s"].to_numpy()
    keep = np.concatenate([[True], np.diff(np.maximum.accumulate(t)) > 0])
    if not keep.all():
        notes.append(f"dropped {int((~keep).sum())} samples with non-increasing time")
        df = df[keep].reset_index(drop=True)
    df = df.dropna(subset=["time_s", "voltage_V", "current_A"]).reset_index(drop=True)
    df["time_s"] -= df["time_s"].iloc[0]

    if flip_current:
        df["current_A"] = -df["current_A"]
        if "charge_Ah" in df:
            df["charge_Ah"] = -df["charge_Ah"]
    if "charge_Ah" in df:
        df["charge_Ah"] -= df["charge_Ah"].iloc[0]

    if not current_sign_looks_right(df):
        notes.append("WARNING: current sign looks inverted (current steps and voltage "
                     "steps are positively correlated); check flip_current")

    meta = {
        "cell": cell,
        "source": source,
        "source_file": str(mat_path.relative_to(raw_root)),
        "test_type": guess_test_type(mat_path.stem),
        "ambient_temp_degC": guess_ambient_temp(mat_path.relative_to(raw_root)),
        "current_sign_flipped": flip_current,
        "converted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "notes": "; ".join(notes),
    }
    return df, meta


def convert_folder(raw_dir: Path, out_dir: Path, cell: str, source: str,
                   flip_current: bool = True) -> list[Path]:
    raw_dir, out_dir = Path(raw_dir), Path(out_dir)
    written = []
    mat_files = sorted(raw_dir.rglob("*.mat"))
    if not mat_files:
        raise FileNotFoundError(f"no .mat files under {raw_dir}")
    for mat_path in mat_files:
        try:
            df, meta = convert_file(mat_path, cell, source, raw_dir, flip_current)
        except (KeyError, ValueError) as err:
            print(f"skip {mat_path.relative_to(raw_dir)}: {err}", file=sys.stderr)
            continue
        rel = mat_path.relative_to(raw_dir).with_suffix("")
        out_base = out_dir / cell / rel
        csv_path, _ = write_run(df, meta, out_base)
        flag = "  <- " + meta["notes"] if "WARNING" in meta["notes"] else ""
        print(f"{rel}: {len(df)} samples, {meta['test_type']}{flag}")
        written.append(csv_path)
    return written


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("raw_dir", type=Path)
    p.add_argument("out_dir", type=Path)
    p.add_argument("--cell", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--no-flip", action="store_true",
                   help="source already uses discharge-positive current")
    args = p.parse_args(argv)
    written = convert_folder(args.raw_dir, args.out_dir, args.cell, args.source,
                             flip_current=not args.no_flip)
    print(f"wrote {len(written)} runs to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
