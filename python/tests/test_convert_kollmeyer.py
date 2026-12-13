"""Tests for the Kollmeyer converter, using small synthetic .mat files that
mimic the source layout (struct `meas`, discharge current negative)."""

import json

import numpy as np
import pytest
import scipy.io

from ctb.convert_kollmeyer import convert_folder, guess_ambient_temp, guess_test_type
from ctb.schema import SchemaError, read_run, validate


def fake_pulse_test(t_start=1000.0, dt=0.1):
    """1RC cell doing 10 s discharge pulses, in source convention."""
    t = t_start + np.arange(0, 120, dt)
    i_dis = np.where((t - t_start) % 60 < 10, 3.0, 0.0)  # A, discharge positive
    r0, r1, c1 = 0.02, 0.015, 2000.0
    v1 = np.zeros_like(t)
    for k in range(1, len(t)):
        v1[k] = v1[k - 1] + dt * (-v1[k - 1] / (r1 * c1) + i_dis[k - 1] / c1)
    v = 3.9 - i_dis * r0 - v1
    ah = -np.cumsum(i_dis) * dt / 3600  # source: negative when discharging
    return {
        "Time": t, "Voltage": v, "Current": -i_dis, "Ah": ah,
        "Battery_Temp_degC": np.full_like(t, 25.3),
        "Chamber_Temp_degC": np.full_like(t, 25.0),
    }


def write_mat(path, meas):
    path.parent.mkdir(parents=True, exist_ok=True)
    scipy.io.savemat(path, {"meas": meas})


def test_converts_and_flips_sign(tmp_path):
    raw = tmp_path / "raw"
    write_mat(raw / "25degC" / "HPPC_25degC.mat", fake_pulse_test())
    written = convert_folder(raw, tmp_path / "out", "test_cell", "unit_test")
    assert len(written) == 1

    df, meta = read_run(written[0].with_suffix(""))
    assert df["time_s"].iloc[0] == 0
    assert df["current_A"].max() == pytest.approx(3.0)  # discharge now positive
    assert df["current_A"].min() == pytest.approx(0.0)
    assert df["charge_Ah"].iloc[-1] > 0
    assert df["charge_Ah"].iloc[0] == 0
    assert meta["test_type"] == "hppc"
    assert meta["ambient_temp_degC"] == 25
    assert meta["current_sign_flipped"] is True
    assert "WARNING" not in meta["notes"]


def test_warns_when_sign_already_positive(tmp_path):
    meas = fake_pulse_test()
    meas["Current"] = -meas["Current"]  # file already discharge-positive
    write_mat(tmp_path / "raw" / "HPPC.mat", meas)
    written = convert_folder(tmp_path / "raw", tmp_path / "out", "c", "s")
    meta = json.loads(written[0].with_suffix(".json").read_text())
    assert "current sign looks inverted" in meta["notes"]


def test_drops_repeated_timestamps(tmp_path):
    meas = fake_pulse_test()
    for key in meas:
        meas[key] = np.insert(meas[key], 50, meas[key][50])
    write_mat(tmp_path / "raw" / "UDDS.mat", meas)
    written = convert_folder(tmp_path / "raw", tmp_path / "out", "c", "s")
    df, meta = read_run(written[0].with_suffix(""))
    assert np.all(np.diff(df["time_s"]) > 0)
    assert "dropped 1 samples" in meta["notes"]
    assert meta["test_type"] == "drive_cycle"


def test_skips_file_without_meas(tmp_path, capsys):
    raw = tmp_path / "raw"
    raw.mkdir()
    scipy.io.savemat(raw / "other.mat", {"x": np.arange(3)})
    write_mat(raw / "HPPC.mat", fake_pulse_test())
    written = convert_folder(raw, tmp_path / "out", "c", "s")
    assert len(written) == 1
    assert "skip other.mat" in capsys.readouterr().err


@pytest.mark.parametrize("name,expected", [
    ("03-11-17_08.47 25degC_5Pulse_HPPC_Pan18650PF", "hppc"),
    ("C20 OCV Test_C20_25dC", "ocv"),
    ("06-01-17_10.36 0degC_LA92_Pan18650PF", "drive_cycle"),
    ("something_else", "other"),
])
def test_guess_test_type(name, expected):
    assert guess_test_type(name) == expected


def test_guess_ambient_temp():
    from pathlib import Path
    assert guess_ambient_temp(Path("-10degC/file.mat")) == -10
    assert guess_ambient_temp(Path("n20degC/file.mat")) == -20
    assert guess_ambient_temp(Path("x/file.mat")) is None


def test_validate_rejects_bad_time():
    import pandas as pd
    df = pd.DataFrame({"time_s": [0, 1, 1], "voltage_V": [4, 4, 4], "current_A": [0, 0, 0]})
    with pytest.raises(SchemaError):
        validate(df, {"cell": "c", "source": "s", "test_type": "other"})
