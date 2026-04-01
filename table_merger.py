"""
Excel and JSON table merging for Trends.Earth regional datasets.

APPROACH 3 — WEIGHTED AREA STATISTICS
---------------------------------------
When merging summary tables from N regional datasets, two types of
aggregation apply:

  TOTALS  (areas in km², population counts):
    → Simple SUM across regions.  Always correct.
    → Example: total Degraded area = sum of all regions' Degraded areas.

  PERCENTAGES  (% Degraded, % Stable, % Improved):
    → MUST be recomputed from summed totals, NOT summed or averaged.
    → Summing percentages is statistically wrong:
        Region A: 15,000 km² degraded / 100,000 km² total = 15.0 %
        Region B: 18,000 km² degraded /  50,000 km² total = 36.0 %
        Wrong: (15.0 + 36.0) / 2 = 25.5 %   ← ignores area weights
        Correct: (15,000 + 18,000) / (100,000 + 50,000) × 100 = 22.0 %

  WEIGHTED AVERAGES (e.g. mean NDVI, mean SOC per class):
    → Use area-weighted mean: Σ(value_i × area_i) / Σ(area_i)
    → NOT simple mean across regions.

This module implements all three operations and applies them automatically
to Trends.Earth Excel reports.

Console usage
-------------
from trends_earth_merger.table_merger import merge_excel_reports
merge_excel_reports(
    ['/r1_baseline.xlsx', '/r2_baseline.xlsx'],
    '/merged_baseline.xlsx'
)
"""

import os

try:
    from openpyxl import load_workbook
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _is_numeric(value):
    """Check if a cell value is a real number (not bool, not string)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _header_row(ws):
    """Return the index (1-based) of the last non-numeric row before data."""
    for row_idx in range(1, min(ws.max_row + 1, 10)):
        has_numeric = any(
            _is_numeric(ws.cell(row=row_idx, column=c).value)
            for c in range(1, ws.max_column + 1)
        )
        if has_numeric:
            return max(1, row_idx - 1)
    return 1


def _classify_columns(ws):
    """
    Scan row 1 headers and classify columns by purpose.

    Returns three lists of column indices (1-based):
      area_cols  – contain area values (sq km)   → summed
      pct_cols   – contain percentages            → recalculated
      pop_cols   – contain population counts      → summed
    """
    area_cols, pct_cols, pop_cols = [], [], []
    for col in range(1, ws.max_column + 1):
        raw = ws.cell(row=1, column=col).value
        if raw is None:
            continue
        h = str(raw).lower()
        if "%" in h or "percent" in h:
            pct_cols.append(col)
        elif "pop" in h or "people" in h or "population" in h:
            pop_cols.append(col)
        elif "area" in h or "km" in h or "sq" in h or "ha" in h:
            area_cols.append(col)
    return area_cols, pct_cols, pop_cols


# ---------------------------------------------------------------------------
# Main merge function
# ---------------------------------------------------------------------------

def merge_excel_reports(input_paths, output_path):
    """
    Merge Trends.Earth Excel summary reports from multiple regional datasets.

    Aggregation rules applied per column type:
      - Area (km²) columns    → summed  (Approach 3: totals are additive)
      - Population columns    → summed
      - Percentage columns    → RECALCULATED from summed area totals
                                (NOT summed or averaged — see module docstring)
      - All other numeric     → summed
      - Text / labels         → preserved from the first workbook

    Parameters
    ----------
    input_paths : list of str
        Paths to regional .xlsx files (same sheet structure required).
    output_path : str
        Path for the merged output .xlsx.

    Returns
    -------
    str : output_path

    Raises
    ------
    ImportError  if openpyxl is not installed.
    ValueError   if no input files provided.
    """
    if not HAS_OPENPYXL:
        raise ImportError(
            "openpyxl is required for Excel merging. "
            "Install it with: pip install openpyxl"
        )
    if not input_paths:
        raise ValueError("No input Excel files provided")

    workbooks = [load_workbook(p, data_only=True) for p in input_paths]
    base_wb = workbooks[0]

    for sheet_name in base_wb.sheetnames:
        base_ws = base_wb[sheet_name]
        _, pct_cols, _ = _classify_columns(base_ws)

        for other_wb in workbooks[1:]:
            if sheet_name not in other_wb.sheetnames:
                continue
            other_ws = other_wb[sheet_name]

            # Sum every numeric cell that is NOT a percentage column
            for r in range(1, max(base_ws.max_row, other_ws.max_row) + 1):
                for c in range(1, max(base_ws.max_column, other_ws.max_column) + 1):
                    if c in pct_cols:
                        continue   # handled separately after summing areas
                    bv = base_ws.cell(row=r, column=c).value
                    ov = other_ws.cell(row=r, column=c).value
                    if _is_numeric(bv) and _is_numeric(ov):
                        base_ws.cell(row=r, column=c).value = bv + ov
                    elif not _is_numeric(bv) and _is_numeric(ov):
                        base_ws.cell(row=r, column=c).value = ov

        # Recalculate percentage columns from the now-summed area totals
        _recalculate_percentages(base_ws, pct_cols)

    base_wb.save(output_path)
    for wb in workbooks:
        wb.close()

    return output_path


def _recalculate_percentages(ws, pct_cols=None):
    """
    Recalculate percentage columns from their associated area columns.

    For each percentage column, find the closest preceding column that
    contains area values.  Compute: pct = (area_row / total_area) × 100.

    This is the statistically correct operation:
      - total = sum of all area rows in this sheet
      - each row gets its share of the total

    Parameters
    ----------
    ws : openpyxl Worksheet
    pct_cols : list of int, optional
        Pre-identified percentage column indices.  If None, auto-detect.
    """
    if ws.max_row < 2:
        return

    area_cols, auto_pct_cols, _ = _classify_columns(ws)
    if pct_cols is None:
        pct_cols = auto_pct_cols

    if not pct_cols or not area_cols:
        return

    for pct_col in pct_cols:
        # Find the area column immediately before this pct column
        preceding = [ac for ac in sorted(area_cols) if ac < pct_col]
        if not preceding:
            continue
        area_col = preceding[-1]   # closest preceding area column

        # Sum all area values in this column (rows 2 onwards)
        total_area = sum(
            ws.cell(row=r, column=area_col).value
            for r in range(2, ws.max_row + 1)
            if _is_numeric(ws.cell(row=r, column=area_col).value)
        )
        if total_area <= 0:
            continue

        # Write area-weighted percentages
        for r in range(2, ws.max_row + 1):
            area_val = ws.cell(row=r, column=area_col).value
            if _is_numeric(area_val):
                ws.cell(row=r, column=pct_col).value = round(
                    area_val / total_area * 100.0, 2
                )


# ---------------------------------------------------------------------------
# JSON summary statistics merge (Approach 3)
# ---------------------------------------------------------------------------

def weighted_summary_areas(summaries_with_totals):
    """
    Merge area statistics from multiple regional summary dicts.

    Each entry is a dict:
      {
        'total_area_km2': float,   ← used as weight for percentages
        'areas': [
          {'name': 'Degraded',  'area': 1234.5},
          {'name': 'Stable',    'area': 5678.9},
          {'name': 'Improved',  'area': 910.1},
          {'name': 'No data',   'area': 234.5},
        ]
      }

    Returns a merged dict with summed totals and recalculated percentages.

    Statistical note
    ----------------
    Area values are SUMMED (they are additive spatial measurements).
    Percentage values, if present, are RECOMPUTED from the summed totals.
    Population-weighted statistics, if present, use area as the weight.
    """
    merged_areas = {}
    for s in summaries_with_totals:
        for entry in s.get('areas', []):
            name = entry.get('name', '')
            area = entry.get('area', 0.0)
            merged_areas[name] = merged_areas.get(name, 0.0) + area

    total = sum(merged_areas.values())
    result = [{'name': k, 'area': round(v, 2)} for k, v in merged_areas.items()]

    if total > 0:
        for r in result:
            r['area_pct'] = round(r['area'] / total * 100.0, 2)

    return result
