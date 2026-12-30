"""Le benchmark naïf : la variation mensuelle habituelle du même mois, sur 1, 2 ou 3 ans.

Pour prévoir janvier, on prend la moyenne des variations de janvier des années passées (la saisonnalité
est donc dans la prévision) et on l'applique au dernier indice publié. M+1 repart de l'indice prévu pour M.
On prévoit un indice, on note l'erreur sur le taux annuel (YoY), en points de base.

La prévision se fait après la publication complète de M-1 et avant le flash de M : le dernier mois connu
est M-1, et forecast() coupe tout ce qui suit.

Le choix de la fenêtre se fait sur la période de sélection seulement. Ce module refuse de noter un mois de
la période de test : le benchmark doit être figé avant qu'on la regarde.

    python -m hicp.naive            # compare les trois fenêtres, puis prévoit M et M+1
    (avec PYTHONPATH=src, après python src/hicp/data.py)
"""

from __future__ import annotations

import json

import pandas as pd

from hicp.data import OUT_DIR, RAW_DIR, ROOT, TARGET_CODE, fetch, to_frame

WINDOWS = [1, 2, 3]                # années moyennées, de la plus simple à la moins simple
SELECTION = ("2016-01", "2022-12")  # mois prévus, bornes comprises
TEST_START = "2023-01"

SCORE_ON = "index"   # "index" : YoY non arrondi, tiré des indices ; "published" : YoY arrondi contre RCH_A
TIE_BP = 1.0         # moins de 1 pb d'écart de MAE : égalité, la fenêtre la plus courte gagne

HORIZONS = {1: "M", 2: "M+1"}      # nombre de mois après le dernier mois publié
JOIN = pd.Period("2026-01", "M")   # premier mois lu dans prc_hicp_fpd


def load_target() -> pd.DataFrame:
    """La table de hicp.data, indexée par mois."""
    df = pd.read_csv(OUT_DIR / "target.csv")
    df.index = pd.PeriodIndex(df["time"], freq="M")
    return df


def load_link() -> float:
    """L'indice de décembre 2025 dans prc_hicp_fpd. Il ne sert qu'à la variation de janvier 2026."""
    path = RAW_DIR / "prc_hicp_fpd_2025-12.json"
    if not path.exists():
        payload = fetch("prc_hicp_fpd", coicop18=TARGET_CODE, unit="I15", release="FIN", time="2025-12")
        path.write_text(json.dumps(payload), encoding="utf-8")
    values = to_frame(json.loads(path.read_text(encoding="utf-8")))["value"]
    if len(values) != 1:
        raise ValueError(f"une seule valeur attendue pour décembre 2025, {len(values)} reçues")
    return float(values.iloc[0])


def monthly_change(index: pd.Series, link: float) -> pd.Series:
    """Variation mensuelle. Celle de janvier 2026 se calcule dans prc_hicp_fpd, pas à travers le raccord."""
    change = index / index.shift(1) - 1
    if JOIN in change.index:
        change[JOIN] = index[JOIN] / link - 1
    return change


def forecast(index: pd.Series, change: pd.Series, last_known: pd.Period, window: int) -> pd.DataFrame:
    """Indice et YoY prévus pour M et M+1, avec les seules données publiées jusqu'à last_known (M-1)."""
    index, change = index[:last_known], change[:last_known]
    level, rows = index[last_known], []
    for h in HORIZONS:
        month = last_known + h
        past = change[[month - 12 * k for k in range(1, window + 1)]]
        if past.isna().any():
            raise ValueError(f"historique insuffisant pour prévoir {month} sur {window} an(s)")
        level = level * (1 + past.mean())
        rows.append({"month": month, "h": h, "window": window, "index": level, "yoy": level / index[month - 12] - 1})
    return pd.DataFrame(rows)


def errors(target: pd.DataFrame, change: pd.Series, start: str, end: str, score_on: str = SCORE_ON) -> pd.DataFrame:
    """Erreur absolue en pb, par mois prévu, horizon et fenêtre. Refuse la période de test."""
    if pd.Period(end, "M") >= pd.Period(TEST_START, "M"):
        raise ValueError(f"{end} est dans la période de test, qui commence en {TEST_START}")
    index, rows = target["index_2015"], []
    first, last = pd.Period(start, "M"), pd.Period(end, "M")
    for origin in pd.period_range(first - max(HORIZONS), last - 1, freq="M"):
        for window in WINDOWS:
            f = forecast(index, change, origin, window)
            rows.append(f[f["month"].between(first, last)])
    out = pd.concat(rows, ignore_index=True)
    months = pd.PeriodIndex(out["month"])
    if score_on == "index":
        actual = index[months].to_numpy() / index[months - 12].to_numpy() - 1
        out["error_bp"] = (out["yoy"] - actual).abs() * 1e4
    elif score_on == "published":
        actual = target["yoy_published"][months].to_numpy()
        out["error_bp"] = ((out["yoy"] * 100).round(1) - actual).abs() * 100
    else:
        raise ValueError(f"SCORE_ON inconnu : {score_on}")
    return out


def summarise(err: pd.DataFrame) -> pd.DataFrame:
    """MAE en pb : une ligne par fenêtre, une colonne par horizon, et leur moyenne."""
    mae = err.pivot_table(index="window", columns="h", values="error_bp", aggfunc="mean").rename(columns=HORIZONS)
    mae.columns.name = None
    return mae.assign(mean=mae.mean(axis=1))


def choose(mae: pd.DataFrame, tie_bp: float = TIE_BP) -> int:
    """Le MAE moyen le plus bas ; à moins de tie_bp du meilleur, la fenêtre la plus courte."""
    gap = mae["mean"] - mae["mean"].min()
    return int(gap[(gap == 0) | (gap < tie_bp)].index.min())


def main() -> None:
    target = load_target()
    index = target["index_2015"]
    change = monthly_change(index, load_link())

    err = errors(target, change, *SELECTION)
    mae = summarise(err)
    path = OUT_DIR / "naive_selection.csv"
    err.to_csv(path, index=False)
    print(f"MAE en pb, sélection {SELECTION[0]} à {SELECTION[1]}, {err['month'].nunique()} mois par horizon")
    print(mae.round(2).to_string())
    print(f"Fenêtre retenue : {choose(mae)} an(s) (égalité sous {TIE_BP} pb, note sur : {SCORE_ON})")
    print(f"Détail : {path.relative_to(ROOT).as_posix()}")

    last = index.index.max()
    table = pd.concat([forecast(index, change, last, w) for w in WINDOWS])
    table["yoy"] = table["yoy"] * 100
    print(f"\nPrévisions, dernier mois publié : {last}")
    print(table.pivot(index="window", columns="month", values=["index", "yoy"]).round(2).to_string())


if __name__ == "__main__":
    main()
