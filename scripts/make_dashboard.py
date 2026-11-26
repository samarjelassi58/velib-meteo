#!/usr/bin/env python3
"""Genere un tableau de bord HTML autonome depuis les requetes SQL du projet."""

import json
import sqlite3
import sys
from html import escape
from pathlib import Path

from load_sql import DB_PATH, read_queries

OUT = Path(__file__).resolve().parent.parent / "docs" / "velib_dashboard.html"

GUIDED_QUERIES = {
    "stations": {
        "label": "Combien de stations au total ?",
        "unit": "stations",
        "sql": "SELECT COUNT(*) FROM velib_stations WHERE nom_arrondissement_communes = ?",
    },
    "vides": {
        "label": "Combien de stations installées sont vides ?",
        "unit": "stations vides",
        "sql": "SELECT COUNT(*) FROM velib_stations WHERE nom_arrondissement_communes = ? AND is_installed = 1 AND numbikesavailable = 0",
    },
    "velos": {
        "label": "Combien de vélos sont disponibles dans les stations installées ?",
        "unit": "vélos disponibles",
        "sql": "SELECT SUM(numbikesavailable) FROM velib_stations WHERE nom_arrondissement_communes = ? AND is_installed = 1",
    },
}


def guided_data(conn):
    communes = [
        row[0] for row in conn.execute(
            """SELECT DISTINCT nom_arrondissement_communes FROM velib_stations
               WHERE nom_arrondissement_communes IS NOT NULL AND TRIM(nom_arrondissement_communes) <> ''
               ORDER BY nom_arrondissement_communes COLLATE NOCASE"""
        )
    ]
    return [
        {
            "commune": commune,
            "results": {
                key: conn.execute(question["sql"], (commune,)).fetchone()[0]
                for key, question in GUIDED_QUERIES.items()
            },
        }
        for commune in communes
    ]


def display(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, float):
        return escape(f"{value:.1f}".replace(".", ","))
    return escape(str(value))


def table(columns, rows):
    headings = "".join(f'<th scope="col">{escape(label)}</th>' for _, label in columns)
    if rows:
        body = "".join(
            "<tr>" + "".join(f"<td>{display(row[key])}</td>" for key, _ in columns) + "</tr>"
            for row in rows
        )
    else:
        body = f'<tr><td colspan="{len(columns)}">Aucun résultat disponible.</td></tr>'
    return f'<div class="scroll"><table><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table></div>'


def bars(rows, label, value, maximum, unit):
    if not rows:
        return '<p class="empty">Aucun résultat disponible.</p>'
    scale = maximum or max((row[value] or 0 for row in rows), default=0)
    return '<ul class="bars">' + "".join(
        f'<li><div><span>{display(row[label])}</span><strong>{display(row[value])} {escape(unit)}</strong></div>'
        f'<div class="track"><span style="width:{min(100, max(0, 100 * (row[value] or 0) / scale)) if scale else 0:.2f}%"></span></div></li>'
        for row in rows
    ) + "</ul>"


def render_dashboard(conn):
    conn.row_factory = sqlite3.Row
    stats = conn.execute("""
        SELECT COUNT(*) AS stations,
               COUNT(CASE WHEN numbikesavailable = 0 THEN 1 END) AS vides,
               SUM(numbikesavailable) AS velos, SUM(capacity) AS capacite,
               MIN(duedate) AS debut, MAX(duedate) AS fin
        FROM velib_stations WHERE is_installed = 1
    """).fetchone()
    dates_meteo = conn.execute(
        "SELECT MIN(validity_time), MAX(validity_time) FROM meteo_observations"
    ).fetchone()
    queries = read_queries()
    if len(queries) != 3:
        raise ValueError("Le tableau de bord attend exactement trois requêtes dans sql/queries.sql.")
    results = [(title, sql, conn.execute(sql).fetchall()) for title, sql in queries.items()]
    (title1, sql1, rows1), (title2, sql2, rows2), (title3, sql3, rows3) = results
    communes = guided_data(conn)
    options = "".join(
        f'<option value="{index}">{escape(row["commune"])}</option>'
        for index, row in enumerate(communes)
    )
    questions = "".join(
        f'<option value="{escape(key)}">{escape(question["label"])}</option>'
        for key, question in GUIDED_QUERIES.items()
    )
    guided_json = json.dumps(
        {"communes": communes, "questions": GUIDED_QUERIES}, ensure_ascii=True
    ).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    empty_communes = '<p class="empty">Aucune commune renseignée dans la base.</p>' if not communes else ""

    def sql_details(sql):
        return f"<details><summary>Voir la requête SQL</summary><pre><code>{escape(sql)}</code></pre></details>"

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vélib’ × météo — Tableau de bord SQL</title>
<style>
:root{{--ink:#142c39;--muted:#607681;--teal:#007c72;--line:#dce8e5;--orange:#db704c}}
*{{box-sizing:border-box}}body{{margin:0;background:#f2f7f5;color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1220px;margin:auto;padding:36px 24px 60px}}header{{display:flex;justify-content:space-between;align-items:end;gap:20px;flex-wrap:wrap;margin-bottom:26px}}.eyebrow{{font-size:12px;letter-spacing:.13em;text-transform:uppercase;font-weight:800;color:var(--teal)}}
h1{{font-size:clamp(30px,5vw,46px);line-height:1.12;margin:7px 0}}h2{{font-size:21px;margin:4px 0 7px}}p{{color:var(--muted);margin:0 0 14px}}a{{color:var(--teal)}}.date{{font-size:13px}}.flow{{background:#dff1eb;border-radius:12px;padding:14px 18px;margin-bottom:22px;color:#24564e}}.flow strong{{color:#006d61}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:22px}}.card,.panel{{background:white;border:1px solid var(--line);border-radius:16px;box-shadow:0 5px 22px #193c3210}}.card{{padding:17px 20px}}.card span{{color:var(--muted);font-size:13px}}.card strong{{display:block;font-size:30px;color:var(--teal)}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start}}.panel{{padding:22px;margin-bottom:18px;min-width:0}}.panel p{{font-size:13px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:9px;border-bottom:1px solid #edf2f0;text-align:left;white-space:nowrap}}thead th{{color:var(--muted);font-weight:600}}
.bars{{list-style:none;padding:0;margin:16px 0}}.bars li{{margin:0 0 11px;font-size:13px}}.bars li>div:first-child{{display:flex;justify-content:space-between;gap:12px}}.track{{height:8px;background:#edf2f0;border-radius:8px;margin-top:5px;overflow:hidden}}.track span{{display:block;height:100%;background:var(--orange);border-radius:8px}}.fill .track span{{background:var(--teal)}}
details{{margin-top:15px;font-size:13px}}summary{{cursor:pointer;color:var(--teal);font-weight:700}}pre{{overflow-x:auto;padding:14px;background:#142c39;color:#e3f5ef;border-radius:10px;font-size:12px}}.note{{background:#e8f4f1;border-radius:10px;padding:13px 15px;margin-top:15px;color:#395b59;font-size:13px}}.empty,footer{{color:var(--muted);font-size:13px}}
.guided-form{{display:flex;align-items:end;gap:14px;flex-wrap:wrap}}.guided-form label{{display:grid;gap:5px;font-weight:600;flex:1 1 220px}}select,button{{font:inherit;border-radius:8px;padding:10px;border:1px solid #b9cfca}}select{{background:white;min-width:0;width:100%}}button{{background:var(--teal);color:white;border-color:var(--teal);font-weight:700;cursor:pointer}}button:disabled{{opacity:.5;cursor:not-allowed}}.answer{{margin-top:18px;padding:15px;background:#e8f4f1;border-radius:10px}}.answer strong{{font-size:24px;color:var(--teal)}}.answer p{{margin:0}}.answer pre{{white-space:pre-wrap;overflow-wrap:anywhere}}
.map-frame{{width:100%;height:500px;border:1px solid var(--line);border-radius:12px;display:block}}.map-legend{{display:flex;gap:10px 20px;flex-wrap:wrap;margin:15px 0;color:var(--ink);font-size:13px}}.map-legend span{{display:flex;align-items:center;gap:7px}}.map-legend i{{display:inline-block;width:12px;height:12px;border-radius:50%}}.map-link{{display:inline-block;margin-top:12px;font-weight:700}}
@media(max-width:850px){{.grid{{grid-template-columns:1fr}}.cards{{grid-template-columns:repeat(2,1fr)}}}}@media(max-width:500px){{main{{padding:22px 14px}}.card strong{{font-size:24px}}}}
</style>
</head>
<body><main>
<header><div><div class="eyebrow">Mission SQL · Python → SQLite → visualisation</div>
<h1>Vélib’ × météo</h1><p>Une lecture visuelle des trois questions métier du projet.</p></div>
<div class="date">Dates Vélib’ : {display(stats["debut"])} → {display(stats["fin"])}<br>
Dates météo : {display(dates_meteo[0])} → {display(dates_meteo[1])}</div></header>
<div class="flow"><strong>Le SQL au cœur du projet</strong> · Les CSV nettoyés sont chargés dans SQLite ; les trois requêtes métier sont exécutées pour produire cette page. Dépliez chaque requête pour voir son SQL.</div>
<section class="cards" aria-label="Chiffres clés des stations installées">
<div class="card"><span>Stations installées</span><strong>{display(stats["stations"])}</strong></div>
<div class="card"><span>Stations sans vélo</span><strong>{display(stats["vides"])}</strong></div>
<div class="card"><span>Vélos disponibles</span><strong>{display(stats["velos"])}</strong></div>
<div class="card"><span>Capacité totale</span><strong>{display(stats["capacite"])}</strong></div>
</section>
<section class="panel"><div class="eyebrow">Carte interactive · Disponibilité</div><h2>Les stations en un coup d’œil</h2>
<p>Zoomez ou déplacez la carte, puis cliquez sur une station pour voir son nom, ses vélos disponibles et ses bornes libres.</p>
<div class="map-legend" aria-label="Légende des couleurs">
<span><i style="background:#d7191c"></i>Vide : 0 vélo</span>
<span><i style="background:#fdae61"></i>Faible : moins de 25 %</span>
<span><i style="background:#a6d96a"></i>Moyen : de 25 à moins de 60 %</span>
<span><i style="background:#1a9641"></i>Bien fourni : 60 % ou plus</span>
</div>
<iframe class="map-frame" src="velib_map.html" title="Carte interactive des stations Vélib’" loading="lazy"></iframe>
<a class="map-link" href="velib_map.html" target="_blank" rel="noopener">Ouvrir la carte en grand ↗</a>
<div class="note">La carte nécessite le fichier velib_map.html à côté de cette page et une connexion Internet pour le fond et Leaflet. Elle utilise le dernier fichier Vélib’ brut disponible lors de sa génération ; ses données peuvent donc différer de celles de la base SQL du dashboard. Pour l’actualiser, lancez <code>python scripts/make_map.py</code>.</div>
</section>
<div class="grid">
<section class="panel"><div class="eyebrow">Requête SQL 01 · Disponibilité</div><h2>{escape(title1)}</h2>
<p>Les 10 communes ayant le plus de stations installées sans vélo.</p>
{bars(rows1, "commune", "nb_vides", None, "vides")}
{table([("commune", "Commune"), ("nb_stations", "Stations"), ("nb_vides", "Vides"), ("pct_vides", "Vides (%)")], rows1)}
{sql_details(sql1)}</section>
<section class="panel fill"><div class="eyebrow">Requête SQL 02 · Remplissage</div><h2>{escape(title2)}</h2>
<p>Les 10 communes les moins remplies parmi celles ayant au moins 5 stations installées de capacité positive. Le taux est le total des vélos divisé par la capacité totale.</p>
{bars(rows2, "commune", "taux_remplissage_pct", 100, "%")}
{table([("commune", "Commune"), ("nb_stations", "Stations"), ("velos", "Vélos"), ("capacite", "Capacité"), ("taux_remplissage_pct", "Remplissage (%)")], rows2)}
{sql_details(sql2)}</section></div>
<section class="panel"><div class="eyebrow">Requête SQL 03 · Croisement des données</div><h2>{escape(title3)}</h2>
<p>Les stations Vélib’ sont associées à la station météo d’Île-de-France la plus proche disposant d’une température. Les 10 groupes les plus représentés sont affichés.</p>
{bars(rows3, "station_meteo", "taux_remplissage_pct", 100, "%")}
{table([("station_meteo", "Station météo"), ("temp_c", "Température (°C)"), ("pluie_1h_mm", "Pluie 1 h (mm)"), ("vent_ms", "Vent (m/s)"), ("nb_stations_velib", "Stations Vélib’"), ("taux_remplissage_pct", "Remplissage (%)")], rows3)}
<div class="note">Association géographique approximative, sans rapprochement temporel. Les dates affichées ci-dessus couvrent l’ensemble de chaque table, pas nécessairement les observations associées. Cet instantané ne démontre pas une influence causale de la météo. « — » signifie donnée manquante.</div>
{sql_details(sql3)}</section>
<section class="panel"><div class="eyebrow">Bonus SQL · Exploration guidée</div><h2>Posez une question sur une commune</h2>
<p>Choisissez une question et une commune pour découvrir le résultat et la requête SQL correspondante.</p>
<form id="guided-form" class="guided-form">
<label for="guided-question">Question<select id="guided-question">{questions}</select></label>
<label for="guided-commune">Commune<select id="guided-commune">{options}</select></label>
<button type="submit"{" disabled" if not communes else ""}>Afficher le résultat</button>
</form>
{empty_communes}
<div id="guided-answer" class="answer" aria-live="polite" hidden>
<p id="guided-context"></p><strong id="guided-value"></strong>
<details><summary>Voir la requête SQL</summary><pre><code id="guided-sql"></code></pre></details>
</div>
<div class="note">Ces résultats ont été calculés par SQLite lors de la génération du fichier : ils ne se mettent pas à jour automatiquement. Les questions proposées sont prédéfinies ; pour écrire une requête libre, utilisez <code>python scripts/load_sql.py --no-load --sql "SELECT ..."</code> dans un terminal.</div></section>
<footer>Généré depuis la base SQLite locale · <a href="velib_map.html">Voir la carte des stations</a></footer>
</main>
<script>
const guidedData = {guided_json};
document.getElementById("guided-form").addEventListener("submit", function (event) {{
  event.preventDefault();
  const commune = guidedData.communes[Number(document.getElementById("guided-commune").value)];
  const key = document.getElementById("guided-question").value;
  const question = guidedData.questions[key];
  if (!commune || !question) return;
  const value = commune.results[key];
  document.getElementById("guided-context").textContent = question.label + " · " + commune.commune;
  document.getElementById("guided-value").textContent = value === null
    ? "Donnée non disponible" : new Intl.NumberFormat("fr-FR").format(value) + " " + question.unit;
  document.getElementById("guided-sql").textContent =
    question.sql.replace("?", "'" + commune.commune.replace(/'/g, "''") + "'") + ";";
  document.getElementById("guided-answer").hidden = false;
}});
</script></body></html>"""


def main():
    if not DB_PATH.is_file():
        sys.exit(f"[ERREUR] Base introuvable : {DB_PATH}. Lancez d'abord python scripts/load_sql.py")
    try:
        with sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True) as conn:
            html = render_dashboard(conn)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(html, encoding="utf-8")
    except (sqlite3.Error, OSError, ValueError) as exc:
        sys.exit(f"[ERREUR] Génération du tableau de bord impossible : {exc}")
    print(f"[OK] Tableau de bord généré : {OUT}")


if __name__ == "__main__":
    main()
