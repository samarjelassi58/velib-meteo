-- Schéma SQLite du projet Vélib' x Météo
-- Les codes station sont en TEXT : les id météo commencent par un 0 (ex. 01014002).

DROP TABLE IF EXISTS velib_stations;
DROP TABLE IF EXISTS meteo_observations;

CREATE TABLE velib_stations (
    stationcode                 TEXT PRIMARY KEY,
    name                        TEXT NOT NULL,
    is_installed                INTEGER NOT NULL CHECK (is_installed IN (0, 1)),
    is_renting                  INTEGER NOT NULL CHECK (is_renting IN (0, 1)),
    is_returning                INTEGER NOT NULL CHECK (is_returning IN (0, 1)),
    capacity                    INTEGER,
    numdocksavailable           INTEGER,
    numbikesavailable           INTEGER,
    mechanical                  INTEGER,
    ebike                       INTEGER,
    latitude                    REAL,
    longitude                   REAL,
    nom_arrondissement_communes TEXT,
    code_insee_commune          TEXT,
    duedate                     TEXT
);

CREATE TABLE meteo_observations (
    id_station      TEXT PRIMARY KEY,
    nom_usuel       TEXT,
    altitude        REAL,
    pack            TEXT,
    lat             REAL,
    lon             REAL,
    reference_time  TEXT,
    insert_time     TEXT,
    validity_time   TEXT,
    t               REAL,   -- température (°C)
    td              REAL,
    tx              REAL,
    tn              REAL,
    u               REAL,   -- humidité (%)
    ux              REAL,
    un              REAL,
    dd              REAL,
    ff              REAL,   -- vent (m/s)
    dxy             REAL,
    fxy             REAL,
    ddraf           REAL,
    raf             REAL,
    rr1             REAL,   -- pluie sur 1 h (mm)
    t_10            REAL,
    t_20            REAL,
    t_50            REAL,
    t_100           REAL,
    vv              REAL,
    etat_sol        REAL,
    sss             REAL,
    n               REAL,
    insolh          REAL,
    ray_glo01       REAL,
    pres            REAL,   -- hPa
    pmer            REAL    -- hPa
);

CREATE INDEX idx_velib_commune ON velib_stations (nom_arrondissement_communes);
CREATE INDEX idx_meteo_dept    ON meteo_observations (substr(id_station, 1, 2));
