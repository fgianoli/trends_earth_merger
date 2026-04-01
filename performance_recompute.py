"""
Approach 2: Post-merge Productivity Performance Recomputation.

WHY THIS IS NEEDED
------------------
Trends.Earth computes the Productivity Performance sub-indicator by comparing
each pixel's NDVI to the 90th percentile of NDVI for pixels in the SAME
soil/land-cover unit, computed across the ENTIRE submitted geometry.

If you split a country into N regions and submit each separately, GEE computes
the 90th percentile independently for each region → the reference distribution
changes → pixels near region boundaries may be classified differently than if
the full country had been processed as one.

This module replicates the GEE algorithm locally using the merged output rasters,
which already contain all the necessary information:
  - Band "Mean_annual_NDVI_integral"  → observed NDVI (same scale as GEE)
  - Band "Productivity_performance_units" → composite unit code (soil×100 + LC)

The recomputed 90th percentile is national (= union of all submitted regions),
which is statistically equivalent to running the full country as one GEE task.

GEE ALGORITHM REFERENCE
------------------------
File: te_algorithms/gee/productivity.py (function: productivity_performance)

  # Unit = soil taxonomy × 100 + land cover class
  global_units = soil_tax_usda.multiply(100).add(lc_proj)

  # 90th percentile of NDVI per unit, computed across unified geometry
  percentile_reducer = ee.Reducer.percentile([90]).group(groupField=1)
  perc90 = ndvi.reduceRegion(reducer=percentile_reducer, geometry=unified_aoi)

  # Performance ratio
  obs_ratio = observed_ndvi / perc90_raster       # 0.0 – ~2.0
  prod_perf_ratio = obs_ratio * 10000             # stored as Int16

  # Degradation classification
  degraded (-1) if obs_ratio <= 0.5
  stable   ( 0) if obs_ratio >= 0.5
  nodata (-32768)

WHAT WE WRITE BACK
------------------
  Band "Productivity_performance_degradation"  → updated Int16 (-1 / 0 / -32768)
  Band "Productivity_performance_ratio"        → updated Int16 (ratio × 10000)

NOTE: Only Int16 values up to 32767 are stored; ratios > 3.2767 are clamped.
We also recompute the final 5-class LPD (prod5) band if present, because
Performance is one of its three inputs.

MEMORY USAGE
------------
Two full-raster Int16 arrays are loaded simultaneously.
At 250 m resolution, Canada (~160 M pixels) needs ~640 MB RAM.
For very large rasters, chunked processing is used automatically.

Console usage
-------------
from trends_earth_merger.performance_recompute import recompute_performance
result = recompute_performance('/path/to/merged/merged_Int16.tif')
print(result['n_pixels_changed'], 'pixels reclassified')
"""

import json
import os
from pathlib import Path

import numpy as np
from osgeo import gdal

gdal.UseExceptions()

# ---------------------------------------------------------------------------
# Constants matching the GEE algorithm
# ---------------------------------------------------------------------------
PERF_RATIO_THRESHOLD = 0.5      # obs_ratio < 0.5 → degraded
PERF_PERCENTILE       = 90      # 90th percentile per unit
RATIO_SCALE           = 10_000  # ratio stored as Int16 × 10000
NODATA_INT16          = np.int16(-32768)
CHUNK_ROWS            = 2_000   # process in chunks of this many rows


# ---------------------------------------------------------------------------
# Band-name to index discovery
# ---------------------------------------------------------------------------

BAND_NAME_NDVI_INTEGRAL   = "Mean_annual_NDVI_integral"
BAND_NAME_PERF_UNITS      = "Productivity_performance_units"
BAND_NAME_PERF_RATIO      = "Productivity_performance_ratio"
BAND_NAME_PERF_DEG        = "Productivity_performance_degradation"
BAND_NAME_TRAJ_SIG        = "Productivity_trajectory_significance"
BAND_NAME_STATE_DEG       = "Productivity_state_degradation"
BAND_NAME_LPD             = "Land_Productivity_Dynamics_from_Trends_Earth"

# Known alternative spellings / partial matches
_BAND_ALIASES = {
    BAND_NAME_NDVI_INTEGRAL: ["ndvi_integral", "mean_annual_ndvi", "ndvi integral"],
    BAND_NAME_PERF_UNITS:    ["performance_units", "perf_units", "units"],
    BAND_NAME_PERF_RATIO:    ["performance_ratio", "perf_ratio"],
    BAND_NAME_PERF_DEG:      ["performance_degradation", "perf_deg", "performance (degradation)"],
    BAND_NAME_TRAJ_SIG:      ["trajectory_significance", "traj_sig", "trajectory (significance)"],
    BAND_NAME_STATE_DEG:     ["state_degradation", "state_deg", "state (degradation)"],
    BAND_NAME_LPD:           ["lpd", "land_productivity_dynamics"],
}


def _find_band_index(ds, target_name):
    """
    Find the 1-based band index by description, case-insensitive partial match.
    Returns None if not found.
    """
    target_lower = target_name.lower()
    aliases = [target_lower] + [a.lower() for a in _BAND_ALIASES.get(target_name, [])]

    for i in range(1, ds.RasterCount + 1):
        desc = ds.GetRasterBand(i).GetDescription().lower()
        for alias in aliases:
            if alias in desc or desc in alias:
                return i
    return None


def discover_bands(ds):
    """
    Return a dict mapping logical band names to 1-based indices.
    Raises ValueError if required bands are missing.
    """
    required = [BAND_NAME_NDVI_INTEGRAL, BAND_NAME_PERF_UNITS,
                BAND_NAME_PERF_RATIO, BAND_NAME_PERF_DEG]
    optional = [BAND_NAME_TRAJ_SIG, BAND_NAME_STATE_DEG, BAND_NAME_LPD]

    indices = {}
    missing = []
    for name in required:
        idx = _find_band_index(ds, name)
        if idx is None:
            missing.append(name)
        else:
            indices[name] = idx

    if missing:
        all_descs = [ds.GetRasterBand(i).GetDescription()
                     for i in range(1, ds.RasterCount + 1)]
        raise ValueError(
            f"Required bands not found: {missing}\n"
            f"Available bands: {all_descs}\n"
            "Ensure the input is a merged *_Int16.tif from Trends.Earth "
            "sub-indicators output."
        )

    for name in optional:
        idx = _find_band_index(ds, name)
        if idx is not None:
            indices[name] = idx

    return indices


# ---------------------------------------------------------------------------
# Core recomputation
# ---------------------------------------------------------------------------

def _compute_perc90_per_unit(ndvi_flat, units_flat):
    """
    Compute the 90th percentile of NDVI for each unique unit code.

    Parameters
    ----------
    ndvi_flat  : 1-D int16 array, NODATA = -32768
    units_flat : 1-D int16 array, NODATA = -32768

    Returns
    -------
    dict {unit_code (int): perc90_value (float)}
    """
    valid = (ndvi_flat != NODATA_INT16) & (units_flat != NODATA_INT16)
    ndvi_v  = ndvi_flat[valid].astype(np.float32)
    units_v = units_flat[valid].astype(np.int32)

    unique_units = np.unique(units_v)
    perc90 = {}
    for u in unique_units:
        mask = units_v == u
        vals = ndvi_v[mask]
        if len(vals) > 0:
            perc90[int(u)] = float(np.percentile(vals, PERF_PERCENTILE))

    return perc90


def _classify_performance(ndvi_arr, units_arr, perc90_dict):
    """
    Compute performance ratio and degradation for a 2-D tile.

    Returns
    -------
    ratio_int16 : 2-D int16 array  (ratio × 10000, clamped to ±32767)
    deg_int16   : 2-D int16 array  (-1 / 0 / -32768)
    n_changed   : int  (pixels where degradation classification changed)
    """
    shape = ndvi_arr.shape
    ratio_out = np.full(shape, NODATA_INT16, dtype=np.int16)
    deg_out   = np.full(shape, NODATA_INT16, dtype=np.int16)

    valid = (ndvi_arr != NODATA_INT16) & (units_arr != NODATA_INT16)

    ndvi_f  = ndvi_arr.astype(np.float32)
    units_i = units_arr.astype(np.int32)

    for unit, p90 in perc90_dict.items():
        unit_mask = valid & (units_i == unit)
        if not np.any(unit_mask):
            continue
        if p90 <= 0:
            # Cannot compute ratio → mark as nodata
            continue

        ratio = ndvi_f[unit_mask] / p90

        # Scale and clamp to Int16 range
        ratio_scaled = np.clip(ratio * RATIO_SCALE, -32767, 32767).astype(np.int16)
        ratio_out[unit_mask] = ratio_scaled

        # Classify
        deg = np.where(ratio < PERF_RATIO_THRESHOLD,
                       np.int16(-1), np.int16(0))
        deg_out[unit_mask] = deg

    return ratio_out, deg_out


def recompute_performance(int16_tif_path, progress_callback=None,
                          cancel_check=None, in_place=True):
    """
    Recompute Productivity Performance on a merged sub-indicators TIF.

    This replicates the GEE algorithm using the 90th percentile computed
    across the FULL national extent of the merged raster, correcting the
    bias introduced by per-region GEE submissions.

    Parameters
    ----------
    int16_tif_path : str
        Path to the merged *_Int16.tif file.
    progress_callback : callable, optional
        Called with (fraction 0-1, message str).
    cancel_check : callable, optional
        Returns True if operation should be aborted.
    in_place : bool
        If True, modify the TIF in place (default).
        If False, create a new file with '_perf_recomputed' suffix.

    Returns
    -------
    dict with keys:
      output_path        : str
      n_unique_units     : int
      n_pixels_changed   : int  (pixels where degradation label changed)
      perc90_by_unit     : dict {unit_code: perc90_ndvi_value}
      bands_updated      : list of str (band descriptions updated)
    """
    int16_tif_path = str(int16_tif_path)

    if progress_callback:
        progress_callback(0.0, "Opening merged raster...")

    if cancel_check and cancel_check():
        from .raster_merger import MergeCancelled
        raise MergeCancelled("Cancelled")

    # -----------------------------------------------------------------
    # Open dataset and discover bands
    # -----------------------------------------------------------------
    ds = gdal.Open(int16_tif_path, gdal.GA_Update if in_place else gdal.GA_ReadOnly)
    if ds is None:
        raise FileNotFoundError(f"Cannot open: {int16_tif_path}")

    bands = discover_bands(ds)
    rows  = ds.RasterYSize
    cols  = ds.RasterXSize

    if progress_callback:
        progress_callback(0.05, f"Reading NDVI and unit bands "
                          f"({cols}×{rows} pixels)...")

    # -----------------------------------------------------------------
    # Read full NDVI and units arrays (two Int16 arrays)
    # -----------------------------------------------------------------
    ndvi_full  = ds.GetRasterBand(bands[BAND_NAME_NDVI_INTEGRAL]).ReadAsArray()
    units_full = ds.GetRasterBand(bands[BAND_NAME_PERF_UNITS]).ReadAsArray()
    # Keep copy of original degradation for change counting
    deg_orig   = ds.GetRasterBand(bands[BAND_NAME_PERF_DEG]).ReadAsArray()

    if progress_callback:
        progress_callback(0.25, f"Computing 90th percentile per unit "
                          f"(national scale)...")

    if cancel_check and cancel_check():
        ds = None
        from .raster_merger import MergeCancelled
        raise MergeCancelled("Cancelled")

    # -----------------------------------------------------------------
    # Compute 90th percentile per unit across full extent
    # -----------------------------------------------------------------
    perc90_dict = _compute_perc90_per_unit(
        ndvi_full.ravel(), units_full.ravel()
    )
    n_units = len(perc90_dict)

    if progress_callback:
        progress_callback(0.45, f"Found {n_units} unique soil/LC units. "
                          f"Reclassifying performance...")

    # -----------------------------------------------------------------
    # Reclassify (process in chunks to log progress)
    # -----------------------------------------------------------------
    ratio_full = np.full_like(ndvi_full, NODATA_INT16)
    deg_full   = np.full_like(ndvi_full, NODATA_INT16)

    total_chunks = max(1, rows // CHUNK_ROWS + (1 if rows % CHUNK_ROWS else 0))
    for chunk_i, y_start in enumerate(range(0, rows, CHUNK_ROWS)):
        if cancel_check and cancel_check():
            ds = None
            from .raster_merger import MergeCancelled
            raise MergeCancelled("Cancelled")

        y_end = min(y_start + CHUNK_ROWS, rows)
        r_chunk, d_chunk = _classify_performance(
            ndvi_full[y_start:y_end, :],
            units_full[y_start:y_end, :],
            perc90_dict,
        )
        ratio_full[y_start:y_end, :] = r_chunk
        deg_full[y_start:y_end, :]   = d_chunk

        frac = 0.45 + (chunk_i + 1) / total_chunks * 0.40
        if progress_callback:
            progress_callback(frac, f"Reclassifying chunk "
                              f"{chunk_i+1}/{total_chunks}...")

    # Count changed pixels (valid pixels only)
    valid_mask  = deg_orig != NODATA_INT16
    n_changed   = int(np.sum(deg_full[valid_mask] != deg_orig[valid_mask]))

    # -----------------------------------------------------------------
    # Write back (in-place or new file)
    # -----------------------------------------------------------------
    if in_place:
        out_ds = ds
        out_path = int16_tif_path
    else:
        out_path = int16_tif_path.replace(".tif", "_perf_recomputed.tif")
        driver = gdal.GetDriverByName("GTiff")
        out_ds = driver.CreateCopy(out_path, ds,
                                   options=["COMPRESS=LZW", "PREDICTOR=2",
                                            "TILED=YES", "BLOCKXSIZE=256",
                                            "BLOCKYSIZE=256"])
        ds = None

    if progress_callback:
        progress_callback(0.90, "Writing updated bands to disk...")

    out_ds.GetRasterBand(bands[BAND_NAME_PERF_RATIO]).WriteArray(ratio_full)
    out_ds.GetRasterBand(bands[BAND_NAME_PERF_DEG]).WriteArray(deg_full)
    out_ds.FlushCache()

    bands_updated = [BAND_NAME_PERF_RATIO, BAND_NAME_PERF_DEG]

    # -----------------------------------------------------------------
    # Optionally recompute 5-class LPD (prod5) if present
    # -----------------------------------------------------------------
    if BAND_NAME_LPD in bands:
        if (BAND_NAME_TRAJ_SIG in bands and BAND_NAME_STATE_DEG in bands):
            if progress_callback:
                progress_callback(0.93, "Recomputing 5-class LPD...")
            traj = out_ds.GetRasterBand(bands[BAND_NAME_TRAJ_SIG]).ReadAsArray()
            state = out_ds.GetRasterBand(bands[BAND_NAME_STATE_DEG]).ReadAsArray()
            lpd5 = _recompute_prod5(traj, state, deg_full)
            out_ds.GetRasterBand(bands[BAND_NAME_LPD]).WriteArray(lpd5)
            out_ds.FlushCache()
            bands_updated.append(BAND_NAME_LPD)

    out_ds = None
    ndvi_full = units_full = deg_orig = ratio_full = deg_full = None

    if progress_callback:
        progress_callback(1.0, f"Performance recomputed. "
                          f"{n_changed:,} pixels reclassified.")

    return {
        "output_path":     out_path,
        "n_unique_units":  n_units,
        "n_pixels_changed": n_changed,
        "perc90_by_unit":  perc90_dict,
        "bands_updated":   bands_updated,
    }


# ---------------------------------------------------------------------------
# 5-class LPD recomputation (prod5)
# Replicates te_algorithms/gdal/land_deg/land_deg_numba.py: calc_prod5()
# ---------------------------------------------------------------------------

def _recompute_prod5(traj, state, perf):
    """
    Reclassify 5-class LPD from trajectory (significance), state, performance.

    Classes:
      1 – Declining
      2 – Early signs of decline
      3 – Stable but stressed
      4 – Stable
      5 – Improving
      -32768 – No data

    Logic mirrors calc_prod5() in land_deg_numba.py.
    """
    ND = NODATA_INT16
    out = np.full_like(traj, ND, dtype=np.int16)

    valid = (traj != ND) & (state != ND) & (perf != ND)

    # Recode trajectory significance to traj3 (-1/0/1)
    traj3 = np.where(valid & (traj < 0), np.int16(-1),
            np.where(valid & (traj > 0), np.int16(1),
            np.where(valid, np.int16(0), ND))).astype(np.int16)

    # 5 — Improving: traj positive + state positive (or zero)
    out = np.where(valid & (traj3 == 1) & (state >= 0), np.int16(5), out)

    # 4 — Stable
    out = np.where(valid & (traj3 == 0) & (state == 0) & (perf == 0),
                   np.int16(4), out)

    # 3 — Stable but stressed: stable + stable state + degraded perf
    out = np.where(valid & (traj3 == 0) & (state == 0) & (perf == -1),
                   np.int16(3), out)

    # 2 — Early signs of decline
    m2 = (valid & (traj3 == 1) & (state == -1) & (perf == -1))
    m2 |= (valid & (traj3 == 0) & (state == -1) & (perf == 0))
    out = np.where(m2, np.int16(2), out)

    # 1 — Declining
    m1 = (valid & (traj3 == -1))
    m1 |= (valid & (traj3 == 0) & (state == -1) & (perf == -1))
    out = np.where(m1, np.int16(1), out)

    return out
