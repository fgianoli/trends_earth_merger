# Trends.Earth Regional Merger

**QGIS plugin — v1.4.0**

A QGIS plugin to split large-country Trends.Earth workloads into manageable
Google Earth Engine tasks and merge the resulting regional outputs back into a
single, statistically correct national dataset.

> **Multilingual:** the plugin interface is available in **English, Spanish,
> French, Russian, and Arabic**. The language is detected automatically from
> your QGIS locale setting. Arabic activates a right-to-left layout.
>
> Translated READMEs: [Español](README_es.md) · [Français](README_fr.md) · [Русский](README_ru.md) · [العربية](README_ar.md)

---

## Why This Plugin Exists

[Trends.Earth](https://trends.earth) computes SDG 15.3.1 (Land Degradation
Neutrality) indicators via Google Earth Engine (GEE). For very large countries
(Russia, Canada, Brazil, China, …) a single GEE task exceeds the platform's
timeout limits and fails.

The standard workaround is to **split the country into smaller regions** and
run each as a separate GEE task. This plugin handles both ends of that
workflow:

1. **Prepare Grid** — divide the country boundary into hex/rect cells and
   export each cell as a GeoJSON file ready to load into Trends.Earth as AOI.
2. **Merge** — once all GEE tasks complete and results are downloaded, merge
   the regional outputs back into one national dataset.

> **Important**: this plugin works *with* Trends.Earth and GEE, not instead of
> them. All actual indicator computation still happens in GEE via Trends.Earth.

---

## Installation

1. Clone or download this repository:
   ```
   git clone https://github.com/fgianoli/trends_earth_merger.git
   ```
2. Copy the `trends_earth_merger/` folder into your QGIS plugins directory:
   ```
   Windows : %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\
   Linux   : ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
   macOS   : ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/
   ```
3. In QGIS, go to **Plugins → Manage and Install Plugins**, find
   *Trends.Earth Regional Merger*, and enable it.
4. The plugin appears under **Plugins → Trends.Earth Merger → Open Merger**.

**Dependencies** (bundled with QGIS / OSGeo4W):
- GDAL (raster mosaicing) — always available in QGIS
- `openpyxl` (Excel merging) — install if missing: `pip install openpyxl`
- NumPy (Approach 2 recomputation) — available in OSGeo4W

---

## Full Workflow

### Step 1 — Prepare Grid

1. Load your country boundary into QGIS (any polygon layer, or a GeoJSON/
   shapefile).
2. Open the plugin and go to the **Prepare Grid** tab.
3. Select the AOI (file path or active QGIS layer).
4. Set the **target cell area** (km²). See the [cell size guide](#cell-size-guide) below.
5. Choose **Hexagonal** (recommended) or **Rectangular** grid.
6. Set the output folder and click **Generate Grid**.
7. Click **Preview in QGIS** to visualise the grid on the map.

Output files written to the output folder:

| File | Description |
|------|-------------|
| `te_cell_001.geojson` … `te_cell_NNN.geojson` | One file per cell — load each as AOI in Trends.Earth |
| `grid_index.json` | Summary of all cells (area, centre, coverage, workflow notes) |
| `grid_preview.geojson` | All cells as one FeatureCollection for QGIS preview |

### Step 2 — Submit One Template Task

Before batch-submitting, submit **one cell manually** to create a template job file:

1. Open Trends.Earth in QGIS.
2. Go to **SDG 15.3.1 → Calculate Sub-indicators**.
3. When asked for Area of Interest, choose **Load from file** and select
   `te_cell_001.geojson`.
4. Configure all parameters (time period, dataset options, etc.) and submit.
5. Trends.Earth saves the job to `~/trends_earth_data/running-jobs/`.

### Step 3 — Batch Submit Remaining Cells

Use the **Batch Submit** tab to automate the remaining N−1 submissions:

1. Open the plugin → **Batch Submit** tab.
2. Click **Auto-detect** to load the most recent template job automatically
   (or **Browse…** to pick the job JSON manually).
3. Click **Add cells from grid folder…** and select the folder where you
   generated the cells in Step 1.
4. Set the **task name prefix** and **delay between submissions** (default 2 s).
5. Click **Submit All Cells**. The list updates in real time:
   - ⏳ pending / in progress
   - ✓ submitted (green) — shows the GEE job ID
   - ✗ failed (red) — shows the error message
6. Click the **refresh** button in the Trends.Earth Running Jobs panel to see
   the submitted tasks immediately (auto-poll is every ~60 s).

> **Requirements:** You must be logged into Trends.Earth in the current QGIS
> session. The JWT token is read automatically from QGIS Auth Manager.

### Step 4 — Merge Regional Outputs

Once all regional datasets are downloaded:

1. Open the plugin and go to the **Sub-indicators Merge** or **SDG 15.3.1
   Report Merge** tab.
2. Click **Add Folder** for each regional dataset folder (UUID directory under
   `~/trends_earth_data/datasets/`), or use **Add from Trends.Earth data**
   to browse auto-detected datasets.
3. Select the **Aggregation Approach** (see below).
4. Choose an output folder and click **Merge**.

### Step 5 — Run the National SDG 15.3.1 Report (optional)

After merging sub-indicators, the plugin exports a **merged AOI GeoJSON** file
(`{task_name}_aoi.geojson`) in the output folder. This file represents the
union of all regional boundaries.

To compute the national SDG 15.3.1 report using the merged sub-indicators:

1. In Trends.Earth, go to **SDG 15.3.1 → Generate SDG 15.3.1 Report**.
2. When asked for Area of Interest, choose **Load from file** and select
   the exported `{task_name}_aoi.geojson`.
3. Point Trends.Earth to the merged sub-indicator dataset (the merged output
   folder) — the correct metadata is now embedded so all bands load correctly.
4. Run the report locally.

---

## Aggregation Approaches

When merging regional outputs three aggregation strategies apply. The plugin
lets you choose Approach 1 or 2 for rasters; Approach 3 is always applied to
tables.

### Approach 1 — Mosaic As-Is *(fastest)*

Directly mosaics all regional rasters without any recomputation.

**When to use:**
- Regions are ecologically coherent (each covers a distinct biome or climate
  zone with its own meaningful reference distribution).
- Cells are large (≥ 5,000 km²) so the GEE reference distribution is stable.
- You have visually inspected the boundary areas and confirmed no artefacts.

**Implication:**
Pixels near region boundaries may show classification discontinuities in the
Productivity **Performance** sub-indicator, because GEE computed the 90th
percentile reference independently for each region.

---

### Approach 2 — Recompute Performance Nationally *(recommended for small cells)*

After mosaicing, recomputes the Productivity Performance sub-indicator using
the **national** (full merged extent) 90th percentile as the reference — which
is exactly what GEE would have computed if the country had been submitted as
one single task.

**Algorithm** (mirrors `productivity_performance()` in GEE):
```
unit       = soil_taxonomy × 100 + land_cover_class
perc90[u]  = 90th-percentile of Mean_annual_NDVI_integral
             for all pixels in unit u, across the ENTIRE merged extent
ratio      = pixel_NDVI / perc90[unit]             (stored ×10,000 as Int16)
performance = -1 (degraded)  if ratio ≤ 0.5
            =  0 (stable)    if ratio > 0.5
```

Bands rewritten in the merged `*_Int16.tif`:
- `PERF_RATIO` — updated ratio (Int16 × 10,000)
- `PERF_DEG` — updated degradation class (-1 / 0)
- `prod5` — 5-class Land Productivity Dynamics (recomputed from updated perf)

**Required bands** (present in standard Trends.Earth sub-indicator output):
- `Mean_annual_NDVI_integral`
- `Productivity_performance_units`

**When to use:**
- General-purpose merging when nationally consistent Performance results are
  needed.
- Small cells (< 5,000 km²) where the per-cell reference distribution is
  unstable.
- When you need results equivalent to a single-task GEE run.

**Implication:** Adds processing time proportional to the size of the merged
raster and the number of unique soil/LC units.

---

### Approach 3 — Weighted Area Statistics *(always applied)*

For **Excel summary tables** and **JSON statistics**, area totals are
**summed** and percentage columns are **recalculated** from the summed totals —
never averaged or summed directly.

| Metric | Operation |
|--------|-----------|
| Area (km²) | SUM |
| Population count | SUM |
| Percentage (% degraded, etc.) | RECALCULATED from summed areas |
| Mean values (e.g. mean NDVI) | Area-weighted mean |

**Why averaging percentages is wrong:**

```
Region A: 15,000 km² degraded / 100,000 km² total = 15.0 %
Region B: 18,000 km² degraded /  50,000 km² total = 36.0 %

WRONG:   (15.0 + 36.0) / 2                            = 25.5 %  ← ignores area
CORRECT: (15,000 + 18,000) / (100,000 + 50,000) × 100 = 22.0 %  ← area-weighted
```

This approach is always applied regardless of raster approach selection.

---

## Approach Comparison

| | Approach 1 | Approach 2 | Approach 3 |
|---|---|---|---|
| **Applies to** | Rasters | Rasters | Tables (Excel / JSON) |
| **Operation** | Direct mosaic | Mosaic + recompute perf | Sum + recalculate % |
| **Speed** | Fast | Medium | Fast |
| **Performance artefacts** | Possible at boundaries | Eliminated | N/A |
| **Extra requirements** | None | NDVI integral band | openpyxl |
| **When to use** | Large cells, coherent regions | General / small cells | Always |
| **Always applied** | User choice | User choice | Yes |

---

## Cell Size Guide

The Productivity Performance sub-indicator uses the **90th percentile of NDVI
across the entire submitted geometry** as its reference. Cell size directly
affects the stability of that reference distribution.

| Cell area | Performance quality | Recommendation |
|-----------|--------------------|--------------------|
| ≥ 5,000 km² | Stable reference | Safe for all sub-indicators |
| 1,000 – 5,000 km² | Minor bias possible | Acceptable; use Approach 2 after merge |
| < 500 km² | Unstable reference | Not recommended |

**Typical task counts** at 10,000 km²/cell:
- Russia (17.1 M km²): ~1,700 tasks
- Canada (9.9 M km²): ~990 tasks
- Brazil (8.5 M km²): ~850 tasks
- DR Congo (2.3 M km²): ~230 tasks

Even at 1,700 tasks GEE handles parallel submissions well; submit batches and
monitor them in the GEE Tasks panel.

---

## Output File Structure

### Sub-indicators merge output
```
output_folder/
  merged_Int16.tif             19-band categorical raster (mosaiced)
  merged_Float32.tif            2-band population raster (mosaiced)
  merged.vrt                    Composite VRT (both TIFs) — used by Trends.Earth Load Data
  merged_metadata.json          Merged dataset metadata (union AOI, correct URI)
  {task_name}_aoi.geojson       Merged AOI — load in Trends.Earth for the SDG report step
  *.qmd                         QGIS metadata sidecar files
```

### SDG 15.3.1 report merge output
```
output_folder/
  merged_baseline.tif
  merged_baseline_sdg.tif
  merged_report_1.tif           (and report_2, report_3 … if present)
  merged_report_1_sdg.tif
  merged_reporting.tif
  merged_baseline_rasterdata.vrt
  merged_report_1_rasterdata.vrt
  merged_baseline.xlsx          Merged Excel summary tables
  merged_report_1.xlsx
  merged_summary.json           Merged area statistics
  merged_band_key.json          Band descriptors (copied from first region)
  merged_metadata.json          Merged dataset metadata (correct URI for all periods)
  reports/                      Merged report images/projects
  *.qmd                         QGIS metadata sidecar files
```

---

## Console Usage (PyQGIS)

```python
# Generate hex grid
from trends_earth_merger.grid_generator import GridGenerator
import json

aoi = json.load(open('/path/to/country_boundary.geojson'))
gen = GridGenerator()
cells = gen.generate(aoi_geojson=aoi, target_area_km2=10_000, grid_type='hex')
gen.export(cells, output_dir='/path/to/cells')
print(f'Generated {len(cells)} cells')

# Merge sub-indicators
from trends_earth_merger.raster_merger import merge_subindicators
result = merge_subindicators(
    ['/path/to/region1', '/path/to/region2'],
    '/path/to/output'
)

# Approach 2: recompute Performance nationally after merge
from trends_earth_merger.performance_recompute import recompute_performance
stats = recompute_performance('/path/to/output/merged_Int16.tif')
print(f"Pixels reclassified: {stats['n_pixels_changed']:,}")
print(f"Unique soil/LC units: {stats['n_unique_units']}")

# Merge SDG 15.3.1 report
from trends_earth_merger.raster_merger import merge_sdg_report
merge_sdg_report(
    ['/path/to/region1', '/path/to/region2'],
    '/path/to/output'
)

# Merge just Excel tables (Approach 3)
from trends_earth_merger.table_merger import merge_excel_reports
merge_excel_reports(
    ['/path/to/region1.xlsx', '/path/to/region2.xlsx'],
    '/path/to/merged.xlsx'
)

# Batch submit all cell GeoJSON files (must be logged into Trends.Earth)
from trends_earth_merger.batch_submit import (
    find_recent_subindicator_jobs, load_template_job, BatchSubmitWorker
)
import glob

jobs = find_recent_subindicator_jobs()          # find template job on disk
template = load_template_job(jobs[0]['path'])   # load params from template

cells = sorted(glob.glob('/path/to/cells/te_cell_*.geojson'))
worker = BatchSubmitWorker(
    template_params=template['params'],
    script_id=template['script_id'],
    cell_files=cells,
    task_name_prefix='MyCountry_baseline',
    delay_seconds=2.0,
)
worker.finished.connect(lambda n, f: print(f'Done: {n} submitted, {f} failed'))
worker.start()
```

---

## Technical Details

### Raster Mosaicing (GDAL Warp)

| Parameter | Sub-indicators Int16 | Sub-indicators Float32 | SDG report TIFs |
|-----------|---------------------|----------------------|-----------------|
| Resampling | Nearest-neighbor | Bilinear | Nearest-neighbor |
| NoData | -32768 | NaN | -32768 |
| Output format | GeoTIFF LZW 256×256 tiles | same | same |
| CRS | EPSG:4326 (WGS 84) | same | same |
| Overlap strategy | First valid pixel | First valid pixel | First valid pixel |

### VRT Construction

Sub-indicator VRTs are hand-crafted XML because GDAL's `BuildVRT` does not
correctly handle mixed Int16/Float32 datatypes in a single `separate=True`
virtual raster. The plugin generates the VRT XML directly, referencing the
two merged TIFs with proper band metadata.

The top-level `results.uri.uri` field in the merged metadata JSON always points
to this composite VRT, so Trends.Earth's **Load Data** function correctly loads
all bands with their styling.

### Percentage Recalculation (Approach 3)

Column classification in Excel sheets is done by header keyword scan:
- `%` or `percent` in header → percentage column (recalculated)
- `pop`, `people`, `population` → population column (summed)
- `area`, `km`, `sq`, `ha` → area column (summed)

For each percentage column, the plugin finds the nearest preceding area column
and computes: `pct = area_row / sum(all_area_rows) × 100`.

### Internationalisation (i18n)

All UI strings are wrapped with `tr()` from `i18n.py`. The locale is read from
`QgsSettings locale/userLocale` at plugin load and falls back to the system
locale. Translation dictionaries are pure Python — no `.ts`/`.qm` compilation
needed.

The Help tab HTML is served from `help_content.py` via `get_help_html(locale)`
and falls back to English for any unknown locale.

---

## Module Reference

| Module | Purpose |
|--------|---------|
| `plugin.py` | QGIS plugin entry point, toolbar/menu |
| `merger_dialog.py` | Qt dialog (5 tabs: Prepare Grid, Sub-indicators, SDG Report, Batch Submit, Help) |
| `raster_merger.py` | GDAL Warp mosaicing, VRT construction, QMD generation |
| `table_merger.py` | Excel/JSON Approach 3 weighted statistics |
| `metadata_merger.py` | JSON metadata union (AOI geometry, area stats, correct VRT URI) |
| `grid_generator.py` | Hex/rect/EFT grid generation and GeoJSON export |
| `performance_recompute.py` | Approach 2 national Performance recomputation |
| `batch_submit.py` | Batch GEE task submission via Trends.Earth REST API |
| `i18n.py` | Translation strings for ES / FR / RU / AR; `tr()`, `get_locale()`, `is_rtl()` |
| `help_content.py` | Help tab HTML in EN / ES / FR / RU / AR; `get_help_html(locale)` |

---

## Changelog

### v1.4.0
- **Multilingual support** (`i18n.py`, `help_content.py`): full UI and Help
  tab in English, Spanish, French, Russian, and Arabic; Arabic activates
  right-to-left layout direction; locale auto-detected from QGIS settings
- **Merged AOI export**: sub-indicator merge now writes `{task_name}_aoi.geojson`
  (union of all regional boundaries) to the output folder; load it in
  Trends.Earth as AOI for the **Generate SDG 15.3.1 Report** local step
- **Load Data fix**: corrected `results.uri.uri` in merged metadata JSONs to
  always point to the composite VRT; Trends.Earth's Load Data now loads all
  bands from the merged file correctly for both sub-indicator and SDG report
  merge types
- Translated READMEs: `README_es.md`, `README_fr.md`, `README_ru.md`,
  `README_ar.md`

### v1.3.0
- **Batch Submit tab** (`batch_submit.py`): submit all N cell GeoJSON files to
  GEE in one operation; reads JWT token from QGIS Auth Manager; uses a template
  job file for all parameters; real-time per-cell status in the UI
- **EFT-based grid** (`grid_generator.py`): third grid mode using Ecosystem
  Functional Types (vector or raster input); optional max-area subdivision;
  `generate_from_eft()` method; EFT cells note that Approach 2 is not needed
- **Raster Approach / Table Approach** separation in merge tabs: two distinct
  QGroupBox widgets — Approach 1/2 radio buttons for rasters, always-on
  Approach 3 description for tables
- Help tab updated with full Batch Submit documentation, EFT workflow, and
  troubleshooting for authentication errors

### v1.2.0
- **Prepare Grid tab**: generate hexagonal or rectangular cells over an AOI,
  export as GeoJSON files ready for Trends.Earth task submission
- **Aggregation Approach selector**: radio buttons for Approach 1 / 2 / 3
  with descriptions and implications in each merge tab
- **Approach 2 implementation** (`performance_recompute.py`): replicates GEE
  `productivity_performance()` locally on the merged raster; updates
  `PERF_RATIO`, `PERF_DEG`, and `prod5` bands
- **GridWorker** background thread for non-blocking grid generation
- **Live bias warning** label updates as cell size is adjusted
- **Preview in QGIS** button loads `grid_preview.geojson` as a vector layer
- Updated Help tab with full documentation of all three approaches,
  hexagonal grid workflow, and approach comparison table

### v1.1.0
- Multi-period support (auto-detect `report_2`, `report_3`, …)
- Band description validation with warnings
- Cancel button (graceful stop between GDAL operations)
- Auto-load merged layers to QGIS canvas
- QMD sidecar file generation
- Reports subfolder copying

### v1.0.0
- Initial release: sub-indicators and SDG 15.3.1 report merging

---

## License

MIT License — see [LICENSE](LICENSE) file.

## Author

GISWork — info@giswork.com
