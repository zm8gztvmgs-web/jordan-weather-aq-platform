import pandas as pd
import pandas as pd
import pytest

from src.transform import (
    check_duplicate_business_keys,
    drop_exact_duplicates,
    flatten_hourly,
    standardize,
)

from src.transform import flatten_hourly, standardize, drop_exact_duplicates


def test_flatten_hourly_returns_one_row_per_hour():
    payload = {"hourly": {"time": ["2026-12-01T00:00", "2026-12-01T01:00"],
                          "temperature_2m": [9.1, 8.7]}}
    df = flatten_hourly(payload, "Amman", 31.9539, 35.9106)
    assert len(df) == 2
    assert df["city_name"].unique().tolist() == ["Amman"]


def test_local_time_is_converted_to_utc():
    payload = {"utc_offset_seconds": 10800, "timezone": "Asia/Amman",
               "hourly": {"time": ["2026-12-01T03:00"], "temperature_2m": [9.1]}}
    df = flatten_hourly(payload, "Amman", 31.9539, 35.9106)
    assert df.loc[0, "observed_at_utc"] == pd.Timestamp("2026-12-01T00:00")
    assert df.loc[0, "timezone"] == "Asia/Amman"


def test_missing_values_stay_null_not_zero():
    payload = {"hourly": {"time": ["2026-12-01T00:00", "2026-12-01T01:00"],
                          "relative_humidity_2m": [None, 74]}}
    df = standardize(flatten_hourly(payload, "Amman", 31.9539, 35.9106))
    assert pd.isna(df.loc[0, "humidity_pct"])
    assert df.loc[1, "humidity_pct"] == 74


def test_exact_duplicates_are_removed():
    payload = {"hourly": {"time": ["2026-12-01T00:00"], "temperature_2m": [9.1]}}
    df = flatten_hourly(payload, "Amman", 31.9539, 35.9106)
    doubled = pd.concat([df, df], ignore_index=True)
    assert len(drop_exact_duplicates(doubled)) == len(df)

def test_conflicting_duplicate_keys_raise_error():
    t = pd.Timestamp("2026-12-01 00:00")
    df = pd.DataFrame({
        "city_name": ["Amman", "Amman"],
        "observed_at_utc": [t, t],
        "temperature_c": [9.1, 9.5],
    })
    with pytest.raises(ValueError):
        check_duplicate_business_keys(df)