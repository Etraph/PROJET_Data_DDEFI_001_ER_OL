"""Le contrat des données HICP, sans réseau : décodage de l'API, choix des codes, fenêtres des deux jeux."""

import pandas as pd
import pytest

from hicp.data import build_target, check_prices, check_weights, select_codes, to_frame


def prices(rows):
    df = pd.DataFrame(rows, columns=["time", "dataset", "code", "unit", "value"])
    return df.assign(publication_date=pd.NA, dataset_updated="")


JOIN = [
    ("2025-12", "prc_hicp_fp", "TOT_X_TBC", "I15", 128.91),
    ("2025-12", "prc_hicp_fp", "TOT_X_TBC", "RCH_A", 1.9),
    ("2026-01", "prc_hicp_fpd", "TOT_X_TBC", "I15", 128.0),
    ("2026-01", "prc_hicp_fpd", "TOT_X_TBC", "RCH_A", 1.6),
]


def test_to_frame_decodes_positions_and_skips_missing_values():
    payload = {
        "id": ["unit", "time"],
        "size": [2, 3],
        "dimension": {
            "unit": {"category": {"index": {"I15": 0, "RCH_A": 1}}},
            "time": {"category": {"index": {"2025-10": 0, "2025-11": 1, "2025-12": 2}}},
        },
        "value": {"0": 100.0, "2": 102.0, "4": 2.1},
    }
    assert to_frame(payload).values.tolist() == [
        ["I15", "2025-10", 100.0], ["I15", "2025-12", 102.0], ["RCH_A", "2025-11", 2.1],
    ]


def test_select_codes_stops_at_group_level():
    assert select_codes(["CP00", "TOTAL", "CP02", "CP021", "CP0211", "CP082_083", "CP0531_0532", "TOT_X_TBC", "TOT_X_NRG", "FOOD"]) == [
        "CP00", "TOTAL", "CP02", "CP021", "CP082_083", "TOT_X_TBC",
    ]


def test_target_keeps_published_rate_and_source():
    df = prices(JOIN)
    check_prices(df)
    target = build_target(df)
    assert target["dataset"].tolist() == ["prc_hicp_fp", "prc_hicp_fpd"]
    assert target["yoy_published"].tolist() == [1.9, 1.6]


def test_weights_of_divisions_sum_to_1000():
    df = pd.DataFrame({"time": ["2025"] * 3, "code": ["CP00", "CP01", "CP02"], "value": [1000.0, 960.0, 40.0]})
    check_weights(df)
    with pytest.raises(ValueError, match="1000"):
        check_weights(df[df["code"] != "CP02"])


@pytest.mark.parametrize("rows, message", [
    ([("2025-12", "prc_hicp_fpd", "TOT_X_TBC", "I15", 128.90)], "fenêtre"),
    (JOIN + [("2026-01", "prc_hicp_fpd", "TOT_X_TBC", "I15", 128.0)], "doublons"),
    (JOIN + [("2026-03", "prc_hicp_fpd", "TOT_X_TBC", "I15", 129.0)], "manquants"),
])
def test_contract_rejects_bad_tables(rows, message):
    with pytest.raises(ValueError, match=message):
        check_prices(prices(rows))
