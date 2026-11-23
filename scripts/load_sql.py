#!/usr/bin/env python3
"""
Etape 4 : chargement (load) des CSV nettoyes dans SQLite, puis requetes SQL.

  python scripts/load_sql.py                      # charge la base + 3 requetes predefinies
  python scripts/load_sql.py --sql "SELECT ..."   # BONUS : sa propre requete (SELECT seulement)
  python scripts/load_sql.py --no-load --sql "..."  # requete sans recharger la base

Entrees : data/clean/velib_clean.csv, data/clean/meteo_clean.csv
Schema  : sql/schema.sql      Requetes : sql/queries.sql
Sortie  : data/velib_meteo.db
Aucune dependance externe.
"""

import argparse
import csv
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "data" / "velib_meteo.db"

# Colonnes a garder en TEXT ; tout le reste est converti automatiquement
TEXT_COLS = {
    "velib_stations": {"stationcode", "name", "nom_arrondissement_communes",
                       "code_insee_commune", "duedate"},
    "meteo_observations": {"id_station", "nom_usuel", "pack",
                           "reference_time", "insert_time", "validity_time"},
}


def convert(table, col, val):
    """Chaine vide -> NULL ; sinon entier/reel selon la colonne."""
    val = val.strip()
    if val == "":
        return None
    if col in TEXT_COLS[table]:
        return val
    try:
        f = float(val)
        return int(f) if f.is_integer() and "." not in val else f
    except ValueError:
        return val


def load_csv(conn, table, path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        cols = reader.fieldnames
        rows = [[convert(table, c, r[c]) for c in cols] for r in reader]
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
    conn.executemany(sql, rows)
    print(f"[LOAD] {table:<20} {len(rows):>5} lignes <- {path.name}")


def load_database():
    for name in ("velib_clean.csv", "meteo_clean.csv"):
        if not (CLEAN / name).exists():
            sys.exit(f"[ERREUR] {CLEAN / name} introuvable. Lancez d'abord les scripts clean_*.py")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        load_csv(conn, "velib_stations", CLEAN / "velib_clean.csv")
        load_csv(conn, "meteo_observations", CLEAN / "meteo_clean.csv")
    print(f"[OK] base -> {DB_PATH}")


def read_queries():
    """Decoupe sql/queries.sql en {titre: requete} grace aux lignes '-- name:'."""
    text = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name:\s*(.+)$", text, flags=re.MULTILINE)
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run(conn, title, sql):
    print(f"\n=== {title} ===")
    cur = conn.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if not rows:
        print("(aucun resultat)")
        return
    table = [cols] + [["" if v is None else str(v) for v in r] for r in rows]
    widths = [max(len(r[i]) for r in table) for i in range(len(cols))]
    for k, r in enumerate(table):
        print("  ".join(c.ljust(w) for c, w in zip(r, widths)))
        if k == 0:
            print("  ".join("-" * w for w in widths))


def main():
    ap = argparse.ArgumentParser(description="Load SQL + requetes Velib x Meteo.")
    ap.add_argument("--sql", help="requete SELECT personnalisee a executer")
    ap.add_argument("--no-load", action="store_true", help="ne pas recharger la base")
    args = ap.parse_args()

    if not args.no_load or not DB_PATH.exists():
        load_database()

    # Base ouverte en lecture seule pour les requetes : un DROP/DELETE est impossible
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    try:
        if args.sql:
            if not re.match(r"^\s*(select|with)\b", args.sql, re.IGNORECASE):
                sys.exit("[ERREUR] Seules les requetes SELECT / WITH sont autorisees.")
            run(conn, "Requete personnalisee", args.sql)
        else:
            for title, sql in read_queries().items():
                run(conn, title, sql)
    except sqlite3.Error as e:
        sys.exit(f"[ERREUR SQL] {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
