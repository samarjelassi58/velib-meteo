#!/usr/bin/env python3
"""
Collecte des donnees d'observation meteo (frequence horaire) depuis l'API
"Donnees Publiques Observation" (DPObs v2) de Meteo-France.

Source : https://public-api.meteofrance.fr/public/DPObs/v2
Station par defaut : Paris-Montsouris (id 75114001)

Comme pour les Velib', cette API ne renvoie que la DERNIERE observation
disponible (temps reel), pas un historique. Pour construire une serie
temporelle correlable avec la disponibilite Velib', on lance ce script
periodiquement (idealement a la meme cadence que collect_velib.py) : chaque
execution enregistre un snapshot horodate dans data/raw/.

Cle API
-------
La cle N'EST JAMAIS ecrite en dur ici. Le script la lit, dans l'ordre :
  1. la variable d'environnement METEOFRANCE_API_KEY ;
  2. a defaut, un fichier .env a la racine du projet (ligne
     METEOFRANCE_API_KEY=...). Ce .env est gitignore, il ne part pas sur GitHub.

En-tete d'authentification : "apikey: <cle>"  (PAS "Authorization: Bearer",
qui est reserve au token OAuth2 temporaire).

Usage :
    python scripts/collect_meteo.py                 # station Paris, CSV + JSON
    python scripts/collect_meteo.py --station 75114001 --format csv

Aucune dependance externe : uniquement la bibliotheque standard Python.
"""

import argparse
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

# --- Configuration ---------------------------------------------------------

BASE = "https://public-api.meteofrance.fr/public/DPObs/v2"
DEFAULT_STATION = "75114001"  # Paris-Montsouris

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
ENV_FILE = PROJECT_ROOT / ".env"

TIMEOUT = 60


# --- Cle API ---------------------------------------------------------------

def load_api_key() -> str:
    """Recupere la cle API depuis l'environnement ou le fichier .env."""
    key = os.environ.get("METEOFRANCE_API_KEY")
    if key:
        return key.strip()

    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("METEOFRANCE_API_KEY") and "=" in line:
                return line.split("=", 1)[1].strip().strip('"').strip("'")

    sys.exit(
        "[ERREUR] Cle API introuvable.\n"
        "  -> definissez METEOFRANCE_API_KEY dans l'environnement, ou\n"
        f"  -> ajoutez 'METEOFRANCE_API_KEY=...' dans {ENV_FILE}\n"
        "  (copiez .env.example en .env et collez la cle)."
    )


# --- Reseau ----------------------------------------------------------------

def fetch(url: str, key: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "apikey": key,  # en-tete attendu par le gateway Meteo-France
            "Accept": "*/*",
            "User-Agent": "velib-meteo-collector/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        sys.exit(f"[ERREUR HTTP] {e.code} {e.reason}\n{body}")
    except urllib.error.URLError as e:
        sys.exit(f"[ERREUR RESEAU] {e.reason}")


# --- Collecte --------------------------------------------------------------

def kelvin_to_c(val: str) -> str:
    try:
        return f"{float(val) - 273.15:.1f}"
    except (ValueError, TypeError):
        return "?"


def collect(station: str, fmt: str) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    key = load_api_key()

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")

    fmts = ["csv", "json"] if fmt == "both" else [fmt]
    first_csv = None
    for f in fmts:
        url = f"{BASE}/station/horaire?id_station={station}&format={f}"
        data = fetch(url, key)
        out = RAW_DIR / f"meteo_{station}_{stamp}.{f}"
        out.write_bytes(data)
        print(f"[OK] {out}")
        if f == "csv":
            first_csv = data.decode("utf-8", errors="replace")

    # Petit apercu lisible dans le log (temperature en degres Celsius)
    if first_csv:
        lines = [l for l in first_csv.splitlines() if l.strip()]
        if len(lines) >= 2:
            header = lines[0].split(";")
            values = lines[1].split(";")
            row = dict(zip(header, values))
            print(
                f"[INFO] Station {station} @ {row.get('validity_time','?')} : "
                f"T={kelvin_to_c(row.get('t',''))}C, "
                f"humidite={row.get('u','?')}%, "
                f"pluie_1h={row.get('rr1','?')}mm, "
                f"vent={row.get('ff','?')}m/s"
            )

    print(f"[INFO] Snapshot horodate a {now.isoformat()}")


def download_station_list() -> None:
    """Telecharge le catalogue complet des stations d'observation (/liste-stations).

    C'est la liste des stations (id, nom, lat/lon, altitude, date d'ouverture),
    PAS des mesures meteo. Le fichier est stable, on l'ecrit sans horodatage
    sous data/raw/meteo_liste-stations.csv.
    """
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    key = load_api_key()
    url = f"{BASE}/liste-stations?format=csv"
    data = fetch(url, key)
    out = RAW_DIR / "meteo_liste-stations.csv"
    out.write_bytes(data)
    n = max(data.decode("utf-8", errors="replace").count("\n") - 1, 0)
    print(f"[OK] {n} stations -> {out}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Collecte meteo Meteo-France (DPObs v2).")
    parser.add_argument("--station", default=DEFAULT_STATION,
                        help=f"ID station Meteo-France (defaut: {DEFAULT_STATION} = Paris-Montsouris).")
    parser.add_argument("--format", choices=["json", "csv", "both"], default="both",
                        help="Format de sortie (defaut: both).")
    parser.add_argument("--liste-stations", action="store_true",
                        help="Telecharger le catalogue complet des stations (au lieu d'une observation).")
    args = parser.parse_args()
    if args.liste_stations:
        download_station_list()
    else:
        collect(args.station, args.format)


if __name__ == "__main__":
    main()
