"""Le benchmark naïf, sans réseau : calcul à la main, pas de fuite, test protégé, règle d'égalité."""

import numpy as np
import pandas as pd
import pytest

from hicp.naive import choose, errors, forecast, monthly_change


def series(start="2010-01", end="2022-12", seed=0):
    months = pd.period_range(start, end, freq="M")
    steps = np.random.default_rng(seed).normal(0.002, 0.004, len(months))
    return pd.Series(100 * np.cumprod(1 + steps), index=months)


def test_forecast_matches_hand_calculation():
    index = series()
    change = monthly_change(index, link=np.nan)
    out = forecast(index, change, pd.Period("2020-11", "M"), window=2)
    dec = index["2020-11"] * (1 + (change["2019-12"] + change["2018-12"]) / 2)
    jan = dec * (1 + (change["2020-01"] + change["2019-01"]) / 2)
    assert out["index"].tolist() == pytest.approx([dec, jan])
    assert out["yoy"].tolist() == pytest.approx([dec / index["2019-12"] - 1, jan / index["2020-01"] - 1])


def test_one_year_window_extends_last_yoy():
    index = series()
    last = pd.Period("2020-11", "M")
    out = forecast(index, monthly_change(index, link=np.nan), last, window=1)
    assert out["yoy"].tolist() == pytest.approx([index[last] / index[last - 12] - 1] * 2)


def test_forecast_ignores_later_data():
    index, last = series(), pd.Period("2020-11", "M")
    changed = index.copy()
    changed[last + 1:] = changed[last + 1:] * 5
    for window in (1, 2, 3):
        a = forecast(index, monthly_change(index, np.nan), last, window)
        b = forecast(changed, monthly_change(changed, np.nan), last, window)
        pd.testing.assert_frame_equal(a, b)


def test_january_2026_change_stays_inside_new_dataset():
    index = pd.Series([128.91, 128.15], index=pd.period_range("2025-12", "2026-01", freq="M"))
    assert monthly_change(index, link=128.90).iloc[-1] == pytest.approx(128.15 / 128.90 - 1)


def test_test_period_is_refused():
    target = pd.DataFrame({"index_2015": series(end="2024-12")})
    with pytest.raises(ValueError, match="période de test"):
        errors(target, monthly_change(target["index_2015"], np.nan), "2016-01", "2023-01")


def test_errors_cover_every_month_at_both_horizons():
    target = pd.DataFrame({"index_2015": series()})
    err = errors(target, monthly_change(target["index_2015"], np.nan), "2016-01", "2022-12", "index")
    assert (err.groupby(["window", "h"])["month"].nunique() == 84).all() and len(err) == 84 * 6


def test_tie_goes_to_shortest_window():
    mae = pd.DataFrame({"mean": [20.9, 20.5, 20.0]}, index=[1, 2, 3])
    assert choose(mae, tie_bp=1.0) == 1
    assert choose(mae, tie_bp=0.1) == 3
    assert choose(mae, tie_bp=0) == 3
