"""Les données HICP en première publication : téléchargement Eurostat et tables au format long.

Source : Eurostat, API Statistics, zone euro à composition changeante (geo = EA) : son périmètre
évolue avec les adhésions à la zone euro. Réutilisation libre à condition de citer la source.

Deux jeux de données se succèdent, et on ne les mélange pas :
- prc_hicp_fp (ECOICOP v1) s'arrête en décembre 2025 : on le garde jusque-là ;
- prc_hicp_fpd (ECOICOP v2) prend la suite. Il remonte à 1996, mais son historique d'avant 2026 est
  presque identique aux données révisées : on ne le lit qu'à partir de janvier 2026.

Le même code peut changer de sens entre les deux (CP022 : tabac en v1, services de production d'alcool
en v2). La colonne « dataset » accompagne donc toujours la colonne « code ».

Point ouvert : l'API ne donne pas la date de publication de chaque observation. La colonne
publication_date reste vide tant qu'une source n'est pas choisie ; on n'y met pas de date supposée.

    python src/hicp/data.py            # télécharge ce qui manque, écrit les tables
    python src/hicp/data.py --force    # retélécharge tout
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "hicp"
OUT_DIR = ROOT / "data" / "processed" / "hicp"

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
GEO = "EA"
TARGET_CODE = "TOT_X_TBC"  # HICP hors tabac, publié par Eurostat
UNITS = ["I15", "RCH_A", "RCH_M"]  # l'indice 2015=100 est la seule base commune aux deux jeux

# dim : le nom de la dimension des composantes ; periods : la fenêtre où ce jeu fait foi.
PRICES = {
    "prc_hicp_fp": {"dim": "coicop", "total": "CP00", "tobacco": "CP022",
                    "periods": {"untilTimePeriod": "2025-12"}},
    "prc_hicp_fpd": {"dim": "coicop18", "total": "TOTAL", "tobacco": "CP023",
                     "periods": {"sinceTimePeriod": "2026-01"}},
}
WEIGHTS = {
    "prc_hicp_inw": {"dim": "coicop", "periods": {"untilTimePeriod": "2025"}, "extra": {}},
    "prc_hicp_iw": {"dim": "coicop18", "periods": {"sinceTimePeriod": "2026"}, "extra": {"statinfo": "IW"}},
}


def fetch(dataset: str, **params) -> dict:
    """Une requête à l'API Eurostat, réponse JSON-stat."""
    r = requests.get(API + dataset, params={"format": "JSON", "lang": "EN", "geo": GEO, **params}, timeout=120)
    r.raise_for_status()
    return r.json()


def to_frame(payload: dict) -> pd.DataFrame:
    """JSON-stat vers format long : une ligne par observation, une colonne par dimension."""
    dims, sizes = payload["id"], payload["size"]
    codes = []
    for d in dims:
        index = payload["dimension"][d]["category"]["index"]
        codes.append(sorted(index, key=index.get))
    rows = []
    for position, value in payload["value"].items():
        rest, labels = int(position), []
        for size, names in zip(reversed(sizes), reversed(codes)):
            rest, i = divmod(rest, size)
            labels.append(names[i])
        rows.append([*reversed(labels), value])
    return pd.DataFrame(rows, columns=[*dims, "value"])


def select_codes(available: list[str]) -> list[str]:
    """Le total, le hors tabac, les divisions (CP02) et les groupes (CP021) ; pas les niveaux plus fins.

    CP082_083 est un groupe : sans lui, les groupes de la division CP08 ne font pas son poids.
    """
    keep = {"CP00", "TOTAL", TARGET_CODE, "CP082_083"}
    return [c for c in available if c in keep or re.fullmatch(r"CP\d{2,3}", c)]


def load_dataset(dataset: str, spec: dict, params: dict, force: bool = False) -> pd.DataFrame:
    """Lit data/raw/hicp/<dataset>.json, téléchargé s'il manque, et le met au format long."""
    path = RAW_DIR / f"{dataset}.json"
    if force or not path.exists():
        print(f"Téléchargement de {dataset}")
        sample = fetch(dataset, lastTimePeriod=1)
        codes = select_codes(list(sample["dimension"][spec["dim"]]["category"]["index"]))
        payload = fetch(dataset, **{spec["dim"]: codes}, **spec["periods"], **params)
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
    payload = json.loads(path.read_text(encoding="utf-8"))
    df = to_frame(payload).rename(columns={spec["dim"]: "code"})
    df["dataset"] = dataset
    df["dataset_updated"] = payload["updated"]
    return df


def build_prices(force: bool = False) -> pd.DataFrame:
    """Tous les indices et taux en première publication, release = FIN (FLS désigne le flash)."""
    parts = [load_dataset(d, s, {"unit": UNITS, "release": "FIN"}, force) for d, s in PRICES.items()]
    df = pd.concat(parts, ignore_index=True)
    df["publication_date"] = pd.NA
    df = df[["time", "dataset", "code", "unit", "value", "publication_date", "dataset_updated"]]
    return df.sort_values(["code", "unit", "time"], ignore_index=True)


def build_weights(force: bool = False) -> pd.DataFrame:
    """Les poids annuels, en millièmes. Version courante d'Eurostat, pas une première publication."""
    parts = [load_dataset(d, s, s["extra"], force) for d, s in WEIGHTS.items()]
    df = pd.concat(parts, ignore_index=True)
    return df[["time", "dataset", "code", "value", "dataset_updated"]].sort_values(["code", "time"], ignore_index=True)


def build_target(prices: pd.DataFrame) -> pd.DataFrame:
    """La cible : indice hors tabac 2015=100 et taux annuel tel que publié, un mois par ligne.

    Le taux annuel n'est pas recalculé depuis l'indice : l'arrondi et les changements de base
    donneraient d'autres décimales que celles publiées.
    """
    df = prices[(prices["code"] == TARGET_CODE) & prices["unit"].isin(["I15", "RCH_A"])]
    out = df.pivot(index=["time", "dataset"], columns="unit", values="value").reset_index()
    out.columns.name = None
    out = out.rename(columns={"I15": "index_2015", "RCH_A": "yoy_published"})
    out["publication_date"] = pd.NA
    return out.sort_values("time", ignore_index=True)


def check_prices(df: pd.DataFrame) -> None:
    """Le contrat : pas de doublon, chaque jeu dans sa fenêtre, une cible sans mois manquant."""
    if df.duplicated(["time", "code", "unit"]).any():
        raise ValueError("doublons (mois, code, unité)")
    old = df["dataset"] == "prc_hicp_fp"
    if (df.loc[old, "time"] > "2025-12").any() or (df.loc[~old, "time"] < "2026-01").any():
        raise ValueError("un jeu de données est lu hors de sa fenêtre")
    months = df.loc[(df["code"] == TARGET_CODE) & (df["unit"] == "I15"), "time"]
    expected = pd.period_range(months.min(), months.max(), freq="M").astype(str)
    missing = sorted(set(expected) - set(months))
    if missing:
        raise ValueError(f"mois manquants dans la cible : {missing}")


def check_weights(df: pd.DataFrame) -> None:
    """Le contrat : chaque année, les poids des divisions font 1000."""
    divisions = df[df["code"].str.fullmatch(r"CP\d{2}") & (df["code"] != "CP00")]
    total = divisions.groupby("time")["value"].sum()
    if ((total - 1000).abs() > 0.1).any():
        raise ValueError(f"les poids des divisions ne font pas 1000 : {total[(total - 1000).abs() > 0.1].to_dict()}")


def main(force: bool = False) -> None:
    prices = build_prices(force)
    check_prices(prices)
    weights = build_weights(force)
    check_weights(weights)
    tables = {"prices": prices, "weights": weights, "target": build_target(prices)}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        path = OUT_DIR / f"{name}.csv"
        table.to_csv(path, index=False)
        print(f"{path.relative_to(ROOT).as_posix()} : {len(table)} lignes, {table['time'].min()} à {table['time'].max()}")
    print("Attention : publication_date est vide, l'API Eurostat ne fournit pas cette date.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Télécharge les données HICP en première publication.")
    p.add_argument("--force", action="store_true", help="retélécharge même si les fichiers existent")
    main(p.parse_args().force)
