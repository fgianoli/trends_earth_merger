"""
Grid Generator for Trends.Earth Regional Processing.

Generates a regular hexagonal, rectangular, or EFT-based grid covering an AOI,
and exports each cell as a GeoJSON file ready to be loaded one-by-one
into the Trends.Earth plugin as Area of Interest for GEE task submission.

WORKFLOW
--------
1. Load your country boundary into QGIS (or provide a GeoJSON file).
2. Use this module (or the "Prepare Grid" tab in the plugin) to generate N cells.
3. For each cell, open Trends.Earth > SDG 15.3.1 sub-indicators,
   load the cell's GeoJSON as AOI, and submit the task to GEE.
4. Wait for all N tasks to complete and download the results.
5. Use the "Sub-indicators Merge" or "SDG Report Merge" tab to aggregate
   all N regional outputs into a single national dataset.

GRID TYPES
----------
  hex  — flat-top hexagonal grid (recommended for geographic grids).
          Compact, no preferential orientation, easy to merge (no overlaps).

  rect — rectangular grid aligned with lat/lon.
          Simpler but cells have slightly different areas at different latitudes.

  eft  — Ecosystem Functional Types.
          Uses an existing EFT raster or vector layer to define cell boundaries.
          Each unique EFT class becomes one GEE task cell.

          WHY EFT IS THE BEST OPTION FOR PRODUCTIVITY PERFORMANCE:
          Trends.Earth computes the 90th percentile of NDVI within the ENTIRE
          submitted geometry. EFTs by definition group pixels with similar
          vegetation phenology and productivity dynamics, so the 90th percentile
          reference computed within each EFT cell is ecologically meaningful
          and naturally consistent across cells.  With EFT-based splitting,
          Approach 2 (post-merge Performance recomputation) is usually
          unnecessary because each GEE task already uses the correct
          ecological reference unit.

STATISTICAL NOTE ON CELL SIZE (hex/rect only)
---------------------------------------------
Productivity Performance uses the 90th percentile of NDVI computed across
the ENTIRE submitted geometry. Cells that are too small produce an unstable
reference distribution. Recommended minimum:

  - >= 5,000 km² per cell  →  safe for all sub-indicators
  - >= 1,000 km²           →  acceptable (Performance may have minor bias)
  - <  500 km²             →  NOT recommended (Performance unreliable)

For Russia (17.1 M km²) at 10,000 km² per cell → ~1,700 cells / tasks.
For Canada  (9.9 M km²) at 10,000 km² per cell → ~990  cells / tasks.

Console usage
-------------
from trends_earth_merger.grid_generator import GridGenerator
gen = GridGenerator()

# Hex grid
cells = gen.generate(aoi_geojson=my_polygon, target_area_km2=10000)
gen.export(cells, output_dir='/path/to/cells')

# EFT-based grid from raster
cells = gen.generate_from_eft(
    aoi_geojson=my_polygon,
    eft_path='/path/to/eft_classes.tif',   # integer raster, 1 value per EFT
    min_patch_area_km2=500.0,
)
gen.export(cells, output_dir='/path/to/eft_cells')
"""

import json
import math
import os
from pathlib import Path

from osgeo import gdal, ogr, osr

gdal.UseExceptions()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
KM_PER_DEG_LAT = 111.0           # km per degree of latitude (constant)
MIN_SAFE_AREA_KM2   = 5_000      # warn if cells are below this
MIN_VIABLE_AREA_KM2 = 500        # error if cells are below this


# ---------------------------------------------------------------------------
# Internal geometry helpers (pure Python + OGR, no external deps)
# ---------------------------------------------------------------------------

def _km_per_deg_lon(lat_deg):
    """Degrees of longitude equivalent to 1 km at a given latitude."""
    return KM_PER_DEG_LAT * math.cos(math.radians(lat_deg))


def _flat_top_hex_ring(cx_deg, cy_deg, R_km):
    """
    Return closed ring of (lon, lat) vertices for a flat-top hexagon.

    Flat-top means the 0° vertex points East, giving horizontal flat edges
    at top and bottom.  Vertices at 0°, 60°, 120°, 180°, 240°, 300°.

    We convert km offsets to degrees using the local scale at cy_deg.
    """
    lon_scale = _km_per_deg_lon(cy_deg)   # km → deg lon
    lat_scale = KM_PER_DEG_LAT            # km → deg lat
    ring = []
    for i in range(6):
        angle = math.radians(60 * i)
        dx_km = R_km * math.cos(angle)
        dy_km = R_km * math.sin(angle)
        ring.append((cx_deg + dx_km / lon_scale,
                     cy_deg + dy_km / lat_scale))
    ring.append(ring[0])   # close
    return ring


def _ogr_polygon_from_ring(ring):
    """Build an OGR Polygon geometry from a list of (lon, lat) tuples."""
    ogr_ring = ogr.Geometry(ogr.wkbLinearRing)
    for lon, lat in ring:
        ogr_ring.AddPoint(lon, lat)
    poly = ogr.Geometry(ogr.wkbPolygon)
    poly.AddGeometry(ogr_ring)
    return poly


def _ogr_from_geojson(geojson_dict):
    """Build an OGR geometry from a GeoJSON geometry dict."""
    return ogr.CreateGeometryFromJson(json.dumps(geojson_dict))


def _geojson_from_ogr(ogr_geom):
    """Convert OGR geometry to a GeoJSON geometry dict."""
    return json.loads(ogr_geom.ExportToJson())


def _approx_area_km2(ogr_geom_wgs84):
    """
    Approximate area in km² for an OGR geometry in EPSG:4326.

    Uses the bounding box centre latitude to convert deg² → km².
    Accurate to ~2% for typical country-scale polygons.
    """
    env = ogr_geom_wgs84.GetEnvelope()     # (xmin, xmax, ymin, ymax)
    center_lat = (env[2] + env[3]) / 2.0
    area_deg2 = ogr_geom_wgs84.GetArea()   # square degrees
    km_per_deg_lon = _km_per_deg_lon(center_lat)
    return area_deg2 * KM_PER_DEG_LAT * km_per_deg_lon


def _reproject_to_wgs84(ogr_geom, src_srs):
    """Reproject an OGR geometry to EPSG:4326 if needed.  Returns a new geom."""
    srs_wgs84 = osr.SpatialReference()
    srs_wgs84.ImportFromEPSG(4326)
    srs_wgs84.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    if src_srs and not src_srs.IsSame(srs_wgs84):
        transform = osr.CoordinateTransformation(src_srs, srs_wgs84)
        geom = ogr_geom.Clone()
        geom.Transform(transform)
        return geom
    return ogr_geom.Clone()


# ---------------------------------------------------------------------------
# Core cell-size formulas
# ---------------------------------------------------------------------------

def circumradius_from_area(area_km2):
    """
    Circumradius (centre → vertex) of a regular hexagon with a given area.

    Area = (3√3 / 2) · R²  →  R = √(2·A / (3√3))
    """
    return math.sqrt(2.0 * area_km2 / (3.0 * math.sqrt(3.0)))


def area_from_circumradius(R_km):
    """Area of a regular hexagon given its circumradius (km)."""
    return (3.0 * math.sqrt(3.0) / 2.0) * R_km ** 2


def recommended_cells_for_country(country_area_km2, target_area_km2=10_000):
    """Estimate how many cells a country needs at a given cell size."""
    return max(1, math.ceil(country_area_km2 / target_area_km2))


# ---------------------------------------------------------------------------
# GridGenerator class
# ---------------------------------------------------------------------------

class GridGenerator:
    """
    Generate a regular hexagonal, rectangular, or EFT-based grid over an AOI,
    and export each cell as a standalone GeoJSON file for Trends.Earth.
    """

    # -----------------------------------------------------------------
    # Public API — hex/rect grid
    # -----------------------------------------------------------------

    def generate(self, aoi_geojson, target_area_km2=10_000,
                 grid_type="hex", min_coverage_pct=5.0):
        """
        Generate grid cells covering the AOI.

        Parameters
        ----------
        aoi_geojson : dict
            GeoJSON geometry (Polygon or MultiPolygon) in EPSG:4326.
        target_area_km2 : float
            Target cell area in km².  Actual cell area may differ slightly
            because cells are generated in geographic (degree) space and
            the exact area depends on latitude.
        grid_type : str
            'hex'  – flat-top hexagonal grid (recommended)
            'rect' – rectangular grid
        min_coverage_pct : float
            Minimum percentage of cell area that must overlap the AOI
            for the cell to be included (0–100).

        Returns
        -------
        list of dict
            Each dict has:
              id          – string identifier (e.g. 'cell_0042')
              geometry    – GeoJSON geometry dict (Polygon)
              area_km2    – approximate cell area
              center      – [lon, lat] of cell center
              col, row    – grid position (int)
              coverage_pct– percentage of cell covered by AOI (float)
              grid_type   – 'hex' or 'rect'

        Raises
        ------
        ValueError  if target_area_km2 is below the viable minimum.
        """
        if target_area_km2 < MIN_VIABLE_AREA_KM2:
            raise ValueError(
                f"target_area_km2={target_area_km2:.0f} km² is too small. "
                f"Minimum viable size is {MIN_VIABLE_AREA_KM2} km². "
                "Smaller cells produce unreliable Productivity Performance "
                "statistics (insufficient NDVI sample per LULC/soil unit)."
            )

        aoi_geom = _ogr_from_geojson(aoi_geojson)
        env = aoi_geom.GetEnvelope()   # (xmin, xmax, ymin, ymax)
        xmin, xmax, ymin, ymax = env[0], env[1], env[2], env[3]
        center_lat = (ymin + ymax) / 2.0

        if grid_type == "hex":
            candidates = self._hex_centers(
                xmin, xmax, ymin, ymax, center_lat, target_area_km2
            )
        else:
            candidates = self._rect_centers(
                xmin, xmax, ymin, ymax, center_lat, target_area_km2
            )

        cells = []
        for idx, (cx, cy, col, row) in enumerate(candidates):
            if grid_type == "hex":
                R_km = circumradius_from_area(target_area_km2)
                ring = _flat_top_hex_ring(cx, cy, R_km)
            else:
                ring = self._rect_ring(cx, cy, center_lat, target_area_km2)

            cell_geom = _ogr_polygon_from_ring(ring)

            if not cell_geom.Intersects(aoi_geom):
                continue

            intersection = cell_geom.Intersection(aoi_geom)
            if intersection is None or intersection.IsEmpty():
                continue

            # Coverage percentage (use envelope area as denominator for speed)
            cell_env = cell_geom.GetEnvelope()
            cell_env_area = ((cell_env[1] - cell_env[0]) *
                             (cell_env[3] - cell_env[2]))
            inter_env = intersection.GetEnvelope()
            inter_env_area = ((inter_env[1] - inter_env[0]) *
                              (inter_env[3] - inter_env[2]))
            coverage = (inter_env_area / cell_env_area * 100.0
                        if cell_env_area > 0 else 0.0)

            if coverage < min_coverage_pct:
                continue

            cells.append({
                "id": f"cell_{idx:04d}",
                "geometry": _geojson_from_ogr(cell_geom),
                "area_km2": round(target_area_km2, 1),
                "center": [round(cx, 6), round(cy, 6)],
                "col": col,
                "row": row,
                "coverage_pct": round(coverage, 1),
                "grid_type": grid_type,
            })

        return cells

    # -----------------------------------------------------------------
    # Public API — EFT-based grid
    # -----------------------------------------------------------------

    def generate_from_eft(self, aoi_geojson, eft_path, eft_field=None,
                          min_patch_area_km2=100.0, max_cell_area_km2=None,
                          subdivide_type="hex", progress_callback=None):
        """
        Generate cells based on Ecosystem Functional Types (EFTs).

        Each unique EFT class becomes one GEE task cell.  The resulting cell is
        a MultiPolygon covering all patches of that EFT within the AOI.

        WHY EFT IS PREFERRED FOR PRODUCTIVITY PERFORMANCE
        --------------------------------------------------
        Trends.Earth computes the 90th percentile of NDVI for pixels within the
        ENTIRE submitted geometry.  EFTs group pixels with similar vegetation
        phenology and productivity dynamics, so the 90th-percentile reference
        within each EFT cell is ecologically meaningful by construction.
        This makes post-merge Approach 2 recomputation unnecessary in most cases:
        the per-EFT GEE computation is already equivalent to the nationally
        correct reference, because pixels of the same EFT share the same
        productivity expectations regardless of geographic location.

        Supported EFT inputs
        --------------------
        Raster (.tif, .img, …):
            Integer band where each pixel value = EFT class ID.
            GDAL Polygonize is used to extract polygon boundaries.
            Recommended source: MODIS-based EFT maps
            (Alcaraz-Segura et al. 2013, or national EFT products).

        Vector (.shp, .gpkg, .geojson, …):
            Polygon layer with an attribute field containing EFT class IDs.
            If eft_field is None, the first integer field is used automatically.

        Parameters
        ----------
        aoi_geojson : dict
            GeoJSON geometry (Polygon or MultiPolygon) in EPSG:4326.
            Used to clip the EFT layer to the country boundary.
        eft_path : str
            Path to EFT raster or vector file.
        eft_field : str, optional
            For vector input: name of the attribute field containing EFT class
            IDs.  If None, the first integer-type field found is used.
            Ignored for raster input (pixel value = class ID).
        min_patch_area_km2 : float
            EFT patches smaller than this threshold are discarded.
            Default: 100 km².  Set to 0 to keep all patches.
            Note: very small patches submitted to GEE will have an unstable
            90th-percentile reference even within a correct EFT — discarding
            them avoids unreliable sub-indicator values for tiny areas.
        max_cell_area_km2 : float or None
            If an EFT cell (after union) is larger than this value, it is
            subdivided into hex grid cells of this target size.
            None = no subdivision (keep each EFT as a single cell).
            Use this when a dominant EFT covers most of the country — very
            large GEE tasks may still time out.
        subdivide_type : str
            'hex' or 'rect'.  Used only when max_cell_area_km2 is set.
        progress_callback : callable, optional
            Called as progress_callback(fraction, message) during processing.

        Returns
        -------
        list of dict
            Each dict has:
              id           – e.g. 'eft_042'
              geometry     – GeoJSON geometry (Polygon or MultiPolygon)
              area_km2     – approximate area of this EFT cell
              center       – [lon, lat] centroid
              col, row     – None (not applicable for EFT cells)
              coverage_pct – 100.0 (EFT is already clipped to AOI)
              grid_type    – 'eft'
              eft_id       – EFT class value (int)
              eft_label    – 'EFT_<id>' label string
              n_patches    – number of disconnected polygon patches
              subdivided   – True if this cell was split from a large EFT

        Raises
        ------
        FileNotFoundError  if eft_path does not exist.
        ValueError         if no EFT polygons remain after clipping and filtering.
        """
        if not os.path.exists(eft_path):
            raise FileNotFoundError(f"EFT file not found: {eft_path}")

        def _progress(f, msg):
            if progress_callback:
                progress_callback(f, msg)

        _progress(0.05, f"Loading EFT layer: {Path(eft_path).name}")

        # Detect input type
        eft_path_str = str(eft_path)
        ext = Path(eft_path_str).suffix.lower()
        is_raster = ext in (".tif", ".tiff", ".img", ".vrt", ".nc", ".adf")

        aoi_geom = _ogr_from_geojson(aoi_geojson)

        if is_raster:
            _progress(0.10, "Polygonizing EFT raster (this may take a moment)...")
            eft_polygons_by_class = self._polygonize_eft_raster(
                eft_path_str, aoi_geom, progress_callback
            )
        else:
            _progress(0.10, "Reading EFT vector layer...")
            eft_polygons_by_class = self._read_eft_vector(
                eft_path_str, eft_field, aoi_geom
            )

        if not eft_polygons_by_class:
            raise ValueError(
                "No EFT polygons found within the AOI. "
                "Check that the EFT layer covers the area of interest and "
                "that the coordinate systems are compatible."
            )

        _progress(0.60, f"Found {len(eft_polygons_by_class)} EFT classes. "
                        "Dissolving patches and filtering...")

        cells = []
        eft_ids = sorted(eft_polygons_by_class.keys())
        n_eft = len(eft_ids)

        for i, eft_id in enumerate(eft_ids):
            _progress(
                0.60 + 0.35 * i / max(n_eft, 1),
                f"Processing EFT {eft_id} ({i+1}/{n_eft})..."
            )

            patches = eft_polygons_by_class[eft_id]

            # Filter patches below min area
            if min_patch_area_km2 > 0:
                patches = [p for p in patches
                           if _approx_area_km2(p) >= min_patch_area_km2]
            if not patches:
                continue

            # Union all patches of this EFT into a MultiPolygon
            union_geom = patches[0]
            for p in patches[1:]:
                union_geom = union_geom.Union(p)
            if union_geom is None or union_geom.IsEmpty():
                continue

            total_area = _approx_area_km2(union_geom)
            env = union_geom.GetEnvelope()
            center_lon = (env[0] + env[1]) / 2.0
            center_lat = (env[2] + env[3]) / 2.0

            base_cell = {
                "id": f"eft_{eft_id:04d}",
                "geometry": _geojson_from_ogr(union_geom),
                "area_km2": round(total_area, 1),
                "center": [round(center_lon, 6), round(center_lat, 6)],
                "col": None,
                "row": None,
                "coverage_pct": 100.0,
                "grid_type": "eft",
                "eft_id": int(eft_id),
                "eft_label": f"EFT_{eft_id}",
                "n_patches": len(patches),
                "subdivided": False,
            }

            # Optionally subdivide oversized EFTs
            if max_cell_area_km2 and total_area > max_cell_area_km2:
                sub_cells = self._subdivide_eft_cell(
                    union_geom, eft_id, max_cell_area_km2,
                    subdivide_type, base_cell
                )
                cells.extend(sub_cells)
            else:
                cells.append(base_cell)

        _progress(1.0, f"EFT grid complete: {len(cells)} cells.")

        if not cells:
            raise ValueError(
                f"No EFT cells remain after filtering "
                f"(min_patch_area_km2={min_patch_area_km2}). "
                "Try reducing the minimum patch area threshold."
            )

        return cells

    # -----------------------------------------------------------------
    # Public API — export
    # -----------------------------------------------------------------

    def export(self, cells, output_dir, prefix="te_cell",
               also_export_index=True):
        """
        Export cells as individual GeoJSON files for Trends.Earth.

        Each file is a valid GeoJSON FeatureCollection with one Feature
        (a Polygon or MultiPolygon) that can be loaded directly as AOI in
        Trends.Earth.

        Parameters
        ----------
        cells : list of dict
            Output of generate() or generate_from_eft().
        output_dir : str
            Directory where files will be written (created if needed).
        prefix : str
            Filename prefix.  Files are named {prefix}_{id}.geojson.
        also_export_index : bool
            If True, also write a grid_index.json with all cells and
            instructions for the Trends.Earth workflow.

        Returns
        -------
        list of str
            Paths of exported GeoJSON files.
        """
        os.makedirs(output_dir, exist_ok=True)
        paths = []

        for cell in cells:
            # Build properties from all non-geometry fields
            props = {
                k: v for k, v in cell.items()
                if k != "geometry"
            }
            props["trends_earth_note"] = (
                "Load this file as AOI in Trends.Earth "
                "(Set area > Select file) and submit a "
                "sub-indicators or SDG 15.3.1 task to GEE."
            )

            feature = {
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "id": cell["id"],
                    "geometry": cell["geometry"],
                    "properties": props,
                }],
            }
            fname = f"{prefix}_{cell['id']}.geojson"
            fpath = os.path.join(output_dir, fname)
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(feature, f, indent=2)
            paths.append(fpath)

        if also_export_index:
            idx_path = os.path.join(output_dir, "grid_index.json")
            self._write_index(cells, paths, idx_path)

        return paths

    def export_collection(self, cells, output_path):
        """
        Export all cells as a single GeoJSON FeatureCollection.

        Useful for previewing the entire grid in QGIS before submitting
        individual tasks to Trends.Earth.

        Parameters
        ----------
        cells : list of dict
        output_path : str

        Returns
        -------
        str : output_path
        """
        collection = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": c["id"],
                    "geometry": c["geometry"],
                    "properties": {k: v for k, v in c.items()
                                   if k != "geometry"},
                }
                for c in cells
            ],
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(collection, f, indent=2)
        return output_path

    # -----------------------------------------------------------------
    # Private helpers — EFT raster
    # -----------------------------------------------------------------

    def _polygonize_eft_raster(self, eft_path, aoi_geom, progress_callback=None):
        """
        Polygonize an integer EFT raster and group polygons by class value.

        Uses GDAL Polygonize (equivalent to gdal_polygonize.py).
        Returns dict {eft_id (int): [OGR geometries in WGS84]}.
        """
        def _prog(f, msg):
            if progress_callback:
                progress_callback(f, msg)

        src_ds = gdal.Open(eft_path)
        if src_ds is None:
            raise FileNotFoundError(f"GDAL cannot open: {eft_path}")

        band = src_ds.GetRasterBand(1)
        nodata = band.GetNoDataValue()

        # Get source SRS
        src_wkt = src_ds.GetProjection()
        src_srs = osr.SpatialReference()
        if src_wkt:
            src_srs.ImportFromWkt(src_wkt)
            src_srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

        # Create in-memory vector layer for polygonize output
        mem_driver = ogr.GetDriverByName("Memory")
        mem_ds = mem_driver.CreateDataSource("eft_polys")
        out_srs = src_srs if src_wkt else None
        out_layer = mem_ds.CreateLayer("eft", srs=out_srs)
        fd = ogr.FieldDefn("eft_id", ogr.OFTInteger)
        out_layer.CreateField(fd)

        _prog(0.15, "Running GDAL Polygonize (may take several minutes for large rasters)...")
        gdal.Polygonize(band, None, out_layer, 0, [], callback=None)
        src_ds = None

        _prog(0.45, "Reprojecting and clipping to AOI...")

        # Group polygons by EFT class, reprojected to WGS84
        eft_polygons = {}
        n_features = out_layer.GetFeatureCount()
        out_layer.ResetReading()

        for feat_idx, feat in enumerate(out_layer):
            if feat_idx % 5000 == 0 and n_features > 0:
                _prog(
                    0.45 + 0.15 * feat_idx / n_features,
                    f"Grouping EFT polygons ({feat_idx}/{n_features})..."
                )
            eft_id = feat.GetField("eft_id")
            if eft_id is None:
                continue
            # Skip NoData class
            if nodata is not None and int(eft_id) == int(nodata):
                continue

            geom = feat.GetGeometryRef()
            if geom is None or geom.IsEmpty():
                continue

            # Reproject to WGS84
            geom_wgs84 = _reproject_to_wgs84(geom, out_srs)

            # Clip to AOI
            if not geom_wgs84.Intersects(aoi_geom):
                continue
            clipped = geom_wgs84.Intersection(aoi_geom)
            if clipped is None or clipped.IsEmpty():
                continue

            if eft_id not in eft_polygons:
                eft_polygons[eft_id] = []
            eft_polygons[eft_id].append(clipped)

        mem_ds = None
        return eft_polygons

    # -----------------------------------------------------------------
    # Private helpers — EFT vector
    # -----------------------------------------------------------------

    def _read_eft_vector(self, eft_path, eft_field, aoi_geom):
        """
        Read a vector EFT layer and group features by EFT class.

        Returns dict {eft_id (int): [OGR geometries in WGS84]}.
        """
        ds = ogr.Open(eft_path)
        if ds is None:
            raise FileNotFoundError(f"OGR cannot open: {eft_path}")

        layer = ds.GetLayer(0)
        src_srs = layer.GetSpatialRef()
        if src_srs:
            src_srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

        # Find EFT field
        if eft_field is None:
            layer_defn = layer.GetLayerDefn()
            for i in range(layer_defn.GetFieldCount()):
                fdefn = layer_defn.GetFieldDefn(i)
                if fdefn.GetType() in (ogr.OFTInteger, ogr.OFTInteger64):
                    eft_field = fdefn.GetName()
                    break
            if eft_field is None:
                raise ValueError(
                    "No integer field found in EFT vector layer. "
                    "Please specify the eft_field parameter with the name "
                    "of the field containing EFT class IDs."
                )

        eft_polygons = {}
        layer.ResetReading()
        for feat in layer:
            eft_id = feat.GetField(eft_field)
            if eft_id is None:
                continue
            try:
                eft_id = int(eft_id)
            except (TypeError, ValueError):
                continue

            geom = feat.GetGeometryRef()
            if geom is None or geom.IsEmpty():
                continue

            # Reproject to WGS84
            geom_wgs84 = _reproject_to_wgs84(geom, src_srs)

            # Clip to AOI
            if not geom_wgs84.Intersects(aoi_geom):
                continue
            clipped = geom_wgs84.Intersection(aoi_geom)
            if clipped is None or clipped.IsEmpty():
                continue

            if eft_id not in eft_polygons:
                eft_polygons[eft_id] = []
            eft_polygons[eft_id].append(clipped)

        ds = None
        return eft_polygons

    # -----------------------------------------------------------------
    # Private helpers — EFT subdivision
    # -----------------------------------------------------------------

    def _subdivide_eft_cell(self, union_geom, eft_id, max_area_km2,
                             subdivide_type, base_cell):
        """
        Subdivide an oversized EFT region into smaller hex/rect cells.

        Each sub-cell inherits the EFT metadata from base_cell.
        Returns a list of cell dicts.
        """
        eft_geojson = _geojson_from_ogr(union_geom)
        sub_cells_raw = self.generate(
            aoi_geojson=eft_geojson,
            target_area_km2=max_area_km2,
            grid_type=subdivide_type,
            min_coverage_pct=5.0,
        )

        sub_cells = []
        for i, sc in enumerate(sub_cells_raw):
            sc["id"] = f"eft_{eft_id:04d}_sub{i:03d}"
            sc["eft_id"] = int(eft_id)
            sc["eft_label"] = f"EFT_{eft_id}"
            sc["n_patches"] = base_cell["n_patches"]
            sc["subdivided"] = True
            sub_cells.append(sc)

        return sub_cells

    # -----------------------------------------------------------------
    # Private helpers — hexagonal grid
    # -----------------------------------------------------------------

    def _hex_centers(self, xmin, xmax, ymin, ymax, center_lat, area_km2):
        """
        Yield (cx_deg, cy_deg, col, row) for all candidate hex centers
        covering the bounding box [xmin,xmax] × [ymin,ymax].

        Flat-top hexagonal grid with column-offset layout:
          col step  = 3/2 · R   (in degrees lon)
          row step  = √3 · R    (in degrees lat)
          odd cols offset by √3·R/2 in lat
        """
        R_km = circumradius_from_area(area_km2)
        lon_scale = _km_per_deg_lon(center_lat)

        col_step_deg = (3.0 / 2.0 * R_km) / lon_scale
        row_step_deg = (math.sqrt(3.0) * R_km) / KM_PER_DEG_LAT

        # Start with a margin so we don't miss border cells
        x0 = xmin - 2 * col_step_deg
        y0 = ymin - 2 * row_step_deg
        x1 = xmax + 2 * col_step_deg
        y1 = ymax + 2 * row_step_deg

        col = 0
        cx = x0
        while cx <= x1:
            row_offset = (row_step_deg / 2.0) if (col % 2 == 1) else 0.0
            row = 0
            cy = y0 + row_offset
            while cy <= y1:
                yield (cx, cy, col, row)
                cy += row_step_deg
                row += 1
            cx += col_step_deg
            col += 1

    # -----------------------------------------------------------------
    # Private helpers — rectangular grid
    # -----------------------------------------------------------------

    def _rect_centers(self, xmin, xmax, ymin, ymax, center_lat, area_km2):
        """Yield (cx, cy, col, row) for a rectangular grid."""
        # Square cells: side = sqrt(area)
        side_km = math.sqrt(area_km2)
        lon_scale = _km_per_deg_lon(center_lat)
        step_lon = side_km / lon_scale
        step_lat = side_km / KM_PER_DEG_LAT

        col, cx = 0, xmin - step_lon
        while cx <= xmax + step_lon:
            row, cy = 0, ymin - step_lat
            while cy <= ymax + step_lat:
                yield (cx + step_lon / 2, cy + step_lat / 2, col, row)
                cy += step_lat
                row += 1
            cx += step_lon
            col += 1

    def _rect_ring(self, cx, cy, center_lat, area_km2):
        """Return ring vertices for a square cell centred at (cx, cy)."""
        side_km = math.sqrt(area_km2)
        lon_scale = _km_per_deg_lon(center_lat)
        dx = side_km / lon_scale / 2.0
        dy = side_km / KM_PER_DEG_LAT / 2.0
        ring = [
            (cx - dx, cy - dy),
            (cx + dx, cy - dy),
            (cx + dx, cy + dy),
            (cx - dx, cy + dy),
            (cx - dx, cy - dy),
        ]
        return ring

    # -----------------------------------------------------------------
    # Private helpers — index file
    # -----------------------------------------------------------------

    def _write_index(self, cells, file_paths, index_path):
        # Detect grid type from cells
        grid_types = {c.get("grid_type", "hex") for c in cells}
        is_eft = "eft" in grid_types

        if is_eft:
            perf_note = (
                "EFT-based cells: each cell covers an ecologically homogeneous "
                "unit (similar NDVI phenology and productivity dynamics). "
                "The 90th-percentile Performance reference computed by GEE "
                "within each EFT is ecologically meaningful by construction — "
                "Approach 2 post-merge recomputation is typically NOT needed."
            )
        else:
            perf_note = (
                "REQUIRES ATTENTION. Performance uses the 90th percentile "
                "of NDVI computed across the ENTIRE submitted geometry. "
                "Splitting into geographic cells means each cell gets its own "
                "percentile reference → potential bias at boundaries. "
                "Use Merge Approach 2 in the merger plugin to recompute "
                "Performance after merge, OR switch to EFT-based cells."
            )

        index = {
            "total_cells": len(cells),
            "grid_type": list(grid_types)[0] if len(grid_types) == 1 else list(grid_types),
            "workflow": [
                "1. For each cell file listed below, open Trends.Earth in QGIS.",
                "2. Go to: SDG 15.3.1 > Sub-indicators (or SDG Report).",
                "3. In 'Set area', choose 'Select file' and load the cell GeoJSON.",
                "4. Configure time periods, land cover, SOC, population as needed.",
                "5. Submit the task to GEE and wait for completion.",
                "6. Download the result (UUID folder) to ~/trends_earth_data/datasets/.",
                "7. Repeat for all cells.",
                "8. Open the Trends.Earth Merger plugin and select all UUID folders.",
                "9. Choose the appropriate Merge Approach (see documentation).",
                "10. Run the merge to produce the unified national dataset.",
            ],
            "statistical_notes": {
                "productivity_trajectory": "Safe to merge — pixel-independent trend test.",
                "productivity_state": "Safe to merge — pixel-independent temporal comparison.",
                "land_cover": "Safe to merge — per-pixel classification.",
                "soil_organic_carbon": "Safe to merge — per-pixel values.",
                "lpd_jrc_fao": "Safe to merge — pre-computed GEE dataset.",
                "productivity_performance": perf_note,
            },
            "cells": [
                {k: v for k, v in c.items() if k not in ("geometry",)}
                | {"file": Path(fp).name}
                for c, fp in zip(cells, file_paths)
            ],
        }
        with open(index_path, "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
        return index_path


# ---------------------------------------------------------------------------
# Convenience functions for console use
# ---------------------------------------------------------------------------

def generate_grid_from_file(aoi_path, target_area_km2=10_000,
                            output_dir=None, grid_type="hex"):
    """
    Generate grid from a GeoJSON or Shapefile path and export cells.

    Parameters
    ----------
    aoi_path : str
        Path to GeoJSON (.geojson) or Shapefile (.shp).
    target_area_km2 : float
    output_dir : str, optional
        Defaults to aoi_path directory + '/grid_cells'.
    grid_type : str
        'hex' or 'rect'.

    Returns
    -------
    tuple (cells, file_paths, index_path)
    """
    ds = ogr.Open(str(aoi_path))
    if ds is None:
        raise FileNotFoundError(f"Cannot open: {aoi_path}")
    layer = ds.GetLayer(0)

    srs_wgs84 = osr.SpatialReference()
    srs_wgs84.ImportFromEPSG(4326)
    srs_wgs84.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

    union_geom = None
    for feat in layer:
        geom = feat.GetGeometryRef()
        src_srs = layer.GetSpatialRef()
        if src_srs and not src_srs.IsSame(srs_wgs84):
            transform = osr.CoordinateTransformation(src_srs, srs_wgs84)
            geom = geom.Clone()
            geom.Transform(transform)
        union_geom = geom if union_geom is None else union_geom.Union(geom)
    ds = None

    if union_geom is None:
        raise ValueError("No features found in AOI file")

    aoi_geojson = _geojson_from_ogr(union_geom)

    if output_dir is None:
        output_dir = os.path.join(os.path.dirname(aoi_path), "grid_cells")

    gen = GridGenerator()
    cells = gen.generate(aoi_geojson, target_area_km2, grid_type=grid_type)
    paths = gen.export(cells, output_dir)

    collection_path = os.path.join(output_dir, "grid_preview.geojson")
    gen.export_collection(cells, collection_path)

    index_path = os.path.join(output_dir, "grid_index.json")
    return cells, paths, index_path


def performance_bias_warning(target_area_km2):
    """
    Return a warning string about Performance bias for a given cell size.

    Use this in UIs to inform the user about statistical implications.
    """
    if target_area_km2 >= MIN_SAFE_AREA_KM2:
        return (
            f"✓ Cell size {target_area_km2:,.0f} km² is adequate for all "
            f"sub-indicators including Productivity Performance."
        )
    elif target_area_km2 >= MIN_VIABLE_AREA_KM2:
        return (
            f"⚠ Cell size {target_area_km2:,.0f} km² is below the recommended "
            f"{MIN_SAFE_AREA_KM2:,} km². Productivity Performance may have "
            f"minor bias. Use Merge Approach 2 (Recompute Performance) after merge."
        )
    else:
        return (
            f"✗ Cell size {target_area_km2:,.0f} km² is too small (minimum "
            f"{MIN_VIABLE_AREA_KM2:,} km²). Productivity Performance will be "
            f"unreliable. Increase cell size."
        )
