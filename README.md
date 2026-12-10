# EcoTrack Estonia

[![Open in Streamlit](https://img.shields.io/badge/Open_in-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://nature-field-observations-pasjbfqkeeb6u3sqy4zdyt.streamlit.app/)

## The Unseen Forest

EcoTrack Estonia is a Python research toolkit for the UF study abroad course Data Storytelling in a Digital Nation. It combines my iNaturalist records with standardized field observations and sets up a separate machine learning analysis of historical bird reporting.

## Research question

How do environmental characteristics and human accessibility predict where bird biodiversity is digitally recorded in Estonia?

This project studies reporting patterns. It does not predict actual species abundance, and it does not prove that sampling bias is causal.

## Quick start on Mac

Unzip the project and open Terminal in the project folder. Then run these commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address that Terminal prints. It is usually `http://localhost:8501`. On Windows, activate with `.venv\Scripts\activate` instead. Python 3.10 to 3.12 is recommended.

## Collecting data during the trip

1. Install iNaturalist on your phone and sign in. Upload bird photos and sounds. Keep GPS on if it makes sense and respect geoprivacy.
2. Follow the field protocol in `docs/field_protocol.md`. If you have no connection or laptop, use the offline Notes template on your phone.
3. In EcoTrack, save a field session for every standardized count. This includes visits with no sightings. Enter environmental and infrastructure details by hand. A blank means unknown and a zero means a measured zero.
4. In the iNaturalist tab, enter your username and set the date range. It defaults to December 11 to 21, 2026. Sync when you are online. The app imports public observations with every returned photo URL, the observation time, taxonomy and quality grade. You do not need a password or API token.
5. In **Link & annotate**, connect each observation to its field session. Add individual counts, confidence and notes for that observation.
6. In **Enrich & export**, you can look up modeled weather or mapped distances. Download both CSVs often. Back up the SQLite file too while the app is closed.

### Good to know

- You can edit saved sessions.
- API updates never overwrite your manual annotations.
- Sync only adds and updates records. It does not delete observations that were removed from iNaturalist.
- The date filter does not remove older local records.
- This app is for one user. It is not a hosted multi user service.

## Phone access

The simplest workflow abroad is iNaturalist plus offline Notes on your phone. You can enter the details into EcoTrack on your laptop later.

On a trusted private network only, you can run this.

```bash
python -m streamlit run app.py --server.address 0.0.0.0
```

Then open `http://YOUR_LAPTOP_LAN_IP:8501` on your phone while it is on the same network. Keep the laptop awake. A firewall or network isolation may still block access.

This local app has no authentication. Do not expose it to a public network, forward its port or deploy it publicly with private data.

## Command line options

```bash
python fetch_observations.py YOUR_USERNAME --start 2026-12-11 --end 2026-12-21 --birds-only
python build_dataset.py
python -m unittest discover -s tests -v
```

## Project files

| File | Role |
|---|---|
| `app.py` | Streamlit field notebook, sync, annotation, enrichment and export |
| `storage.py` | SQLite database and CSV export |
| `fetch_observations.py` | Paginated iNaturalist API sync |
| `fetch_weather.py` | Open-Meteo historical hourly weather enrichment |
| `fetch_infrastructure.py` | OpenStreetMap Overpass geometry and distance calculation |
| `http_client.py` | HTTP transport |
| `build_dataset.py` | Exports personal field datasets |
| `train_model.py` | Spatially held out Random Forest comparison and two figures |
| `docs/field_protocol.md` | Standardized counts and offline phone template |
| `docs/model_protocol.md` | Historical dataset construction, citations and limitations |
| `tests/` | Automated mock data checks |
| `data/model_template.csv` | Required columns for historical modeling input |

## Data schema

**sessions.csv** holds each independent timed visit. It records the site and GPS, the date and time in Estonia with the UTC offset, habitat, weather, snow, road and trail distances, people, birds, signage and infrastructure. Sessions with zero sightings stay in this file.

**observations.csv** has one row per iNaturalist record. It includes API metadata, photo links, an optional session ID, count, confidence and notes. Unlinked records stay visible.

**model_template.csv** is the header for a separate historical national grid dataset. Do not merge it with the short winter field sample.

### Data notes

- EcoTrack withholds API coordinates for obscured or private records.
- The API quality grade is not a confidence score.
- iNaturalist photo links may be low resolution and may expire. The original observation link stays available. Only links are stored and never image files.
- Weather results are modeled historical values near the session hour. The archive may lag behind recent days.
- Overpass distances are approximate straight line distances to mapped road or path segments within 2 km. They are not walking distances.
- A missing distance means no eligible geometry was found within 2 km or enrichment was not run. It does not mean zero.
- Lookups send session coordinates to outside public services. Only use them when that is appropriate.
- Field measurements are stored separately from enrichment results.
- Changing a saved session's time or location clears its old automated enrichment. Run enrichment again afterward.

## Machine learning after the trip

Follow the historical dataset protocol in `docs/model_protocol.md` to get and document published data. You fill in the grid CSV yourself. No made up historical records are included. Then run this.

```bash
python train_model.py data/model_data.csv
```

This trains four models. They are a baseline, an environmental only model, an accessibility only model and a combined model. It uses grouped spatial cross validation and outputs held out predictions, MAE, RMSE, R² and two figures. Preparing the national data is a research task. This starter project does not download it for you.

## Sources

- iNaturalist API and download guidance
- Open-Meteo historical weather API
- OpenStreetMap contributors and the Overpass API
- GBIF
- Statistics Estonia spatial data
- Copernicus Land Monitoring Service

Record the retrieval dates and exact dataset versions or DOIs for the final report.

## Privacy

Keep raw photos, private field logs, the SQLite database and exported data off GitHub unless you have permission and have checked for sensitive locations. The `.gitignore` excludes data and outputs except for the empty template.
