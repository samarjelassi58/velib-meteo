-- Requêtes métier. Chaque requête commence par une ligne "-- name: ..."
-- (lues par scripts/load_sql.py). Une seule instruction SQL par requête.

-- name: Communes avec le plus de stations vides
SELECT nom_arrondissement_communes AS commune,
       COUNT(*)                                            AS nb_stations,
       SUM(CASE WHEN numbikesavailable = 0 THEN 1 ELSE 0 END) AS nb_vides,
       ROUND(100.0 * SUM(CASE WHEN numbikesavailable = 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_vides
FROM velib_stations
WHERE is_installed = 1
GROUP BY nom_arrondissement_communes
ORDER BY nb_vides DESC, pct_vides DESC
LIMIT 10;

-- name: Taux de remplissage par commune (communes de 5 stations ou plus)
SELECT nom_arrondissement_communes AS commune,
       COUNT(*)                    AS nb_stations,
       SUM(numbikesavailable)      AS velos,
       SUM(capacity)               AS capacite,
       ROUND(100.0 * SUM(numbikesavailable) / SUM(capacity), 1) AS taux_remplissage_pct
FROM velib_stations
WHERE is_installed = 1 AND capacity > 0
GROUP BY nom_arrondissement_communes
HAVING COUNT(*) >= 5
ORDER BY taux_remplissage_pct ASC
LIMIT 10;

-- name: Vélib' x météo (station météo la plus proche de chaque station Vélib')
WITH meteo_idf AS (
    SELECT id_station, nom_usuel, lat, lon, t, rr1, ff
    FROM meteo_observations
    WHERE substr(id_station, 1, 2) IN ('75', '77', '78', '91', '92', '93', '94', '95')
      AND t IS NOT NULL
),
paires AS (
    SELECT v.stationcode, v.numbikesavailable, v.capacity,
           m.id_station, m.nom_usuel, m.t, m.rr1, m.ff,
           (v.latitude - m.lat) * (v.latitude - m.lat)
         + ((v.longitude - m.lon) * 0.658) * ((v.longitude - m.lon) * 0.658) AS d2
    FROM velib_stations v
    JOIN meteo_idf m
    WHERE v.is_installed = 1 AND v.capacity > 0
),
plus_proche AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY stationcode ORDER BY d2) AS rang
    FROM paires
)
SELECT nom_usuel AS station_meteo,
       t         AS temp_c,
       rr1       AS pluie_1h_mm,
       ff        AS vent_ms,
       COUNT(*)  AS nb_stations_velib,
       ROUND(100.0 * SUM(numbikesavailable) / SUM(capacity), 1) AS taux_remplissage_pct
FROM plus_proche
WHERE rang = 1
GROUP BY id_station
ORDER BY nb_stations_velib DESC
LIMIT 10;
