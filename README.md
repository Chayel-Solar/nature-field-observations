# EcoTrack Estonia — The Unseen Forest 🌿

A Python research toolkit for UF's *Data Storytelling in a Digital Nation* study abroad. It combines personal iNaturalist records with standardized field observations and prepares an independent historical biodiversity-reporting machine-learning analysis.

**Research question:** How do environmental characteristics and human accessibility predict where bird biodiversity is digitally recorded in Estonia?

This is a study of **reporting patterns**, not a prediction of actual species abundance or proof of causal sampling bias.

## Quick start (Mac)

Unzip this project, open Terminal in the project folder, and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address displayed in Terminal (usually http://localhost:8501). On Windows activate with `.venv\Scripts\activate` instead. Python 3.10–3.12 recommended.

### Collect data during the trip

1. Install iNaturalist on your phone and sign in. Capture and upload bird photos/sounds. Keep GPS permissions enabled if appropriate, but respect geoprivacy.
2. Follow [the field protocol](docs/field_protocol.md). Use the offline Notes template on your phone if no connection or laptop is available.
3. In EcoTrack, save a **field session** for each standardized count, including visits with no sightings. Enter environmental and infrastructure details manually. Blank means unknown; zero means measured zero.
4. In **iNaturalist**, enter your username and adjust your date range (defaults to Dec 11–21, 2026). Sync when online. The app imports public observations, including all returned photo URLs, observation time, taxonomy and quality grade. No password or API token is required.
5. In **Link & annotate**, connect observations to the appropriate field session and enter individual counts, confidence and observation-specific notes.
6. In **Enrich & export**, optionally look up modeled weather or mapped distances. Download both CSVs frequently; also back up the SQLite file when the app is closed.

You can edit saved sessions. API updates never overwrite manual annotations. Sync is upsert-only; it does not delete observations removed from iNaturalist. The date filter does not remove older local records. This app is single-user, not a hosted multi-user service.

### Phone access

The simplest reliable workflow abroad is iNaturalist + offline Notes on your phone, then enter details into EcoTrack on your laptop. On a trusted private network only, you may run:

```bash
python -m streamlit run app.py --server.address 0.0.0.0
```

Open `http://YOUR_LAPTOP_LAN_IP:8501` on your phone on the same network. Keep laptop awake; firewall and network isolation may prevent access. This local app has no authentication: **do not expose it to a public network, forward its port, or publicly deploy it with private data**.

### CLI alternatives

```bash
python fetch_observations.py YOUR_USERNAME --start 2026-12-11 --end 2026-12-21 --birds-only
python build_dataset.py
python -m unittest discover -s tests -v
```

## Project files

| File | Role |
|---|---|
| app.py | Streamlit field notebook, sync, annotation, enrichment, export |
| storage.py | SQLite database and CSV export |
| fetch_observations.py | Paginated iNaturalist API sync |
| fetch_weather.py | Open-Meteo historical hourly weather enrichment |
| fetch_infrastructure.py | OpenStreetMap Overpass geometry and distance calculation |
| http_client.py | HTTP transport |
| build_dataset.py | Export personal field datasets |
| train_model.py | Spatially held-out Random Forest comparison and two figures |
| docs/field_protocol.md | Standardized counts and offline phone template |
| docs/model_protocol.md | Historical dataset construction, citations and limitations |
| tests/ | Automated mock-data checks |
| data/model_template.csv | Required columns for historical modeling input |

## Data schema

- **sessions.csv** — each independent timed visit, site/GPS, date/time in Estonia with UTC offset, habitat, weather, snow, road/trail distances, people, birds, signage and infrastructure. This retains zero-sighting sessions.
- **observations.csv** — one row per iNaturalist record, API metadata and photo links, optional session ID, count, confidence, notes. Unlinked records remain visible.
- **model_template.csv** — header for a separate historical national grid dataset. Do not merge this with the short winter field session sample.

API coordinates for obscured/private records are withheld in EcoTrack. API quality grade is not a confidence score. The iNaturalist photo links may be low-resolution and may expire; the original observation link remains available. Only links are stored, not image files.

Weather API results are modeled historical values near the session hour; the archive may lag recent days. Overpass distances are approximate straight-line distances to mapped road/path segments within 2 km, not walking distance. Missing distance means no eligible geometry found within that radius (or enrichment not run), not zero. Lookups send session coordinates to external public services; use only when appropriate. Field measurements are stored separately. Changing a saved session’s time or location clears stale automated enrichment; run it again afterward.

## Machine learning (after the trip)

Follow [the historical dataset protocol](docs/model_protocol.md) to obtain and document published data. Populate the grid CSV yourself; no fabricated historical records are included. Then:

```bash
python train_model.py data/model_data.csv
```

This trains baseline, environmental-only, accessibility-only and combined models using grouped spatial cross-validation and outputs held-out predictions, MAE/RMSE/R² and two figures. The actual national data preparation is a research task, not an automated downloader in this starter project.

## Sources

- [iNaturalist API](https://api.inaturalist.org/v1/docs/) and [download guidance](https://help.inaturalist.org/en/support/solutions/articles/151000170342-how-can-i-download-data-from-inaturalist-)
- [Open-Meteo historical weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)
- [GBIF](https://www.gbif.org/occurrence/search?country=EE)
- [Statistics Estonia spatial data](https://www.stat.ee/en/find-statistics/spatial-data)
- [Copernicus Land Monitoring Service](https://land.copernicus.eu/)

Record retrieval dates and exact dataset versions/DOIs for the final report. Keep your raw photos, private field logs, SQLite database and exported data off GitHub unless you have permission and have assessed sensitive locations. The .gitignore excludes data and outputs except the empty template.
