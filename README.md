# velib-meteo

Projet de groupe **Vélib' × Météo** — mission SQL.

Objectif : collecter la disponibilité des stations Vélib' à Paris et les observations
météo des stations françaises, nettoyer ces données, puis les exploiter en SQL pour
analyser l'influence de la météo sur l'usage des Vélib'.

## Structure du projet

```
data/
  raw/     # données brutes collectées (telles que renvoyées par les API)
  clean/   # données nettoyées, prêtes pour l'import SQL
scripts/   # scripts de collecte et de nettoyage (Python, bibliothèque standard)
sql/       # schéma et requêtes SQL
docs/      # documentation (méthodologie, carte)
```

## Sources de données

| Dataset | Source | API |
|---|---|---|
| Vélib' (disponibilité temps réel) | Open Data Paris | `opendata.paris.fr` — dataset `velib-disponibilite-en-temps-reel` |
| Météo (observations horaires) | Météo-France | `public-api.meteofrance.fr/public/DPObs/v2` |

## Scripts

| Script | Rôle |
|---|---|
| `scripts/collect_velib.py` | Télécharge un snapshot de la disponibilité Vélib' (1520 stations). |
| `scripts/collect_meteo.py` | Observation météo d'une station (`--liste-stations` pour le catalogue). |
| `scripts/build_meteo_all.py` | Boucle sur toutes les stations → un CSV météo national. |
| `scripts/clean_velib.py` | Nettoyage du dataset Vélib' → `data/clean/velib_clean.csv`. |
| `scripts/clean_meteo.py` | Nettoyage du dataset Météo → `data/clean/meteo_clean.csv`. |
| `scripts/make_map.py` | Carte interactive des stations Vélib' (`docs/velib_map.html`). |
| `scripts/make_cleaning_report.py` | Génère le PDF méthodologie du nettoyage. |

## Utilisation

```bash
# Collecte
python scripts/collect_velib.py
python scripts/collect_meteo.py --liste-stations
python scripts/build_meteo_all.py

# Nettoyage
python scripts/clean_velib.py
python scripts/clean_meteo.py
```

### Clé API Météo-France

Les scripts météo nécessitent une clé API Météo-France (API *Données Publiques
Observation*). Copiez `.env.example` en `.env` et renseignez votre clé :

```
METEOFRANCE_API_KEY=votre_cle
```

> Le fichier `.env` est ignoré par git : la clé ne doit jamais être publiée.

## Documentation

- `docs/nettoyage_methodologie.pdf` — explication justifiée de chaque étape de nettoyage.
- `docs/velib_map.html` — carte interactive des stations Vélib'.
