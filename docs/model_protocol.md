# Historical study protocol

## Define response before analysis
Use GBIF's occurrence download tool (cite its DOI) to retrieve Estonia bird observations (Aves), 2020–2025, with geographic coordinates, human observation basis of record and appropriate licenses. Ideally restrict to one citizen-science platform to reduce collection-method differences. Exclude known coordinate issues and obscured/poor-precision coordinates (define an accuracy threshold in advance, e.g. 1 km); document exclusions and missing accuracy. Deduplicate by stable occurrence ID. Count observational records, not unique birds or actual species richness. Different people may report the same animal.

## Construct a 5 km grid
Use an equal-area or suitable national metric projection (e.g. EPSG:3301 Estonia L-EST97), overlay with Estonia's land boundary and retain only predominantly terrestrial cells or explicitly account for land area. Grid cells with no eligible records have count zero *if covered by the query*; that is not species absence. Convert points to the projected CRS and spatially join them to cells. Include all eligible cells.

Candidate features:
- Forest and wetland proportion, land-cover diversity: [Copernicus](https://land.copernicus.eu/). Record land cover product and year.
- Protected-area proportion: [Protected Planet](https://www.protectedplanet.net/) or national protected-area layers.
- Road and trail density (km per land km²): [OpenStreetMap](https://www.openstreetmap.org/copyright). Separate vehicular roads and paths; mapped trails may omit real trails.
- Population density (persons per land km²): [Statistics Estonia](https://www.stat.ee/en/find-statistics/spatial-data).

Each feature must correspond to the same spatial unit. Use consistent temporal coverage where possible. Do not assign missing features as zero. Create large contiguous blocks (e.g. 50 km grid IDs); assign each small cell to a block before modeling. Avoid adjacent train/test leakage further via buffer or alternate block sizes in a sensitivity analysis. Export the columns in data/model_template.csv. Keep the geographic boundaries with cell IDs separately for mapping predictions in GeoPandas/QGIS.

## Analysis
Run train_model.py and compare the combined held-out prediction errors against environment-only, accessibility-only and naive baseline. Consider log-count or count-regression approaches if counts are highly skewed. Report sample size, metrics and uncertainty, and test sensitivity to grid size, block size, date and filter choices. A negative residual means fewer reported records than predicted by the model, not necessarily undocumented biodiversity or measurement bias.

Use at least two different figure types in your assignment: a map of observed record counts (distinguish zero from missing), and the model comparison bar chart or held-out scatterplot. Use your winter field log and photos as lived context, not validation of national year-round biodiversity. Include your sampling limitations and original field observations, published sources and 750–1,000 word narrative.
