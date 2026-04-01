"""
JSON metadata merging for Trends.Earth regional datasets.

Merges summary.json files (area statistics) and main metadata JSON files
from multiple regional outputs into unified national metadata.

Can be used standalone from the QGIS Python console:
    from trends_earth_merger.metadata_merger import merge_summary_jsons
    merge_summary_jsons(['/path/to/r1_summary.json', '/path/to/r2_summary.json'], '/path/to/output.json')
"""

import json
import os
import uuid
import copy
from datetime import datetime, timezone


def _deep_sum_areas(summaries):
    """
    Recursively sum 'area' fields in matching summary structures.

    Handles the nested structure:
    {
        "land_condition": {
            "baseline": {
                "period_assessment": {
                    "sdg": {
                        "summary": {
                            "areas": [{"name": "Improved", "area": 100}, ...]
                        }
                    }
                }
            }
        }
    }
    """
    if not summaries:
        return {}

    merged = copy.deepcopy(summaries[0])

    def _sum_areas_list(target_list, source_lists):
        """Sum area values in matching list entries by name."""
        for item in target_list:
            name = item.get("name")
            if name is None:
                continue
            for src_list in source_lists:
                for src_item in src_list:
                    if src_item.get("name") == name:
                        if "area" in item and "area" in src_item:
                            item["area"] += src_item["area"]
                        if "population" in item and "population" in src_item:
                            item["population"] += src_item["population"]
                        break

    def _walk_and_sum(target, sources):
        """Walk the dict tree, summing areas/populations at matching paths."""
        if isinstance(target, dict):
            for key, val in target.items():
                if key == "areas" and isinstance(val, list):
                    source_area_lists = []
                    for src in sources:
                        if isinstance(src, dict) and key in src:
                            source_area_lists.append(src[key])
                    if source_area_lists:
                        _sum_areas_list(val, source_area_lists)
                elif isinstance(val, (dict, list)):
                    child_sources = []
                    for src in sources:
                        if isinstance(src, dict) and key in src:
                            child_sources.append(src[key])
                    _walk_and_sum(val, child_sources)
        elif isinstance(target, list):
            for i, item in enumerate(target):
                if isinstance(item, (dict, list)):
                    child_sources = []
                    for src in sources:
                        if isinstance(src, list) and i < len(src):
                            child_sources.append(src[i])
                    _walk_and_sum(item, child_sources)

    # Sum from all other summaries into merged
    other_summaries = summaries[1:]
    _walk_and_sum(merged, other_summaries)

    return merged


def merge_geojsons(geojson_list):
    """
    Merge multiple GeoJSON geometries into a single MultiPolygon or GeometryCollection.

    Parameters
    ----------
    geojson_list : list of dict
        GeoJSON geometry objects (Polygon, MultiPolygon, etc.)

    Returns
    -------
    dict : merged GeoJSON geometry
    """
    all_polygons = []
    for geojson in geojson_list:
        geo_type = geojson.get("type", "")
        if geo_type == "Polygon":
            all_polygons.append(geojson["coordinates"])
        elif geo_type == "MultiPolygon":
            all_polygons.extend(geojson["coordinates"])
        elif geo_type == "GeometryCollection":
            for geom in geojson.get("geometries", []):
                if geom["type"] == "Polygon":
                    all_polygons.append(geom["coordinates"])
                elif geom["type"] == "MultiPolygon":
                    all_polygons.extend(geom["coordinates"])

    if len(all_polygons) == 1:
        return {"type": "Polygon", "coordinates": all_polygons[0]}
    return {"type": "MultiPolygon", "coordinates": all_polygons}


def merge_summary_jsons(input_paths, output_path):
    """
    Merge multiple _summary.json files into one with summed area statistics.

    Parameters
    ----------
    input_paths : list of str
        Paths to regional _summary.json files.
    output_path : str
        Path for the merged summary JSON.

    Returns
    -------
    str : output path
    """
    summaries = []
    for p in input_paths:
        with open(p, "r", encoding="utf-8") as f:
            summaries.append(json.load(f))

    merged = _deep_sum_areas(summaries)

    # Update metadata
    if "metadata" in merged:
        merged["metadata"]["title"] = "Trends.Earth Summary Report (Merged)"
        merged["metadata"]["date"] = datetime.now(timezone.utc).isoformat()

        # Merge AOI geometries
        geojsons = []
        for s in summaries:
            aoi = s.get("metadata", {}).get("area_of_interest", {})
            geojson = aoi.get("geojson")
            if geojson:
                geojsons.append(geojson)
        if geojsons:
            merged["metadata"]["area_of_interest"]["geojson"] = merge_geojsons(geojsons)
            merged["metadata"]["area_of_interest"]["name"] = "merged_regions"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)

    return output_path


def merge_main_metadata_jsons(input_paths, output_path, merged_base_dir=None,
                               merged_rasters=None, merged_vrt=None,
                               area_name="merged_regions"):
    """
    Merge multiple main metadata JSON files into one.

    Parameters
    ----------
    input_paths : list of str
        Paths to regional main metadata JSON files.
    output_path : str
        Path for the merged metadata JSON.
    merged_base_dir : str, optional
        Base dir for the merged dataset. Defaults to parent of output_path.
    merged_rasters : dict, optional
        Mapping of raster key → path for the merged output TIF files.
        Example: ``{"Int16": "/out/merged_Int16.tif", "Float32": "/out/merged_Float32.tif"}``
        When provided, the ``results.rasters`` URIs and extents in the metadata
        are updated to point to the actual merged files instead of keeping the
        first source dataset's paths.
    merged_vrt : str, optional
        Path to the composite VRT linking all merged TIFs.  When provided,
        ``results.uri.uri`` is updated to this path so that Trends.Earth's
        "Load Data" interface loads all bands from the correct merged VRT
        instead of the first source region's VRT.

    Returns
    -------
    str : output path
    """
    metadata_list = []
    for p in input_paths:
        with open(p, "r", encoding="utf-8") as f:
            metadata_list.append(json.load(f))

    if not metadata_list:
        raise ValueError("No metadata files to merge")

    merged = copy.deepcopy(metadata_list[0])
    merged["id"] = str(uuid.uuid4())
    merged["start_date"] = datetime.now(timezone.utc).isoformat()
    merged["status"] = "GENERATED_LOCALLY"

    # Merge AOI geojsons
    if "params" in merged:
        all_geojsons = []
        for m in metadata_list:
            geos = m.get("params", {}).get("geojsons", [])
            all_geojsons.extend(geos)
        if all_geojsons:
            merged["params"]["geojsons"] = [merge_geojsons(all_geojsons)]

    # Update local_context
    if merged_base_dir is None:
        merged_base_dir = os.path.dirname(output_path)
    if "local_context" in merged:
        merged["local_context"]["base_dir"] = merged_base_dir
        merged["local_context"]["area_of_interest_name"] = area_name

    merged["progress"] = 100

    # Ensure the merged dataset is treated as locally-generated, not as a
    # pending remote (GEE) job.  Keeping run_mode="remote" causes Trends.Earth
    # to enter the cloud-download code path when the user clicks "Execute
    # Locally", which can crash QGIS.
    if "script" in merged and isinstance(merged["script"], dict):
        merged["script"]["run_mode"] = "local"
        merged["script"]["execution_callable"] = ""

    # Clear fields that belong to the original GEE submission and would
    # confuse Trends.Earth into treating the merged dataset as an active job.
    for _field in ("end_date", "user_id"):
        merged.pop(_field, None)

    # Ensure task_name is never null (null can cause string-format crashes
    # in LDMP code that does f"{task_name}_{suffix}").
    if not merged.get("task_name"):
        merged["task_name"] = area_name

    # Update raster URIs and extents to point to the merged TIF files
    if merged_rasters and "results" in merged and "rasters" in merged["results"]:
        for key, raster_path in merged_rasters.items():
            if key not in merged["results"]["rasters"]:
                continue
            raster_path = str(raster_path)
            entry = merged["results"]["rasters"][key]

            # Update file URI
            if "uri" in entry and isinstance(entry["uri"], dict):
                entry["uri"]["uri"] = raster_path
                entry["uri"]["etag"] = None
            elif "uri" in entry and isinstance(entry["uri"], str):
                entry["uri"] = raster_path

            # Update spatial extent from the actual merged file
            try:
                from osgeo import gdal as _gdal
                ds = _gdal.Open(raster_path, _gdal.GA_ReadOnly)
                if ds:
                    gt = ds.GetGeoTransform()
                    minx = gt[0]
                    maxy = gt[3]
                    maxx = minx + gt[1] * ds.RasterXSize
                    miny = maxy + gt[5] * ds.RasterYSize
                    # Trends.Earth extent convention: [xmin, ymin, xmax, ymax]
                    entry["extent"] = [minx, miny, maxx, maxy]
                    ds = None
            except Exception:
                pass  # Non-fatal — extent stays as-is

    # Update the top-level results.uri to point to the merged composite VRT.
    # Trends.Earth's display_default_job_results() loads ALL bands from this
    # single URI (result.uri.uri), so it must point to the merged file, not the
    # first source region's VRT that was copied by deepcopy.
    if merged_vrt and "results" in merged:
        results = merged["results"]
        if isinstance(results, dict):
            vrt_str = str(merged_vrt)
            if "uri" in results and isinstance(results["uri"], dict):
                results["uri"]["uri"] = vrt_str
                results["uri"]["etag"] = None
            elif "uri" not in results or results.get("uri") is None:
                results["uri"] = {"uri": vrt_str, "etag": None}

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)

    return output_path
