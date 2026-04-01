# -*- coding: utf-8 -*-
"""
Help tab HTML content for the Trends.Earth Regional Merger QGIS plugin.
Available languages: English (en), Spanish (es), French (fr), Russian (ru), Arabic (ar).
"""

# ---------------------------------------------------------------------------
# English
# ---------------------------------------------------------------------------
HELP_HTML_EN = """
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
      <td style="color:green">&#10003; Safe for all sub-indicators</td></tr>
  <tr><td>1,000 &ndash; 5,000 km²</td>
      <td style="color:orange">&#9888; Acceptable — minor Performance bias possible</td></tr>
  <tr><td>&lt; 500 km²</td>
      <td style="color:red">&#10007; Not recommended — Performance results unreliable</td></tr>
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
  <li>You must be <b>logged into Trends.Earth</b> in this QGIS session.</li>
  <li>The <code>requests</code> library must be available — it is bundled with the
      Trends.Earth (LDMP) plugin.</li>
  <li>Batch submission only applies to <b>sub-indicator tasks</b>.</li>
</ul>

<h4>Step-by-step workflow</h4>
<ol>
  <li><b>Submit one cell manually</b>: Open Trends.Earth → Calculate SDG 15.3.1 sub-indicators. Load <code>te_cell_001.geojson</code> as AOI. Configure all parameters and submit to GEE.</li>
  <li><b>Load the template job</b>: Click <i>"Auto-detect"</i> or <i>"Browse..."</i> to select the job file.</li>
  <li><b>Add cell files</b>: Click <i>"Add cells from grid folder..."</i> or use <i>"Load from grid_index.json"</i>.</li>
  <li><b>Configure submission settings</b>: Set task name prefix and delay between submissions.</li>
  <li><b>Submit</b>: Click <i>"Submit All Cells"</i>. Status shown per cell: &#9203; pending, &#10003; submitted, &#10007; failed.</li>
  <li><b>Monitor in Trends.Earth</b>: Jobs appear in the Running Jobs panel after the next poll (~60 s).</li>
</ol>

<h3>Troubleshooting</h3>
<ul>
  <li><b>"Band count mismatch"</b>: All regional tiles must have the same band count.</li>
  <li><b>"PERF bands not found"</b>: Approach 2 requires <code>Mean_annual_NDVI_integral</code> and <code>Productivity_performance_units</code> bands.</li>
  <li><b>Excel merge warnings</b>: Install openpyxl: <code>pip install openpyxl</code></li>
  <li><b>Cancel doesn't stop immediately</b>: Cancellation is checked between operations.</li>
  <li><b>"Not logged into Trends.Earth"</b>: Open Trends.Earth plugin → Settings → Login.</li>
  <li><b>Jobs do not appear in Trends.Earth panel</b>: Click the refresh button in the Running Jobs panel.</li>
</ul>
"""

# ---------------------------------------------------------------------------
# Spanish
# ---------------------------------------------------------------------------
HELP_HTML_ES = """
<h2>Trends.Earth Regional Merger &ndash; Ayuda</h2>

<h3>Descripción general</h3>
<p>
Al calcular los indicadores del ODS 15.3.1 (Neutralidad en la Degradación de la Tierra)
a través de <b>Trends.Earth</b>, Google Earth Engine puede fallar para países muy grandes
(p. ej. Canadá, Rusia, Brasil) porque el cálculo supera los límites de tiempo de GEE.
La solución habitual consiste en dividir el país en regiones más pequeñas y procesar
cada una por separado. Este complemento tiene dos finalidades:
</p>
<ol>
  <li><b>Preparar cuadrícula</b>: Generar una cuadrícula hexagonal o rectangular de
      celdas sobre el área de interés (AOI), exportando cada celda como archivo GeoJSON
      para cargarla en Trends.Earth una a una como área de interés para el envío de
      tareas a GEE.</li>
  <li><b>Fusionar</b>: Una vez que todas las tareas regionales de GEE hayan concluido,
      fusionar los resultados regionales en un conjunto de datos nacional unificado
      (rásteres + tablas Excel + metadatos JSON).</li>
</ol>
<p>
<em>Importante: este complemento prepara los datos <b>para</b> Trends.Earth y
post-procesa sus resultados. No reemplaza los algoritmos de GEE ni de Trends.Earth.</em>
</p>

<h3>Pestaña 0 &ndash; Preparar cuadrícula</h3>
<p>Use esta pestaña para subdividir su área de interés en celdas manejables antes de
enviar tareas a GEE a través de Trends.Earth.</p>

<p><b>Entradas:</b></p>
<ul>
  <li><b>Archivo AOI o capa QGIS</b>: Un GeoJSON o shapefile con el límite de su país.
      También puede seleccionar cualquier capa de polígonos cargada actualmente en QGIS.</li>
  <li><b>Área objetivo por celda</b>: Área deseada por celda en km². La etiqueta de
      advertencia de sesgo se actualiza en tiempo real al ajustar este valor.</li>
  <li><b>Tipo de cuadrícula</b>: Hexagonal (recomendado — más compacta, sin orientación
      preferencial) o rectangular (más simple, alineada con lat/lon).</li>
  <li><b>Cobertura mínima %</b>: Las celdas que cubren menos de este porcentaje de su
      área ideal son descartadas (celdas de borde a lo largo del límite del AOI).</li>
  <li><b>Carpeta de salida</b>: Dónde escribir los archivos GeoJSON individuales.</li>
</ul>

<p><b>Salidas:</b></p>
<ul>
  <li>Un archivo <code>te_cell_NNN.geojson</code> por celda &mdash; cargue cada uno
      directamente en Trends.Earth como AOI.</li>
  <li><code>grid_index.json</code> &mdash; resumen de todas las celdas con área,
      coordenadas del centro e instrucciones de flujo de trabajo.</li>
  <li><code>grid_preview.geojson</code> &mdash; todas las celdas como una única
      FeatureCollection para previsualizar en QGIS.</li>
</ul>

<h3>Nota estadística sobre el tamaño de celda</h3>
<p>
El Rendimiento de Productividad utiliza el <b>percentil 90 del NDVI</b> calculado
sobre <em>toda la geometría enviada</em>. Las celdas demasiado pequeñas producen una
distribución de referencia inestable, causando clasificaciones erróneas especialmente
en áreas ecológicamente homogéneas.
</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>Área de celda</th><th>Evaluación</th></tr>
  <tr><td>&ge; 5.000 km²</td>
      <td style="color:green">&#10003; Seguro para todos los sub-indicadores</td></tr>
  <tr><td>1.000 &ndash; 5.000 km²</td>
      <td style="color:orange">&#9888; Aceptable — posible sesgo menor en Rendimiento</td></tr>
  <tr><td>&lt; 500 km²</td>
      <td style="color:red">&#10007; No recomendado — resultados de Rendimiento poco fiables</td></tr>
</table>
<p>
Para Rusia (17,1 M km²) a 10.000 km²/celda → ~1.700 tareas GEE.<br/>
Para Canadá (9,9 M km²) a 10.000 km²/celda → ~990 tareas GEE.
</p>

<h3>Pestaña 1 &ndash; Fusión de sub-indicadores</h3>
<p>Use esta pestaña para fusionar conjuntos de datos de <b>sub-indicadores UNCCD</b>.
Estos son producidos por el paso <i>"Calcular sub-indicadores del ODS 15.3.1"</i>
en Trends.Earth.</p>

<p><b>Archivos de entrada esperados por región:</b></p>
<ul>
  <li><code>*_Int16.tif</code> &ndash; 19 bandas: trayectoria de productividad,
      rendimiento, estado, degradación y transiciones de cobertura del suelo, SOC,
      LPD, etc.</li>
  <li><code>*_Float32.tif</code> &ndash; 2 bandas: recuentos de población
      (año de inicio y año de fin).</li>
  <li><code>*.vrt</code> &ndash; Ráster virtual que combina ambos archivos TIF.</li>
  <li><code>*.json</code> &ndash; Metadatos del conjunto de datos (CRS, AOI, parámetros).</li>
</ul>

<h3>Selector de enfoque de agregación</h3>
<p>
Al fusionar sub-indicadores, debe elegir cómo manejar el sub-indicador de
<b>Rendimiento de Productividad</b>, que es sensible a cómo se definieron las regiones:
</p>

<p><b>Enfoque 1 &mdash; Mosaico tal cual</b> (rápido, más simple)</p>
<ul>
  <li>Crea un mosaico de todos los rásteres regionales directamente sin ningún
      recálculo.</li>
  <li><em>Cuándo usarlo</em>: Las regiones son <b>ecológicamente coherentes</b>
      (p. ej., cada una cubre un bioma o zona climática distinta) y la distribución
      de referencia de GEE dentro de cada región tiene sentido por sí misma.</li>
  <li><em>Implicación</em>: Los píxeles cerca de los límites de región pueden mostrar
      discontinuidades en la clase de Rendimiento si las distribuciones de referencia
      difieren entre regiones.</li>
  <li><em>Aceptable para</em>: Celdas grandes (&ge;5.000 km²) o cuando la inspección
      visual confirma que no hay artefactos en los límites.</li>
</ul>

<p><b>Enfoque 2 &mdash; Recalcular Rendimiento a nivel nacional</b> (recomendado)</p>
<ul>
  <li>Tras el mosaico, lee las bandas fusionadas
      <code>Mean_annual_NDVI_integral</code> y
      <code>Productivity_performance_units</code> del TIF fusionado.</li>
  <li>Recalcula el <b>percentil 90 nacional</b> por unidad de suelo/cobertura de
      suelo sobre toda la extensión fusionada — equivalente a lo que GEE habría
      calculado si el país completo se hubiera enviado como una sola tarea.</li>
  <li>Reescribe las bandas <code>PERF_RATIO</code> y <code>PERF_DEG</code> y,
      opcionalmente, el LPD de 5 clases (prod5).</li>
  <li><em>Cuándo usarlo</em>: Fusión de propósito general, especialmente para celdas
      pequeñas (&lt;5.000 km²) o cuando se necesitan resultados de Rendimiento
      coherentes a nivel nacional.</li>
  <li><em>Implicación</em>: Requiere que las bandas
      <code>Mean_annual_NDVI_integral</code> y
      <code>Productivity_performance_units</code> estén presentes. Añade tiempo de
      procesamiento proporcional al tamaño del ráster nacional.</li>
</ul>

<p><b>Enfoque 3 &mdash; Estadísticas de área ponderadas (siempre aplicado)</b></p>
<ul>
  <li>Para las tablas resumen de Excel y JSON, los totales de área se <b>suman</b>
      y los valores porcentuales se <b>recalculan</b> a partir de los totales sumados
      — no se promedian.</li>
  <li>Esta es siempre la operación correcta y se aplica independientemente del
      enfoque de ráster.</li>
  <li><em>Ejemplo</em>: Región A = 15.000 km² degradados / 100.000 km² = 15,0%.
      Región B = 18.000 km² degradados / 50.000 km² = 36,0%.
      Promedio simple = 25,5% (INCORRECTO). Ponderado por área = (15.000+18.000) / (100.000+50.000) × 100 = 22,0% (CORRECTO).</li>
</ul>

<h3>Pestaña 2 &ndash; Fusión del informe SDG 15.3.1</h3>
<p>Use esta pestaña para fusionar conjuntos de datos del <b>informe resumen final del
ODS 15.3.1</b>. Estos son producidos por el paso <i>"Generar informe del ODS 15.3.1"</i>
en Trends.Earth.</p>

<p><b>Archivos de entrada esperados por región:</b></p>
<ul>
  <li><code>*_baseline.tif</code>, <code>*_baseline_sdg.tif</code>,
      <code>*_report_1.tif</code>, <code>*_report_1_sdg.tif</code>,
      <code>*_reporting.tif</code> &ndash; Salidas ráster por período.</li>
  <li><code>*.xlsx</code> &ndash; Tablas resumen de Excel.</li>
  <li><code>*_summary.json</code> &ndash; Estadísticas de área por clase de degradación.</li>
  <li><code>*_band_key.json</code> &ndash; Descriptores de banda.</li>
</ul>

<p><b>Enfoque de agregación</b>: El mismo marco de tres enfoques que los sub-indicadores.
Para los informes del ODS, el Enfoque 2 raramente es necesario (la capa compuesta del
ODS ya es un producto resumido), por lo que el Enfoque 1 suele ser suficiente.</p>

<h3>Cómo utilizar</h3>
<ol>
  <li><b>Agregar conjuntos de datos:</b> Haga clic en <i>"Añadir carpeta..."</i> para
      buscar carpetas de conjuntos de datos regionales, o en <i>"Añadir desde datos de
      Trends.Earth..."</i> para seleccionar de los conjuntos de datos detectados
      automáticamente en <code>~/trends_earth_data/datasets/</code>.</li>
  <li><b>Seleccionar enfoque:</b> Elija el enfoque de agregación (1 = mosaico directo,
      2 = recalcular Rendimiento a nivel nacional, 3 = siempre aplicado a tablas).</li>
  <li><b>Seleccionar carpeta de salida:</b> Elija dónde se guardarán los archivos
      fusionados.</li>
  <li><b>Ejecutar fusión:</b> Haga clic en el botón de fusión. El progreso se muestra
      en el registro y en la barra de progreso.</li>
</ol>

<h3>Remuestreo y manejo de superposiciones</h3>
<ul>
  <li><b>Datos categóricos</b> (Int16: cobertura del suelo, clases de productividad,
      degradación): remuestreo por <b>vecino más cercano</b> para preservar los valores
      de clase.</li>
  <li><b>Datos continuos</b> (Float32: recuentos de población): remuestreo
      <b>bilineal</b> para interpolación suave.</li>
  <li><b>Regiones superpuestas:</b> Gana el <b>primer píxel válido</b> (primer valor
      distinto de NoData). En regiones correctamente divididas, las áreas superpuestas
      deberían tener valores idénticos de GEE.</li>
  <li><b>NoData:</b> -32768 para bandas Int16, NaN para bandas Float32.</li>
</ul>

<h3>Uso en consola (PyQGIS)</h3>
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

<h3>Múltiples períodos de reporte</h3>
<p>Todos los períodos de reporte (<code>report_2</code>, <code>report_3</code>, etc.)
son <b>descubiertos automáticamente</b> y fusionados. El panel de registro muestra
qué períodos fueron encontrados.</p>

<h3>Pestaña 3 &ndash; Envío por lotes</h3>
<p>
Use esta pestaña para enviar todos los N archivos GeoJSON de celdas a GEE como tareas
separadas de Trends.Earth <b>sin</b> tener que configurar cada una manualmente.
Trends.Earth no tiene modo por lotes nativo — esta pestaña automatiza el proceso
reutilizando la configuración de un único <b>trabajo plantilla</b> que usted envía
manualmente primero.
</p>

<h4>Requisitos</h4>
<ul>
  <li>Debe estar <b>conectado a Trends.Earth</b> en esta sesión de QGIS.</li>
  <li>La biblioteca <code>requests</code> debe estar disponible — está incluida con el
      complemento Trends.Earth (LDMP).</li>
  <li>El envío por lotes solo se aplica a <b>tareas de sub-indicadores</b>.</li>
</ul>

<h4>Flujo de trabajo paso a paso</h4>
<ol>
  <li><b>Enviar una celda manualmente</b>: Abra Trends.Earth → Calcular sub-indicadores
      del ODS 15.3.1. Cargue <code>te_cell_001.geojson</code> como AOI. Configure todos
      los parámetros y envíe a GEE.</li>
  <li><b>Cargar el trabajo plantilla</b>: Haga clic en <i>"Detección automática"</i> o
      <i>"Examinar..."</i> para seleccionar el archivo de trabajo.</li>
  <li><b>Agregar archivos de celdas</b>: Haga clic en <i>"Añadir celdas desde carpeta
      de cuadrícula..."</i> o use <i>"Cargar desde grid_index.json"</i>.</li>
  <li><b>Configurar ajustes de envío</b>: Establezca el prefijo del nombre de tarea y
      el retraso entre envíos.</li>
  <li><b>Enviar</b>: Haga clic en <i>"Enviar todas las celdas"</i>. Estado mostrado
      por celda: &#9203; pendiente, &#10003; enviado, &#10007; fallido.</li>
  <li><b>Monitorear en Trends.Earth</b>: Los trabajos aparecen en el panel de Trabajos
      en Ejecución tras el siguiente sondeo (~60 s).</li>
</ol>

<h3>Solución de problemas</h3>
<ul>
  <li><b>"Discrepancia en el número de bandas"</b>: Todos los mosaicos regionales
      deben tener el mismo número de bandas.</li>
  <li><b>"Bandas PERF no encontradas"</b>: El Enfoque 2 requiere las bandas
      <code>Mean_annual_NDVI_integral</code> y <code>Productivity_performance_units</code>.</li>
  <li><b>Advertencias de fusión de Excel</b>: Instale openpyxl:
      <code>pip install openpyxl</code></li>
  <li><b>Cancelar no detiene inmediatamente</b>: La cancelación se verifica entre
      operaciones.</li>
  <li><b>"No conectado a Trends.Earth"</b>: Abra el complemento Trends.Earth →
      Configuración → Iniciar sesión.</li>
  <li><b>Los trabajos no aparecen en el panel de Trends.Earth</b>: Haga clic en el
      botón de actualización en el panel de Trabajos en Ejecución.</li>
</ul>
"""

# ---------------------------------------------------------------------------
# French
# ---------------------------------------------------------------------------
HELP_HTML_FR = """
<h2>Trends.Earth Regional Merger &ndash; Aide</h2>

<h3>Vue d'ensemble</h3>
<p>
Lors du calcul des indicateurs de l'ODD 15.3.1 (Neutralité en matière de dégradation
des terres) via <b>Trends.Earth</b>, Google Earth Engine peut échouer pour les très
grands pays (p. ex. Canada, Russie, Brésil) car le calcul dépasse les limites de
délai d'attente de GEE. La solution habituelle consiste à diviser le pays en régions
plus petites et à traiter chacune séparément. Cette extension a deux objectifs :
</p>
<ol>
  <li><b>Préparer la grille</b> : Générer une grille hexagonale ou rectangulaire de
      cellules sur votre AOI, chaque cellule étant exportée comme fichier GeoJSON à
      charger dans Trends.Earth une par une comme zone d'intérêt pour la soumission
      de tâches GEE.</li>
  <li><b>Fusionner</b> : Une fois que toutes les tâches GEE régionales sont terminées,
      fusionner les résultats régionaux en un jeu de données national unifié (rasters
      + tableaux Excel + métadonnées JSON).</li>
</ol>
<p>
<em>Important : cette extension prépare les données <b>pour</b> Trends.Earth et
post-traite ses résultats. Elle ne remplace pas les algorithmes de GEE ni de
Trends.Earth.</em>
</p>

<h3>Onglet 0 &ndash; Préparer la grille</h3>
<p>Utilisez cet onglet pour subdiviser votre zone d'intérêt en cellules gérables
avant de soumettre des tâches à GEE via Trends.Earth.</p>

<p><b>Entrées :</b></p>
<ul>
  <li><b>Fichier AOI ou couche QGIS</b> : Un GeoJSON ou shapefile du contour de
      votre pays. Vous pouvez également sélectionner n'importe quelle couche de
      polygones actuellement chargée dans QGIS.</li>
  <li><b>Surface cible par cellule</b> : Surface souhaitée par cellule en km². Le
      libellé d'avertissement de biais se met à jour en temps réel lorsque vous
      ajustez cette valeur.</li>
  <li><b>Type de grille</b> : Hexagonale (recommandée — plus compacte, sans
      orientation préférentielle) ou rectangulaire (plus simple, alignée avec
      lat/lon).</li>
  <li><b>Couverture min. %</b> : Les cellules couvrant moins que ce pourcentage de
      leur surface idéale sont éliminées (cellules de bord le long du contour de
      l'AOI).</li>
  <li><b>Dossier de sortie</b> : Emplacement où écrire les fichiers GeoJSON
      individuels.</li>
</ul>

<p><b>Sorties :</b></p>
<ul>
  <li>Un fichier <code>te_cell_NNN.geojson</code> par cellule &mdash; chargez chacun
      directement dans Trends.Earth comme AOI.</li>
  <li><code>grid_index.json</code> &mdash; résumé de toutes les cellules avec surface,
      coordonnées du centre et instructions de flux de travail.</li>
  <li><code>grid_preview.geojson</code> &mdash; toutes les cellules comme une seule
      FeatureCollection pour la prévisualisation dans QGIS.</li>
</ul>

<h3>Note statistique sur la taille des cellules</h3>
<p>
La Performance de Productivité utilise le <b>90e percentile du NDVI</b> calculé sur
<em>toute la géométrie soumise</em>. Les cellules trop petites produisent une
distribution de référence instable, entraînant des erreurs de classification,
notamment dans les zones écologiquement homogènes.
</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>Surface de la cellule</th><th>Évaluation</th></tr>
  <tr><td>&ge; 5 000 km²</td>
      <td style="color:green">&#10003; Sûr pour tous les sous-indicateurs</td></tr>
  <tr><td>1 000 &ndash; 5 000 km²</td>
      <td style="color:orange">&#9888; Acceptable — biais mineur de Performance possible</td></tr>
  <tr><td>&lt; 500 km²</td>
      <td style="color:red">&#10007; Déconseillé — résultats de Performance non fiables</td></tr>
</table>
<p>
Pour la Russie (17,1 M km²) à 10 000 km²/cellule → ~1 700 tâches GEE.<br/>
Pour le Canada (9,9 M km²) à 10 000 km²/cellule → ~990 tâches GEE.
</p>

<h3>Onglet 1 &ndash; Fusion des sous-indicateurs</h3>
<p>Utilisez cet onglet pour fusionner les jeux de données des <b>sous-indicateurs
UNCCD</b>. Ils sont produits par l'étape <i>"Calculer les sous-indicateurs de l'ODD
15.3.1"</i> dans Trends.Earth.</p>

<p><b>Fichiers d'entrée attendus par région :</b></p>
<ul>
  <li><code>*_Int16.tif</code> &ndash; 19 bandes : trajectoire de productivité,
      performance, état, dégradation et transitions de couverture terrestre, SOC,
      LPD, etc.</li>
  <li><code>*_Float32.tif</code> &ndash; 2 bandes : comptages de population
      (année de début et année de fin).</li>
  <li><code>*.vrt</code> &ndash; Raster virtuel combinant les deux fichiers TIF.</li>
  <li><code>*.json</code> &ndash; Métadonnées du jeu de données (CRS, AOI, paramètres).</li>
</ul>

<h3>Sélecteur d'approche d'agrégation</h3>
<p>
Lors de la fusion des sous-indicateurs, vous devez choisir comment traiter le
sous-indicateur de <b>Performance de Productivité</b>, qui est sensible à la
définition des régions :
</p>

<p><b>Approche 1 &mdash; Mosaïque telle quelle</b> (rapide, la plus simple)</p>
<ul>
  <li>Crée un mosaïque de tous les rasters régionaux directement sans aucun
      recalcul.</li>
  <li><em>Quand l'utiliser</em> : Les régions sont <b>écologiquement cohérentes</b>
      (p. ex., chacune couvre un biome ou une zone climatique distincte) et la
      distribution de référence GEE au sein de chaque région est significative en
      elle-même.</li>
  <li><em>Implication</em> : Les pixels proches des limites de région peuvent
      présenter des discontinuités dans la classe de Performance si les distributions
      de référence diffèrent entre les régions.</li>
  <li><em>Acceptable pour</em> : Les grandes cellules (&ge;5 000 km²) ou lorsque
      l'inspection visuelle confirme l'absence d'artefacts aux limites.</li>
</ul>

<p><b>Approche 2 &mdash; Recalculer la Performance au niveau national</b> (recommandée)</p>
<ul>
  <li>Après la création de la mosaïque, lit les bandes fusionnées
      <code>Mean_annual_NDVI_integral</code> et
      <code>Productivity_performance_units</code> du TIF fusionné.</li>
  <li>Recalcule le <b>90e percentile national</b> par unité sol/couverture terrestre
      sur toute l'étendue fusionnée — équivalent à ce que GEE aurait calculé si le
      pays entier avait été soumis comme une seule tâche.</li>
  <li>Réécrit les bandes <code>PERF_RATIO</code> et <code>PERF_DEG</code> et
      éventuellement le LPD à 5 classes (prod5).</li>
  <li><em>Quand l'utiliser</em> : Fusion à usage général, notamment pour les petites
      cellules (&lt;5 000 km²) ou lorsque des résultats de Performance cohérents au
      niveau national sont nécessaires.</li>
  <li><em>Implication</em> : Nécessite la présence des bandes
      <code>Mean_annual_NDVI_integral</code> et
      <code>Productivity_performance_units</code>. Ajoute un temps de traitement
      proportionnel à la taille du raster national.</li>
</ul>

<p><b>Approche 3 &mdash; Statistiques de surface pondérées (toujours appliquée)</b></p>
<ul>
  <li>Pour les tableaux récapitulatifs Excel et JSON, les totaux de surface sont
      <b>additionnés</b> et les valeurs en pourcentage sont <b>recalculées</b> à
      partir des totaux additionnés — non moyennées.</li>
  <li>Il s'agit toujours de l'opération correcte, appliquée indépendamment de
      l'approche raster.</li>
  <li><em>Exemple</em> : Région A = 15 000 km² dégradés / 100 000 km² = 15,0%.
      Région B = 18 000 km² dégradés / 50 000 km² = 36,0%.
      Moyenne naïve = 25,5% (INCORRECT). Pondérée par surface = (15 000+18 000) / (100 000+50 000) × 100 = 22,0% (CORRECT).</li>
</ul>

<h3>Onglet 2 &ndash; Fusion du rapport SDG 15.3.1</h3>
<p>Utilisez cet onglet pour fusionner les jeux de données du <b>rapport récapitulatif
final ODD 15.3.1</b>. Ils sont produits par l'étape <i>"Générer le rapport ODD 15.3.1"</i>
dans Trends.Earth.</p>

<p><b>Fichiers d'entrée attendus par région :</b></p>
<ul>
  <li><code>*_baseline.tif</code>, <code>*_baseline_sdg.tif</code>,
      <code>*_report_1.tif</code>, <code>*_report_1_sdg.tif</code>,
      <code>*_reporting.tif</code> &ndash; Sorties raster par période.</li>
  <li><code>*.xlsx</code> &ndash; Tableaux récapitulatifs Excel.</li>
  <li><code>*_summary.json</code> &ndash; Statistiques de surface par classe de
      dégradation.</li>
  <li><code>*_band_key.json</code> &ndash; Descripteurs de bandes.</li>
</ul>

<p><b>Approche d'agrégation</b> : Même cadre à trois approches que pour les
sous-indicateurs. Pour les rapports ODD, l'Approche 2 est rarement nécessaire
(la couche composite ODD est déjà un produit récapitulatif), donc l'Approche 1
est généralement suffisante.</p>

<h3>Comment utiliser</h3>
<ol>
  <li><b>Ajouter des jeux de données :</b> Cliquez sur <i>"Ajouter un dossier..."</i>
      pour parcourir les dossiers de jeux de données régionaux, ou sur <i>"Ajouter
      depuis les données Trends.Earth..."</i> pour choisir parmi les jeux de données
      détectés automatiquement dans <code>~/trends_earth_data/datasets/</code>.</li>
  <li><b>Sélectionner l'approche :</b> Choisissez l'approche d'agrégation (1 = mosaïque
      directe, 2 = recalculer la Performance au niveau national, 3 = toujours appliquée
      aux tableaux).</li>
  <li><b>Sélectionner le dossier de sortie :</b> Choisissez l'emplacement où les
      fichiers fusionnés seront enregistrés.</li>
  <li><b>Lancer la fusion :</b> Cliquez sur le bouton de fusion. La progression est
      affichée dans le journal et la barre de progression.</li>
</ol>

<h3>Rééchantillonnage et gestion des chevauchements</h3>
<ul>
  <li><b>Données catégorielles</b> (Int16 : couverture terrestre, classes de
      productivité, dégradation) : rééchantillonnage par <b>plus proche voisin</b>
      pour préserver les valeurs de classe.</li>
  <li><b>Données continues</b> (Float32 : comptages de population) : rééchantillonnage
      <b>bilinéaire</b> pour une interpolation lisse.</li>
  <li><b>Régions qui se chevauchent :</b> Le <b>premier pixel valide</b> l'emporte
      (première valeur non-NoData). Dans les régions correctement découpées, les zones
      de chevauchement devraient avoir des valeurs identiques issues de GEE.</li>
  <li><b>NoData :</b> -32768 pour les bandes Int16, NaN pour les bandes Float32.</li>
</ul>

<h3>Utilisation en console (PyQGIS)</h3>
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

<h3>Périodes de rapport multiples</h3>
<p>Toutes les périodes de rapport (<code>report_2</code>, <code>report_3</code>, etc.)
sont <b>découvertes automatiquement</b> et fusionnées. Le panneau de journal affiche
les périodes trouvées.</p>

<h3>Onglet 3 &ndash; Soumission par lot</h3>
<p>
Utilisez cet onglet pour soumettre tous les N fichiers GeoJSON de cellules à GEE en
tant que tâches Trends.Earth séparées <b>sans</b> avoir à configurer chacune
manuellement. Trends.Earth n'a pas de mode par lot natif — cet onglet automatise
le processus en réutilisant la configuration d'un unique <b>travail modèle</b> que
vous soumettez manuellement au préalable.
</p>

<h4>Prérequis</h4>
<ul>
  <li>Vous devez être <b>connecté à Trends.Earth</b> dans cette session QGIS.</li>
  <li>La bibliothèque <code>requests</code> doit être disponible — elle est fournie
      avec l'extension Trends.Earth (LDMP).</li>
  <li>La soumission par lot ne s'applique qu'aux <b>tâches de sous-indicateurs</b>.</li>
</ul>

<h4>Flux de travail étape par étape</h4>
<ol>
  <li><b>Soumettre une cellule manuellement</b> : Ouvrez Trends.Earth → Calculer les
      sous-indicateurs ODD 15.3.1. Chargez <code>te_cell_001.geojson</code> comme AOI.
      Configurez tous les paramètres et soumettez à GEE.</li>
  <li><b>Charger le travail modèle</b> : Cliquez sur <i>"Détection automatique"</i>
      ou <i>"Parcourir..."</i> pour sélectionner le fichier de travail.</li>
  <li><b>Ajouter les fichiers de cellules</b> : Cliquez sur <i>"Ajouter des cellules
      depuis le dossier de grille..."</i> ou utilisez <i>"Charger depuis
      grid_index.json"</i>.</li>
  <li><b>Configurer les paramètres de soumission</b> : Définissez le préfixe du nom
      de tâche et le délai entre les soumissions.</li>
  <li><b>Soumettre</b> : Cliquez sur <i>"Soumettre toutes les cellules"</i>. Statut
      affiché par cellule : &#9203; en attente, &#10003; soumis, &#10007; échec.</li>
  <li><b>Surveiller dans Trends.Earth</b> : Les travaux apparaissent dans le panneau
      des Travaux en cours après la prochaine interrogation (~60 s).</li>
</ol>

<h3>Dépannage</h3>
<ul>
  <li><b>"Nombre de bandes non concordant"</b> : Toutes les tuiles régionales doivent
      avoir le même nombre de bandes.</li>
  <li><b>"Bandes PERF introuvables"</b> : L'Approche 2 requiert les bandes
      <code>Mean_annual_NDVI_integral</code> et
      <code>Productivity_performance_units</code>.</li>
  <li><b>Avertissements de fusion Excel</b> : Installez openpyxl :
      <code>pip install openpyxl</code></li>
  <li><b>L'annulation ne s'arrête pas immédiatement</b> : L'annulation est vérifiée
      entre les opérations.</li>
  <li><b>"Non connecté à Trends.Earth"</b> : Ouvrez l'extension Trends.Earth →
      Paramètres → Connexion.</li>
  <li><b>Les travaux n'apparaissent pas dans le panneau Trends.Earth</b> : Cliquez
      sur le bouton d'actualisation dans le panneau des Travaux en cours.</li>
</ul>
"""

# ---------------------------------------------------------------------------
# Russian
# ---------------------------------------------------------------------------
HELP_HTML_RU = """
<h2>Trends.Earth Regional Merger &ndash; Справка</h2>

<h3>Обзор</h3>
<p>
При вычислении показателей ЦУР 15.3.1 (Нейтральный баланс деградации земель) с
помощью <b>Trends.Earth</b> Google Earth Engine может завершиться ошибкой для
очень больших стран (например, Канада, Россия, Бразилия), поскольку вычисление
превышает временны́е ограничения GEE. Стандартным решением является разбиение
страны на меньшие регионы с последующей обработкой каждого из них по отдельности.
Данный плагин решает две задачи:
</p>
<ol>
  <li><b>Подготовить сетку</b>: Создать шестиугольную или прямоугольную сетку ячеек
      над вашей областью интереса (AOI), экспортируя каждую ячейку как файл GeoJSON
      для последовательной загрузки в Trends.Earth в качестве области интереса при
      отправке задач в GEE.</li>
  <li><b>Объединить</b>: После завершения всех региональных задач GEE объединить
      региональные результаты в единый национальный набор данных (растры + таблицы
      Excel + метаданные JSON).</li>
</ol>
<p>
<em>Важно: этот плагин подготавливает данные <b>для</b> Trends.Earth и выполняет
пост-обработку его результатов. Он не заменяет алгоритмы GEE или Trends.Earth.</em>
</p>

<h3>Вкладка 0 &ndash; Подготовить сетку</h3>
<p>Используйте эту вкладку для разбиения области интереса на управляемые ячейки
перед отправкой задач в GEE через Trends.Earth.</p>

<p><b>Входные данные:</b></p>
<ul>
  <li><b>Файл AOI или слой QGIS</b>: GeoJSON или шейп-файл с границей вашей страны.
      Также можно выбрать любой полигональный слой, загруженный в QGIS.</li>
  <li><b>Целевая площадь ячейки</b>: Желаемая площадь ячейки в км². Метка
      предупреждения о смещении обновляется в режиме реального времени при изменении
      этого значения.</li>
  <li><b>Тип сетки</b>: Шестиугольная (рекомендуется — более компактная, без
      предпочтительной ориентации) или прямоугольная (проще, выравнивается по
      широте/долготе).</li>
  <li><b>Мин. покрытие %</b>: Ячейки, покрывающие менее данного процента своей
      идеальной площади, отбрасываются (краевые ячейки вдоль границы AOI).</li>
  <li><b>Выходная папка</b>: Место сохранения отдельных файлов GeoJSON.</li>
</ul>

<p><b>Выходные данные:</b></p>
<ul>
  <li>Один файл <code>te_cell_NNN.geojson</code> на ячейку &mdash; загружайте
      каждый непосредственно в Trends.Earth в качестве AOI.</li>
  <li><code>grid_index.json</code> &mdash; сводка всех ячеек с площадью,
      координатами центра и инструкциями по рабочему процессу.</li>
  <li><code>grid_preview.geojson</code> &mdash; все ячейки в виде единой
      коллекции объектов (FeatureCollection) для предпросмотра в QGIS.</li>
</ul>

<h3>Статистическая заметка о размере ячейки</h3>
<p>
Производительность продуктивности использует <b>90-й процентиль NDVI</b>,
вычисленный по <em>всей переданной геометрии</em>. Слишком маленькие ячейки
дают нестабильное эталонное распределение, что приводит к ошибочной классификации,
особенно в экологически однородных районах.
</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>Площадь ячейки</th><th>Оценка</th></tr>
  <tr><td>&ge; 5 000 км²</td>
      <td style="color:green">&#10003; Безопасно для всех суб-индикаторов</td></tr>
  <tr><td>1 000 &ndash; 5 000 км²</td>
      <td style="color:orange">&#9888; Допустимо — возможно незначительное смещение Производительности</td></tr>
  <tr><td>&lt; 500 км²</td>
      <td style="color:red">&#10007; Не рекомендуется — результаты Производительности ненадёжны</td></tr>
</table>
<p>
Для России (17,1 млн км²) при 10 000 км²/ячейку → ~1 700 задач GEE.<br/>
Для Канады (9,9 млн км²) при 10 000 км²/ячейку → ~990 задач GEE.
</p>

<h3>Вкладка 1 &ndash; Объединение суб-индикаторов</h3>
<p>Используйте эту вкладку для объединения наборов данных <b>суб-индикаторов UNCCD</b>.
Они создаются на шаге <i>«Вычислить суб-индикаторы ЦУР 15.3.1»</i> в Trends.Earth.</p>

<p><b>Ожидаемые входные файлы на регион:</b></p>
<ul>
  <li><code>*_Int16.tif</code> &ndash; 19 полос: траектория продуктивности,
      производительность, состояние, деградация и переходы земного покрова, SOC,
      LPD и др.</li>
  <li><code>*_Float32.tif</code> &ndash; 2 полосы: численность населения
      (начальный и конечный год).</li>
  <li><code>*.vrt</code> &ndash; Виртуальный растр, объединяющий оба файла TIF.</li>
  <li><code>*.json</code> &ndash; Метаданные набора данных (CRS, AOI, параметры).</li>
</ul>

<h3>Выбор подхода агрегирования</h3>
<p>
При объединении суб-индикаторов необходимо выбрать способ обработки суб-индикатора
<b>Производительность продуктивности</b>, который чувствителен к тому, как были
определены регионы:
</p>

<p><b>Подход 1 &mdash; Мозаика как есть</b> (быстрый, самый простой)</p>
<ul>
  <li>Создаёт мозаику всех региональных растров напрямую без каких-либо
      пересчётов.</li>
  <li><em>Когда применять</em>: Регионы <b>экологически однородны</b> (например,
      каждый охватывает отдельный биом или климатическую зону), и эталонное
      распределение GEE в каждом регионе значимо само по себе.</li>
  <li><em>Следствие</em>: Пиксели вблизи границ регионов могут показывать разрывы
      в классе Производительности, если эталонные распределения различаются между
      регионами.</li>
  <li><em>Допустимо для</em>: Больших ячеек (&ge;5 000 км²) или при визуальном
      подтверждении отсутствия граничных артефактов.</li>
</ul>

<p><b>Подход 2 &mdash; Пересчёт Производительности на национальном уровне</b>
(рекомендуется)</p>
<ul>
  <li>После создания мозаики считывает объединённые полосы
      <code>Mean_annual_NDVI_integral</code> и
      <code>Productivity_performance_units</code> из объединённого TIF.</li>
  <li>Пересчитывает <b>национальный 90-й процентиль</b> по единицам почвы/земного
      покрова на всём объединённом охвате — эквивалентно тому, что GEE вычислил бы,
      если бы вся страна была передана как одна задача.</li>
  <li>Перезаписывает полосы <code>PERF_RATIO</code> и <code>PERF_DEG</code>, а также
      при необходимости 5-классовый LPD (prod5).</li>
  <li><em>Когда применять</em>: Универсальное объединение, особенно для малых ячеек
      (&lt;5 000 км²) или при необходимости получить последовательные на
      национальном уровне результаты Производительности.</li>
  <li><em>Следствие</em>: Требует наличия полос <code>Mean_annual_NDVI_integral</code>
      и <code>Productivity_performance_units</code>. Добавляет время обработки,
      пропорциональное размеру национального растра.</li>
</ul>

<p><b>Подход 3 &mdash; Взвешенные площадные статистики (применяется всегда)</b></p>
<ul>
  <li>Для сводных таблиц Excel и JSON итоги площадей <b>суммируются</b>, а
      процентные значения <b>пересчитываются</b> по суммарным итогам — не
      усредняются.</li>
  <li>Это всегда правильная операция, применяемая независимо от подхода к растру.</li>
  <li><em>Пример</em>: Регион A = 15 000 км² деградировано / 100 000 км² = 15,0%.
      Регион B = 18 000 км² деградировано / 50 000 км² = 36,0%.
      Простое среднее = 25,5% (НЕВЕРНО). Взвешенное по площади = (15 000+18 000) / (100 000+50 000) × 100 = 22,0% (ВЕРНО).</li>
</ul>

<h3>Вкладка 2 &ndash; Объединение отчёта SDG 15.3.1</h3>
<p>Используйте эту вкладку для объединения наборов данных <b>итогового сводного
отчёта ЦУР 15.3.1</b>. Они создаются на шаге <i>«Создать отчёт ЦУР 15.3.1»</i>
в Trends.Earth.</p>

<p><b>Ожидаемые входные файлы на регион:</b></p>
<ul>
  <li><code>*_baseline.tif</code>, <code>*_baseline_sdg.tif</code>,
      <code>*_report_1.tif</code>, <code>*_report_1_sdg.tif</code>,
      <code>*_reporting.tif</code> &ndash; Растровые результаты по периодам.</li>
  <li><code>*.xlsx</code> &ndash; Сводные таблицы Excel.</li>
  <li><code>*_summary.json</code> &ndash; Статистика площадей по классам деградации.</li>
  <li><code>*_band_key.json</code> &ndash; Дескрипторы полос.</li>
</ul>

<p><b>Подход агрегирования</b>: Та же трёхступенчатая схема, что и для
суб-индикаторов. Для отчётов ЦУР Подход 2 редко требуется (составной слой ЦУР
уже является сводным продуктом), поэтому Подход 1 обычно достаточен.</p>

<h3>Как использовать</h3>
<ol>
  <li><b>Добавить наборы данных:</b> Нажмите <i>«Добавить папку...»</i> для поиска
      папок с региональными наборами данных или <i>«Добавить из данных Trends.Earth...»</i>
      для выбора из автоматически обнаруженных наборов данных в
      <code>~/trends_earth_data/datasets/</code>.</li>
  <li><b>Выбрать подход:</b> Выберите подход агрегирования (1 = прямая мозаика,
      2 = пересчёт Производительности на национальном уровне, 3 = всегда применяется
      к таблицам).</li>
  <li><b>Выбрать выходную папку:</b> Укажите место сохранения объединённых файлов.</li>
  <li><b>Запустить объединение:</b> Нажмите кнопку объединения. Прогресс отображается
      в журнале и на панели прогресса.</li>
</ol>

<h3>Ресэмплинг и обработка перекрытий</h3>
<ul>
  <li><b>Категориальные данные</b> (Int16: земной покров, классы продуктивности,
      деградация): ресэмплинг методом <b>ближайшего соседа</b> для сохранения
      значений классов.</li>
  <li><b>Непрерывные данные</b> (Float32: численность населения): <b>билинейный</b>
      ресэмплинг для плавной интерполяции.</li>
  <li><b>Перекрывающиеся регионы:</b> Побеждает <b>первый действительный пиксель</b>
      (первое значение, не равное NoData). В правильно разбитых регионах
      перекрывающиеся области должны иметь идентичные значения из GEE.</li>
  <li><b>NoData:</b> -32768 для полос Int16, NaN для полос Float32.</li>
</ul>

<h3>Использование в консоли (PyQGIS)</h3>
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

<h3>Несколько отчётных периодов</h3>
<p>Все отчётные периоды (<code>report_2</code>, <code>report_3</code> и т. д.)
<b>обнаруживаются автоматически</b> и объединяются. На панели журнала отображаются
найденные периоды.</p>

<h3>Вкладка 3 &ndash; Пакетная отправка</h3>
<p>
Используйте эту вкладку для отправки всех N файлов GeoJSON ячеек в GEE в виде
отдельных задач Trends.Earth <b>без</b> необходимости настраивать каждую вручную.
Trends.Earth не имеет встроенного пакетного режима — эта вкладка автоматизирует
процесс, повторно используя конфигурацию единственного <b>шаблонного задания</b>,
которое вы отправляете вручную первым.
</p>

<h4>Требования</h4>
<ul>
  <li>Вы должны быть <b>авторизованы в Trends.Earth</b> в данной сессии QGIS.</li>
  <li>Библиотека <code>requests</code> должна быть доступна — она входит в состав
      плагина Trends.Earth (LDMP).</li>
  <li>Пакетная отправка применима только к <b>задачам суб-индикаторов</b>.</li>
</ul>

<h4>Пошаговый рабочий процесс</h4>
<ol>
  <li><b>Отправить одну ячейку вручную</b>: Откройте Trends.Earth → Вычислить
      суб-индикаторы ЦУР 15.3.1. Загрузите <code>te_cell_001.geojson</code> как AOI.
      Настройте все параметры и отправьте в GEE.</li>
  <li><b>Загрузить шаблонное задание</b>: Нажмите <i>«Авто-определение»</i> или
      <i>«Обзор...»</i> для выбора файла задания.</li>
  <li><b>Добавить файлы ячеек</b>: Нажмите <i>«Добавить ячейки из папки сетки...»</i>
      или используйте <i>«Загрузить из grid_index.json»</i>.</li>
  <li><b>Настроить параметры отправки</b>: Укажите префикс имени задачи и задержку
      между отправками.</li>
  <li><b>Отправить</b>: Нажмите <i>«Отправить все ячейки»</i>. Статус отображается
      для каждой ячейки: &#9203; ожидание, &#10003; отправлено, &#10007; ошибка.</li>
  <li><b>Мониторинг в Trends.Earth</b>: Задания появляются на панели выполняемых
      заданий после следующего опроса (~60 с).</li>
</ol>

<h3>Устранение неполадок</h3>
<ul>
  <li><b>«Несоответствие числа полос»</b>: Все региональные тайлы должны иметь
      одинаковое число полос.</li>
  <li><b>«Полосы PERF не найдены»</b>: Подход 2 требует наличия полос
      <code>Mean_annual_NDVI_integral</code> и <code>Productivity_performance_units</code>.</li>
  <li><b>Предупреждения при объединении Excel</b>: Установите openpyxl:
      <code>pip install openpyxl</code></li>
  <li><b>Отмена не происходит немедленно</b>: Проверка отмены выполняется между
      операциями.</li>
  <li><b>«Нет авторизации в Trends.Earth»</b>: Откройте плагин Trends.Earth →
      Настройки → Вход.</li>
  <li><b>Задания не появляются на панели Trends.Earth</b>: Нажмите кнопку обновления
      на панели выполняемых заданий.</li>
</ul>
"""

# ---------------------------------------------------------------------------
# Arabic  (dir="rtl" added to the outer h2 for correct bidirectional display)
# ---------------------------------------------------------------------------
HELP_HTML_AR = """
<h2 dir="rtl">Trends.Earth Regional Merger &ndash; المساعدة</h2>

<h3>نظرة عامة</h3>
<p>
عند حساب مؤشرات هدف التنمية المستدامة 15.3.1 (الحياد في تدهور الأراضي) من خلال
<b>Trends.Earth</b>، قد يفشل Google Earth Engine في الدول الكبيرة جدًا
(مثل كندا وروسيا والبرازيل) لأن الحساب يتجاوز حدود المهلة الزمنية لـ GEE.
الحل المعتاد هو تقسيم البلد إلى مناطق أصغر ومعالجة كل منها على حدة.
يخدم هذا المكوّن الإضافي غرضين:
</p>
<ol>
  <li><b>إعداد الشبكة</b>: توليد شبكة سداسية أو مستطيلة من الخلايا فوق منطقة
      الاهتمام (AOI)، وتصدير كل خلية كملف GeoJSON لتحميله في Trends.Earth
      واحدةً تلو الأخرى بوصفها منطقة اهتمام لإرسال مهام GEE.</li>
  <li><b>الدمج</b>: بعد اكتمال جميع مهام GEE الإقليمية، يتم دمج المخرجات
      الإقليمية في مجموعة بيانات وطنية موحدة (صور نقطية + جداول Excel +
      بيانات وصفية JSON).</li>
</ol>
<p>
<em>مهم: يُعدّ هذا المكوّن الإضافي البيانات <b>لـ</b> Trends.Earth ويعالج
مخرجاته معالجةً لاحقة. ولا يحل محل خوارزميات GEE أو Trends.Earth.</em>
</p>

<h3>علامة التبويب 0 &ndash; إعداد الشبكة</h3>
<p>استخدم علامة التبويب هذه لتقسيم منطقة الاهتمام إلى خلايا قابلة للإدارة
قبل إرسال المهام إلى GEE عبر Trends.Earth.</p>

<p><b>المدخلات:</b></p>
<ul>
  <li><b>ملف AOI أو طبقة QGIS</b>: ملف GeoJSON أو shapefile لحدود بلدك.
      يمكنك أيضًا تحديد أي طبقة متعددة الأضلاع محملة حاليًا في QGIS.</li>
  <li><b>مساحة الخلية المستهدفة</b>: المساحة المرغوبة لكل خلية بالكيلومتر المربع.
      يتحدث تسمية تحذير التحيز في الوقت الفعلي عند ضبط هذه القيمة.</li>
  <li><b>نوع الشبكة</b>: سداسية (موصى بها — أكثر إحكامًا، بلا اتجاه تفضيلي)
      أو مستطيلة (أبسط، تتوافق مع خطوط الطول والعرض).</li>
  <li><b>الحد الأدنى للتغطية %</b>: تُستبعد الخلايا التي تغطي أقل من هذه النسبة
      من مساحتها المثالية (خلايا الحواف على طول حدود AOI).</li>
  <li><b>مجلد الإخراج</b>: المكان الذي تُكتب فيه ملفات GeoJSON الفردية.</li>
</ul>

<p><b>المخرجات:</b></p>
<ul>
  <li>ملف <code>te_cell_NNN.geojson</code> واحد لكل خلية &mdash; قم بتحميل
      كل منها مباشرةً في Trends.Earth بوصفها AOI.</li>
  <li><code>grid_index.json</code> &mdash; ملخص لجميع الخلايا مع المساحة
      وإحداثيات المركز وتعليمات سير العمل.</li>
  <li><code>grid_preview.geojson</code> &mdash; جميع الخلايا كمجموعة ميزات
      (FeatureCollection) واحدة للمعاينة في QGIS.</li>
</ul>

<h3>ملاحظة إحصائية حول حجم الخلية</h3>
<p>
تستخدم أداء الإنتاجية <b>النسبة المئوية التسعينية لـ NDVI</b> المحسوبة عبر
<em>الهندسة المُرسَلة بأكملها</em>. تُنتج الخلايا الصغيرة جدًا توزيعًا مرجعيًا
غير مستقر، مما يؤدي إلى تصنيف خاطئ لا سيما في المناطق المتجانسة بيئيًا.
</p>
<table border="1" cellpadding="4" cellspacing="0">
  <tr><th>مساحة الخلية</th><th>التقييم</th></tr>
  <tr><td>&ge; 5,000 كم²</td>
      <td style="color:green">&#10003; آمن لجميع المؤشرات الفرعية</td></tr>
  <tr><td>1,000 &ndash; 5,000 كم²</td>
      <td style="color:orange">&#9888; مقبول — تحيز طفيف محتمل في الأداء</td></tr>
  <tr><td>&lt; 500 كم²</td>
      <td style="color:red">&#10007; غير موصى به — نتائج الأداء غير موثوقة</td></tr>
</table>
<p>
بالنسبة لروسيا (17.1 مليون كم²) بمعدل 10,000 كم²/خلية → ~1,700 مهمة GEE.<br/>
بالنسبة لكندا (9.9 مليون كم²) بمعدل 10,000 كم²/خلية → ~990 مهمة GEE.
</p>

<h3>علامة التبويب 1 &ndash; دمج المؤشرات الفرعية</h3>
<p>استخدم علامة التبويب هذه لدمج مجموعات بيانات <b>المؤشرات الفرعية UNCCD</b>.
يتم إنتاجها من خطوة <i>"حساب المؤشرات الفرعية لـ SDG 15.3.1"</i> في Trends.Earth.</p>

<p><b>ملفات الإدخال المتوقعة لكل منطقة:</b></p>
<ul>
  <li><code>*_Int16.tif</code> &ndash; 19 نطاقًا: مسار الإنتاجية والأداء والحالة،
      تدهور وانتقالات الغطاء الأرضي، SOC، LPD، إلخ.</li>
  <li><code>*_Float32.tif</code> &ndash; نطاقان: أعداد السكان
      (سنة البداية وسنة النهاية).</li>
  <li><code>*.vrt</code> &ndash; صورة نقطية افتراضية تجمع كلا ملفي TIF.</li>
  <li><code>*.json</code> &ndash; البيانات الوصفية لمجموعة البيانات (CRS، AOI،
      المعاملات).</li>
</ul>

<h3>محدد أسلوب التجميع</h3>
<p>
عند دمج المؤشرات الفرعية، يجب اختيار كيفية التعامل مع مؤشر
<b>أداء الإنتاجية</b> الفرعي، الذي يتحسس من كيفية تعريف المناطق:
</p>

<p><b>الأسلوب 1 &mdash; الفسيفساء كما هي</b> (سريع، الأبسط)</p>
<ul>
  <li>يُنشئ فسيفساء لجميع الصور النقطية الإقليمية مباشرةً دون أي إعادة حساب.</li>
  <li><em>متى يُستخدم</em>: المناطق <b>متجانسة بيئيًا</b> (مثل كل منطقة تغطي
      نطاقًا حيويًا أو منطقة مناخية مميزة)، والتوزيع المرجعي لـ GEE داخل كل
      منطقة له معنى قائم بذاته.</li>
  <li><em>الأثر</em>: قد تُظهر البكسلات القريبة من حدود المناطق انقطاعات في
      فئة الأداء إذا اختلفت التوزيعات المرجعية بين المناطق.</li>
  <li><em>مقبول لـ</em>: الخلايا الكبيرة (&ge;5,000 كم²) أو عند تأكيد الفحص
      البصري لعدم وجود تشوهات حدودية.</li>
</ul>

<p><b>الأسلوب 2 &mdash; إعادة حساب الأداء على المستوى الوطني</b> (موصى به)</p>
<ul>
  <li>بعد إنشاء الفسيفساء، يقرأ النطاقين المدمجين
      <code>Mean_annual_NDVI_integral</code> و
      <code>Productivity_performance_units</code> من ملف TIF المدمج.</li>
  <li>يعيد حساب <b>النسبة المئوية التسعينية الوطنية</b> لكل وحدة تربة/غطاء
      أرضي عبر الامتداد المدمج الكامل — مكافئ لما كان سيحسبه GEE لو أُرسل
      البلد بأكمله كمهمة واحدة.</li>
  <li>يُعيد كتابة نطاقي <code>PERF_RATIO</code> و<code>PERF_DEG</code>
      واختياريًا LPD ذي الـ 5 فئات (prod5).</li>
  <li><em>متى يُستخدم</em>: الدمج متعدد الأغراض، لا سيما للخلايا الصغيرة
      (&lt;5,000 كم²) أو عند الحاجة إلى نتائج أداء متسقة على المستوى الوطني.</li>
  <li><em>الأثر</em>: يتطلب وجود نطاقي <code>Mean_annual_NDVI_integral</code>
      و<code>Productivity_performance_units</code>. يُضيف وقت معالجة يتناسب مع
      حجم الصورة النقطية الوطنية.</li>
</ul>

<p><b>الأسلوب 3 &mdash; إحصاءات المساحة الموزونة (يُطبَّق دائمًا)</b></p>
<ul>
  <li>بالنسبة لجداول الملخص في Excel وJSON، تُجمَع إجماليات المساحة
      <b>بالجمع</b> وتُعاد حساب القيم المئوية من الإجماليات المجمعة —
      لا بالمتوسط.</li>
  <li>هذه دائمًا العملية الصحيحة وتُطبَّق بصرف النظر عن أسلوب الصورة النقطية.</li>
  <li><em>مثال</em>: المنطقة أ = 15,000 كم² متدهورة / 100,000 كم² = 15.0%.
      المنطقة ب = 18,000 كم² متدهورة / 50,000 كم² = 36.0%.
      المتوسط البسيط = 25.5% (خطأ). الموزون بالمساحة = (15,000+18,000) / (100,000+50,000) × 100 = 22.0% (صحيح).</li>
</ul>

<h3>علامة التبويب 2 &ndash; دمج تقرير SDG 15.3.1</h3>
<p>استخدم علامة التبويب هذه لدمج مجموعات بيانات <b>تقرير الملخص النهائي لـ
SDG 15.3.1</b>. يتم إنتاجها من خطوة <i>"إنشاء تقرير SDG 15.3.1"</i> في
Trends.Earth.</p>

<p><b>ملفات الإدخال المتوقعة لكل منطقة:</b></p>
<ul>
  <li><code>*_baseline.tif</code>، <code>*_baseline_sdg.tif</code>،
      <code>*_report_1.tif</code>، <code>*_report_1_sdg.tif</code>،
      <code>*_reporting.tif</code> &ndash; مخرجات صور نقطية لكل فترة.</li>
  <li><code>*.xlsx</code> &ndash; جداول الملخص في Excel.</li>
  <li><code>*_summary.json</code> &ndash; إحصاءات المساحة حسب فئة التدهور.</li>
  <li><code>*_band_key.json</code> &ndash; واصفات النطاقات.</li>
</ul>

<p><b>أسلوب التجميع</b>: نفس الإطار الثلاثي المستخدم للمؤشرات الفرعية.
بالنسبة لتقارير SDG، نادرًا ما يكون الأسلوب 2 ضروريًا (الطبقة المركّبة لـ
SDG منتج ملخص بالفعل)، لذا يكفي الأسلوب 1 في الغالب.</p>

<h3>كيفية الاستخدام</h3>
<ol>
  <li><b>إضافة مجموعات البيانات:</b> انقر على <i>"إضافة مجلد..."</i> للبحث عن
      مجلدات مجموعات البيانات الإقليمية، أو <i>"إضافة من بيانات Trends.Earth..."</i>
      للاختيار من مجموعات البيانات المكتشفة تلقائيًا في
      <code>~/trends_earth_data/datasets/</code>.</li>
  <li><b>تحديد الأسلوب:</b> اختر أسلوب التجميع (1 = فسيفساء مباشرة، 2 = إعادة
      حساب الأداء وطنيًا، 3 = يُطبَّق دائمًا على الجداول).</li>
  <li><b>تحديد مجلد الإخراج:</b> اختر مكان حفظ الملفات المدمجة.</li>
  <li><b>تشغيل الدمج:</b> انقر على زر الدمج. يظهر التقدم في السجل وشريط
      التقدم.</li>
</ol>

<h3>إعادة أخذ العينات والتعامل مع التداخلات</h3>
<ul>
  <li><b>البيانات الفئوية</b> (Int16: الغطاء الأرضي، فئات الإنتاجية، التدهور):
      إعادة أخذ العينات بـ <b>أقرب جار</b> للحفاظ على قيم الفئات.</li>
  <li><b>البيانات المستمرة</b> (Float32: أعداد السكان): إعادة أخذ العينات
      <b>ثنائية الخطية</b> للاستيفاء السلس.</li>
  <li><b>المناطق المتداخلة:</b> يفوز <b>أول بكسل صالح</b> (أول قيمة غير NoData).
      في المناطق المقسّمة بشكل صحيح، يجب أن تحمل المناطق المتداخلة قيمًا
      متطابقة من GEE.</li>
  <li><b>NoData:</b> -32768 لنطاقات Int16، و NaN لنطاقات Float32.</li>
</ul>

<h3>الاستخدام في وحدة التحكم (PyQGIS)</h3>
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

<h3>فترات إعداد التقارير المتعددة</h3>
<p>جميع فترات إعداد التقارير (<code>report_2</code>، <code>report_3</code>، إلخ)
يتم <b>اكتشافها تلقائيًا</b> ودمجها. تُظهر لوحة السجل الفترات التي تم العثور
عليها.</p>

<h3>علامة التبويب 3 &ndash; الإرسال الجماعي</h3>
<p>
استخدم علامة التبويب هذه لإرسال جميع ملفات GeoJSON الخاصة بـ N خلية إلى GEE
كمهام Trends.Earth منفصلة <b>دون</b> الحاجة إلى تهيئة كل منها يدويًا.
لا يمتلك Trends.Earth وضع دُفعات أصليًا — تُؤتمت علامة التبويب هذه العملية
بإعادة استخدام التهيئة من <b>مهمة نموذجية</b> واحدة ترسلها يدويًا أولًا.
</p>

<h4>المتطلبات</h4>
<ul>
  <li>يجب أن تكون <b>مسجلًا الدخول في Trends.Earth</b> في جلسة QGIS هذه.</li>
  <li>يجب توفر مكتبة <code>requests</code> — وهي مضمّنة مع مكوّن
      Trends.Earth (LDMP) الإضافي.</li>
  <li>يسري الإرسال الجماعي فقط على <b>مهام المؤشرات الفرعية</b>.</li>
</ul>

<h4>سير العمل خطوة بخطوة</h4>
<ol>
  <li><b>إرسال خلية واحدة يدويًا</b>: افتح Trends.Earth ← حساب المؤشرات
      الفرعية لـ SDG 15.3.1. حمِّل <code>te_cell_001.geojson</code> بوصفها AOI.
      هيِّئ جميع المعاملات وأرسلها إلى GEE.</li>
  <li><b>تحميل المهمة النموذجية</b>: انقر على <i>"الاكتشاف التلقائي"</i> أو
      <i>"تصفح..."</i> لتحديد ملف المهمة.</li>
  <li><b>إضافة ملفات الخلايا</b>: انقر على <i>"إضافة خلايا من مجلد الشبكة..."</i>
      أو استخدم <i>"تحميل من grid_index.json"</i>.</li>
  <li><b>تهيئة إعدادات الإرسال</b>: حدد بادئة اسم المهمة والتأخير بين
      الإرسالات.</li>
  <li><b>إرسال</b>: انقر على <i>"إرسال جميع الخلايا"</i>. الحالة المعروضة لكل
      خلية: &#9203; قيد الانتظار، &#10003; مُرسَل، &#10007; فشل.</li>
  <li><b>المراقبة في Trends.Earth</b>: تظهر المهام في لوحة المهام الجارية بعد
      الاستطلاع التالي (~60 ث).</li>
</ol>

<h3>استكشاف الأخطاء وإصلاحها</h3>
<ul>
  <li><b>"عدم تطابق عدد النطاقات"</b>: يجب أن تحمل جميع البلاطات الإقليمية
      العدد ذاته من النطاقات.</li>
  <li><b>"لم يتم العثور على نطاقات PERF"</b>: يتطلب الأسلوب 2 نطاقي
      <code>Mean_annual_NDVI_integral</code> و<code>Productivity_performance_units</code>.</li>
  <li><b>تحذيرات دمج Excel</b>: ثبّت openpyxl:
      <code>pip install openpyxl</code></li>
  <li><b>الإلغاء لا يتوقف فورًا</b>: يتم فحص الإلغاء بين العمليات.</li>
  <li><b>"لم يتم تسجيل الدخول إلى Trends.Earth"</b>: افتح مكوّن Trends.Earth
      الإضافي ← الإعدادات ← تسجيل الدخول.</li>
  <li><b>المهام لا تظهر في لوحة Trends.Earth</b>: انقر على زر التحديث في
      لوحة المهام الجارية.</li>
</ul>
"""

# ---------------------------------------------------------------------------
# Dispatch function
# ---------------------------------------------------------------------------
_HELP_MAP = {
    "en": HELP_HTML_EN,
    "es": HELP_HTML_ES,
    "fr": HELP_HTML_FR,
    "ru": HELP_HTML_RU,
    "ar": HELP_HTML_AR,
}


def get_help_html(locale: str) -> str:
    """Return the Help-tab HTML for the given 2-letter locale code.

    Supported codes: 'en', 'es', 'fr', 'ru', 'ar'.
    Any unrecognised locale falls back to English.

    Args:
        locale: A 2-letter ISO 639-1 language code (case-insensitive).
                Compound locales such as 'fr_CH' or 'es-419' are handled
                by taking the first two characters.

    Returns:
        An HTML string suitable for display in a QTextBrowser widget.
    """
    key = str(locale).lower()[:2]
    return _HELP_MAP.get(key, HELP_HTML_EN)
