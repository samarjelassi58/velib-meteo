#!/usr/bin/env python3
"""
Genere une carte interactive (HTML autonome) a partir du dernier snapshot Velib'.

Lit le JSON le plus recent de data/raw/ et ecrit docs/velib_map.html :
une carte Leaflet ou chaque station est un point colore selon son taux de
remplissage (rouge = vide, vert = plein de velos). Cliquer un point affiche
le detail de la station.

Usage : python scripts/make_map.py
Aucune dependance externe (Leaflet charge via CDN dans le navigateur).
"""

import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "velib_map.html"


def latest_snapshot() -> Path:
    files = sorted(RAW.glob("velib_*.json"))
    if not files:
        raise SystemExit("Aucun snapshot JSON dans data/raw/. Lancez d'abord collect_velib.py")
    return files[-1]


def main() -> None:
    src = latest_snapshot()
    records = json.loads(src.read_text(encoding="utf-8"))

    # On ne garde que le strict necessaire pour alleger le HTML
    points = []
    for r in records:
        geo = r.get("coordonnees_geo") or {}
        lat, lon = geo.get("lat"), geo.get("lon")
        if lat is None or lon is None:
            continue
        points.append({
            "n": r.get("name", ""),
            "code": r.get("stationcode", ""),
            "cap": r.get("capacity", 0),
            "b": r.get("numbikesavailable", 0),
            "m": r.get("mechanical", 0),
            "e": r.get("ebike", 0),
            "d": r.get("numdocksavailable", 0),
            "c": r.get("nom_arrondissement_communes", ""),
            "lat": lat,
            "lon": lon,
        })

    data_js = json.dumps(points, ensure_ascii=False)
    title = f"Vélib' — {len(points)} stations — {src.stem.replace('velib_', '')}"

    html = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html,body{margin:0;height:100%;font-family:system-ui,Segoe UI,Arial,sans-serif}
  #map{height:100vh;width:100%}
  .hdr{position:absolute;z-index:1000;top:10px;left:50px;background:rgba(255,255,255,.92);
       padding:8px 14px;border-radius:8px;box-shadow:0 1px 6px rgba(0,0,0,.3);font-size:14px}
  .hdr b{font-size:15px}
  .lgd{position:absolute;z-index:1000;bottom:18px;left:10px;background:rgba(255,255,255,.92);
       padding:8px 12px;border-radius:8px;box-shadow:0 1px 6px rgba(0,0,0,.3);font-size:12px}
  .dot{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:middle}
</style>
</head>
<body>
<div class="hdr"><b>__TITLE__</b><br>Couleur = vélos disponibles (rouge vide → vert plein)</div>
<div class="lgd">
  <span class="dot" style="background:#d7191c"></span>0 vélo (vide)<br>
  <span class="dot" style="background:#fdae61"></span>faible<br>
  <span class="dot" style="background:#a6d96a"></span>moyen<br>
  <span class="dot" style="background:#1a9641"></span>bien rempli
</div>
<div id="map"></div>
<script>
const DATA = __DATA__;
const map = L.map('map').setView([48.856, 2.352], 12);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  {maxZoom:19, attribution:'&copy; OpenStreetMap'}).addTo(map);

function color(ratio){
  if(ratio<=0) return '#d7191c';
  if(ratio<0.25) return '#fdae61';
  if(ratio<0.6) return '#a6d96a';
  return '#1a9641';
}
DATA.forEach(s=>{
  const ratio = s.cap>0 ? s.b/s.cap : 0;
  L.circleMarker([s.lat,s.lon],{
    radius: Math.max(4, Math.min(12, 3+s.cap/8)),
    fillColor: color(ratio), color:'#333', weight:.6, fillOpacity:.85
  }).addTo(map).bindPopup(
    `<b>${s.n}</b> <small>(${s.code})</small><br>`+
    `Commune : ${s.c}<br>`+
    `Vélos : <b>${s.b}</b> / ${s.cap} (méca ${s.m} · élec ${s.e})<br>`+
    `Bornes libres : ${s.d}`
  );
});
</script>
</body>
</html>"""

    html = html.replace("__TITLE__", title).replace("__DATA__", data_js)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"[OK] Carte generee : {OUT}  ({len(points)} stations)")


if __name__ == "__main__":
    main()
