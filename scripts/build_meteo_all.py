#!/usr/bin/env python3
"""
Construit UN CSV final des observations meteo pour TOUTES les stations
Meteo-France (ou un sous-ensemble par departement).

Principe : on lit le catalogue des stations (data/raw/meteo_liste-stations.csv),
puis on boucle sur chaque Id_station en appelant l'endpoint /station/horaire
(qui ne renvoie qu'une station a la fois). On concatene toutes les reponses en
un seul fichier data/clean/meteo_france_<stamp>.csv.

Chaque ligne = une station + sa derniere observation horaire. On ajoute en tete
quelques colonnes issues du catalogue (nom, altitude, pack) et une colonne
temp_c (temperature convertie des Kelvin en degres Celsius) pour la lisibilite.

Limite de debit : l'API autorise 100 requetes/minute. On temporise donc entre
chaque appel (~0.7s). Pour 2151 stations => ~25 min.

Usage :
    python scripts/build_meteo_all.py                 # toutes les stations
    python scripts/build_meteo_all.py --dept 75 92 93 # seulement ces departements
    python scripts/build_meteo_all.py --limit 20      # test rapide sur 20 stations

Cle API : lue comme dans collect_meteo.py (env METEOFRANCE_API_KEY ou .env).
Aucune dependance externe.
"""

import argparse
import csv
import io
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://public-api.meteofrance.fr/public/DPObs/v2"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
ENV_FILE = PROJECT_ROOT / ".env"
STATION_LIST = RAW_DIR / "meteo_liste-stations.csv"

TIMEOUT = 30
THROTTLE = 0.7          # secondes entre deux requetes (reste sous 100/min)
MAX_RETRY = 2           # tentatives en cas d'erreur reseau/429
PROGRESS_EVERY = 50     # frequence des messages de progression


# --- Cle API (identique a collect_meteo.py) --------------------------------

def load_api_key() -> str:
    import os
    key = os.environ.get("METEOFRANCE_API_KEY")
    if key:
        return key.strip()
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("METEOFRANCE_API_KEY") and "=" in line:
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("[ERREUR] Cle API introuvable (METEOFRANCE_API_KEY ou .env).")


# --- Reseau ----------------------------------------------------------------

def fetch(url: str, key: str):
    """Renvoie (status, text). status None en cas d'echec reseau."""
    req = urllib.request.Request(url, headers={"apikey": key, "Accept": "*/*",
                                               "User-Agent": "velib-meteo/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except urllib.error.URLError:
        return None, ""


# --- Utilitaires -----------------------------------------------------------

def kelvin_to_c(val):
    try:
        return f"{float(val) - 273.15:.1f}"
    except (ValueError, TypeError):
        return ""


def load_stations(depts):
    if not STATION_LIST.exists():
        sys.exit(f"[ERREUR] {STATION_LIST} absent. Lancez d'abord :\n"
                 "  python scripts/collect_meteo.py --liste-stations")
    rows = list(csv.DictReader(STATION_LIST.open(encoding="utf-8"), delimiter=";"))
    if depts:
        depts = set(depts)
        rows = [r for r in rows if r["Id_station"][:2] in depts]
    return rows


# --- Programme principal ---------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="CSV final meteo toutes stations.")
    ap.add_argument("--dept", nargs="*", default=None,
                    help="Filtrer par departement(s), ex: --dept 75 92 93. Defaut: toutes.")
    ap.add_argument("--limit", type=int, default=None, help="Limiter le nombre de stations (test).")
    args = ap.parse_args()

    key = load_api_key()
    stations = load_stations(args.dept)
    if args.limit:
        stations = stations[:args.limit]

    total = len(stations)
    if total == 0:
        sys.exit("[ERREUR] Aucune station a traiter.")

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = CLEAN_DIR / f"meteo_france_{stamp}.csv"

    est_min = round(total * THROTTLE / 60, 1)
    print(f"[INFO] {total} stations a interroger (~{est_min} min estimees).")
    print(f"[INFO] Sortie : {out_path}")

    header = None
    n_ok = n_empty = n_err = 0

    with out_path.open("w", encoding="utf-8", newline="") as fout:
        writer = None
        for i, st in enumerate(stations, 1):
            sid = st["Id_station"]
            url = f"{BASE}/station/horaire?id_station={sid}&format=csv"

            status, text = None, ""
            for attempt in range(MAX_RETRY + 1):
                status, text = fetch(url, key)
                if status == 200:
                    break
                if status == 429:        # trop de requetes : on attend plus
                    time.sleep(2.0)
                elif status is None:     # erreur reseau : petite pause
                    time.sleep(1.0)
                else:
                    break                # 404 etc. : inutile de reessayer

            if status == 200:
                lines = [l for l in text.splitlines() if l.strip()]
                if len(lines) >= 2:
                    cols = lines[0].split(";")
                    if header is None:
                        # en-tete final = colonnes catalogue + colonnes obs + temp_c
                        header = ["Id_station", "Nom_usuel", "Altitude", "Pack"] + cols + ["temp_c"]
                        writer = csv.writer(fout, delimiter=";")
                        writer.writerow(header)
                    for datarow in lines[1:]:
                        vals = datarow.split(";")
                        row = dict(zip(cols, vals))
                        writer.writerow(
                            [sid, st.get("Nom_usuel", ""), st.get("Altitude", ""),
                             st.get("Pack", "")] + vals + [kelvin_to_c(row.get("t", ""))]
                        )
                    n_ok += 1
                else:
                    n_empty += 1
            else:
                n_err += 1

            if i % PROGRESS_EVERY == 0 or i == total:
                print(f"  [{i}/{total}] ok={n_ok} vides={n_empty} erreurs={n_err}", flush=True)

            if i < total:
                time.sleep(THROTTLE)

    print(f"[TERMINE] {n_ok} stations avec donnees, {n_empty} vides, {n_err} en erreur.")
    print(f"[OK] CSV final -> {out_path}")


if __name__ == "__main__":
    main()
