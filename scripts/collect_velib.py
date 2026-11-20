#!/usr/bin/env python3
"""
Collecte des donnees Velib' (disponibilite temps reel) depuis l'API Opendatasoft
de la Ville de Paris.

Source : https://opendata.paris.fr/explore/dataset/velib-disponibilite-en-temps-reel/
Dataset : velib-disponibilite-en-temps-reel (~1520 stations)

Chaque execution recupere un SNAPSHOT de l'etat des stations a l'instant T et
l'enregistre, horodate, dans data/raw/. Pour construire un historique (et le
correler avec la meteo), il suffit de lancer ce script periodiquement (cron /
tache planifiee, ex. toutes les 5 a 10 minutes).

Usage :
    python scripts/collect_velib.py              # snapshot JSON + CSV horodates
    python scripts/collect_velib.py --format csv # CSV uniquement
    python scripts/collect_velib.py --format json

Aucune dependance externe : uniquement la bibliotheque standard Python.
"""

import argparse
import csv
import io
import json
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

# --- Configuration ---------------------------------------------------------

DATASET = "velib-disponibilite-en-temps-reel"
BASE = "https://opendata.paris.fr/api/explore/v2.1/catalog/datasets"
EXPORT_JSON = f"{BASE}/{DATASET}/exports/json"
EXPORT_CSV = f"{BASE}/{DATASET}/exports/csv"

# Dossier racine du projet (le parent de scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

TIMEOUT = 60  # secondes


# --- Reseau ----------------------------------------------------------------

def fetch(url: str) -> bytes:
    """Telecharge le contenu d'une URL et renvoie les octets bruts."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "velib-meteo-collector/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"[ERREUR HTTP] {e.code} {e.reason} sur {url}")
    except urllib.error.URLError as e:
        sys.exit(f"[ERREUR RESEAU] {e.reason} sur {url}")


# --- Collecte --------------------------------------------------------------

def collect(fmt: str) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Horodatage de la collecte (UTC), utilise dans les noms de fichiers
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")

    if fmt in ("json", "both"):
        data = fetch(EXPORT_JSON)
        records = json.loads(data)
        out = RAW_DIR / f"velib_{stamp}.json"
        out.write_bytes(data)
        print(f"[OK] {len(records)} stations -> {out}")

    if fmt in ("csv", "both"):
        data = fetch(EXPORT_CSV)
        out = RAW_DIR / f"velib_{stamp}.csv"
        out.write_bytes(data)
        # Comptage des lignes (hors en-tete) pour le log
        text = data.decode("utf-8", errors="replace")
        n = max(sum(1 for _ in csv.reader(io.StringIO(text))) - 1, 0)
        print(f"[OK] {n} stations -> {out}")

    print(f"[INFO] Snapshot horodate a {now.isoformat()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Collecte un snapshot Velib'.")
    parser.add_argument(
        "--format",
        choices=["json", "csv", "both"],
        default="both",
        help="Format de sortie (defaut: both).",
    )
    args = parser.parse_args()
    collect(args.format)


if __name__ == "__main__":
    main()
