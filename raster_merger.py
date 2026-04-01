"""
Raster mosaicing for Trends.Earth regional datasets.

Handles merging of regional TIF tiles into unified national rasters,
preserving band descriptions, NoData values, and datatypes.

Can be used standalone from the QGIS Python console:
    from trends_earth_merger.raster_merger import merge_rasters
    merge_rasters(['/path/to/region1.tif', '/path/to/region2.tif'], '/path/to/output.tif')
"""

import os
import re
import shutil
import tempfile
from pathlib import Path

from osgeo import gdal, ogr, osr

gdal.UseExceptions()

TARGET_CRS = "EPSG:4326"


class MergeCancelled(Exception):
    """Raised when the user cancels a merge operation."""
    pass


def get_raster_info(path):
    """Return dict with CRS, resolution, extent, bands, datatype, band descriptions."""
    ds = gdal.Open(str(path), gdal.GA_ReadOnly)
    if ds is None:
        raise FileNotFoundError(f"Cannot open raster: {path}")

    gt = ds.GetGeoTransform()
    srs = osr.SpatialReference(wkt=ds.GetProjection())
    srs.AutoIdentifyEPSG()

    band_descs = []
    for i in range(1, ds.RasterCount + 1):
        band = ds.GetRasterBand(i)
        band_descs.append(band.GetDescription() or f"Band_{i}")

    nodata = ds.GetRasterBand(1).GetNoDataValue()
    dtype = gdal.GetDataTypeName(ds.GetRasterBand(1).DataType)

    info = {
        "path": str(path),
        "crs_wkt": ds.GetProjection(),
        "crs_epsg": srs.GetAuthorityCode(None),
        "res_x": abs(gt[1]),
        "res_y": abs(gt[5]),
        "origin_x": gt[0],
        "origin_y": gt[3],
        "cols": ds.RasterXSize,
        "rows": ds.RasterYSize,
        "extent": (
            gt[0],
            gt[3] + gt[5] * ds.RasterYSize,
            gt[0] + gt[1] * ds.RasterXSize,
            gt[3],
        ),  # (xmin, ymin, xmax, ymax)
        "n_bands": ds.RasterCount,
        "datatype": dtype,
        "gdal_dtype": ds.GetRasterBand(1).DataType,
        "nodata": nodata,
        "band_descriptions": band_descs,
    }
    ds = None
    return info


def _determine_target_resolution(infos):
    """Pick the finest resolution among all inputs."""
    res_x = min(i["res_x"] for i in infos)
    res_y = min(i["res_y"] for i in infos)
    return res_x, res_y


def _compute_union_extent(infos):
    """Compute the union bounding box of all inputs."""
    xmin = min(i["extent"][0] for i in infos)
    ymin = min(i["extent"][1] for i in infos)
    xmax = max(i["extent"][2] for i in infos)
    ymax = max(i["extent"][3] for i in infos)
    return (xmin, ymin, xmax, ymax)


def validate_band_descriptions(infos):
    """
    Validate that band descriptions match across all input rasters.

    Returns a list of warning messages (empty if all match).
    """
    warnings = []
    ref_descs = infos[0]["band_descriptions"]
    for info in infos[1:]:
        for i, (ref, other) in enumerate(zip(ref_descs, info["band_descriptions"])):
            if ref != other and not ref.startswith("Band_") and not other.startswith("Band_"):
                warnings.append(
                    f"Band {i+1} description mismatch: "
                    f"'{ref}' vs '{other}' in {Path(info['path']).name}"
                )
    return warnings


def merge_rasters(input_paths, output_path, target_crs=TARGET_CRS,
                  creation_options=None, progress_callback=None,
                  cancel_check=None):
    """
    Mosaic multiple regional TIF files into a single output TIF.

    Uses gdal.Warp with first-valid-pixel strategy for overlaps.
    Automatically handles CRS reprojection and resolution differences.
    Uses nearest-neighbor for Int16 (categorical) and bilinear for Float32 (continuous).

    Parameters
    ----------
    input_paths : list of str
        Paths to regional TIF files. Must all have the same band count and structure.
    output_path : str
        Path for the merged output TIF.
    target_crs : str
        Target CRS (default EPSG:4326).
    creation_options : list of str, optional
        GDAL creation options. Defaults to COG-like tiled LZW.
    progress_callback : callable, optional
        Called with (fraction, message) for progress updates.
    cancel_check : callable, optional
        Called periodically; should return True if operation should be cancelled.

    Returns
    -------
    dict with keys: output_path, n_bands, extent, resolution, datatype, band_warnings
    """
    if not input_paths:
        raise ValueError("No input files provided")

    if cancel_check and cancel_check():
        raise MergeCancelled("Merge cancelled by user")

    infos = [get_raster_info(p) for p in input_paths]

    # Validate band count consistency
    band_counts = set(i["n_bands"] for i in infos)
    if len(band_counts) > 1:
        raise ValueError(
            f"Band count mismatch across inputs: {band_counts}. "
            "All regional tiles must have the same band structure."
        )

    # Validate band descriptions
    band_warnings = validate_band_descriptions(infos)

    n_bands = infos[0]["n_bands"]
    gdal_dtype = infos[0]["gdal_dtype"]
    dtype_name = infos[0]["datatype"]
    nodata = infos[0]["nodata"]
    band_descs = infos[0]["band_descriptions"]

    # Determine resampling based on datatype
    if dtype_name in ("Int16", "Int32", "Byte", "UInt16", "UInt32"):
        resample_alg = "near"
    else:
        resample_alg = "bilinear"

    target_res_x, target_res_y = _determine_target_resolution(infos)
    union_extent = _compute_union_extent(infos)

    if creation_options is None:
        creation_options = [
            "COMPRESS=LZW",
            "PREDICTOR=2",
            "TILED=YES",
            "BLOCKXSIZE=256",
            "BLOCKYSIZE=256",
            "BIGTIFF=IF_SAFER",
        ]

    if cancel_check and cancel_check():
        raise MergeCancelled("Merge cancelled by user")

    if progress_callback:
        progress_callback(0.1, "Mosaicing rasters...")

    warp_options = gdal.WarpOptions(
        format="GTiff",
        dstSRS=target_crs,
        xRes=target_res_x,
        yRes=target_res_y,
        outputBounds=[union_extent[0], union_extent[1], union_extent[2], union_extent[3]],
        resampleAlg=resample_alg,
        srcNodata=nodata,
        dstNodata=nodata,
        creationOptions=creation_options,
        multithread=True,
    )

    result = gdal.Warp(
        str(output_path),
        [str(p) for p in input_paths],
        options=warp_options,
    )

    if result is None:
        raise RuntimeError(f"gdal.Warp failed for {output_path}")

    # Restore band descriptions
    for i, desc in enumerate(band_descs, 1):
        if i <= result.RasterCount:
            band = result.GetRasterBand(i)
            band.SetDescription(desc)

    result.FlushCache()
    result = None

    if progress_callback:
        progress_callback(1.0, "Mosaic complete")

    return {
        "output_path": str(output_path),
        "n_bands": n_bands,
        "extent": union_extent,
        "resolution": (target_res_x, target_res_y),
        "datatype": dtype_name,
        "band_warnings": band_warnings,
    }


def build_vrt(band_sources, output_vrt_path, relative=True):
    """
    Build a VRT that combines bands from multiple source TIFs.

    Parameters
    ----------
    band_sources : list of (tif_path, band_index, description)
        Each entry defines one VRT band.
    output_vrt_path : str
        Output VRT path.
    relative : bool
        Use relative paths in VRT.

    Returns
    -------
    str : output VRT path
    """
    if not band_sources:
        raise ValueError("No band sources provided")

    vrt_dir = os.path.dirname(os.path.abspath(output_vrt_path))

    # Get info from first source to establish geometry
    first_path = band_sources[0][0]
    ref_ds = gdal.Open(str(first_path), gdal.GA_ReadOnly)
    gt = ref_ds.GetGeoTransform()
    proj = ref_ds.GetProjection()
    x_size = ref_ds.RasterXSize
    y_size = ref_ds.RasterYSize

    # For mixed-type VRTs we need to check each source
    ref_ds = None

    lines = [
        '<VRTDataset rasterXSize="{}" rasterYSize="{}">'.format(x_size, y_size),
        '  <SRS>{}</SRS>'.format(proj),
        '  <GeoTransform>{}</GeoTransform>'.format(', '.join(str(v) for v in gt)),
    ]

    for vrt_band_idx, (src_path, src_band, desc) in enumerate(band_sources, 1):
        src_ds = gdal.Open(str(src_path), gdal.GA_ReadOnly)
        band = src_ds.GetRasterBand(src_band)
        dtype_name = gdal.GetDataTypeName(band.DataType)
        nodata = band.GetNoDataValue()
        src_ds = None

        if relative:
            rel_path = os.path.relpath(src_path, vrt_dir)
        else:
            rel_path = str(src_path)

        lines.append(f'  <VRTRasterBand dataType="{dtype_name}" band="{vrt_band_idx}">')
        if desc:
            lines.append(f'    <Description>{desc}</Description>')
        if nodata is not None:
            lines.append(f'    <NoDataValue>{nodata}</NoDataValue>')
        lines.append('    <SimpleSource>')
        lines.append(f'      <SourceFilename relativeToVRT="{1 if relative else 0}">{rel_path}</SourceFilename>')
        lines.append(f'      <SourceBand>{src_band}</SourceBand>')
        lines.append('    </SimpleSource>')
        lines.append('  </VRTRasterBand>')

    lines.append('</VRTDataset>')

    with open(output_vrt_path, 'w') as f:
        f.write('\n'.join(lines))

    return output_vrt_path


def merge_subindicators(dataset_folders, output_folder, progress_callback=None,
                        cancel_check=None):
    """
    Merge multiple regional sub-indicator datasets.

    Each dataset_folder should contain:
    - *_Int16.tif (19 bands: productivity, land cover, SOC, LPD)
    - *_Float32.tif (2 bands: population)
    - *.vrt (composite)
    - *.json (metadata)

    Parameters
    ----------
    dataset_folders : list of str
        Paths to regional dataset directories.
    output_folder : str
        Output directory for merged dataset.
    progress_callback : callable, optional
        Called with (fraction, message).
    cancel_check : callable, optional
        Returns True if operation should be cancelled.

    Returns
    -------
    dict with merged file paths
    """
    os.makedirs(output_folder, exist_ok=True)

    if cancel_check and cancel_check():
        raise MergeCancelled("Merge cancelled by user")

    int16_files = []
    float32_files = []
    json_files = []

    for folder in dataset_folders:
        folder = Path(folder)
        int16 = list(folder.glob("*_Int16.tif"))
        float32 = list(folder.glob("*_Float32.tif"))
        meta_json = [f for f in folder.glob("*.json") if not f.name.endswith("_band_key.json")]

        if not int16:
            raise FileNotFoundError(f"No *_Int16.tif found in {folder}")
        if not float32:
            raise FileNotFoundError(f"No *_Float32.tif found in {folder}")

        int16_files.append(str(int16[0]))
        float32_files.append(str(float32[0]))
        if meta_json:
            json_files.append(str(meta_json[0]))

    # Derive output name from first input
    first_int16 = Path(int16_files[0]).name
    base_name = first_int16.replace("_Int16.tif", "")

    if progress_callback:
        progress_callback(0.05, "Merging Int16 bands (sub-indicators)...")

    # Merge Int16 (categorical - nearest neighbor)
    out_int16 = os.path.join(output_folder, f"{base_name}_Int16.tif")
    merge_rasters(
        int16_files, out_int16,
        progress_callback=lambda f, m: progress_callback(0.05 + f * 0.4, m) if progress_callback else None,
        cancel_check=cancel_check,
    )

    if cancel_check and cancel_check():
        raise MergeCancelled("Merge cancelled by user")

    if progress_callback:
        progress_callback(0.5, "Merging Float32 bands (population)...")

    # Merge Float32 (continuous - bilinear)
    out_float32 = os.path.join(output_folder, f"{base_name}_Float32.tif")
    merge_rasters(
        float32_files, out_float32,
        progress_callback=lambda f, m: progress_callback(0.5 + f * 0.3, m) if progress_callback else None,
        cancel_check=cancel_check,
    )

    if progress_callback:
        progress_callback(0.85, "Building composite VRT...")

    # Build composite VRT (Float32 bands first, then Int16, matching Trends.Earth convention)
    float32_info = get_raster_info(out_float32)
    int16_info = get_raster_info(out_int16)

    band_sources = []
    for i in range(1, float32_info["n_bands"] + 1):
        band_sources.append((out_float32, i, float32_info["band_descriptions"][i - 1]))
    for i in range(1, int16_info["n_bands"] + 1):
        band_sources.append((out_int16, i, int16_info["band_descriptions"][i - 1]))

    out_vrt = os.path.join(output_folder, f"{base_name}.vrt")
    build_vrt(band_sources, out_vrt)

    # Generate QMD sidecar files
    if progress_callback:
        progress_callback(0.92, "Generating QMD metadata files...")
    qmd_files = [
        generate_qmd(out_int16),
        generate_qmd(out_float32),
        generate_qmd(out_vrt),
    ]

    if progress_callback:
        progress_callback(1.0, "Sub-indicators merge complete")

    return {
        "int16_tif": out_int16,
        "float32_tif": out_float32,
        "vrt": out_vrt,
        "base_name": base_name,
        "json_files": json_files,
        "qmd_files": qmd_files,
    }


def _discover_report_periods(dataset_folders):
    """
    Auto-discover all reporting periods (report_1, report_2, ...) present in the data.

    Returns a sorted list of period names found (e.g. ['baseline', 'report_1', 'report_2']).
    """
    periods = set()
    period_re = re.compile(r'_(report_\d+)(?:_sdg)?\.tif$')
    for folder in dataset_folders:
        for f in Path(folder).glob("*.tif"):
            m = period_re.search(f.name)
            if m:
                periods.add(m.group(1))
            if f.name.endswith("_baseline.tif") or f.name.endswith("_baseline_sdg.tif"):
                periods.add("baseline")
    return sorted(periods)


def _discover_tif_suffixes(dataset_folders):
    """
    Auto-discover all TIF suffixes present across all dataset folders.

    Returns a sorted list of unique suffixes like
    ['_baseline.tif', '_baseline_sdg.tif', '_report_1.tif', '_report_1_sdg.tif', '_reporting.tif']
    """
    # Known suffix patterns
    suffix_re = re.compile(r'(_(?:baseline|report_\d+)(?:_sdg)?\.tif|_reporting\.tif)$')
    suffixes = set()
    for folder in dataset_folders:
        for f in Path(folder).glob("*.tif"):
            m = suffix_re.search(f.name)
            if m:
                suffixes.add(m.group(1))
    return sorted(suffixes)


def generate_qmd(tif_path):
    """
    Generate a QGIS .qmd sidecar metadata file for a merged TIF.

    Creates a minimal QMD XML with CRS, extent, and title information.
    """
    info = get_raster_info(tif_path)
    qmd_path = tif_path.replace('.tif', '.qmd')
    if tif_path.endswith('.vrt'):
        qmd_path = tif_path.replace('.vrt', '.qmd')

    extent = info["extent"]
    title = Path(tif_path).stem

    qmd_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<qgis version="3.28">
  <identifier>{title}</identifier>
  <title>{title}</title>
  <type>dataset</type>
  <crs>
    <spatialrefsys>
      <wkt>{info["crs_wkt"]}</wkt>
    </spatialrefsys>
  </crs>
  <extent>
    <spatial crs="EPSG:4326" minx="{extent[0]}" miny="{extent[1]}" maxx="{extent[2]}" maxy="{extent[3]}"/>
  </extent>
</qgis>
"""
    with open(qmd_path, 'w', encoding='utf-8') as f:
        f.write(qmd_xml)
    return qmd_path


def merge_sdg_report(dataset_folders, output_folder, progress_callback=None,
                     cancel_check=None):
    """
    Merge multiple regional SDG 15.3.1 report datasets.

    Auto-discovers all reporting periods (report_1, report_2, etc.)
    present in the input data.

    Each dataset_folder should contain:
    - *_baseline.tif, *_baseline_sdg.tif
    - *_report_N.tif, *_report_N_sdg.tif (for each reporting period N)
    - *_reporting.tif
    - *.vrt, *_band_key.json, *.xlsx, *_summary.json

    Parameters
    ----------
    dataset_folders : list of str
        Paths to regional dataset directories.
    output_folder : str
        Output directory for merged dataset.
    progress_callback : callable, optional
        Called with (fraction, message).
    cancel_check : callable, optional
        Returns True if operation should be cancelled.

    Returns
    -------
    dict with merged file paths
    """
    os.makedirs(output_folder, exist_ok=True)

    if cancel_check and cancel_check():
        raise MergeCancelled("Merge cancelled by user")

    # Auto-discover TIF suffixes (supports report_1, report_2, ...)
    tif_suffixes = _discover_tif_suffixes(dataset_folders)
    if not tif_suffixes:
        raise FileNotFoundError(
            "No recognized TIF files found in the provided folders. "
            "Expected files like *_baseline.tif, *_report_1.tif, etc."
        )

    # Collect files by suffix
    files_by_suffix = {s: [] for s in tif_suffixes}
    xlsx_files = []
    summary_json_files = []
    band_key_files = []
    meta_json_files = []

    for folder in dataset_folders:
        folder = Path(folder)
        for suffix in tif_suffixes:
            matches = list(folder.glob(f"*{suffix}"))
            if matches:
                files_by_suffix[suffix].append(str(matches[0]))

        xlsx = list(folder.glob("*.xlsx"))
        if xlsx:
            xlsx_files.extend(str(f) for f in xlsx)

        summary = list(folder.glob("*_summary.json"))
        if summary:
            summary_json_files.append(str(summary[0]))

        bk = list(folder.glob("*_band_key.json"))
        if bk:
            band_key_files.append(str(bk[0]))

        meta = [f for f in folder.glob("*.json")
                if not f.name.endswith(("_summary.json", "_band_key.json"))]
        if meta:
            meta_json_files.append(str(meta[0]))

    # Determine base name from first input
    first_folder = Path(dataset_folders[0])
    first_baseline = list(first_folder.glob("*_baseline.tif"))
    if first_baseline:
        base_name = first_baseline[0].name.replace("_baseline.tif", "")
    else:
        base_name = "merged_sdg1531"

    if progress_callback:
        progress_callback(0.02, f"Found {len(tif_suffixes)} TIF types to merge: "
                          f"{', '.join(tif_suffixes)}")

    # Merge each TIF type
    merged_tifs = {}
    total_suffixes = len([s for s in tif_suffixes if files_by_suffix[s]])
    for idx, suffix in enumerate(tif_suffixes):
        if cancel_check and cancel_check():
            raise MergeCancelled("Merge cancelled by user")

        inputs = files_by_suffix[suffix]
        if not inputs:
            continue

        frac_start = idx / max(total_suffixes, 1) * 0.75
        frac_end = (idx + 1) / max(total_suffixes, 1) * 0.75

        if progress_callback:
            progress_callback(frac_start, f"Merging {suffix} ({len(inputs)} regions)...")

        out_path = os.path.join(output_folder, f"{base_name}{suffix}")
        merge_rasters(
            inputs, out_path,
            progress_callback=lambda f, m: progress_callback(
                frac_start + f * (frac_end - frac_start), m
            ) if progress_callback else None,
            cancel_check=cancel_check,
        )
        merged_tifs[suffix] = out_path

    if progress_callback:
        progress_callback(0.78, "Building VRTs...")

    # Auto-discover periods and build rasterdata VRTs
    periods = _discover_report_periods(dataset_folders)
    for period in periods:
        sdg_suffix = f"_{period}_sdg.tif"
        data_suffix = f"_{period}.tif"

        if sdg_suffix in merged_tifs and data_suffix in merged_tifs:
            sdg_info = get_raster_info(merged_tifs[sdg_suffix])
            data_info = get_raster_info(merged_tifs[data_suffix])

            band_sources = []
            for i in range(1, sdg_info["n_bands"] + 1):
                band_sources.append((merged_tifs[sdg_suffix], i, sdg_info["band_descriptions"][i - 1]))
            for i in range(1, data_info["n_bands"] + 1):
                band_sources.append((merged_tifs[data_suffix], i, data_info["band_descriptions"][i - 1]))

            rasterdata_vrt = os.path.join(output_folder, f"{base_name}_{period}_rasterdata.vrt")
            build_vrt(band_sources, rasterdata_vrt)

    # Copy band_key.json from first region (band structure is identical across regions)
    if band_key_files:
        out_bk = os.path.join(output_folder, f"{base_name}_band_key.json")
        shutil.copy2(band_key_files[0], out_bk)

    # Generate QMD sidecar files for all merged TIFs and VRTs
    if progress_callback:
        progress_callback(0.88, "Generating QMD metadata files...")
    qmd_files = []
    for tif_path in merged_tifs.values():
        qmd_files.append(generate_qmd(tif_path))
    for vrt_file in Path(output_folder).glob("*.vrt"):
        qmd_files.append(generate_qmd(str(vrt_file)))

    # Copy reports/ subfolder from first region (PNG maps, .qgz project)
    if progress_callback:
        progress_callback(0.92, "Copying report assets...")
    reports_dir = os.path.join(output_folder, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    for folder in dataset_folders:
        src_reports = os.path.join(folder, "reports")
        if os.path.isdir(src_reports):
            for f in os.listdir(src_reports):
                src_file = os.path.join(src_reports, f)
                dst_file = os.path.join(reports_dir, f)
                if not os.path.exists(dst_file) and os.path.isfile(src_file):
                    shutil.copy2(src_file, dst_file)

    if progress_callback:
        progress_callback(1.0, "SDG report raster merge complete")

    return {
        "merged_tifs": merged_tifs,
        "base_name": base_name,
        "xlsx_files": xlsx_files,
        "summary_json_files": summary_json_files,
        "meta_json_files": meta_json_files,
        "band_key_files": band_key_files,
        "qmd_files": qmd_files,
        "periods": periods,
    }
