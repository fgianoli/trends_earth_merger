"""
Qt dialog for the Trends.Earth Regional Merger plugin.
"""

import json
import os
import traceback
from pathlib import Path

from qgis.PyQt.QtCore import Qt, QThread, pyqtSignal
from qgis.PyQt.QtGui import QColor

# ---------------------------------------------------------------------------
# Qt5 / Qt6 enum compatibility
# In Qt6 all enums are scoped (Qt.CursorShape.PointingHandCursor, etc.).
# In Qt5 they live directly on Qt (Qt.PointingHandCursor).
# We normalise here so the rest of the file works unchanged on both versions.
# ---------------------------------------------------------------------------
try:
    _Qt_PointingHandCursor = Qt.CursorShape.PointingHandCursor   # Qt6
    _Qt_UserRole           = Qt.ItemDataRole.UserRole            # Qt6
    _Qt_ItemIsEnabled      = Qt.ItemFlag.ItemIsEnabled           # Qt6
    _Qt_RightToLeft        = Qt.LayoutDirection.RightToLeft      # Qt6
except AttributeError:
    _Qt_PointingHandCursor = Qt.PointingHandCursor               # Qt5
    _Qt_UserRole           = _Qt_UserRole                         # Qt5
    _Qt_ItemIsEnabled      = _Qt_ItemIsEnabled                    # Qt5
    _Qt_RightToLeft        = Qt.RightToLeft                      # Qt5
from qgis.PyQt.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QLineEdit,
    QRadioButton,
    QFileDialog,
    QProgressBar,
    QMessageBox,
    QGroupBox,
    QScrollArea,
    QTextEdit,
    QSpinBox,
    QSizePolicy,
)
from qgis.core import (
    QgsMessageLog, QgsProject, QgsRasterLayer,
    QgsVectorLayer, Qgis,
)

from .raster_merger import merge_subindicators, merge_sdg_report, MergeCancelled
from .metadata_merger import merge_summary_jsons, merge_main_metadata_jsons
from .table_merger import merge_excel_reports
from .grid_generator import (
    GridGenerator, performance_bias_warning,
    recommended_cells_for_country, MIN_SAFE_AREA_KM2,
)
from .batch_submit import (
    BatchSubmitWorker, find_recent_subindicator_jobs,
    load_template_job, SUBINDICATORS_SCRIPT_ID,
)
from .i18n import tr, get_locale, is_rtl


TRENDS_EARTH_DATA_DIR = os.path.join(
    os.path.expanduser("~"), "trends_earth_data", "datasets"
)

HELP_HTML = """
<h2>Trends.Earth Regional Merger &ndash; Help</h2>

<h3>Overview</h3>
<p>
When computing SDG 15.3.1 (Land Degradation Neutrality) indicators through
<b>Trends.Earth</b>, Google Earth Engine may fail for very large countries
(e.g. Canada, Russia, Brazil) because the computation exceeds GEE timeout limits.
The standard workaround is to split the country into smaller regions and run each
one separately. This plugin has two purposes:
</p>
<ol>
  <li><b>Prepare Grid</b>: Generate a hexagonal or rectangular grid of cells over
      your AOI, each cell exported as a GeoJSON file to be loaded into Trends.Earth
      one-by-one as the Area of Interest for GEE task submission.</li>
  <li><b>Merge</b>: Once all regional GEE tasks complete, merge the regional outputs
      back into a unified national dataset (rasters + Excel tables + JSON metadata).</li>
</ol>
<p>
<em>Important: this plugin prepares data <b>for</b> Trends.Earth and post-processes its
outputs. It does not replace GEE or Trends.Earth's algorithms.</em>
</p>

<h3>Tab 0 &ndash; Prepare Grid</h3>
<p>Use this tab to subdivide your Area of Interest into manageable cells before
submitting tasks to GEE via Trends.Earth.</p>

<p><b>Inputs:</b></p>
<ul>
  <li><b>AOI file or QGIS layer</b>: A GeoJSON or shapefile of your country boundary.
      You can also select any polygon layer currently loaded in QGIS.</li>
  <li><b>Target cell area</b>: Desired area per cell in km². The bias warning label
      updates in real time as you adjust this value.</li>
  <li><b>Grid type</b>: Hexagonal (recommended — more compact, no preferential
      orientation) or rectangular (simpler, aligns with lat/lon).</li>
  <li><b>Min coverage %</b>: Cells covering less than this percentage of their ideal
      area are discarded (edge cells along the AOI boundary).</li>
  <li><b>Output folder</b>: Where to write the individual GeoJSON files.</li>
</ul>

<p><b>Outputs:</b></p>
<ul>
  <li>One <code>te_cell_NNN.geojson</code> per cell &mdash; load each directly into
      Trends.Earth as AOI.</li>
  <li><code>grid_index.json</code> &mdash; summary of all cells with area, center
      coordinates, and workflow instructions.</li>
  <li><code>grid_preview.geojson</code> &mdash; all cells as a single
      FeatureCollection for preview in QGIS.</li>
</ul>

<h3>Statistical Note on Cell Size</h3>
<p>
Productivity Performance uses the <b>90th percentile of NDVI</b> computed across the
<em>entire submitted geometry</em>. Cells that are too small produce an unstable reference
distribution, causing misclassification especially in ecologically homogeneous areas.
</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>Cell area</th><th>Assessment</th></tr>
  <tr><td>&ge; 5,000 km²</td>
      <td style="color:green">✓ Safe for all sub-indicators</td></tr>
  <tr><td>1,000 &ndash; 5,000 km²</td>
      <td style="color:orange">⚠ Acceptable — minor Performance bias possible</td></tr>
  <tr><td>&lt; 500 km²</td>
      <td style="color:red">✗ Not recommended — Performance results unreliable</td></tr>
</table>
<p>
For Russia (17.1 M km²) at 10,000 km²/cell → ~1,700 GEE tasks.<br/>
For Canada (9.9 M km²) at 10,000 km²/cell → ~990 GEE tasks.
</p>

<h3>Tab 1 &ndash; Sub-indicators Merge</h3>
<p>Use this tab to merge <b>UNCCD sub-indicator</b> datasets. These are produced by
the <i>"Calculate SDG 15.3.1 sub-indicators"</i> step in Trends.Earth.</p>

<p><b>Expected input files per region:</b></p>
<ul>
  <li><code>*_Int16.tif</code> &ndash; 19 bands: Productivity trajectory, performance,
      state, Land cover degradation &amp; transitions, SOC, LPD, etc.</li>
  <li><code>*_Float32.tif</code> &ndash; 2 bands: population counts
      (start year and end year).</li>
  <li><code>*.vrt</code> &ndash; Virtual raster combining both TIF files.</li>
  <li><code>*.json</code> &ndash; Dataset metadata (CRS, AOI, parameters).</li>
</ul>

<h3>Aggregation Approach Selector</h3>
<p>
When merging sub-indicators, you must choose how to handle the
<b>Productivity Performance</b> sub-indicator, which is sensitive to how regions
were defined:
</p>

<p><b>Approach 1 &mdash; Mosaic as-is</b> (fast, simplest)</p>
<ul>
  <li>Mosaics all regional rasters directly without any recomputation.</li>
  <li><em>When to use</em>: Regions are <b>ecologically coherent</b> (e.g., each
      covers a distinct biome or climate zone), and the GEE reference distribution
      within each region is meaningful on its own.</li>
  <li><em>Implication</em>: Pixels near region boundaries may show discontinuities
      in Performance class if reference distributions differ between regions.</li>
  <li><em>Acceptable for</em>: Large cells (&ge;5,000 km²) or when visual inspection
      confirms no boundary artefacts.</li>
</ul>

<p><b>Approach 2 &mdash; Recompute Performance nationally</b> (recommended)</p>
<ul>
  <li>After mosaicing, reads the merged
      <code>Mean_annual_NDVI_integral</code> and
      <code>Productivity_performance_units</code> bands from the merged TIF.</li>
  <li>Recomputes the <b>national 90th percentile</b> per soil/LC unit across the
      full merged extent — equivalent to what GEE would have computed if the entire
      country had been submitted as one task.</li>
  <li>Rewrites the <code>PERF_RATIO</code> and <code>PERF_DEG</code> bands and
      optionally the 5-class LPD (prod5).</li>
  <li><em>When to use</em>: General-purpose merging, especially for small cells
      (&lt;5,000 km²) or when you need nationally consistent Performance results.</li>
  <li><em>Implication</em>: Requires the bands
      <code>Mean_annual_NDVI_integral</code> and
      <code>Productivity_performance_units</code> to be present. Adds processing
      time proportional to the national raster size.</li>
</ul>

<p><b>Approach 3 &mdash; Weighted area statistics (always applied)</b></p>
<ul>
  <li>For Excel and JSON summary tables, area totals are <b>summed</b> and
      percentage values are <b>recalculated</b> from the summed totals — not
      averaged.</li>
  <li>This is always the correct operation and is applied regardless of raster
      approach.</li>
  <li><em>Example</em>: Region A = 15,000 km² degraded / 100,000 km² = 15.0%.
      Region B = 18,000 km² degraded / 50,000 km² = 36.0%.
      Naive average = 25.5% (WRONG). Area-weighted = (15,000+18,000) / (100,000+50,000) × 100 = 22.0% (CORRECT).</li>
</ul>

<h3>Tab 2 &ndash; SDG 15.3.1 Report Merge</h3>
<p>Use this tab to merge <b>final SDG 15.3.1 summary report</b> datasets. These are
produced by the <i>"Generate SDG 15.3.1 report"</i> step in Trends.Earth.</p>

<p><b>Expected input files per region:</b></p>
<ul>
  <li><code>*_baseline.tif</code>, <code>*_baseline_sdg.tif</code>,
      <code>*_report_1.tif</code>, <code>*_report_1_sdg.tif</code>,
      <code>*_reporting.tif</code> &ndash; Raster outputs per period.</li>
  <li><code>*.xlsx</code> &ndash; Excel summary tables.</li>
  <li><code>*_summary.json</code> &ndash; Area statistics by degradation class.</li>
  <li><code>*_band_key.json</code> &ndash; Band descriptors.</li>
</ul>

<p><b>Aggregation approach</b>: Same three-approach framework as sub-indicators.
For SDG reports, Approach 2 is rarely needed (the SDG composite layer is already
a summarised product), so Approach 1 is usually sufficient.</p>

<h3>How to Use</h3>
<ol>
  <li><b>Add datasets:</b> Click <i>"Add Folder..."</i> to browse for regional
      dataset folders, or <i>"Add from Trends.Earth data..."</i> to pick from
      auto-detected datasets in <code>~/trends_earth_data/datasets/</code>.</li>
  <li><b>Select approach:</b> Choose the aggregation approach (1 = direct mosaic,
      2 = recompute Performance nationally, 3 = always applied to tables).</li>
  <li><b>Select output folder:</b> Choose where the merged files will be saved.</li>
  <li><b>Run merge:</b> Click the merge button. Progress is shown in the log and
      progress bar.</li>
</ol>

<h3>Resampling &amp; Overlap Handling</h3>
<ul>
  <li><b>Categorical data</b> (Int16: land cover, productivity classes, degradation):
      <b>Nearest-neighbor</b> resampling to preserve class values.</li>
  <li><b>Continuous data</b> (Float32: population counts):
      <b>Bilinear</b> resampling for smooth interpolation.</li>
  <li><b>Overlapping regions:</b> <b>First valid pixel</b> wins (first non-NoData
      value). In correctly split regions, overlapping areas should have identical
      values from GEE.</li>
  <li><b>NoData:</b> -32768 for Int16 bands, NaN for Float32 bands.</li>
</ul>

<h3>Console Usage (PyQGIS)</h3>
<pre>
# Merge sub-indicators
from trends_earth_merger.raster_merger import merge_subindicators
merge_subindicators(
    ['/path/to/region1_folder', '/path/to/region2_folder'],
    '/path/to/output_folder'
)

# After merge: recompute Performance nationally (Approach 2)
from trends_earth_merger.performance_recompute import recompute_performance
recompute_performance('/path/to/output_folder/merged_Int16.tif')

# Generate hex grid for a country
from trends_earth_merger.grid_generator import GridGenerator
gen = GridGenerator()
cells = gen.generate(aoi_geojson=my_polygon, target_area_km2=10000)
gen.export(cells, output_dir='/path/to/cells')
</pre>

<h3>Multiple Reporting Periods</h3>
<p>All reporting periods (<code>report_2</code>, <code>report_3</code>, etc.) are
<b>automatically discovered</b> and merged. The log panel shows which periods
were found.</p>

<h3>Tab 3 &ndash; Batch Submit</h3>
<p>
Use this tab to submit all N cell GeoJSON files to GEE as separate Trends.Earth tasks
<b>without</b> having to manually configure each one. Trends.Earth has no native batch
mode — this tab automates the process by reusing the configuration from a single
<b>template job</b> that you submit manually first.
</p>

<h4>Requirements</h4>
<ul>
  <li>You must be <b>logged into Trends.Earth</b> in this QGIS session (Settings &rarr;
      Login in the Trends.Earth plugin). The JWT token is read automatically.</li>
  <li>The <code>requests</code> library must be available — it is bundled with the
      Trends.Earth (LDMP) plugin.</li>
  <li>Batch submission only applies to <b>sub-indicator tasks</b>. The SDG 15.3.1
      Report runs locally in QGIS and does not need to be submitted to GEE.</li>
</ul>

<h4>Step-by-step workflow</h4>
<ol>
  <li>
    <b>Submit one cell manually</b> (the template cell):<br/>
    Open Trends.Earth &rarr; Calculate SDG 15.3.1 sub-indicators. Load
    <code>te_cell_001.geojson</code> as the Area of Interest. Configure all parameters
    (time period, dataset options, etc.) and submit to GEE. Trends.Earth saves a job
    file to <code>~/trends_earth_data/running-jobs/</code>.
  </li>
  <li>
    <b>Load the template job</b>:<br/>
    In the <i>Batch Submit</i> tab, click <i>"Auto-detect"</i> to find the most recent
    job file automatically, or <i>"Browse..."</i> to locate it manually. The panel
    shows the script name, time period, and AOI name.
  </li>
  <li>
    <b>Add cell files</b>:<br/>
    Click <i>"Add cells from grid folder..."</i> to load all
    <code>te_cell_NNN.geojson</code> files from the folder where the grid was generated.
    You can also load cells listed in <code>grid_index.json</code> using
    <i>"Load from grid_index.json"</i>, or add individual files with
    <i>"Add cell files..."</i>. Remove entries with the <i>"Remove selected"</i>
    and <i>"Clear done"</i> buttons.
  </li>
  <li>
    <b>Configure submission settings</b>:<br/>
    Set the <i>task name prefix</i> (cell ID is appended automatically) and the
    <i>delay between submissions</i> (default: 2 s; increase to 5&ndash;10 s for
    very large batches to avoid rate-limiting).
  </li>
  <li>
    <b>Submit</b>:<br/>
    Click <i>"Submit All Cells"</i>. Each cell is submitted to the Trends.Earth API
    in a background thread. The list shows real-time status:
    <ul>
      <li>&#9203; Pending / in progress</li>
      <li style="color:green">&#10003; Submitted successfully (shows GEE job ID)</li>
      <li style="color:red">&#10007; Failed (shows error message)</li>
    </ul>
    You can click <i>"Stop"</i> to halt after the current submission finishes.
  </li>
  <li>
    <b>Monitor in Trends.Earth</b>:<br/>
    Submitted tasks appear in the Trends.Earth <i>Running Jobs</i> panel after the next
    automatic poll (~60 s). Click the refresh button to see them immediately. Download
    results as they finish; you do not need to wait for all tasks to complete before
    downloading earlier ones.
  </li>
</ol>

<h4>How it works internally</h4>
<p>
The template job file (<code>*.json</code> in <code>running-jobs/</code>) contains the
full parameter set that Trends.Earth sent to GEE: script ID, time period, dataset IDs,
land cover legend, etc. The batch submitter copies this entire parameter block for every
subsequent cell, replacing only the <code>geojsons</code> field (the cell geometry) and
the <code>task_name</code>. The <code>local_context</code> block is stripped because the
API server regenerates it. Everything else — including NDVI, land cover, and SOC
dataset selections — is identical to the template.
</p>

<h4>EFT cells and Performance recomputation</h4>
<p>
If you used <b>EFT-based grid</b> cells, each submitted task computes the Productivity
Performance 90th-percentile reference within a single Ecosystem Functional Type.
Because EFTs are ecologically homogeneous, this reference is already nationally
meaningful &mdash; you do <b>not</b> need Approach 2 after merging.
</p>

<h4>Console usage (PyQGIS)</h4>
<pre>
from trends_earth_merger.batch_submit import (
    find_recent_subindicator_jobs, load_template_job, BatchSubmitWorker
)

# 1. Find recent template jobs
jobs = find_recent_subindicator_jobs()
for j in jobs:
    print(j['name'], j['period'], j['area'])

# 2. Load template
template = load_template_job(jobs[0]['path'])

# 3. Submit (in a thread — here simplified for console)
import glob
cells = sorted(glob.glob('/path/to/cells/te_cell_*.geojson'))
worker = BatchSubmitWorker(
    template_params=template['params'],
    script_id=template['script_id'],
    cell_files=cells,
    task_name_prefix='MyCountry_baseline',
    delay_seconds=2.0,
)
worker.finished.connect(lambda n, f: print(f'Done: {n} ok, {f} failed'))
worker.start()
</pre>

<h3>Troubleshooting</h3>
<ul>
  <li><b>"Band count mismatch"</b>: All regional tiles must have the same band count.
      Ensure all regions were computed with identical Trends.Earth settings.</li>
  <li><b>"Band description mismatch" warnings</b>: Regions were computed with
      different settings. Merge proceeds but verify results.</li>
  <li><b>"PERF bands not found"</b>: Approach 2 requires
      <code>Mean_annual_NDVI_integral</code> and
      <code>Productivity_performance_units</code> bands. These must be present in
      the sub-indicator Int16 TIF.</li>
  <li><b>Excel merge warnings</b>: Install openpyxl:
      <code>pip install openpyxl</code></li>
  <li><b>Cancel doesn't stop immediately</b>: Cancellation is checked between
      operations. A large GDAL warp will finish before the cancel takes effect.</li>
  <li><b>"Not logged into Trends.Earth"</b> (Batch Submit): Open Trends.Earth plugin
      &rarr; Settings &rarr; Login, then retry.</li>
  <li><b>"requests library not available"</b> (Batch Submit): Make sure the
      Trends.Earth (LDMP) plugin is installed and enabled — it bundles
      <code>requests</code>.</li>
  <li><b>Batch submissions appear 401 Unauthorized</b>: Your JWT token may have
      expired. Log out and back into Trends.Earth, then reload the template job
      and retry.</li>
  <li><b>Jobs do not appear in Trends.Earth panel</b>: Click the refresh button
      in the Running Jobs panel. The auto-poll cycle is ~60 s.</li>
</ul>
"""

try:
    from .help_content import get_help_html as _get_help_html
    from .i18n import get_locale as _get_locale
    _loc = _get_locale()
    if _loc != 'en':
        HELP_HTML = _get_help_html(_loc)
except Exception:
    pass  # Fall back to English


def _detect_dataset_type(folder_path):
    """
    Detect the type of Trends.Earth dataset in a folder.

    Returns
    -------
    str : 'subindicators', 'sdg_report', or 'unknown'
    """
    folder = Path(folder_path)
    has_int16 = bool(list(folder.glob("*_Int16.tif")))
    has_float32 = bool(list(folder.glob("*_Float32.tif")))
    has_baseline = bool(list(folder.glob("*_baseline.tif")))
    has_baseline_sdg = bool(list(folder.glob("*_baseline_sdg.tif")))
    has_sub_indicators = bool(list(folder.glob("*sub-indicators*")))

    if has_int16 and has_float32 and has_sub_indicators:
        return "subindicators"
    elif has_baseline and has_baseline_sdg:
        return "sdg_report"
    elif has_int16 and has_float32:
        return "subindicators"
    return "unknown"


def _get_dataset_info(folder_path):
    """Extract human-readable info from a dataset folder."""
    folder = Path(folder_path)
    info = {
        "type": _detect_dataset_type(folder_path),
        "folder_name": folder.name,
        "aoi_name": "",
        "periods": "",
    }

    # Try to read the main JSON for more details
    for f in folder.glob("*.json"):
        if f.name.endswith(("_summary.json", "_band_key.json")):
            continue
        try:
            with open(f, "r", encoding="utf-8") as fh:
                meta = json.load(fh)
            ctx = meta.get("local_context", {})
            info["aoi_name"] = ctx.get("area_of_interest_name", "")
            params = meta.get("params", {})
            periods = params.get("periods", [])
            if periods:
                period_names = [p.get("name", "") for p in periods]
                info["periods"] = ", ".join(period_names)
            break
        except Exception:
            pass

    return info


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

class MergeWorker(QThread):
    """Background worker thread for merge operations."""

    progress = pyqtSignal(float, str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, merge_type, dataset_folders, output_folder, approach=1,
                 task_name=""):
        """
        Parameters
        ----------
        merge_type : str
            'subindicators' or 'sdg_report'
        dataset_folders : list of str
        output_folder : str
        approach : int
            1 = mosaic as-is
            2 = mosaic then recompute Performance nationally
            (Approach 3 table stats are always applied)
        """
        super().__init__()
        self.merge_type = merge_type
        self.dataset_folders = dataset_folders
        self.output_folder = output_folder
        self.approach = approach
        self.task_name = task_name
        self._cancel_requested = False

    def cancel(self):
        """Request cancellation of the merge operation."""
        self._cancel_requested = True

    def _is_cancelled(self):
        return self._cancel_requested

    def run(self):
        try:
            if self.merge_type == "subindicators":
                result = self._merge_subindicators()
            elif self.merge_type == "sdg_report":
                result = self._merge_sdg_report()
            else:
                self.error.emit(f"Unknown merge type: {self.merge_type}")
                return
            self.finished.emit(result)
        except MergeCancelled:
            self.cancelled.emit()
        except Exception as e:
            self.error.emit(f"{e}\n\n{traceback.format_exc()}")

    def _merge_subindicators(self):
        self.progress.emit(0.0, "Starting sub-indicators merge...")

        result = merge_subindicators(
            self.dataset_folders,
            self.output_folder,
            progress_callback=lambda f, m: self.progress.emit(f * 0.75, m),
            cancel_check=self._is_cancelled,
        )

        # Merge metadata JSONs — pass merged raster paths so URIs/extents
        # are updated to point to the actual merged files, not the first source.
        # Name the JSON using the task name when provided, otherwise the TIF base name,
        # so it matches Trends.Earth's expected naming convention.
        self.progress.emit(0.80, "Merging metadata...")
        json_files = result.get("json_files", [])
        if json_files:
            base_name = result.get("base_name", "")
            if self.task_name:
                json_stem = f"sdg-15-3-1-sub-indicators_{self.task_name}"
            else:
                # Strip "_sdg_sub_indicators" suffix to match source JSON naming
                json_stem = base_name.replace("_sdg_sub_indicators", "")
            out_json = os.path.join(
                self.output_folder,
                f"{json_stem}.json" if json_stem else "merged_metadata.json",
            )
            merged_rasters = {}
            if result.get("int16_tif"):
                merged_rasters["Int16"] = result["int16_tif"]
            if result.get("float32_tif"):
                merged_rasters["Float32"] = result["float32_tif"]
            area_name = self.task_name if self.task_name else "merged_regions"
            merge_main_metadata_jsons(
                json_files, out_json, self.output_folder,
                merged_rasters=merged_rasters,
                merged_vrt=result.get("vrt"),
                area_name=area_name,
            )
            result["metadata_json"] = out_json
            result["task_name"] = self.task_name

            # Export merged AOI as a standalone GeoJSON so the user can load
            # it directly in Trends.Earth as the Area of Interest for the
            # "Generate SDG 15.3.1 Report" local computation step.
            #
            # NOTE: GEE-downloaded datasets typically have "params": {} (empty),
            # so params.geojsons is always missing.  We fall back to building a
            # bounding-box polygon from the merged raster extent so that an AOI
            # file is always produced and can be set in Trends.Earth.
            try:
                aoi_name = self.task_name if self.task_name else "merged_aoi"
                aoi_geojson_path = os.path.join(
                    self.output_folder, f"{aoi_name}_aoi.geojson"
                )
                with open(out_json, "r", encoding="utf-8") as _fh:
                    _meta = json.load(_fh)

                # Primary: use geometry stored in params.geojsons (may be empty)
                _geojsons = _meta.get("params", {}).get("geojsons", [])

                # Fallback: build bbox from merged raster extent
                if not _geojsons:
                    _extent = None
                    _rasters = _meta.get("results", {}).get("rasters", {})
                    for _key in ("Int16", "Float32"):
                        _e = _rasters.get(_key, {}).get("extent")
                        if _e and len(_e) == 4 and all(
                            v is not None and v == v  # not NaN
                            for v in _e
                        ):
                            _extent = _e
                            break

                    # Last resort: ask GDAL directly
                    if _extent is None:
                        try:
                            from osgeo import gdal as _gdal
                            _tif = result.get("int16_tif") or result.get("float32_tif")
                            if _tif:
                                _ds = _gdal.Open(_tif, _gdal.GA_ReadOnly)
                                if _ds:
                                    _gt = _ds.GetGeoTransform()
                                    _minx = _gt[0]
                                    _maxy = _gt[3]
                                    _maxx = _minx + _gt[1] * _ds.RasterXSize
                                    _miny = _maxy + _gt[5] * _ds.RasterYSize
                                    _extent = [_minx, _miny, _maxx, _maxy]
                                    _ds = None
                        except Exception:
                            pass

                    if _extent is not None:
                        _minx, _miny, _maxx, _maxy = _extent
                        _geojsons = [{
                            "type": "Polygon",
                            "coordinates": [[
                                [_minx, _miny], [_maxx, _miny],
                                [_maxx, _maxy], [_minx, _maxy],
                                [_minx, _miny],
                            ]],
                        }]

                if _geojsons:
                    _aoi_fc = {
                        "type": "FeatureCollection",
                        "name": aoi_name,
                        "features": [
                            {
                                "type": "Feature",
                                "geometry": _geojsons[0],
                                "properties": {"name": aoi_name},
                            }
                        ],
                    }
                    with open(aoi_geojson_path, "w", encoding="utf-8") as _fh:
                        json.dump(_aoi_fc, _fh, indent=2, ensure_ascii=False)
                    result["aoi_geojson"] = aoi_geojson_path
                    result["area_name"] = aoi_name
            except Exception:
                pass  # Non-fatal — AOI export is a convenience, not required

        # Approach 2: recompute Performance nationally
        if self.approach == 2:
            int16_tif = result.get("int16_tif")
            if int16_tif and os.path.exists(int16_tif):
                self.progress.emit(0.85, "Approach 2: recomputing Productivity Performance nationally...")
                try:
                    from .performance_recompute import recompute_performance
                    recompute_result = recompute_performance(
                        int16_tif,
                        progress_callback=lambda f, m: self.progress.emit(
                            0.85 + f * 0.12, m
                        ),
                        cancel_check=self._is_cancelled,
                        in_place=True,
                    )
                    n_changed = recompute_result.get("n_pixels_changed", 0)
                    n_units = recompute_result.get("n_unique_units", 0)
                    self.progress.emit(
                        0.97,
                        f"Performance recomputed: {n_changed:,} pixels changed "
                        f"across {n_units} soil/LC units."
                    )
                    result["performance_recompute"] = recompute_result
                except ImportError:
                    self.progress.emit(
                        0.97,
                        "WARNING: performance_recompute module not available. "
                        "Skipping Approach 2."
                    )
                except Exception as e:
                    self.progress.emit(
                        0.97,
                        f"WARNING: Performance recomputation failed: {e}"
                    )
            else:
                self.progress.emit(
                    0.97,
                    "WARNING: Int16 TIF not found in result — "
                    "cannot run Approach 2 recomputation."
                )

        self.progress.emit(1.0, "Sub-indicators merge complete!")
        return result

    def _merge_sdg_report(self):
        self.progress.emit(0.0, "Starting SDG 15.3.1 report merge...")

        result = merge_sdg_report(
            self.dataset_folders,
            self.output_folder,
            progress_callback=lambda f, m: self.progress.emit(f * 0.6, m),
            cancel_check=self._is_cancelled,
        )

        # Merge Excel files (Approach 3 always applied)
        xlsx_files = result.get("xlsx_files", [])
        if xlsx_files:
            self.progress.emit(0.65, "Merging Excel reports (Approach 3: weighted statistics)...")
            baseline_xlsx = [f for f in xlsx_files if "baseline" in f.lower()]
            report1_xlsx = [f for f in xlsx_files if "report_1" in f.lower()]

            base_name = result.get("base_name", "merged")
            if baseline_xlsx:
                out_xlsx = os.path.join(self.output_folder, f"{base_name}_baseline.xlsx")
                try:
                    merge_excel_reports(baseline_xlsx, out_xlsx)
                except Exception as e:
                    QgsMessageLog.logMessage(
                        f"Warning: Excel merge failed for baseline: {e}",
                        "TrendsEarthMerger", Qgis.Warning
                    )
            if report1_xlsx:
                out_xlsx = os.path.join(self.output_folder, f"{base_name}_report_1.xlsx")
                try:
                    merge_excel_reports(report1_xlsx, out_xlsx)
                except Exception as e:
                    QgsMessageLog.logMessage(
                        f"Warning: Excel merge failed for report_1: {e}",
                        "TrendsEarthMerger", Qgis.Warning
                    )
            if not baseline_xlsx and not report1_xlsx and xlsx_files:
                out_xlsx = os.path.join(self.output_folder, f"{base_name}.xlsx")
                try:
                    merge_excel_reports(xlsx_files, out_xlsx)
                except Exception as e:
                    QgsMessageLog.logMessage(
                        f"Warning: Excel merge failed: {e}",
                        "TrendsEarthMerger", Qgis.Warning
                    )

        # Merge summary JSONs
        summary_files = result.get("summary_json_files", [])
        if summary_files:
            self.progress.emit(0.80, "Merging summary statistics...")
            base_name = result.get("base_name", "merged")
            out_summary = os.path.join(self.output_folder, f"{base_name}_summary.json")
            merge_summary_jsons(summary_files, out_summary)

        # Merge main metadata JSONs
        meta_files = result.get("meta_json_files", [])
        if meta_files:
            self.progress.emit(0.90, "Merging dataset metadata...")
            out_meta = os.path.join(self.output_folder, "merged_metadata.json")

            # Fix: update results.uri.uri and results.rasters["Int16"].uri.uri
            # to point to the merged VRT, not the first source region's VRT.
            # SDG reports store all bands in a single VRT (rasters key = "Int16").
            base_name_sdg = result.get("base_name", "")
            periods_sdg = result.get("periods", [])
            merged_vrt_sdg = None
            for period_candidate in (["baseline"] + list(periods_sdg)):
                candidate = os.path.join(
                    self.output_folder,
                    f"{base_name_sdg}_{period_candidate}_rasterdata.vrt",
                )
                if os.path.exists(candidate):
                    merged_vrt_sdg = candidate
                    break

            merged_rasters_sdg = {}
            if merged_vrt_sdg:
                merged_rasters_sdg["Int16"] = merged_vrt_sdg

            merge_main_metadata_jsons(
                meta_files, out_meta, self.output_folder,
                merged_rasters=merged_rasters_sdg,
                merged_vrt=merged_vrt_sdg,
            )

        self.progress.emit(1.0, "SDG 15.3.1 report merge complete!")
        return result


# ---------------------------------------------------------------------------
# Grid worker
# ---------------------------------------------------------------------------

class GridWorker(QThread):
    """Background worker thread for grid generation (hex, rect, or EFT)."""

    progress = pyqtSignal(float, str)
    finished = pyqtSignal(list, str)   # cells, output_dir
    error = pyqtSignal(str)

    def __init__(self, aoi_geojson, output_dir, grid_type,
                 # hex/rect params
                 target_area_km2=10_000.0, min_coverage_pct=5.0,
                 # EFT params
                 eft_path=None, eft_field=None,
                 eft_min_patch_area_km2=100.0, eft_max_cell_area_km2=None,
                 eft_subdivide_type="hex"):
        super().__init__()
        self.aoi_geojson = aoi_geojson
        self.output_dir = output_dir
        self.grid_type = grid_type
        self.target_area_km2 = target_area_km2
        self.min_coverage_pct = min_coverage_pct
        self.eft_path = eft_path
        self.eft_field = eft_field
        self.eft_min_patch_area_km2 = eft_min_patch_area_km2
        self.eft_max_cell_area_km2 = eft_max_cell_area_km2
        self.eft_subdivide_type = eft_subdivide_type

    def run(self):
        try:
            gen = GridGenerator()

            if self.grid_type == "eft":
                cells = gen.generate_from_eft(
                    aoi_geojson=self.aoi_geojson,
                    eft_path=self.eft_path,
                    eft_field=self.eft_field or None,
                    min_patch_area_km2=self.eft_min_patch_area_km2,
                    max_cell_area_km2=self.eft_max_cell_area_km2 or None,
                    subdivide_type=self.eft_subdivide_type,
                    progress_callback=lambda f, m: self.progress.emit(f * 0.85, m),
                )
            else:
                self.progress.emit(0.05, f"Generating {self.grid_type} grid cells...")
                cells = gen.generate(
                    aoi_geojson=self.aoi_geojson,
                    target_area_km2=self.target_area_km2,
                    grid_type=self.grid_type,
                    min_coverage_pct=self.min_coverage_pct,
                )

            self.progress.emit(0.88, f"{len(cells)} cells generated. Exporting GeoJSON files...")
            gen.export(cells, output_dir=self.output_dir, also_export_index=True)
            gen.export_collection(
                cells, os.path.join(self.output_dir, "grid_preview.geojson")
            )
            self.progress.emit(1.0, f"Done — {len(cells)} cell files written.")
            self.finished.emit(cells, self.output_dir)
        except Exception as e:
            self.error.emit(f"{e}\n\n{traceback.format_exc()}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _StatusProxy:
    """
    Thin proxy that makes ``self.status_label.setText(msg)`` update the
    progress bar's format text instead of a dedicated QLabel.

    Keeps all existing ``status_label.setText(...)`` call-sites unchanged
    while the dedicated label is gone from the UI.
    """

    def __init__(self, progress_bar):
        self._bar = progress_bar

    def setText(self, text):
        # Truncate very long messages so they fit inside the progress bar
        short = text[:70] + "…" if len(text) > 70 else text
        self._bar.setFormat(short)


# ---------------------------------------------------------------------------
# Main dialog
# ---------------------------------------------------------------------------

class TrendsEarthMergerDialog(QDialog):
    """Main dialog for the Trends.Earth Regional Merger plugin."""

    def __init__(self, iface=None, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.setWindowTitle(tr("Trends.Earth Regional Merger"))
        self.setMinimumSize(700, 480)
        self.resize(820, 700)
        # Apply RTL layout direction for Arabic (Qt5 and Qt6 compatible)
        if is_rtl():
            self.setLayoutDirection(_Qt_RightToLeft)
        self.worker = None
        self.grid_worker = None
        self.batch_worker = None
        # Store approach button groups per merge_type
        self._approach_groups = {}
        self._setup_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    @staticmethod
    def _make_scrollable_tab(setup_fn, *args, **kwargs):
        """
        Create a tab widget whose content is wrapped in a QScrollArea.

        ``setup_fn(inner_widget, *args, **kwargs)`` builds the layout on
        ``inner_widget``.  The returned *outer* QWidget is the tab to be
        added to the QTabWidget.
        """
        outer = QWidget()
        scroll = QScrollArea(outer)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)

        inner = QWidget()
        inner.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        setup_fn(inner, *args, **kwargs)
        scroll.setWidget(inner)

        tab_layout = QVBoxLayout(outer)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.addWidget(scroll)
        return outer

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)

        # Tab widget
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Tab 0: Prepare Grid
        self.grid_tab = self._make_scrollable_tab(self._setup_grid_tab)
        self.tabs.addTab(self.grid_tab, tr("Prepare Grid"))

        # Tab 1: Sub-indicators
        self.sub_tab = self._make_scrollable_tab(
            self._setup_merge_tab,
            tr("Sub-indicators"), "subindicators",
            tr("Select regional sub-indicator dataset folders to merge.\n"
            "Each folder should contain *_Int16.tif and *_Float32.tif files."),
        )
        self.tabs.addTab(self.sub_tab, tr("Sub-indicators Merge"))

        # Tab 2: SDG Report
        self.sdg_tab = self._make_scrollable_tab(
            self._setup_merge_tab,
            tr("SDG 15.3.1 Report"), "sdg_report",
            tr("Select regional SDG 15.3.1 report dataset folders to merge.\n"
            "Each folder should contain *_baseline.tif, *_report_1.tif, etc."),
        )
        self.tabs.addTab(self.sdg_tab, tr("SDG 15.3.1 Report Merge"))

        # Tab 3: Batch Submit
        self.batch_tab = self._make_scrollable_tab(self._setup_batch_tab)
        self.tabs.addTab(self.batch_tab, tr("Batch Submit"))

        # Tab 4: Help (already has an internal QTextEdit — no extra scroll needed)
        self.help_tab = QWidget()
        self._setup_help_tab(self.help_tab)
        self.tabs.addTab(self.help_tab, tr("Help"))

        # ── Collapsible log ───────────────────────────────────────────────
        log_header = QHBoxLayout()
        log_header.setContentsMargins(0, 4, 0, 0)
        self._log_toggle_btn = QPushButton(tr("▶  Log"))
        self._log_toggle_btn.setFlat(True)
        self._log_toggle_btn.setStyleSheet(
            "text-align: left; font-weight: bold; color: palette(mid);"
        )
        self._log_toggle_btn.setFixedHeight(20)
        self._log_toggle_btn.setCursor(_Qt_PointingHandCursor)
        self._log_toggle_btn.clicked.connect(self._toggle_log)
        log_header.addWidget(self._log_toggle_btn)
        log_header.addStretch()
        main_layout.addLayout(log_header)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(100)
        self.log_text.setMinimumHeight(60)
        self.log_text.setVisible(False)   # collapsed by default
        self.log_text.setStyleSheet("font-size: 9px;")
        main_layout.addWidget(self.log_text)

        # ── Bottom bar: checkbox + progress + cancel (single row) ─────────
        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 2, 0, 2)

        self.auto_load_cb = QCheckBox(tr("Add to QGIS canvas"))
        self.auto_load_cb.setChecked(True)
        self.auto_load_cb.setToolTip(tr("Automatically load merged layers into the QGIS map canvas"))
        bottom_row.addWidget(self.auto_load_cb)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat(tr("Ready"))
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFixedHeight(20)
        bottom_row.addWidget(self.progress_bar, stretch=1)

        self.cancel_btn = QPushButton(tr("Cancel"))
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setFixedWidth(70)
        self.cancel_btn.setFixedHeight(20)
        self.cancel_btn.clicked.connect(self._cancel_merge)
        bottom_row.addWidget(self.cancel_btn)

        main_layout.addLayout(bottom_row)

        # status_label kept as a proxy so existing code compiles unchanged
        self.status_label = _StatusProxy(self.progress_bar)

    # ------------------------------------------------------------------
    # Prepare Grid tab
    # ------------------------------------------------------------------

    def _setup_grid_tab(self, tab):
        layout = QVBoxLayout(tab)

        # Description
        desc = QLabel(
            tr("Subdivide an Area of Interest into cells for parallel GEE task submission "
            "via Trends.Earth. Each cell is exported as a GeoJSON file. "
            "Three subdivision modes: <b>Hexagonal</b>, <b>Rectangular</b>, "
            "or <b>EFT-based</b> (Ecosystem Functional Types, if available).")
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # AOI input
        aoi_group = QGroupBox(tr("Area of Interest (country boundary)"))
        aoi_layout = QVBoxLayout(aoi_group)

        file_row = QHBoxLayout()
        self.grid_aoi_edit = QLineEdit()
        self.grid_aoi_edit.setObjectName("grid_aoi_edit")
        self.grid_aoi_edit.setPlaceholderText(tr("Path to GeoJSON / Shapefile boundary..."))
        file_row.addWidget(self.grid_aoi_edit)
        aoi_browse_btn = QPushButton(tr("Browse..."))
        aoi_browse_btn.clicked.connect(self._browse_aoi)
        file_row.addWidget(aoi_browse_btn)
        aoi_layout.addLayout(file_row)

        layer_row = QHBoxLayout()
        layer_row.addWidget(QLabel(tr("or use QGIS layer:")))
        self.grid_layer_btn = QPushButton(tr("Use Active Layer"))
        self.grid_layer_btn.setToolTip(
            tr("Exports the currently selected polygon layer from the QGIS layers panel")
        )
        self.grid_layer_btn.clicked.connect(self._use_active_layer)
        layer_row.addWidget(self.grid_layer_btn)
        layer_row.addStretch()
        aoi_layout.addLayout(layer_row)
        layout.addWidget(aoi_group)

        # ── Grid type selector ───────────────────────────────────────────
        type_group = QGroupBox(tr("Subdivision Mode"))
        type_layout = QVBoxLayout(type_group)

        type_btn_group = QButtonGroup(type_group)
        type_row = QHBoxLayout()

        self.grid_type_hex = QRadioButton(tr("Hexagonal"))
        self.grid_type_hex.setChecked(True)
        self.grid_type_hex.setToolTip(
            tr("Regular flat-top hexagonal grid. Compact, no directional bias.\n"
            "Recommended for geographic grids.")
        )
        type_btn_group.addButton(self.grid_type_hex)
        type_row.addWidget(self.grid_type_hex)

        self.grid_type_rect = QRadioButton(tr("Rectangular"))
        self.grid_type_rect.setToolTip(
            tr("Regular rectangular grid aligned with lat/lon. Simple, but cells\n"
            "have slightly different areas at different latitudes.")
        )
        type_btn_group.addButton(self.grid_type_rect)
        type_row.addWidget(self.grid_type_rect)

        self.grid_type_eft = QRadioButton(tr("EFT-based (Ecosystem Functional Types)"))
        self.grid_type_eft.setToolTip(
            tr("Uses an existing EFT raster or vector layer to define cell boundaries.\n"
            "Each EFT class becomes one GEE task. Optimal for Productivity Performance\n"
            "because each cell is ecologically homogeneous by definition.\n\n"
            "This option requires an EFT layer for your country. If you do not\n"
            "have one, use Hexagonal or Rectangular instead.")
        )
        type_btn_group.addButton(self.grid_type_eft)
        type_row.addWidget(self.grid_type_eft)
        type_row.addStretch()
        type_layout.addLayout(type_row)

        layout.addWidget(type_group)

        # ── Hex/rect parameters (shown when hex or rect selected) ────────
        self._hexrect_params_group = QGroupBox(tr("Grid Parameters"))
        hexrect_layout = QVBoxLayout(self._hexrect_params_group)

        area_row = QHBoxLayout()
        area_row.addWidget(QLabel(tr("Target cell area (km²):")))
        self.grid_area_spin = QDoubleSpinBox()
        self.grid_area_spin.setRange(100.0, 500_000.0)
        self.grid_area_spin.setValue(10_000.0)
        self.grid_area_spin.setSingleStep(1_000.0)
        self.grid_area_spin.setDecimals(0)
        area_row.addWidget(self.grid_area_spin)
        area_row.addStretch()
        hexrect_layout.addLayout(area_row)

        self.grid_bias_label = QLabel()
        self.grid_bias_label.setWordWrap(True)
        self._update_bias_label(10_000.0)
        hexrect_layout.addWidget(self.grid_bias_label)
        self.grid_area_spin.valueChanged.connect(self._update_bias_label)

        cov_row = QHBoxLayout()
        cov_row.addWidget(QLabel(tr("Min cell coverage (%):")))
        self.grid_coverage_spin = QDoubleSpinBox()
        self.grid_coverage_spin.setRange(0.0, 99.0)
        self.grid_coverage_spin.setValue(5.0)
        self.grid_coverage_spin.setSingleStep(5.0)
        self.grid_coverage_spin.setDecimals(1)
        cov_row.addWidget(self.grid_coverage_spin)
        cov_row.addWidget(QLabel(tr("(edge cells below this coverage are discarded)")))
        cov_row.addStretch()
        hexrect_layout.addLayout(cov_row)

        layout.addWidget(self._hexrect_params_group)

        # ── EFT parameters (shown only when EFT selected) ────────────────
        self._eft_params_group = QGroupBox(tr("EFT Layer Parameters"))
        eft_layout = QVBoxLayout(self._eft_params_group)

        # EFT note
        eft_note = QLabel(
            tr("Each unique EFT class within the AOI becomes one GEE task cell. "
            "EFTs group pixels with similar NDVI phenology, so the Productivity "
            "Performance 90th-percentile reference is ecologically correct within "
            "each cell — Approach 2 post-merge recomputation is usually not needed.")
        )
        eft_note.setWordWrap(True)
        eft_note.setStyleSheet("color: #336633; font-size: 10px;")
        eft_layout.addWidget(eft_note)

        # EFT source file
        eft_file_row = QHBoxLayout()
        eft_file_row.addWidget(QLabel(tr("EFT layer:")))
        self.eft_path_edit = QLineEdit()
        self.eft_path_edit.setPlaceholderText(
            tr("Path to EFT raster (.tif) or vector (.shp / .gpkg / .geojson)...")
        )
        eft_file_row.addWidget(self.eft_path_edit)
        eft_browse_btn = QPushButton(tr("Browse..."))
        eft_browse_btn.clicked.connect(self._browse_eft_file)
        eft_file_row.addWidget(eft_browse_btn)
        eft_layout.addLayout(eft_file_row)

        # EFT field (for vector only)
        eft_field_row = QHBoxLayout()
        eft_field_row.addWidget(QLabel(tr("EFT class field (vector only):")))
        self.eft_field_edit = QLineEdit()
        self.eft_field_edit.setPlaceholderText(
            tr("Leave empty to auto-detect first integer field")
        )
        self.eft_field_edit.setMaximumWidth(200)
        eft_field_row.addWidget(self.eft_field_edit)
        eft_field_row.addStretch()
        eft_layout.addLayout(eft_field_row)

        # Min patch area
        eft_minarea_row = QHBoxLayout()
        eft_minarea_row.addWidget(QLabel(tr("Min patch area to keep (km²):")))
        self.eft_min_patch_spin = QDoubleSpinBox()
        self.eft_min_patch_spin.setRange(0.0, 50_000.0)
        self.eft_min_patch_spin.setValue(100.0)
        self.eft_min_patch_spin.setSingleStep(50.0)
        self.eft_min_patch_spin.setDecimals(0)
        self.eft_min_patch_spin.setToolTip(
            tr("EFT patches smaller than this threshold are discarded.\n"
            "Very small patches submitted to GEE would have an unstable\n"
            "90th-percentile reference even within the correct EFT.\n"
            "Set to 0 to keep all patches.")
        )
        eft_minarea_row.addWidget(self.eft_min_patch_spin)
        eft_minarea_row.addStretch()
        eft_layout.addLayout(eft_minarea_row)

        # Max cell area + subdivision
        eft_maxarea_row = QHBoxLayout()
        eft_maxarea_row.addWidget(QLabel(tr("Max cell area before subdivision (km², 0 = off):")))
        self.eft_max_area_spin = QDoubleSpinBox()
        self.eft_max_area_spin.setRange(0.0, 5_000_000.0)
        self.eft_max_area_spin.setValue(0.0)
        self.eft_max_area_spin.setSingleStep(10_000.0)
        self.eft_max_area_spin.setDecimals(0)
        self.eft_max_area_spin.setToolTip(
            tr("If an EFT cell exceeds this area, it is subdivided into\n"
            "smaller hex/rect cells of this target size.\n"
            "Use this if a dominant EFT covers most of the country\n"
            "and the GEE task might time out.\n"
            "0 = no subdivision (each EFT stays as one cell).")
        )
        eft_maxarea_row.addWidget(self.eft_max_area_spin)
        eft_maxarea_row.addWidget(QLabel(tr("  subdivide with:")))
        self.eft_subdiv_hex = QRadioButton(tr("Hex"))
        self.eft_subdiv_hex.setChecked(True)
        self.eft_subdiv_rect = QRadioButton(tr("Rect"))
        eft_maxarea_row.addWidget(self.eft_subdiv_hex)
        eft_maxarea_row.addWidget(self.eft_subdiv_rect)
        eft_maxarea_row.addStretch()
        eft_layout.addLayout(eft_maxarea_row)

        self._eft_params_group.setVisible(False)   # hidden by default
        layout.addWidget(self._eft_params_group)

        # Wire radio buttons to show/hide parameter panels
        self.grid_type_hex.toggled.connect(self._on_grid_type_changed)
        self.grid_type_rect.toggled.connect(self._on_grid_type_changed)
        self.grid_type_eft.toggled.connect(self._on_grid_type_changed)

        # ── Output folder ────────────────────────────────────────────────
        out_group = QGroupBox(tr("Output Folder"))
        out_layout = QHBoxLayout(out_group)
        self.grid_output_edit = QLineEdit()
        self.grid_output_edit.setObjectName("grid_output_edit")
        self.grid_output_edit.setPlaceholderText(tr("Select folder for cell GeoJSON files..."))
        out_layout.addWidget(self.grid_output_edit)
        out_browse_btn = QPushButton(tr("Browse..."))
        out_browse_btn.clicked.connect(self._browse_grid_output)
        out_layout.addWidget(out_browse_btn)
        layout.addWidget(out_group)

        # ── Buttons ──────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        self.grid_generate_btn = QPushButton(tr("Generate Grid"))
        self.grid_generate_btn.setMinimumHeight(36)
        self.grid_generate_btn.clicked.connect(self._run_generate_grid)
        btn_row.addWidget(self.grid_generate_btn)

        self.grid_preview_btn = QPushButton(tr("Preview in QGIS"))
        self.grid_preview_btn.setMinimumHeight(36)
        self.grid_preview_btn.setToolTip(
            tr("Loads grid_preview.geojson from the output folder into the QGIS canvas")
        )
        self.grid_preview_btn.clicked.connect(self._preview_grid_in_qgis)
        btn_row.addWidget(self.grid_preview_btn)

        layout.addLayout(btn_row)
        layout.addStretch()

    # ------------------------------------------------------------------
    # Merge tabs (sub-indicators + SDG report)
    # ------------------------------------------------------------------

    def _setup_merge_tab(self, tab, title, merge_type, description):
        layout = QVBoxLayout(tab)

        # Description
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        # Dataset list
        list_group = QGroupBox(tr("Regional {} Datasets").format(title))
        list_layout = QVBoxLayout(list_group)

        dataset_list = QListWidget()
        dataset_list.setObjectName(f"{merge_type}_list")
        list_layout.addWidget(dataset_list)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton(tr("Add Folder..."))
        add_btn.clicked.connect(lambda: self._add_dataset(merge_type))
        btn_layout.addWidget(add_btn)

        add_from_te_btn = QPushButton(tr("Add from Trends.Earth data..."))
        add_from_te_btn.clicked.connect(lambda: self._add_from_trends_earth(merge_type))
        btn_layout.addWidget(add_from_te_btn)

        remove_btn = QPushButton(tr("Remove Selected"))
        remove_btn.clicked.connect(lambda: self._remove_dataset(merge_type))
        btn_layout.addWidget(remove_btn)

        list_layout.addLayout(btn_layout)
        layout.addWidget(list_group)

        # ── Raster approach selector ────────────────────────────────────
        raster_group = QGroupBox(tr("Raster Approach (applies to TIF files)"))
        raster_layout = QVBoxLayout(raster_group)

        btn_group = QButtonGroup(raster_group)
        self._approach_groups[merge_type] = btn_group

        # Approach 1
        rb1 = QRadioButton(tr("Approach 1 — Mosaic as-is (fastest)"))
        rb1.setChecked(True)
        rb1.setToolTip(
            tr("Directly mosaic regional rasters without any recomputation.\n"
            "Use when regions are ecologically coherent and cells are large (≥5,000 km²).")
        )
        btn_group.addButton(rb1, 1)
        raster_layout.addWidget(rb1)
        lbl1 = QLabel(
            tr("    ✓ Fast  |  ⚠ May show Performance boundary artefacts for small cells")
        )
        lbl1.setStyleSheet("color: #555; font-size: 10px; padding-left: 20px;")
        raster_layout.addWidget(lbl1)

        # Approach 2
        rb2 = QRadioButton(
            tr("Approach 2 — Recompute Productivity Performance nationally (recommended)")
        )
        rb2.setToolTip(
            tr("After mosaicing, reads Mean_annual_NDVI_integral and\n"
            "Productivity_performance_units from the merged TIF (both already\n"
            "present in the Trends.Earth output — no raw GEE data needed).\n\n"
            "Recomputes the 90th-percentile reference nationally across all pixels,\n"
            "eliminating boundary artefacts caused by per-region GEE computation.\n\n"
            "Equivalent to submitting the whole country as a single GEE task.")
        )
        btn_group.addButton(rb2, 2)
        raster_layout.addWidget(rb2)
        if merge_type == "sdg_report":
            rb2.setEnabled(False)
            lbl2_text = tr(
                "    N/A for SDG report — the NDVI integral band is not present\n"
                "    in SDG report outputs (use sub-indicators merge for Approach 2)"
            )
        else:
            lbl2_text = tr(
                "    ✓ Nationally consistent Performance  |  ⚠ Extra processing time\n"
                "    Uses Mean_annual_NDVI_integral + Productivity_performance_units\n"
                "    bands already stored in the Trends.Earth output TIF"
            )
        lbl2 = QLabel(lbl2_text)
        lbl2.setStyleSheet("color: #555; font-size: 10px; padding-left: 20px;")
        lbl2.setWordWrap(True)
        raster_layout.addWidget(lbl2)

        layout.addWidget(raster_group)

        # ── Table statistics (always applied) ───────────────────────────
        table_group = QGroupBox(tr("Table Statistics — Approach 3 (applies to Excel / JSON)"))
        table_layout = QVBoxLayout(table_group)

        lbl3 = QLabel(
            tr("Area totals are summed and percentages are recalculated from the "
            "summed totals. This is the only statistically correct aggregation for "
            "percentage data and is always applied automatically.\n\n"
            "Example: Region A = 15 % degraded (100,000 km²), "
            "Region B = 36 % degraded (50,000 km²).\n"
            "Naive average = 25.5 %  ✗   |   "
            "Area-weighted = 22.0 %  ✓")
        )
        lbl3.setWordWrap(True)
        lbl3.setStyleSheet("font-size: 10px; padding: 2px;")
        table_layout.addWidget(lbl3)

        layout.addWidget(table_group)

        # Task name
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel(tr("Task name:")))
        task_name_edit = QLineEdit()
        task_name_edit.setObjectName(f"{merge_type}_task_name")
        task_name_edit.setPlaceholderText(
            tr("e.g. ITA_baseline_2001_2015  (shown in Trends.Earth dataset list)")
        )
        task_name_edit.setToolTip(
            tr("This name identifies the merged dataset in Trends.Earth's 'Manage Data' panel.\n"
            "Use letters, numbers, underscores and hyphens only.")
        )
        name_row.addWidget(task_name_edit)
        layout.addLayout(name_row)

        # Output folder
        out_group = QGroupBox(tr("Output Folder"))
        out_layout = QVBoxLayout(out_group)

        out_path_row = QHBoxLayout()
        out_edit = QLineEdit()
        out_edit.setObjectName(f"{merge_type}_output")
        out_edit.setPlaceholderText(tr("Select output folder for merged dataset..."))
        out_path_row.addWidget(out_edit)
        out_btn = QPushButton(tr("Browse..."))
        out_btn.clicked.connect(lambda: self._browse_output(merge_type))
        out_path_row.addWidget(out_btn)
        out_layout.addLayout(out_path_row)

        # Checkbox: save inside Trends.Earth datasets folder (UUID subfolder)
        te_cb = QCheckBox(
            tr("Save inside ~/trends_earth_data/datasets/ (auto-generates UUID subfolder "
            "so Trends.Earth can discover the merged dataset automatically)")
        )
        te_cb.setObjectName(f"{merge_type}_te_datasets_cb")
        te_cb.setChecked(True)
        te_cb.setToolTip(
            tr("When checked, the merged dataset is saved to a new UUID-named folder\n"
            "inside ~/trends_earth_data/datasets/, exactly where Trends.Earth expects\n"
            "to find datasets. The output folder field is then used as a base only\n"
            "if you uncheck this option.")
        )
        # Disable manual path field when TE checkbox is on
        te_cb.toggled.connect(lambda on: out_edit.setEnabled(not on))
        te_cb.toggled.connect(lambda on: out_btn.setEnabled(not on))
        out_edit.setEnabled(False)   # disabled by default (TE checkbox is on)
        out_btn.setEnabled(False)
        out_layout.addWidget(te_cb)

        layout.addWidget(out_group)

        # Run button
        run_btn = QPushButton(tr("Merge {}").format(title))
        run_btn.setMinimumHeight(40)
        run_btn.setObjectName(f"{merge_type}_run")
        run_btn.clicked.connect(lambda: self._run_merge(merge_type))
        layout.addWidget(run_btn)

    # ------------------------------------------------------------------
    # Batch Submit tab
    # ------------------------------------------------------------------

    def _setup_batch_tab(self, tab):
        layout = QVBoxLayout(tab)

        # Description
        desc = QLabel(
            tr("<b>Batch GEE Task Submission</b><br>"
            "Submit all grid cells to Trends.Earth / GEE in one operation, "
            "reusing the configuration from a previously submitted job.<br><br>"
            "<b>Workflow:</b> "
            "(1) Submit <i>one cell</i> manually via the Trends.Earth plugin to create a "
            "template job. "
            "(2) Select that template here. "
            "(3) Add the remaining cell GeoJSON files. "
            "(4) Click <i>Submit All</i>.")
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # ── Template job ─────────────────────────────────────────────────
        tmpl_group = QGroupBox(tr("Step 1 — Template Job (parameter configuration)"))
        tmpl_layout = QVBoxLayout(tmpl_group)

        tmpl_note = QLabel(
            tr("Select a job JSON file that was already submitted via Trends.Earth "
            "(found in ~/trends_earth_data/running-jobs/ or finished-jobs/). "
            "All parameters (time period, land cover dataset, SOC, population) "
            "will be copied from this job for every subsequent submission.")
        )
        tmpl_note.setWordWrap(True)
        tmpl_note.setStyleSheet("font-size: 10px; color: #444;")
        tmpl_layout.addWidget(tmpl_note)

        # Auto-detect row
        auto_row = QHBoxLayout()
        self.batch_autodetect_btn = QPushButton(tr("Auto-detect recent sub-indicator jobs"))
        self.batch_autodetect_btn.setToolTip(
            tr("Searches ~/trends_earth_data/running-jobs/ and finished-jobs/ "
            "for recently submitted sub-indicator tasks")
        )
        self.batch_autodetect_btn.clicked.connect(self._batch_autodetect_template)
        auto_row.addWidget(self.batch_autodetect_btn)
        auto_row.addStretch()
        tmpl_layout.addLayout(auto_row)

        # File row
        tmpl_file_row = QHBoxLayout()
        tmpl_file_row.addWidget(QLabel(tr("Job file:")))
        self.batch_tmpl_edit = QLineEdit()
        self.batch_tmpl_edit.setPlaceholderText(
            tr("Path to a Trends.Earth job JSON file (template)...")
        )
        tmpl_file_row.addWidget(self.batch_tmpl_edit)
        tmpl_browse_btn = QPushButton(tr("Browse..."))
        tmpl_browse_btn.clicked.connect(self._batch_browse_template)
        tmpl_file_row.addWidget(tmpl_browse_btn)
        tmpl_layout.addLayout(tmpl_file_row)

        # Template info label (populated after file is selected)
        self.batch_tmpl_info = QLabel(tr("No template selected."))
        self.batch_tmpl_info.setStyleSheet(
            "color: #555; font-size: 10px; padding: 2px;"
        )
        self.batch_tmpl_info.setWordWrap(True)
        tmpl_layout.addWidget(self.batch_tmpl_info)
        self.batch_tmpl_edit.textChanged.connect(self._batch_load_template_info)

        layout.addWidget(tmpl_group)

        # ── Cell files ───────────────────────────────────────────────────
        cells_group = QGroupBox(tr("Step 2 — Cell GeoJSON Files to Submit"))
        cells_layout = QVBoxLayout(cells_group)

        cell_note = QLabel(
            tr("Add the GeoJSON files for all cells you want to submit. "
            "Do NOT include the cell already submitted as template — "
            "that one is already running on GEE.")
        )
        cell_note.setWordWrap(True)
        cell_note.setStyleSheet("font-size: 10px; color: #444;")
        cells_layout.addWidget(cell_note)

        self.batch_cell_list = QListWidget()
        self.batch_cell_list.setMinimumHeight(100)
        cells_layout.addWidget(self.batch_cell_list)

        cell_btn_row = QHBoxLayout()

        load_index_btn = QPushButton(tr("Load from grid_index.json..."))
        load_index_btn.setToolTip(
            tr("Reads grid_index.json from a grid output folder and adds "
            "all listed cell GeoJSON files automatically")
        )
        load_index_btn.clicked.connect(self._batch_load_from_index)
        cell_btn_row.addWidget(load_index_btn)

        add_cells_btn = QPushButton(tr("Add GeoJSON files..."))
        add_cells_btn.clicked.connect(self._batch_add_cells)
        cell_btn_row.addWidget(add_cells_btn)

        remove_cells_btn = QPushButton(tr("Remove Selected"))
        remove_cells_btn.clicked.connect(self._batch_remove_selected_cells)
        cell_btn_row.addWidget(remove_cells_btn)

        clear_done_btn = QPushButton(tr("Clear Submitted"))
        clear_done_btn.setToolTip(tr("Remove cells already marked as submitted"))
        clear_done_btn.clicked.connect(self._batch_clear_done_cells)
        cell_btn_row.addWidget(clear_done_btn)

        cells_layout.addLayout(cell_btn_row)
        layout.addWidget(cells_group)

        # ── Settings ──────────────────────────────────────────────────────
        settings_group = QGroupBox(tr("Step 3 — Submission Settings"))
        settings_layout = QVBoxLayout(settings_group)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel(tr("Task name prefix:")))
        self.batch_prefix_edit = QLineEdit("te_cell")
        self.batch_prefix_edit.setMaximumWidth(180)
        self.batch_prefix_edit.setToolTip(
            tr("Each task is named {prefix}_{cell_id}. "
            "Appears in the Trends.Earth 'Running Jobs' panel.")
        )
        name_row.addWidget(self.batch_prefix_edit)
        name_row.addStretch()
        settings_layout.addLayout(name_row)

        delay_row = QHBoxLayout()
        delay_row.addWidget(QLabel(tr("Delay between submissions (seconds):")))
        self.batch_delay_spin = QDoubleSpinBox()
        self.batch_delay_spin.setRange(0.5, 60.0)
        self.batch_delay_spin.setValue(2.0)
        self.batch_delay_spin.setSingleStep(0.5)
        self.batch_delay_spin.setDecimals(1)
        self.batch_delay_spin.setToolTip(
            tr("Rate limiting: seconds to wait between API calls. "
            "Minimum 0.5 s recommended to avoid overloading the server.")
        )
        delay_row.addWidget(self.batch_delay_spin)
        delay_row.addStretch()
        settings_layout.addLayout(delay_row)

        layout.addWidget(settings_group)

        # ── Submit / Stop row ─────────────────────────────────────────────
        submit_row = QHBoxLayout()
        self.batch_submit_btn = QPushButton(tr("Submit All Cells"))
        self.batch_submit_btn.setMinimumHeight(38)
        self.batch_submit_btn.clicked.connect(self._batch_submit_all)
        submit_row.addWidget(self.batch_submit_btn)

        self.batch_stop_btn = QPushButton(tr("Stop"))
        self.batch_stop_btn.setEnabled(False)
        self.batch_stop_btn.setFixedWidth(70)
        self.batch_stop_btn.clicked.connect(self._batch_stop)
        submit_row.addWidget(self.batch_stop_btn)

        self.batch_count_label = QLabel(tr("0 cells queued"))
        self.batch_count_label.setStyleSheet("font-size: 10px; color: #555;")
        submit_row.addWidget(self.batch_count_label)
        submit_row.addStretch()
        layout.addLayout(submit_row)

        # Update count when list changes
        self.batch_cell_list.model().rowsInserted.connect(self._batch_update_count)
        self.batch_cell_list.model().rowsRemoved.connect(self._batch_update_count)

        layout.addStretch()

    # ------------------------------------------------------------------
    # Batch Submit helpers
    # ------------------------------------------------------------------

    def _batch_update_count(self):
        n = self.batch_cell_list.count()
        self.batch_count_label.setText(
            tr("{n} cell queued" if n == 1 else "{n} cells queued").format(n=n)
        )

    def _batch_browse_template(self):
        te_jobs_dir = str(
            Path.home() / "trends_earth_data" / "running-jobs"
        )
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select Template Job File"), te_jobs_dir,
            tr("JSON files (*.json);;All files (*)")
        )
        if path:
            self.batch_tmpl_edit.setText(path)

    def _batch_autodetect_template(self):
        """Search for recent sub-indicator jobs and let user pick one."""
        jobs = find_recent_subindicator_jobs(limit=20)
        if not jobs:
            QMessageBox.information(
                self, tr("No Jobs Found"),
                tr("No recent sub-indicator job files found in:\n"
                "~/trends_earth_data/running-jobs/\n"
                "~/trends_earth_data/finished-jobs/\n\n"
                "Please submit at least one cell manually via the "
                "Trends.Earth plugin first.")
            )
            return

        from qgis.PyQt.QtWidgets import QInputDialog
        items = []
        for j in jobs:
            label = j["name"]
            if j["area"]:
                label += f"  |  {j['area']}"
            if j["period"]:
                label += f"  |  {j['period']}"
            items.append(label)

        item, ok = QInputDialog.getItem(
            self, tr("Select Template Job"),
            tr("Choose the job whose parameters to reuse:"), items, 0, False
        )
        if ok and item:
            idx = items.index(item)
            self.batch_tmpl_edit.setText(jobs[idx]["path"])

    def _batch_load_template_info(self, path):
        """Load and display info from the selected template job file."""
        path = path.strip()
        if not path or not os.path.exists(path):
            self.batch_tmpl_info.setText(tr("File not found."))
            return
        try:
            tmpl = load_template_job(path)
            self.batch_tmpl_info.setText(
                f"Script : {tmpl['script_name']}\n"
                f"Period : {tmpl['period']}\n"
                f"Area   : {tmpl['area'] or '(not set)'}\n"
                f"Script ID : {tmpl['script_id']}"
            )
            self.batch_tmpl_info.setStyleSheet(
                "color: #226622; font-size: 10px; padding: 2px;"
            )
        except Exception as e:
            self.batch_tmpl_info.setText(f"Error reading template: {e}")
            self.batch_tmpl_info.setStyleSheet(
                "color: #882222; font-size: 10px; padding: 2px;"
            )

    def _batch_load_from_index(self):
        """Load all cell GeoJSON paths from a grid_index.json file."""
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select grid_index.json"), "",
            tr("JSON files (grid_index.json *.json);;All files (*)")
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                index = json.load(fh)
            grid_dir = os.path.dirname(path)
            cells = index.get("cells", [])
            added = 0
            skipped = 0
            for c in cells:
                fname = c.get("file")
                if not fname:
                    continue
                # Try exact filename first, then search for te_cell_*.geojson
                cell_path = os.path.join(grid_dir, fname)
                if not os.path.exists(cell_path):
                    # Try with prefix variants
                    candidates = list(Path(grid_dir).glob(f"*{Path(fname).stem}*.geojson"))
                    if candidates:
                        cell_path = str(candidates[0])
                    else:
                        skipped += 1
                        continue
                self._batch_add_cell_to_list(cell_path, c.get("id", ""))
                added += 1
            self.log_text.append(
                f"Batch Submit: loaded {added} cells from grid_index.json"
                + (f" ({skipped} files not found)" if skipped else "")
            )
        except Exception as e:
            QMessageBox.critical(
                self, tr("Load Error"),
                tr("Could not read grid_index.json:\n{}").format(e)
            )

    def _batch_add_cells(self):
        """Browse for multiple GeoJSON cell files."""
        paths, _ = QFileDialog.getOpenFileNames(
            self, tr("Select Cell GeoJSON Files"), "",
            tr("GeoJSON files (*.geojson *.json);;All files (*)")
        )
        for p in paths:
            self._batch_add_cell_to_list(p)

    def _batch_add_cell_to_list(self, file_path, cell_id=""):
        """Add a cell to the list widget if not already present."""
        # Check for duplicates
        for i in range(self.batch_cell_list.count()):
            if self.batch_cell_list.item(i).data(_Qt_UserRole) == file_path:
                return
        label = cell_id or Path(file_path).stem
        item = QListWidgetItem(f"⏳  {label}")
        item.setData(_Qt_UserRole, file_path)
        item.setData(_Qt_UserRole + 1, "pending")
        item.setToolTip(file_path)
        self.batch_cell_list.addItem(item)

    def _batch_remove_selected_cells(self):
        for item in self.batch_cell_list.selectedItems():
            self.batch_cell_list.takeItem(self.batch_cell_list.row(item))

    def _batch_clear_done_cells(self):
        """Remove cells already marked as submitted."""
        to_remove = []
        for i in range(self.batch_cell_list.count()):
            if self.batch_cell_list.item(i).data(_Qt_UserRole + 1) == "ok":
                to_remove.append(i)
        for i in reversed(to_remove):
            self.batch_cell_list.takeItem(i)

    def _batch_submit_all(self):
        """Validate inputs and start the BatchSubmitWorker."""
        tmpl_path = self.batch_tmpl_edit.text().strip()
        if not tmpl_path or not os.path.exists(tmpl_path):
            QMessageBox.warning(
                self, tr("No Template"),
                tr("Please select a valid template job JSON file.\n\n"
                "Use 'Auto-detect' to find recently submitted jobs, or "
                "browse to ~/trends_earth_data/running-jobs/.")
            )
            return

        n = self.batch_cell_list.count()
        if n == 0:
            QMessageBox.warning(
                self, tr("No Cells"),
                tr("Please add at least one cell GeoJSON file to submit.")
            )
            return

        try:
            tmpl = load_template_job(tmpl_path)
        except Exception as e:
            QMessageBox.critical(
                self, tr("Template Error"),
                tr("Could not read template job:\n{}").format(e)
            )
            return

        cell_files = [
            self.batch_cell_list.item(i).data(_Qt_UserRole)
            for i in range(n)
        ]
        prefix = self.batch_prefix_edit.text().strip() or "te_cell"
        delay = self.batch_delay_spin.value()

        # Confirm
        reply = QMessageBox.question(
            self, tr("Confirm Batch Submission"),
            tr("Submit {n} cells to Trends.Earth / GEE?\n\n"
            "Script  : {script}\n"
            "Period  : {period}\n"
            "Delay   : {delay:.1f} s between submissions\n"
            "Est. time: ~{est:.1f} min\n\n"
            "Submitted jobs will appear in the Trends.Earth 'Running Jobs'\n"
            "panel after the next automatic refresh (~60 s).").format(
                n=n,
                script=tmpl['script_name'],
                period=tmpl['period'],
                delay=delay,
                est=n * delay / 60,
            ),
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        self.batch_submit_btn.setEnabled(False)
        self.batch_stop_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("Submitting cells to GEE..."))

        self.batch_worker = BatchSubmitWorker(
            template_params=tmpl["params"],
            script_id=tmpl["script_id"],
            cell_files=cell_files,
            task_name_prefix=prefix,
            delay_seconds=delay,
        )
        self.batch_worker.progress.connect(self._on_progress)
        self.batch_worker.cell_done.connect(self._on_batch_cell_done)
        self.batch_worker.finished.connect(self._on_batch_finished)
        self.batch_worker.error.connect(self._on_batch_error)
        self.batch_worker.start()

    def _batch_stop(self):
        if self.batch_worker and self.batch_worker.isRunning():
            self.batch_worker.stop()
            self.batch_stop_btn.setEnabled(False)
            self.status_label.setText(tr("Stopping after current submission..."))

    def _on_batch_cell_done(self, index, status, detail):
        """Update the list item for a completed cell submission."""
        item = self.batch_cell_list.item(index)
        if item is None:
            return
        cell_id = item.data(_Qt_UserRole + 2) or Path(
            item.data(_Qt_UserRole)
        ).stem
        item.setData(_Qt_UserRole + 1, status)
        if status == "ok":
            item.setText(f"✓  {cell_id}  — {detail}")
            item.setForeground(QColor("#226622"))
        else:
            item.setText(f"✗  {cell_id}  — {detail}")
            item.setForeground(QColor("#882222"))

    def _on_batch_finished(self, n_submitted, n_failed):
        self.batch_submit_btn.setEnabled(True)
        self.batch_stop_btn.setEnabled(False)
        self.progress_bar.setValue(100)
        self.status_label.setText(
            tr("Batch complete: {n_submitted} submitted, {n_failed} failed").format(
                n_submitted=n_submitted, n_failed=n_failed
            )
        )
        self.log_text.append(
            f"\n--- Batch Submit complete ---\n"
            f"Submitted : {n_submitted}\n"
            f"Failed    : {n_failed}\n"
            "Jobs will appear in Trends.Earth 'Running Jobs' panel "
            "after the next automatic refresh."
        )
        QMessageBox.information(
            self, tr("Batch Submit Complete"),
            tr("Submitted {n_submitted} cells to GEE.\n").format(n_submitted=n_submitted)
            + (tr("{n_failed} failed — see log for details.\n\n").format(n_failed=n_failed) if n_failed else "\n")
            + tr("Jobs will appear in the Trends.Earth 'Running Jobs' panel\n"
            "after the next automatic refresh (~60 s).\n\n"
            "Once all jobs finish downloading, use the\n"
            "'Sub-indicators Merge' tab to combine the results.")
        )

    def _on_batch_error(self, error_msg):
        self.batch_submit_btn.setEnabled(True)
        self.batch_stop_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("Batch submission error"))
        self.log_text.append(f"\n--- BATCH ERROR ---\n{error_msg}")
        QMessageBox.critical(
            self, tr("Batch Submit Error"),
            tr("Batch submission failed:\n\n{}").format(error_msg)
        )

    def _setup_help_tab(self, tab):
        layout = QVBoxLayout(tab)
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setHtml(HELP_HTML)
        layout.addWidget(help_text)

    # ------------------------------------------------------------------
    # Grid tab helpers
    # ------------------------------------------------------------------

    def _on_grid_type_changed(self):
        """Show/hide parameter panels based on selected grid type."""
        is_eft = self.grid_type_eft.isChecked()
        self._hexrect_params_group.setVisible(not is_eft)
        self._eft_params_group.setVisible(is_eft)

    def _update_bias_label(self, area_km2):
        """Update the bias warning label based on current cell area."""
        try:
            warning = performance_bias_warning(float(area_km2))
        except Exception:
            warning = f"Target: {area_km2:,.0f} km² per cell"
        self.grid_bias_label.setText(warning)

        # Colour the label based on severity
        if "✓" in warning:
            self.grid_bias_label.setStyleSheet("color: #226622; font-weight: bold;")
        elif "⚠" in warning:
            self.grid_bias_label.setStyleSheet("color: #885500; font-weight: bold;")
        else:
            self.grid_bias_label.setStyleSheet("color: #882222; font-weight: bold;")

    def _browse_aoi(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select AOI file"), "",
            tr("Vector files (*.geojson *.json *.shp *.gpkg);;All files (*)")
        )
        if path:
            self.grid_aoi_edit.setText(path)

    def _browse_eft_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select EFT layer"), "",
            tr("Raster/Vector files (*.tif *.tiff *.img *.shp *.gpkg *.geojson *.json)")
            + tr(";;All files (*)")
        )
        if path:
            self.eft_path_edit.setText(path)

    def _use_active_layer(self):
        """Export the active QGIS layer to a temp GeoJSON and fill the AOI path."""
        if not self.iface:
            QMessageBox.warning(self, tr("No QGIS interface"), tr("Plugin not running inside QGIS."))
            return
        layer = self.iface.activeLayer()
        if not layer or not isinstance(layer, QgsVectorLayer):
            QMessageBox.warning(
                self, tr("No active vector layer"),
                tr("Please select a polygon layer in the QGIS layers panel first.")
            )
            return

        import tempfile
        tmp_dir = tempfile.mkdtemp(prefix="te_merger_aoi_")
        tmp_path = os.path.join(tmp_dir, "aoi.geojson")

        from qgis.core import QgsVectorFileWriter, QgsCoordinateReferenceSystem
        opts = QgsVectorFileWriter.SaveVectorOptions()
        opts.driverName = "GeoJSON"
        opts.fileEncoding = "UTF-8"
        error, msg = QgsVectorFileWriter.writeAsVectorFormatV2(
            layer, tmp_path,
            QgsCoordinateReferenceSystem("EPSG:4326"),
            opts
        )
        if error == QgsVectorFileWriter.NoError:
            self.grid_aoi_edit.setText(tmp_path)
            self.log_text.append(tr("Active layer '{}' exported to temp GeoJSON.").format(layer.name()))
        else:
            QMessageBox.critical(
                self, tr("Export Failed"),
                tr("Could not export layer to GeoJSON:\n{}").format(msg)
            )

    def _browse_grid_output(self):
        folder = QFileDialog.getExistingDirectory(self, tr("Select Output Folder for Grid Cells"))
        if folder:
            self.grid_output_edit.setText(folder)

    def _run_generate_grid(self):
        aoi_path = self.grid_aoi_edit.text().strip()
        output_dir = self.grid_output_edit.text().strip()

        if not aoi_path:
            QMessageBox.warning(self, tr("No AOI"), tr("Please select an AOI file or active layer."))
            return
        if not os.path.exists(aoi_path):
            QMessageBox.warning(self, tr("File Not Found"), tr("AOI file not found:\n{}").format(aoi_path))
            return
        if not output_dir:
            QMessageBox.warning(self, tr("No Output Folder"), tr("Please select an output folder."))
            return
        os.makedirs(output_dir, exist_ok=True)

        # Determine grid type
        if self.grid_type_eft.isChecked():
            grid_type = "eft"
        elif self.grid_type_rect.isChecked():
            grid_type = "rect"
        else:
            grid_type = "hex"

        # EFT-specific validation
        eft_path = None
        eft_field = None
        eft_min_patch = 100.0
        eft_max_area = None
        eft_subdivide = "hex"

        if grid_type == "eft":
            eft_path = self.eft_path_edit.text().strip()
            if not eft_path:
                QMessageBox.warning(
                    self, tr("No EFT Layer"),
                    tr("Please provide an EFT raster or vector file path.\n\n"
                    "If you do not have an EFT layer for your country, "
                    "use Hexagonal or Rectangular mode instead.")
                )
                return
            if not os.path.exists(eft_path):
                QMessageBox.warning(
                    self, tr("EFT File Not Found"),
                    tr("EFT file not found:\n{}").format(eft_path)
                )
                return
            eft_field = self.eft_field_edit.text().strip() or None
            eft_min_patch = self.eft_min_patch_spin.value()
            raw_max = self.eft_max_area_spin.value()
            eft_max_area = raw_max if raw_max > 0 else None
            eft_subdivide = "hex" if self.eft_subdiv_hex.isChecked() else "rect"

        # Load AOI GeoJSON
        try:
            with open(aoi_path, "r", encoding="utf-8") as fh:
                aoi_geojson = json.load(fh)
        except Exception as e:
            QMessageBox.critical(self, tr("AOI Load Error"), tr("Could not read AOI file:\n{}").format(e))
            return

        self.grid_generate_btn.setEnabled(False)
        self.log_text.clear()
        self.progress_bar.setValue(0)
        self._open_log()

        mode_label = {"hex": "hexagonal", "rect": "rectangular", "eft": "EFT-based"}
        self.status_label.setText(f"Generating {mode_label[grid_type]} grid...")
        self.log_text.append(f"Grid type: {mode_label[grid_type]}")
        if grid_type == "eft":
            self.log_text.append(f"EFT layer: {eft_path}")
            self.log_text.append(
                "Note: with EFT-based cells, Productivity Performance is computed\n"
                "within ecologically homogeneous units — Approach 2 post-merge\n"
                "recomputation is usually NOT needed."
            )

        self.grid_worker = GridWorker(
            aoi_geojson=aoi_geojson,
            output_dir=output_dir,
            grid_type=grid_type,
            target_area_km2=self.grid_area_spin.value(),
            min_coverage_pct=self.grid_coverage_spin.value(),
            eft_path=eft_path,
            eft_field=eft_field,
            eft_min_patch_area_km2=eft_min_patch,
            eft_max_cell_area_km2=eft_max_area,
            eft_subdivide_type=eft_subdivide,
        )
        self.grid_worker.progress.connect(self._on_progress)
        self.grid_worker.finished.connect(self._on_grid_finished)
        self.grid_worker.error.connect(self._on_grid_error)
        self.grid_worker.start()

    def _preview_grid_in_qgis(self):
        """Load grid_preview.geojson from the output folder into QGIS."""
        output_dir = self.grid_output_edit.text().strip()
        if not output_dir:
            QMessageBox.warning(self, tr("No Output Folder"),
                                tr("Please set the output folder first."))
            return
        preview_path = os.path.join(output_dir, "grid_preview.geojson")
        if not os.path.exists(preview_path):
            QMessageBox.warning(
                self, tr("Preview Not Found"),
                tr("grid_preview.geojson not found in:\n{}\n\nGenerate the grid first.").format(output_dir)
            )
            return
        if not self.iface:
            QMessageBox.warning(self, tr("No QGIS interface"),
                                tr("Plugin not running inside QGIS."))
            return
        layer = QgsVectorLayer(preview_path, "Grid Preview", "ogr")
        if layer.isValid():
            QgsProject.instance().addMapLayer(layer)
            self.log_text.append(tr("Grid preview loaded into QGIS."))
        else:
            QMessageBox.critical(self, tr("Load Failed"),
                                 tr("Could not load grid_preview.geojson as a QGIS layer."))

    def _on_grid_finished(self, cells, output_dir):
        self.grid_generate_btn.setEnabled(True)
        self.progress_bar.setValue(100)
        n = len(cells)

        # Check if EFT mode
        is_eft = any(c.get("grid_type") == "eft" for c in cells)
        perf_note = (
            "EFT cells: Productivity Performance computed per EFT is already "
            "ecologically correct — Approach 2 recomputation after merge is "
            "usually NOT needed."
            if is_eft else
            "After merging regional outputs, consider using Approach 2 "
            "(Recompute Performance nationally) in the merge tabs."
        )

        self.status_label.setText(tr("Grid ready: {} cells").format(n))
        self.log_text.append(
            f"\n--- Grid generation complete: {n} cells ---\n"
            f"Files written to: {output_dir}\n"
            f"{perf_note}\n"
            f"Load grid_preview.geojson into QGIS, then submit each "
            f"te_cell_NNN.geojson as AOI in Trends.Earth."
        )
        QMessageBox.information(
            self, tr("Grid Ready"),
            tr("Generated {n} cells.\n\nOutput folder:\n{output_dir}\n\n{perf_note}\n\n"
            "Click 'Preview in QGIS' to visualise the grid, then submit\n"
            "each te_cell_NNN.geojson as AOI in Trends.Earth.").format(
                n=n, output_dir=output_dir, perf_note=perf_note
            )
        )

    def _on_grid_error(self, error_msg):
        self.grid_generate_btn.setEnabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("Grid generation failed"))
        self.log_text.append(f"\n--- GRID ERROR ---\n{error_msg}")
        QMessageBox.critical(self, tr("Grid Error"),
                             tr("Grid generation failed:\n\n{}").format(error_msg))

    # ------------------------------------------------------------------
    # Merge tab helpers
    # ------------------------------------------------------------------

    def _get_list_widget(self, merge_type):
        return self.findChild(QListWidget, f"{merge_type}_list")

    def _get_output_edit(self, merge_type):
        return self.findChild(QLineEdit, f"{merge_type}_output")

    def _get_task_name_edit(self, merge_type):
        return self.findChild(QLineEdit, f"{merge_type}_task_name")

    def _get_approach(self, merge_type):
        """Return the selected approach (1 or 2) for a merge tab."""
        btn_group = self._approach_groups.get(merge_type)
        if btn_group:
            return btn_group.checkedId()
        return 1

    def _add_dataset(self, merge_type):
        folder = QFileDialog.getExistingDirectory(
            self, tr("Select Dataset Folder"), TRENDS_EARTH_DATA_DIR
        )
        if folder:
            self._add_folder_to_list(merge_type, folder)

    def _add_from_trends_earth(self, merge_type):
        """Show a multi-select list of available Trends.Earth datasets to add."""
        import re as _re
        _uuid_re = _re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            _re.IGNORECASE,
        )

        if not os.path.isdir(TRENDS_EARTH_DATA_DIR):
            QMessageBox.warning(
                self, tr("Not Found"),
                tr("Trends.Earth data directory not found:\n{}").format(TRENDS_EARTH_DATA_DIR)
            )
            return

        folders = []
        for d in sorted(os.listdir(TRENDS_EARTH_DATA_DIR)):
            # Only consider UUID-named folders (ignore 'merged', 'merged2', etc.)
            if not _uuid_re.match(d):
                continue
            full = os.path.join(TRENDS_EARTH_DATA_DIR, d)
            if os.path.isdir(full) and _detect_dataset_type(full) == merge_type:
                folders.append(full)

        if not folders:
            QMessageBox.information(
                self, tr("No Datasets"),
                tr("No {} datasets found in:\n{}").format(merge_type, TRENDS_EARTH_DATA_DIR)
            )
            return

        # Build a multi-select dialog
        from qgis.PyQt.QtWidgets import QDialog, QDialogButtonBox

        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Add {} Datasets").format(merge_type.replace('_', ' ').title()))
        dlg.setMinimumWidth(560)
        dlg_layout = QVBoxLayout(dlg)
        dlg_layout.addWidget(
            QLabel(tr("Select one or more datasets (Ctrl+click or Shift+click for multiple):"))
        )

        lw = QListWidget()
        lw.setSelectionMode(QListWidget.ExtendedSelection)
        # Mark already-added folders
        current_list = self._get_list_widget(merge_type)
        already_added = set()
        for i in range(current_list.count()):
            already_added.add(current_list.item(i).data(_Qt_UserRole))

        for f in folders:
            info = _get_dataset_info(f)
            uuid_short = os.path.basename(f)[:8]
            label_parts = [f"[{uuid_short}]"]
            if info["aoi_name"] and info["aoi_name"] not in ("unknown-area", ""):
                label_parts.append(info["aoi_name"])
            if info["periods"]:
                label_parts.append(info["periods"])
            label = "  ".join(label_parts)
            list_item = QListWidgetItem(label)
            list_item.setData(_Qt_UserRole, f)
            if f in already_added:
                list_item.setText(label + "  ✓ (already added)")
                list_item.setFlags(list_item.flags() & ~_Qt_ItemIsEnabled)
            lw.addItem(list_item)

        dlg_layout.addWidget(lw)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(dlg.accept)
        btn_box.rejected.connect(dlg.reject)
        dlg_layout.addWidget(btn_box)

        if dlg.exec_() != QDialog.Accepted:
            return

        for sel_item in lw.selectedItems():
            folder_path = sel_item.data(_Qt_UserRole)
            if folder_path:
                self._add_folder_to_list(merge_type, folder_path)

    def _add_folder_to_list(self, merge_type, folder_path):
        list_widget = self._get_list_widget(merge_type)

        # Check for duplicates
        for i in range(list_widget.count()):
            if list_widget.item(i).data(_Qt_UserRole) == folder_path:
                return

        info = _get_dataset_info(folder_path)
        label = Path(folder_path).name
        if info["aoi_name"]:
            label += f" | {info['aoi_name']}"
        if info["type"] != merge_type and info["type"] != "unknown":
            QMessageBox.warning(
                self, tr("Type Mismatch"),
                tr("This folder appears to be a '{}' dataset, not '{}'. Add it anyway?").format(
                    info['type'], merge_type
                )
            )

        item = QListWidgetItem(label)
        item.setData(_Qt_UserRole, folder_path)
        item.setToolTip(folder_path)
        list_widget.addItem(item)

    def _remove_dataset(self, merge_type):
        list_widget = self._get_list_widget(merge_type)
        for item in list_widget.selectedItems():
            list_widget.takeItem(list_widget.row(item))

    def _browse_output(self, merge_type):
        folder = QFileDialog.getExistingDirectory(self, tr("Select Output Folder"))
        if folder:
            self._get_output_edit(merge_type).setText(folder)
            # Warn if the user chose a folder inside LDMP-managed directories.
            # Files placed in running-jobs/ or finished-jobs/ will be treated
            # by Trends.Earth as pending GEE downloads and may cause crashes.
            te_data = os.path.expanduser(
                os.path.join("~", "trends_earth_data")
            )
            protected = [
                os.path.join(te_data, "running-jobs"),
                os.path.join(te_data, "finished-jobs"),
            ]
            folder_norm = os.path.normcase(os.path.abspath(folder))
            for p in protected:
                if folder_norm.startswith(os.path.normcase(os.path.abspath(p))):
                    QMessageBox.warning(
                        self,
                        tr("Warning"),
                        tr(
                            "The selected output folder is inside Trends.Earth's "
                            "'{}' directory.\n\n"
                            "Files placed there will be treated as pending GEE "
                            "downloads and may cause errors when Trends.Earth "
                            "opens.\n\n"
                            "Please choose a different output folder."
                        ).format(os.path.basename(p)),
                    )
                    break

    def _get_te_datasets_cb(self, merge_type):
        """Return the 'Save to TE datasets folder' checkbox for merge_type."""
        return self.findChild(QCheckBox, f"{merge_type}_te_datasets_cb")

    def _run_merge(self, merge_type):
        import uuid as _uuid
        list_widget = self._get_list_widget(merge_type)

        if list_widget.count() < 2:
            QMessageBox.warning(
                self, tr("Not Enough Datasets"),
                tr("Please add at least 2 regional datasets to merge.")
            )
            return

        # Determine output folder
        te_cb = self._get_te_datasets_cb(merge_type)
        use_te_folder = te_cb is not None and te_cb.isChecked()

        if use_te_folder:
            # Create a UUID-named subfolder inside ~/trends_earth_data/datasets/
            new_uuid = str(_uuid.uuid4())
            te_datasets_root = os.path.join(
                os.path.expanduser("~"), "trends_earth_data", "datasets"
            )
            output_folder = os.path.join(te_datasets_root, new_uuid)
        else:
            output_edit = self._get_output_edit(merge_type)
            output_folder = output_edit.text().strip()
            if not output_folder:
                QMessageBox.warning(self, tr("No Output"), tr("Please select an output folder."))
                return

        dataset_folders = [
            list_widget.item(i).data(_Qt_UserRole)
            for i in range(list_widget.count())
        ]

        approach = self._get_approach(merge_type)

        # Warn if Approach 2 is selected and cell size was small
        if approach == 2:
            self.log_text.append(
                "Approach 2 selected: after mosaicing, Productivity Performance "
                "will be recomputed nationally from the merged NDVI integral band."
            )

        # Disable UI during merge
        self._set_ui_enabled(False)
        self.log_text.clear()
        self.progress_bar.setValue(0)

        approach_labels = {1: "Approach 1 (mosaic as-is)", 2: "Approach 2 (recompute Performance)"}
        self.log_text.append(
            f"Starting {merge_type} merge with {approach_labels.get(approach, '')} + "
            f"Approach 3 (weighted table statistics)..."
        )

        # Read optional task name (used to identify dataset in Trends.Earth)
        task_name_widget = self._get_task_name_edit(merge_type)
        task_name = ""
        if task_name_widget:
            raw = task_name_widget.text().strip()
            # Sanitise: keep only safe chars
            import re as _re
            task_name = _re.sub(r"[^A-Za-z0-9_\-]", "_", raw).strip("_")

        # Start worker thread
        self.worker = MergeWorker(
            merge_type, dataset_folders, output_folder, approach=approach,
            task_name=task_name,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished.connect(self._on_finished)
        self.worker.error.connect(self._on_error)
        self.worker.cancelled.connect(self._on_cancelled)
        self.worker.start()

    # ------------------------------------------------------------------
    # Log panel helpers
    # ------------------------------------------------------------------

    def _toggle_log(self):
        """Show/hide the collapsible log panel."""
        if self.log_text.isVisible():
            self.log_text.setVisible(False)
            self._log_toggle_btn.setText(tr("▶  Log"))
        else:
            self._open_log()

    def _open_log(self):
        """Expand the log panel (no-op if already visible)."""
        if not self.log_text.isVisible():
            self.log_text.setVisible(True)
            self._log_toggle_btn.setText(tr("▼  Log"))

    # ------------------------------------------------------------------

    def _cancel_merge(self):
        """Request cancellation of the running merge."""
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.cancel_btn.setEnabled(False)
            self.status_label.setText(tr("Cancelling..."))
            self.log_text.append(
                tr("Cancellation requested — waiting for current operation to finish...")
            )

    def _set_ui_enabled(self, enabled):
        for merge_type in ("subindicators", "sdg_report"):
            run_btn = self.findChild(QPushButton, f"{merge_type}_run")
            if run_btn:
                run_btn.setEnabled(enabled)
        self.cancel_btn.setEnabled(not enabled)
        self.grid_generate_btn.setEnabled(enabled)

    # ------------------------------------------------------------------
    # Merge callbacks
    # ------------------------------------------------------------------

    def _on_progress(self, fraction, message):
        self.progress_bar.setValue(int(fraction * 100))
        self.status_label.setText(message)
        self.log_text.append(message)
        # Auto-expand the log the first time a message arrives
        if not self.log_text.isVisible():
            self._open_log()

    def _on_finished(self, result):
        self._set_ui_enabled(True)
        self.progress_bar.setValue(100)
        self.status_label.setText(tr("Merge completed successfully!"))
        self.log_text.append("\n--- Merge completed successfully! ---")

        # Log band description warnings if any
        band_warnings = result.get("band_warnings", [])
        if band_warnings:
            self.log_text.append(f"\nBand description warnings ({len(band_warnings)}):")
            for w in band_warnings[:10]:
                self.log_text.append(f"  WARNING: {w}")
            if len(band_warnings) > 10:
                self.log_text.append(f"  ... and {len(band_warnings) - 10} more")

        # Log discovered periods
        periods = result.get("periods", [])
        if periods:
            self.log_text.append(f"\nPeriods merged: {', '.join(periods)}")

        # Log Approach 2 result
        perf_result = result.get("performance_recompute")
        if perf_result:
            self.log_text.append(
                f"\nApproach 2 — Performance recomputed:"
                f"\n  Unique soil/LC units : {perf_result.get('n_unique_units', 'N/A')}"
                f"\n  Pixels reclassified  : {perf_result.get('n_pixels_changed', 'N/A'):,}"
                f"\n  Bands updated        : {', '.join(perf_result.get('bands_updated', []))}"
            )

        # Collect output files for log
        output_files = []
        if "merged_tifs" in result:
            output_files.extend(result["merged_tifs"].values())
        if "int16_tif" in result:
            output_files.append(result["int16_tif"])
        if "float32_tif" in result:
            output_files.append(result["float32_tif"])
        if "vrt" in result:
            output_files.append(result["vrt"])
        if "metadata_json" in result:
            output_files.append(result["metadata_json"])

        if output_files:
            out_dir = os.path.dirname(output_files[0])
            self.log_text.append(f"\nOutput folder:\n  {out_dir}")
            self.log_text.append("\nOutput files:")
            for f in output_files:
                self.log_text.append(f"  {os.path.basename(f)}")

        # Log exported AOI GeoJSON and automatically set it in Trends.Earth
        aoi_geojson = result.get("aoi_geojson")
        if aoi_geojson:
            self.log_text.append(
                f"\nMerged AOI exported:\n  {os.path.basename(aoi_geojson)}"
            )
            # ------------------------------------------------------------------
            # Automatically configure Trends.Earth's Region of Interest to point
            # at the merged AOI GeoJSON.
            #
            # Why this is necessary:
            #   LDMP's _check_dataset_overlap_raster() requires ≥99% overlap
            #   between the active AOI and the dataset's raster extent.  If the
            #   user had "all Italy" selected, the Nord-Italy merged dataset would
            #   only overlap ~35% of the AOI and would be invisible in the SDG
            #   report dialog.  Setting the AOI here ensures the overlap is ~100%.
            #
            # We write directly to the same QSettings keys that LDMP uses:
            #   trends_earth/region_of_interest/chosen_method  → "vector_layer"
            #   trends_earth/region_of_interest/vector_file    → GeoJSON path
            #   trends_earth/region_of_interest/area_settings_name → area name
            # ------------------------------------------------------------------
            _ldmp_aoi_set = False
            try:
                from qgis.PyQt.QtCore import QSettings
                _qs = QSettings()
                _area_name = (
                    result.get("area_name")
                    or result.get("task_name")
                    or "merged_regions"
                )
                _qs.setValue(
                    "trends_earth/region_of_interest/chosen_method",
                    "vector_layer",
                )
                _qs.setValue(
                    "trends_earth/region_of_interest/vector_file",
                    aoi_geojson,
                )
                _qs.setValue(
                    "trends_earth/region_of_interest/area_settings_name",
                    _area_name,
                )
                _qs.sync()
                # Invalidate LDMP's lru_cache so it re-evaluates with the new AOI
                try:
                    from LDMP.data_io import get_usable_datasets
                    get_usable_datasets.cache_clear()
                except Exception:
                    pass
                _ldmp_aoi_set = True
                self.log_text.append(
                    f"  ✓ Trends.Earth Region of Interest automatically set to"
                    f" this area.\n"
                    f"  → Open Trends.Earth → 'Generate SDG 15.3.1 Report'"
                    f" → 'Execute Locally'\n"
                    f"    The merged dataset will now appear in the dialog."
                )
            except Exception as _e:
                self.log_text.append(
                    f"  Note: could not auto-set Trends.Earth AOI: {_e}\n"
                    f"  → Manually set Region of Interest to:\n"
                    f"    {aoi_geojson}"
                )

        # Auto-load merged VRT into QGIS canvas
        if self.auto_load_cb.isChecked() and self.iface:
            self._load_results_to_qgis(result)

        success_msg = tr("Merge completed successfully!\n\nCheck the output folder for merged files.")
        if aoi_geojson:
            if _ldmp_aoi_set:
                success_msg += (
                    f"\n\n"
                    + tr("Trends.Earth Region of Interest has been automatically set to the merged area.")
                    + f"\n"
                    + tr("Open Trends.Earth → 'Generate SDG 15.3.1 Report' → 'Execute Locally'")
                    + f"\n"
                    + tr("The merged dataset will now appear in the selection dialog.")
                )
            else:
                success_msg += (
                    f"\n\n" + tr("Merged AOI saved as:") +
                    f"\n  {os.path.basename(aoi_geojson)}"
                    f"\n" + tr("Load it in Trends.Earth as AOI to run the SDG 15.3.1 report.")
                )
        QMessageBox.information(self, tr("Success"), success_msg)

    def _load_results_to_qgis(self, result):
        """
        Load merged raster layers into QGIS.

        For sub-indicator results, tries to use Trends.Earth's (LDMP) internal
        ``add_layer()`` so each band is loaded individually with the correct
        classification legend.  Falls back to loading the three raster files
        (Int16, Float32, VRT) if LDMP is not importable.
        """
        # ── Sub-indicators: try LDMP-based per-band loading ──────────────
        metadata_json = result.get("metadata_json")
        if metadata_json and os.path.exists(metadata_json):
            try:
                from LDMP.layers import add_layer as _ldmp_add_layer  # noqa
                self._load_bands_with_te_styles(result, _ldmp_add_layer)
                # Also load the SDG report VRTs if present
                self._load_sdg_report_vrts(result)
                return
            except ImportError:
                self.log_text.append(
                    "LDMP not available — loading rasters without band styling."
                )
            except Exception as e:
                self.log_text.append(
                    f"LDMP band loading failed ({e}) — using fallback."
                )

        # ── Fallback: load Int16 / Float32 / VRT as plain layers ─────────
        self._load_bands_fallback(result)

    def _load_bands_with_te_styles(self, result, ldmp_add_layer):
        """
        Call LDMP's add_layer() for every band flagged add_to_map=True in the
        merged metadata JSON.  Each band becomes a separate QGIS layer with the
        correct classification legend (categorical or pseudo-colour ramp).
        """
        with open(result["metadata_json"], encoding="utf-8") as fh:
            metadata = json.load(fh)

        rasters = metadata.get("results", {}).get("rasters", {})
        task_name = result.get("task_name", "") or "merged"
        n_loaded = 0
        n_failed = 0

        # Float32 first (population), then Int16 (indicators)
        for raster_key in ("Float32", "Int16"):
            raster_info = rasters.get(raster_key, {})
            uri_obj = raster_info.get("uri", {})
            tif_path = (
                uri_obj.get("uri", "") if isinstance(uri_obj, dict) else str(uri_obj)
            )
            if not tif_path or not os.path.exists(tif_path):
                continue

            for i, band in enumerate(raster_info.get("bands", [])):
                if not band.get("add_to_map", False):
                    continue

                band_info = {
                    "name": band.get("name", ""),
                    "metadata": dict(band.get("metadata", {})),
                    "no_data_value": band.get("no_data_value", -32768),
                    "activated": band.get("activated", True),
                    "add_to_map": True,
                }
                # Inject task_name into metadata so the layer title is clear
                band_info["metadata"].setdefault("area", task_name)

                try:
                    ok = ldmp_add_layer(tif_path, i + 1, band_info)
                    if ok is not False:
                        n_loaded += 1
                        self.log_text.append(
                            f"  ✓ [{raster_key} band {i+1}] {band_info['name']}"
                        )
                    else:
                        n_failed += 1
                        self.log_text.append(
                            f"  ✗ [{raster_key} band {i+1}] {band_info['name']} "
                            "(no style found)"
                        )
                except Exception as exc:
                    n_failed += 1
                    self.log_text.append(
                        f"  ✗ [{raster_key} band {i+1}] {band_info['name']}: {exc}"
                    )

        summary = f"\n{n_loaded} band(s) loaded with Trends.Earth styling"
        if n_failed:
            summary += f" ({n_failed} skipped — no matching style)"
        summary += (
            "\nUse Trends.Earth → Manage Data to load additional bands "
            "or apply the full dataset viewer."
        )
        self.log_text.append(summary)
        self._open_log()

    def _load_bands_fallback(self, result):
        """Fallback: load Int16, Float32 and VRT as plain QGIS raster layers."""
        layers_added = []
        try:
            task_name = result.get("task_name", "") or "merged"

            int16_path = result.get("int16_tif")
            if int16_path and os.path.exists(int16_path):
                layer = QgsRasterLayer(
                    int16_path,
                    f"{task_name} – sub-indicators (Int16, 20 bands)",
                )
                if layer.isValid():
                    QgsProject.instance().addMapLayer(layer)
                    layers_added.append(int16_path)
                    self.log_text.append(f"\nLoaded: {Path(int16_path).name}")

            float32_path = result.get("float32_tif")
            if float32_path and os.path.exists(float32_path):
                layer = QgsRasterLayer(
                    float32_path, f"{task_name} – population (Float32)"
                )
                if layer.isValid():
                    QgsProject.instance().addMapLayer(layer)
                    layers_added.append(float32_path)
                    self.log_text.append(f"Loaded: {Path(float32_path).name}")

            vrt_path = result.get("vrt")
            if vrt_path and os.path.exists(vrt_path):
                layer = QgsRasterLayer(
                    vrt_path, f"{task_name} – VRT (all 22 bands)"
                )
                if layer.isValid():
                    QgsProject.instance().addMapLayer(layer)
                    layers_added.append(vrt_path)
                    self.log_text.append(f"Loaded: {Path(vrt_path).name}")

            if layers_added:
                self.log_text.append(
                    f"\n{len(layers_added)} layer(s) loaded (no band styling).\n"
                    "Use Trends.Earth → Manage Data for proper classification."
                )
            self._load_sdg_report_vrts(result)

        except Exception as e:
            self.log_text.append(f"\nWarning: Could not auto-load layers: {e}")

    def _load_sdg_report_vrts(self, result):
        """Load *_rasterdata.vrt files for SDG report merges."""
        if "merged_tifs" not in result:
            return
        try:
            output_folder = os.path.dirname(
                list(result["merged_tifs"].values())[0]
            )
            loaded = []
            for vrt_file in sorted(Path(output_folder).glob("*_rasterdata.vrt")):
                layer = QgsRasterLayer(str(vrt_file), vrt_file.stem)
                if layer.isValid():
                    QgsProject.instance().addMapLayer(layer)
                    loaded.append(vrt_file.name)
                    self.log_text.append(f"Loaded: {vrt_file.name}")
        except Exception as e:
            self.log_text.append(f"Warning: SDG report VRT load failed: {e}")

    def _on_cancelled(self):
        self._set_ui_enabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("Merge cancelled"))
        self.log_text.append("\n--- Merge cancelled by user ---")

    def _on_error(self, error_msg):
        self._set_ui_enabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("Error during merge"))
        self.log_text.append(f"\n--- ERROR ---\n{error_msg}")
        QMessageBox.critical(
            self, tr("Merge Error"),
            tr("An error occurred during merge:\n\n{}").format(error_msg)
        )
