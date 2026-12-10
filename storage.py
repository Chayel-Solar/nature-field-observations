"""Local SQLite storage. API fields and researcher annotations are separate."""
import sqlite3
import csv
import io
import os
from pathlib import Path
from contextlib import contextmanager
from uuid import uuid4

DB = Path(os.environ.get("ECOTRACK_DB", "data/ecotrack.sqlite3"))
SESSION_FIELDS = ("site","start_time","duration_min","latitude","longitude","habitat",
    "temperature_c","weather","snow_pct","road_distance_m","trail_distance_m",
    "people_passing","birds_total","signage","infrastructure","notes")
OBS_FIELDS = ("observation_id","username","observed_on","observed_at","latitude","longitude",
    "positional_accuracy_m","geoprivacy","scientific_name","common_name","taxon_group",
    "quality_grade","photo_urls","source_url","api_description")
ANNOTATION_FIELDS = ("session_id","individual_count","identification_confidence","field_notes")
SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
 session_id TEXT PRIMARY KEY, site TEXT NOT NULL, start_time TEXT NOT NULL,
 duration_min REAL NOT NULL CHECK(duration_min>0),
 latitude REAL, longitude REAL, habitat TEXT, temperature_c REAL, weather TEXT,
 snow_pct REAL CHECK(snow_pct BETWEEN 0 AND 100), road_distance_m REAL,
 trail_distance_m REAL, people_passing INTEGER CHECK(people_passing>=0),
 birds_total INTEGER CHECK(birds_total>=0), signage TEXT, infrastructure TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS observations (
 observation_id INTEGER PRIMARY KEY, username TEXT, observed_on TEXT, observed_at TEXT,
 latitude REAL, longitude REAL, positional_accuracy_m REAL, geoprivacy TEXT,
 scientific_name TEXT, common_name TEXT, taxon_group TEXT, quality_grade TEXT,
 photo_urls TEXT, source_url TEXT, api_description TEXT
);
CREATE TABLE IF NOT EXISTS annotations (
 observation_id INTEGER PRIMARY KEY REFERENCES observations(observation_id),
 session_id TEXT REFERENCES sessions(session_id), individual_count INTEGER CHECK(individual_count>=1),
 identification_confidence TEXT, field_notes TEXT
);
CREATE TABLE IF NOT EXISTS enrichment (
 session_id TEXT PRIMARY KEY REFERENCES sessions(session_id),
 modeled_temperature_c REAL, weather_code INTEGER, weather_hour_utc TEXT, weather_source TEXT,
 mapped_road_distance_m REAL, mapped_trail_distance_m REAL, search_radius_m INTEGER,
 map_source TEXT, map_checked_utc TEXT
);
"""
@contextmanager
def connect(path=None):
    path = Path(path or DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        conn.executescript(SCHEMA)
        with conn:
            yield conn
    finally:
        conn.close()

def save_session(record, session_id=None, path=None):
    sid = session_id or uuid4().hex[:12]
    with connect(path) as c:
        # Do not retain auto-enrichment for edited locations/times.
        old = c.execute("SELECT latitude, longitude, start_time FROM sessions WHERE session_id=?", (sid,)).fetchone()
        if old and any(old[k] != record.get(k) for k in ("latitude","longitude","start_time")):
            c.execute("DELETE FROM enrichment WHERE session_id=?", (sid,))
        columns = ("session_id",) + SESSION_FIELDS
        c.execute(f"INSERT INTO sessions ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)}) "
            f"ON CONFLICT(session_id) DO UPDATE SET {','.join(f'{x}=excluded.{x}' for x in SESSION_FIELDS)}",
            [sid]+[record.get(k) for k in SESSION_FIELDS])
    return sid

def sync_records(records, path=None):
    with connect(path) as c:
        c.executemany(f"INSERT INTO observations ({','.join(OBS_FIELDS)}) VALUES ({','.join('?' for _ in OBS_FIELDS)}) "
            f"ON CONFLICT(observation_id) DO UPDATE SET {','.join(f'{x}=excluded.{x}' for x in OBS_FIELDS[1:])}",
            [[r.get(k) for k in OBS_FIELDS] for r in records])

def annotate(obs_id, record, path=None):
    with connect(path) as c:
        c.execute("INSERT INTO annotations VALUES (?,?,?,?,?) ON CONFLICT(observation_id) DO UPDATE SET "
                  + ",".join(f"{x}=excluded.{x}" for x in ANNOTATION_FIELDS),
                  [obs_id]+[record.get(k) for k in ANNOTATION_FIELDS])

def enrich_session(sid, values, path=None):
    allowed = {"modeled_temperature_c","weather_code","weather_hour_utc","weather_source",
               "mapped_road_distance_m","mapped_trail_distance_m","search_radius_m","map_source","map_checked_utc"}
    keys = tuple(values)
    if not keys or not set(keys)<=allowed:
        raise ValueError("Invalid enrichment columns")
    with connect(path) as c:
        c.execute(f"INSERT INTO enrichment (session_id,{','.join(keys)}) VALUES ({','.join('?' for _ in range(len(keys)+1))}) "
                  f"ON CONFLICT(session_id) DO UPDATE SET {','.join(f'{k}=excluded.{k}' for k in keys)}",
                  [sid]+[values[k] for k in keys])

QUERIES = {
 "sessions": "SELECT s.*,e.modeled_temperature_c,e.weather_code,e.weather_hour_utc,e.weather_source,e.mapped_road_distance_m,e.mapped_trail_distance_m,e.search_radius_m,e.map_source,e.map_checked_utc FROM sessions s LEFT JOIN enrichment e USING(session_id) ORDER BY start_time",
 "observations": "SELECT o.*, a.session_id,a.individual_count,a.identification_confidence,a.field_notes FROM observations o LEFT JOIN annotations a USING(observation_id) ORDER BY observed_at"
}
def rows(table, path=None):
    with connect(path) as c:
        return [dict(r) for r in c.execute(QUERIES[table])]

def export_csv(table, path=None):
    with connect(path) as c:
        cursor=c.execute(QUERIES[table])
        out=io.StringIO()
        writer=csv.writer(out)
        writer.writerow([x[0] for x in cursor.description])
        writer.writerows(cursor)
        return out.getvalue()
