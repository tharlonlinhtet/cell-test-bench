"""Shared data format for all test runs (see docs/data-format.md)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SCHEMA_VERSION = 1

COLUMNS = [
    "time_s",
    "voltage_V",
    "current_A",
    "charge_Ah",
    "temp_cell_degC",
    "temp_ambient_degC",
]
REQUIRED = ["time_s", "voltage_V", "current_A"]
TEST_TYPES = {"capacity", "hppc", "ocv", "drive_cycle", "other"}


class SchemaError(ValueError):
    pass


def validate(df: pd.DataFrame, meta: dict) -> None:
    """Raise SchemaError if df/meta break the data format."""
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise SchemaError(f"missing required columns: {missing}")
    extra = [c for c in df.columns if c not in COLUMNS]
    if extra:
        raise SchemaError(f"unknown columns: {extra}")
    if len(df) < 2:
        raise SchemaError("need at least 2 samples")
    t = df["time_s"].to_numpy()
    if not np.all(np.isfinite(t)):
        raise SchemaError("time_s contains NaN/inf")
    if t[0] != 0:
        raise SchemaError("time_s must start at 0")
    if not np.all(np.diff(t) > 0):
        raise SchemaError("time_s must be strictly increasing")
    if meta.get("test_type") not in TEST_TYPES:
        raise SchemaError(f"test_type must be one of {sorted(TEST_TYPES)}")
    for key in ("cell", "source"):
        if not meta.get(key):
            raise SchemaError(f"metadata field '{key}' is required")


def write_run(df: pd.DataFrame, meta: dict, out_base: Path) -> tuple[Path, Path]:
    """Write <out_base>.csv and <out_base>.json after validating."""
    df = df[[c for c in COLUMNS if c in df.columns]]
    meta = {"schema_version": SCHEMA_VERSION, **meta, "n_samples": int(len(df))}
    validate(df, meta)
    out_base = Path(out_base)
    out_base.parent.mkdir(parents=True, exist_ok=True)
    csv_path = out_base.with_suffix(".csv")
    json_path = out_base.with_suffix(".json")
    df.to_csv(csv_path, index=False, float_format="%.6g")
    json_path.write_text(json.dumps(meta, indent=2) + "\n")
    return csv_path, json_path


def read_run(base: Path) -> tuple[pd.DataFrame, dict]:
    base = Path(base)
    df = pd.read_csv(base.with_suffix(".csv"))
    meta = json.loads(base.with_suffix(".json").read_text())
    validate(df, meta)
    return df, meta
