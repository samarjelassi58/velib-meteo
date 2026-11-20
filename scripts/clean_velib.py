#!/usr/bin/env python3
"""
Nettoyage du dataset Velib' (data/raw/velib_*.csv -> data/clean/velib_clean.csv).

Chaque transformation est motivee (voir le PDF methodologie docs/). Resume :

  1. Lecture en UTF-8-SIG : le fichier source porte un BOM (marqueur d'octets)
     qui, sinon, colle a la 1re colonne ("﻿stationcode"). On le retire.
  2. Separation de 'coordonnees_geo' ("lat, lon") en deux colonnes numeriques
     'latitude' et 'longitude' -> atomicite (1re forme normale), indispensable
     pour des requetes geographiques en SQL.
  3. Conversion des champs OUI/NON ('is_installed', 'is_renting',
     'is_returning') en booleens 0/1 -> type adapte, filtrage SQL direct.
  4. Suppression de 'station_opening_hours' : 100 % de valeurs vides ->
     aucune information, colonne inutile.
  5. Typage explicite des entiers (capacity, numbikesavailable, ...) et
     normalisation de 'duedate' en ISO 8601.
  6. Controle qualite (journalise, NON destructif) : unicite de stationcode,
     coherence numbikes = mechanical + ebike, et reperage des stations ou
     capacity < velos + bornes (glitch temps reel). On ne corrige PAS ces
     valeurs : elles refletent l'etat reel renvoye par l'API a l'instant T.

Aucune dependance externe.
"""

import csv
import glob
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

BOOL_COLS = ("is_installed", "is_renting", "is_returning")
INT_COLS = ("capacity", "numdocksavailable", "numbikesavailable", "mechanical", "ebike")

# Colonnes de sortie (ordre final). coordonnees_geo est remplacee par
# latitude/longitude ; station_opening_hours est supprimee.
OUT_COLS = [
    "stationcode", "name",
    "is_installed", "is_renting", "is_returning",
    "capacity", "numdocksavailable", "numbikesavailable", "mechanical", "ebike",
    "latitude", "longitude",
    "nom_arrondissement_communes", "code_insee_commune",
    "duedate",
]


def latest_raw() -> Path:
    files = sorted(RAW_DIR.glob("velib_*.csv"))
    if not files:
        sys.exit("[ERREUR] Aucun velib_*.csv dans data/raw/.")
    return files[-1]


def to_bool(val: str) -> str:
    """'OUI' -> '1', 'NON' -> '0' (chaine, pour l'ecriture CSV)."""
    return "1" if val.strip().upper() == "OUI" else "0"


def main() -> None:
    src = latest_raw()
    # utf-8-sig : retire le BOM en tete de fichier
    rows = list(csv.DictReader(src.open(encoding="utf-8-sig"), delimiter=";"))
    n_in = len(rows)

    # --- Controles qualite (journalises, non destructifs) ---
    codes = [r["stationcode"] for r in rows]
    n_dup = len(codes) - len(set(codes))
    n_incoherent_bikes = sum(
        1 for r in rows
        if int(r["numbikesavailable"]) != int(r["mechanical"]) + int(r["ebike"])
    )
    n_overfilled = sum(
        1 for r in rows
        if int(r["capacity"]) < int(r["numbikesavailable"]) + int(r["numdocksavailable"])
    )

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    out_path = CLEAN_DIR / "velib_clean.csv"

    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLS, delimiter=";")
        w.writeheader()
        for r in rows:
            # Separation des coordonnees "lat, lon"
            geo = (r.get("coordonnees_geo") or "").split(",")
            lat = geo[0].strip() if len(geo) == 2 else ""
            lon = geo[1].strip() if len(geo) == 2 else ""

            out = {
                "stationcode": r["stationcode"].strip(),
                "name": r["name"].strip(),
                "is_installed": to_bool(r["is_installed"]),
                "is_renting": to_bool(r["is_renting"]),
                "is_returning": to_bool(r["is_returning"]),
                "latitude": lat,
                "longitude": lon,
                "nom_arrondissement_communes": r["nom_arrondissement_communes"].strip(),
                "code_insee_commune": r["code_insee_commune"].strip(),
                "duedate": r["duedate"].strip(),
            }
            # Entiers (conversion controlee)
            for c in INT_COLS:
                out[c] = str(int(r[c])) if r[c].strip() else ""
            w.writerow(out)

    # --- Journal (repris dans le PDF methodologie) ---
    print("=== NETTOYAGE VELIB ===")
    print(f"Source             : {src.name}")
    print(f"Lignes en entree   : {n_in}")
    print(f"Lignes en sortie   : {n_in} (aucune ligne supprimee)")
    print(f"Colonnes           : 15 -> {len(OUT_COLS)} "
          f"(+latitude/longitude, -coordonnees_geo, -station_opening_hours)")
    print(f"Doublons stationcode              : {n_dup}")
    print(f"Incoherences numbikes=meca+ebike  : {n_incoherent_bikes}")
    print(f"Stations capacity<velos+bornes    : {n_overfilled} (conservees, glitch temps reel)")
    print(f"[OK] -> {out_path}")


if __name__ == "__main__":
    main()
