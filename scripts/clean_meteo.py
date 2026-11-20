#!/usr/bin/env python3
"""
Nettoyage du dataset Meteo (data/clean/meteo_france_*.csv -> data/clean/meteo_clean.csv).

Chaque transformation est motivee (voir le PDF methodologie docs/). Resume :

  1. Suppression de 'geo_id_insee' : strictement identique a 'Id_station' sur
     100 % des lignes -> colonne redondante.
  2. Conversion des temperatures de KELVIN en degres CELSIUS (t, td, tx, tn et
     temperatures du sol t_10..t_100) : t_C = t_K - 273.15. Les degres Celsius
     sont l'unite attendue pour l'analyse et la lecture humaine.
  3. Conversion des pressions de PASCAL en HECTOPASCAL (pres, pmer) : hPa / 100,
     unite meteorologique standard (ex. 1013 hPa).
  4. Suppression de 'temp_c' : devenue redondante une fois 't' converti en C.
  5. Suppression des lignes SANS AUCUNE mesure (ni temperature 't' ni pluie
     'rr1') : ces stations n'apportent qu'une identite, aucune donnee meteo.
  6. Valeurs manquantes : on NE LES IMPUTE PAS. Une valeur vide signifie que la
     station ne mesure pas ce parametre (reseau heterogene RADOME/ETENDU).
     Inventer une valeur (moyenne, 0...) fausserait l'analyse -> on conserve NULL.
  7. Noms de colonnes homogeneises en minuscules snake_case (Id_station ->
     id_station) pour une convention SQL coherente.

Aucune dependance externe.
"""

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

KELVIN_COLS = ("t", "td", "tx", "tn", "t_10", "t_20", "t_50", "t_100")
PRESSURE_COLS = ("pres", "pmer")

# Colonnes source conservees (geo_id_insee et temp_c retirees), dans l'ordre.
KEEP = [
    "Id_station", "Nom_usuel", "Altitude", "Pack", "lat", "lon",
    "reference_time", "insert_time", "validity_time",
    "t", "td", "tx", "tn", "u", "ux", "un",
    "dd", "ff", "dxy", "fxy", "ddraf", "raf", "rr1",
    "t_10", "t_20", "t_50", "t_100",
    "vv", "etat_sol", "sss", "n", "insolh", "ray_glo01", "pres", "pmer",
]


def latest_france() -> Path:
    files = sorted(CLEAN_DIR.glob("meteo_france_*.csv"))
    if not files:
        sys.exit("[ERREUR] Aucun meteo_france_*.csv dans data/clean/. "
                 "Lancez d'abord scripts/build_meteo_all.py.")
    return files[-1]


def k_to_c(val: str) -> str:
    try:
        return f"{float(val) - 273.15:.1f}"
    except (ValueError, TypeError):
        return ""


def pa_to_hpa(val: str) -> str:
    try:
        return f"{float(val) / 100:.1f}"
    except (ValueError, TypeError):
        return ""


def main() -> None:
    src = latest_france()
    rows = list(csv.DictReader(src.open(encoding="utf-8"), delimiter=";"))
    n_in = len(rows)

    # Controle : geo_id_insee == Id_station ?
    n_redundant = sum(1 for r in rows if r.get("geo_id_insee") == r.get("Id_station"))

    out_cols = [c.lower() for c in KEEP]
    out_path = CLEAN_DIR / "meteo_clean.csv"

    n_dropped = n_out = 0
    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(out_cols)
        for r in rows:
            # Regle 5 : retirer les stations sans aucune mesure utile
            if not r["t"].strip() and not r["rr1"].strip():
                n_dropped += 1
                continue

            vals = []
            for c in KEEP:
                v = r.get(c, "")
                if c in KELVIN_COLS:
                    v = k_to_c(v) if v.strip() else ""
                elif c in PRESSURE_COLS:
                    v = pa_to_hpa(v) if v.strip() else ""
                else:
                    v = v.strip()
                vals.append(v)
            w.writerow(vals)
            n_out += 1

    print("=== NETTOYAGE METEO ===")
    print(f"Source                         : {src.name}")
    print(f"Lignes en entree               : {n_in}")
    print(f"Lignes supprimees (sans mesure): {n_dropped}")
    print(f"Lignes en sortie               : {n_out}")
    print(f"Colonnes                       : 37 -> {len(out_cols)} "
          f"(-geo_id_insee redondante, -temp_c)")
    print(f"geo_id_insee == Id_station     : {n_redundant}/{n_in} (confirme redondance)")
    print(f"Temperatures K->C              : {', '.join(KELVIN_COLS)}")
    print(f"Pressions Pa->hPa              : {', '.join(PRESSURE_COLS)}")
    print(f"[OK] -> {out_path}")


if __name__ == "__main__":
    main()
