"""
Batch GEE Task Submission for Trends.Earth Regional Processing.

PURPOSE
-------
When a country is split into N cells (hexagonal, rectangular, or EFT-based),
each cell must be submitted as a separate GEE task via Trends.Earth.

This module automates that process:
  1. The user submits ONE cell manually via the Trends.Earth plugin (as normal).
     This creates a job JSON file in ~/trends_earth_data/running-jobs/ that
     contains the full parameter configuration.
  2. This module reads that job file as a "template", extracts all parameters,
     and submits the remaining N-1 cells by replacing only the geojsons field
     (the AOI geometry) in the payload.

IMPORTANT NOTES
---------------
- This module submits jobs directly to the Trends.Earth REST API using the
  `requests` library and the JWT token already stored by the LDMP plugin.
  It does NOT drive the Trends.Earth UI — it reuses only the configuration.

- The JWT token is read from the QGIS Auth Manager (where the LDMP plugin
  stores it after login). No re-authentication is required.

- Submitted jobs will appear in the Trends.Earth "Running Jobs" panel after
  the next automatic poll cycle (default: every ~60 seconds). To see them
  immediately, click the refresh button in the Trends.Earth panel.

- The SDG 15.3.1 REPORT (final summary) runs LOCALLY in QGIS, not on GEE.
  Batch submission only applies to SUB-INDICATOR tasks.

SCRIPT IDs (from LDMP/data/scripts.json)
-----------------------------------------
  Sub-indicators:  965a2ff1-3b05-40a9-96cb-0aa4199b53d0
  (SDG Report runs locally — no script ID needed)

Console usage
-------------
from trends_earth_merger.batch_submit import load_template_job, find_recent_subindicator_jobs
jobs = find_recent_subindicator_jobs()
template = load_template_job(jobs[0]['path'])
print(template['script_name'], template['period'])
"""

import json
import time
import uuid
from pathlib import Path

from qgis.PyQt.QtCore import QThread, pyqtSignal

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

#: UUID of the "SDG 15.3.1 sub-indicators" GEE script in Trends.Earth
SUBINDICATORS_SCRIPT_ID = uuid.UUID("965a2ff1-3b05-40a9-96cb-0aa4199b53d0")

#: Default base directory for Trends.Earth data
_TE_BASE_DIR = Path.home() / "trends_earth_data"

#: WGS84 CRS as WKT (used when cells don't carry an explicit CRS)
WGS84_WKT = (
    'GEOGCS["WGS 84",DATUM["WGS_1984",'
    'SPHEROID["WGS 84",6378137,298.257223563]],'
    'PRIMEM["Greenwich",0],'
    'UNIT["degree",0.0174532925199433,'
    'AUTHORITY["EPSG","9122"]],'
    'AUTHORITY["EPSG","4326"]]'
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _te_base_dir():
    """Return the Trends.Earth base directory from LDMP settings if available."""
    try:
        from LDMP import conf
        v = conf.settings_manager.get_value(conf.Setting.BASE_DIR)
        if v:
            return Path(v)
    except Exception:
        pass
    return _TE_BASE_DIR


def find_recent_subindicator_jobs(limit=20):
    """
    Find recently submitted SDG 15.3.1 sub-indicator job files on disk.

    Searches in running-jobs/ and finished-jobs/ subdirectories of the
    Trends.Earth data folder.

    Parameters
    ----------
    limit : int
        Maximum number of jobs to return (most recent first).

    Returns
    -------
    list of dict
        Each dict has:
          path   – absolute path to the job JSON file
          name   – task_name from the job
          area   – area_of_interest_name from local_context
          period – period name (e.g. 'baseline')
          mtime  – file modification time (float)
    """
    base = _te_base_dir()
    results = []

    for status_dir in ("running-jobs", "finished-jobs"):
        d = base / status_dir
        if not d.is_dir():
            continue
        for f in d.glob("*sdg-15-3-1-sub-indicators*.json"):
            try:
                with open(f, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                ctx = data.get("local_context") or {}
                params = data.get("params") or {}
                results.append({
                    "path": str(f),
                    "name": data.get("task_name", f.stem),
                    "area": ctx.get("area_of_interest_name", ""),
                    "period": (params.get("period") or {}).get("name", ""),
                    "mtime": f.stat().st_mtime,
                })
            except Exception:
                pass

    results.sort(key=lambda x: x["mtime"], reverse=True)
    return results[:limit]


def load_template_job(job_json_path):
    """
    Load a Trends.Earth job JSON file and extract the submission parameters.

    The returned params dict is ready to be modified (replace geojsons, task_name)
    and passed to BatchSubmitWorker.

    Parameters
    ----------
    job_json_path : str or Path

    Returns
    -------
    dict with:
      params      – dict of submission parameters (copy, safe to modify)
      script_id   – uuid.UUID of the script to run
      script_name – human-readable script name
      period      – period name string (e.g. 'baseline', 'reporting_1')
      area        – area_of_interest_name from local_context

    Raises
    ------
    ValueError   if the file doesn't look like a sub-indicators job
    FileNotFoundError
    """
    with open(job_json_path, "r", encoding="utf-8") as fh:
        job = json.load(fh)

    script = job.get("script") or {}
    script_id_str = script.get("id")
    script_name = script.get("name", "unknown")

    # Fall back to SUBINDICATORS_SCRIPT_ID if not found
    try:
        script_id = uuid.UUID(script_id_str) if script_id_str else SUBINDICATORS_SCRIPT_ID
    except ValueError:
        script_id = SUBINDICATORS_SCRIPT_ID

    params = dict(job.get("params") or {})
    ctx = job.get("local_context") or {}

    period = (params.get("period") or {}).get("name", "baseline")
    area = ctx.get("area_of_interest_name", "")

    return {
        "params": params,
        "script_id": script_id,
        "script_name": script_name,
        "period": period,
        "area": area,
    }


def _get_access_token():
    """
    Retrieve the Trends.Earth JWT access token from QGIS Auth Manager.

    Returns
    -------
    str or None
    """
    try:
        from LDMP.auth import get_jwt_tokens
        access_token, _ = get_jwt_tokens()
        return access_token
    except Exception:
        return None


def _get_api_url():
    """Return the configured Trends.Earth API base URL."""
    try:
        from LDMP.constants import get_api_url
        return get_api_url()
    except Exception:
        return "https://api.trends.earth"


def _cell_crosses_180(geom_dict):
    """
    Heuristic check: does this cell geometry cross the 180th meridian?
    Returns True only if any coordinate has lon < -170 AND another lon > 170.
    """
    lons = []

    def _collect_lons(coords):
        if not coords:
            return
        if isinstance(coords[0], (int, float)):
            lons.append(coords[0])
        else:
            for c in coords:
                _collect_lons(c)

    _collect_lons(geom_dict.get("coordinates", []))
    if not lons:
        return False
    return min(lons) < -170 and max(lons) > 170


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

class BatchSubmitWorker(QThread):
    """
    Submit N GEE sub-indicator tasks to the Trends.Earth API.

    Uses the `requests` library directly in a background thread to avoid
    Qt event-loop issues. The JWT token is read from QGIS Auth Manager.

    Parameters
    ----------
    template_params : dict
        Parameters extracted from a template job (from load_template_job).
    script_id : uuid.UUID
        Script UUID to submit (default: SUBINDICATORS_SCRIPT_ID).
    cell_files : list of str
        Paths to cell GeoJSON files (one per cell to submit).
    task_name_prefix : str
        Prefix for auto-generated task names. Cell ID is appended.
    delay_seconds : float
        Seconds to wait between submissions (rate limiting).
    """

    progress   = pyqtSignal(float, str)    # fraction, message
    cell_done  = pyqtSignal(int, str, str) # index, status ('ok'/'fail'), detail
    finished   = pyqtSignal(int, int)      # n_submitted, n_failed
    error      = pyqtSignal(str)

    def __init__(self, template_params, script_id, cell_files,
                 task_name_prefix="te_cell", delay_seconds=2.0):
        super().__init__()
        self.template_params = dict(template_params)
        self.script_id = script_id
        self.cell_files = list(cell_files)
        self.task_name_prefix = task_name_prefix
        self.delay_seconds = delay_seconds
        self._stop_requested = False

    def stop(self):
        """Request graceful stop after current submission finishes."""
        self._stop_requested = True

    def run(self):
        try:
            import requests
        except ImportError:
            self.error.emit(
                "The `requests` library is not available.\n"
                "It is bundled with the Trends.Earth plugin — make sure "
                "Trends.Earth (LDMP) is installed and enabled."
            )
            return

        access_token = _get_access_token()
        if not access_token:
            self.error.emit(
                "Not logged into Trends.Earth.\n\n"
                "Please open the Trends.Earth plugin, go to Settings, "
                "and log in with your account before using Batch Submit."
            )
            return

        api_url = _get_api_url()
        endpoint = f"{api_url}/api/v1/script/{self.script_id}/run"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        n = len(self.cell_files)
        n_submitted = 0
        n_failed = 0

        for i, cell_path in enumerate(self.cell_files):
            if self._stop_requested:
                self.progress.emit(i / max(n, 1), f"Stopped after {i}/{n} cells.")
                break

            self.progress.emit(
                i / max(n, 1),
                f"Submitting cell {i + 1}/{n}: {Path(cell_path).name}"
            )

            try:
                # Load cell GeoJSON
                with open(cell_path, "r", encoding="utf-8") as fh:
                    cell_data = json.load(fh)

                features = cell_data.get("features", [])
                if not features:
                    raise ValueError("No features in GeoJSON file")
                geom = features[0]["geometry"]
                cell_id = features[0].get("id") or features[0].get(
                    "properties", {}
                ).get("cell_id", f"cell_{i:04d}")

                # Build payload: copy template, replace geojsons + task_name
                payload = dict(self.template_params)
                payload["geojsons"] = [geom]
                payload["crosses_180th"] = _cell_crosses_180(geom)
                payload["crs"] = payload.get("crs") or WGS84_WKT
                payload["task_name"] = f"{self.task_name_prefix}_{cell_id}"
                # Remove local_context — the API server regenerates it
                payload.pop("local_context", None)

                # Submit to Trends.Earth API
                resp = requests.post(
                    endpoint, json=payload, headers=headers, timeout=60
                )
                resp.raise_for_status()
                resp_data = resp.json()

                job_id = (resp_data.get("data") or {}).get("id", "?")
                n_submitted += 1
                self.cell_done.emit(i, "ok", f"job_id={job_id}")

            except Exception as exc:
                n_failed += 1
                self.cell_done.emit(i, "fail", str(exc))

            # Rate limiting between submissions
            if i < n - 1 and not self._stop_requested:
                time.sleep(self.delay_seconds)

        self.progress.emit(1.0, f"Done: {n_submitted} submitted, {n_failed} failed.")
        self.finished.emit(n_submitted, n_failed)
