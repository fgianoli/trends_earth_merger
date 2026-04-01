# Nota: traducción automática — para el original consulte README.md

# Trends.Earth Regional Merger

**Plugin de QGIS — v1.2.0**

Un plugin de QGIS para dividir las cargas de trabajo de Trends.Earth de países
de gran extensión en tareas manejables de Google Earth Engine y combinar los
resultados regionales en un único conjunto de datos nacional estadísticamente
correcto.

---

## Por Qué Existe Este Plugin

[Trends.Earth](https://trends.earth) calcula los indicadores del ODS 15.3.1
(Neutralidad de la Degradación de la Tierra) mediante Google Earth Engine (GEE).
Para países de gran extensión (Rusia, Canadá, Brasil, China, …) una sola tarea
de GEE supera los límites de tiempo de la plataforma y falla.

La solución habitual consiste en **dividir el país en regiones más pequeñas** y
ejecutar cada una como una tarea independiente de GEE. Este plugin gestiona
ambos extremos del flujo de trabajo:

1. **Preparar cuadrícula** — divide el límite del país en celdas hexagonales o
   rectangulares y exporta cada celda como un archivo GeoJSON listo para cargar
   en Trends.Earth como AOI.
2. **Combinar** — una vez completadas todas las tareas de GEE y descargados los
   resultados, combina los resultados regionales en un único conjunto de datos
   nacional.

> **Importante**: este plugin funciona *junto con* Trends.Earth y GEE, no en su
> lugar. Todo el cálculo real de indicadores sigue ocurriendo en GEE a través de
> Trends.Earth.

---

## Instalación

1. Copie la carpeta `trends_earth_merger/` en el directorio de plugins de QGIS:
   ```
   Windows : %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\
   Linux   : ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
   macOS   : ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/
   ```
2. En QGIS, vaya a **Plugins → Administrar e Instalar Plugins**, localice
   *Trends.Earth Regional Merger* y actívelo.
3. El plugin aparece en **Plugins → Trends.Earth Merger → Open Merger**.

**Dependencias** (incluidas con QGIS / OSGeo4W):
- GDAL (mosaico ráster) — siempre disponible en QGIS
- `openpyxl` (combinación de Excel) — instale si falta: `pip install openpyxl`
- NumPy (recálculo del Enfoque 2) — disponible en OSGeo4W

---

## Flujo de Trabajo Completo

### Paso 1 — Preparar Cuadrícula

1. Cargue el límite de su país en QGIS (cualquier capa poligonal, un GeoJSON o
   shapefile).
2. Abra el plugin y vaya a la pestaña **Prepare Grid**.
3. Seleccione el AOI (ruta de archivo o capa activa de QGIS).
4. Establezca el **área objetivo de celda** (km²). Consulte la
   [guía de tamaño de celda](#guía-de-tamaño-de-celda) más abajo.
5. Elija una cuadrícula **Hexagonal** (recomendada) o **Rectangular**.
6. Establezca la carpeta de salida y haga clic en **Generate Grid**.
7. Haga clic en **Preview in QGIS** para visualizar la cuadrícula en el mapa.

Archivos generados en la carpeta de salida:

| Archivo | Descripción |
|---------|-------------|
| `te_cell_001.geojson` … `te_cell_NNN.geojson` | Un archivo por celda — cargue cada uno como AOI en Trends.Earth |
| `grid_index.json` | Resumen de todas las celdas (área, centro, cobertura, notas de flujo de trabajo) |
| `grid_preview.geojson` | Todas las celdas como un único FeatureCollection para previsualización en QGIS |

### Paso 2 — Enviar una Tarea Plantilla

Antes de enviar en lote, envíe **una celda manualmente** para crear un archivo
de tarea plantilla:

1. Abra Trends.Earth en QGIS.
2. Vaya a **SDG 15.3.1 → Calculate Sub-indicators**.
3. Cuando se le pida el Área de Interés, elija **Load from file** y seleccione
   `te_cell_001.geojson`.
4. Configure todos los parámetros (periodo de tiempo, opciones de conjunto de
   datos, etc.) y envíe.
5. Trends.Earth guarda el trabajo en `~/trends_earth_data/running-jobs/`.

### Paso 3 — Enviar en Lote las Celdas Restantes

Use la pestaña **Batch Submit** para automatizar los N−1 envíos restantes:

1. Abra el plugin → pestaña **Batch Submit**.
2. Haga clic en **Auto-detect** para cargar automáticamente el trabajo plantilla
   más reciente (o en **Browse…** para seleccionar el JSON del trabajo
   manualmente).
3. Haga clic en **Add cells from grid folder…** y seleccione la carpeta donde
   generó las celdas en el Paso 1.
4. Establezca el **prefijo del nombre de tarea** y el **intervalo entre envíos**
   (por defecto 2 s).
5. Haga clic en **Submit All Cells**. La lista se actualiza en tiempo real:
   - ⏳ pendiente / en progreso
   - ✓ enviado (verde) — muestra el ID de trabajo de GEE
   - ✗ fallido (rojo) — muestra el mensaje de error

### Paso 4 — Combinar los Resultados Regionales

Una vez descargados todos los conjuntos de datos regionales:

1. Abra el plugin y vaya a la pestaña **Sub-indicators Merge** o **SDG 15.3.1
   Report Merge**.
2. Haga clic en **Add Folder** para cada carpeta de conjunto de datos regional.
3. Seleccione el **Enfoque de Agregación** (véase más abajo).
4. Elija una carpeta de salida y haga clic en **Merge**.

---

## Enfoques de Agregación

### Enfoque 1 — Mosaico Tal Cual *(más rápido)*

Combina directamente todos los rásters regionales sin ningún recálculo.

**Cuándo usarlo:**
- Las regiones son ecológicamente coherentes (cada una cubre un bioma o zona
  climática distinta).
- Las celdas son grandes (≥ 5 000 km²) por lo que la distribución de referencia
  de GEE es estable.

### Enfoque 2 — Recalcular el Rendimiento a Nivel Nacional *(recomendado para celdas pequeñas)*

Tras el mosaico, recalcula el subindicador de Rendimiento de Productividad
usando el percentil 90 **nacional** como referencia.

**Cuándo usarlo:**
- Combinación de uso general cuando se necesitan resultados de Rendimiento
  consistentes a nivel nacional.
- Celdas pequeñas (< 5 000 km²) donde la distribución de referencia por celda
  es inestable.

### Enfoque 3 — Estadísticas de Área Ponderada *(siempre aplicado)*

Para las **tablas de resumen de Excel** y las **estadísticas JSON**, los totales
de área se **suman** y las columnas de porcentaje se **recalculan** a partir de
los totales sumados.

| Métrica | Operación |
|---------|-----------|
| Área (km²) | SUMA |
| Recuento de población | SUMA |
| Porcentaje (% degradado, etc.) | RECALCULADO a partir de las áreas sumadas |

---

## Guía de Tamaño de Celda

| Área de celda | Calidad del rendimiento | Recomendación |
|---------------|------------------------|---------------|
| ≥ 5 000 km² | Referencia estable | Seguro para todos los subindicadores |
| 1 000 – 5 000 km² | Posible sesgo menor | Aceptable; use el Enfoque 2 tras la combinación |
| < 500 km² | Referencia inestable | No recomendado |

---

## Uso en Consola (PyQGIS)

```python
# Combinar subindicadores
from trends_earth_merger.raster_merger import merge_subindicators
result = merge_subindicators(
    ['/path/to/region1', '/path/to/region2'],
    '/path/to/output'
)

# Enfoque 2: recalcular el Rendimiento a nivel nacional tras la combinación
from trends_earth_merger.performance_recompute import recompute_performance
stats = recompute_performance('/path/to/output/merged_Int16.tif')

# Generar cuadrícula hexagonal
from trends_earth_merger.grid_generator import GridGenerator
gen = GridGenerator()
cells = gen.generate(aoi_geojson=my_polygon, target_area_km2=10_000)
gen.export(cells, output_dir='/path/to/cells')
```

---

## Licencia

Licencia MIT — consulte el archivo [LICENSE](LICENSE).

## Autor

GISWork — info@giswork.com
