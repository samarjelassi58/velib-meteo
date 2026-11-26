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
docs/      # documentation (méthodologie, carte, tableau de bord)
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
| `scripts/load_sql.py` | Charge les CSV nettoyés dans SQLite et exécute les requêtes métier. |
| `scripts/make_map.py` | Carte interactive des stations Vélib' (`docs/velib_map.html`). |
| `scripts/make_dashboard.py` | Génère le tableau de bord à partir de la base et des requêtes SQL. |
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

### SQL : chargement et questions métier

```bash
# Charge les CSV nettoyés dans data/velib_meteo.db et lance les trois requêtes
python scripts/load_sql.py

# Relance les requêtes sur la base existante sans la recharger
python scripts/load_sql.py --no-load

# Bonus : lance une requête personnalisée en lecture seule
python scripts/load_sql.py --no-load --sql "SELECT nom_arrondissement_communes, COUNT(*) AS stations FROM velib_stations GROUP BY nom_arrondissement_communes ORDER BY stations DESC LIMIT 10"
```

Les trois requêtes de `sql/queries.sql` répondent aux questions suivantes :
quelles communes ont le plus de stations vides, quelles communes ont les taux
de remplissage les plus bas, et comment ces taux se présentent-ils à proximité
des stations météo ? La deuxième requête concerne les communes ayant au moins
cinq stations installées de capacité positive et affiche les dix taux les plus
bas. Le croisement météo est géographique et ne rapproche pas les dates ; il
ne démontre donc pas une relation de cause à effet.

### Bonus : tableau de bord

Après le chargement SQL, générez le tableau de bord :

```bash
python scripts/make_dashboard.py
```

Ouvrez `docs/velib_dashboard.html` dans un navigateur. Aucune installation
supplémentaire ni connexion Internet n'est nécessaire pour consulter les
résultats SQL ; l'aperçu de la carte nécessite cependant Internet. La page
affiche les chiffres clés et les résultats des trois requêtes
prédéfinies, dont le SQL est consultable sur la page. Pour actualiser les
résultats, rechargez la base puis régénérez le fichier HTML. La requête SQL
personnalisée s'exécute dans le terminal, pas dans la page statique. Le
formulaire guidé permet de choisir une question et une commune et présente
le résultat ainsi que la requête SQL correspondante. Ces réponses sont
calculées à la génération, et non au moment du clic.

Le tableau de bord intègre également `docs/velib_map.html` : cet aperçu
nécessite ce fichier à côté du tableau de bord et une connexion Internet pour
Leaflet et le fond de carte. Il provient du dernier instantané brut utilisé
lors de la génération de la carte, et peut différer des résultats de la base
SQL. Actualisez-le avec `python scripts/make_map.py`. Le reste du tableau de
bord reste consultable hors ligne.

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
- `docs/velib_dashboard.html` — tableau de bord SQL (à générer).
