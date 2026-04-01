"""
Internationalization (i18n) support for the Trends.Earth Regional Merger plugin.

Supported locales: en (English), es (Spanish), fr (French), ru (Russian), ar (Arabic)

Usage:
    from .i18n import tr, get_locale, is_rtl

    label = tr("Browse...")
    if is_rtl():
        dialog.setLayoutDirection(Qt.RightToLeft)
"""

import os

_locale = None


def get_locale() -> str:
    """Return the current 2-letter locale code ('en', 'es', 'fr', 'ru', 'ar')."""
    global _locale
    if _locale is not None:
        return _locale

    code = "en"
    try:
        from qgis.core import QgsSettings
        raw = QgsSettings().value("locale/userLocale", "en_US") or "en_US"
        code = str(raw)[:2].lower()
    except Exception:
        try:
            import locale as _lc
            raw = _lc.getdefaultlocale()[0] or "en"
            code = raw[:2].lower()
        except Exception:
            code = "en"

    _locale = code if code in _TRANSLATIONS else "en"
    return _locale


def is_rtl() -> bool:
    """Return True if the current locale uses right-to-left text direction."""
    return get_locale() in ("ar",)


def tr(text: str) -> str:
    """Return the translation of *text* for the current locale.

    Falls back to the original English string when no translation is found.
    """
    locale = get_locale()
    if locale == "en":
        return text
    return _TRANSLATIONS.get(locale, {}).get(text, text)


# ---------------------------------------------------------------------------
# Translation dictionaries
# Keys must be the exact English source strings used in the plugin UI.
# ---------------------------------------------------------------------------

_TRANSLATIONS: dict = {
    # ------------------------------------------------------------------ #
    # Spanish (es)
    # ------------------------------------------------------------------ #
    "es": {
        # Tab names
        "Prepare Grid": "Preparar cuadrícula",
        "Sub-indicators Merge": "Fusión de subindicadores",
        "SDG 15.3.1 Report Merge": "Fusión del informe ODS 15.3.1",
        "Batch Submit": "Envío por lotes",
        "Help": "Ayuda",

        # Window title
        "Trends.Earth Regional Merger": "Fusionador Regional de Trends.Earth",

        # Buttons
        "Browse...": "Examinar...",
        "Use Active Layer": "Usar capa activa",
        "Generate Grid": "Generar cuadrícula",
        "Preview in QGIS": "Vista previa en QGIS",
        "Add Folder...": "Agregar carpeta...",
        "Add from Trends.Earth data...": "Agregar desde datos de Trends.Earth...",
        "Remove Selected": "Eliminar seleccionado",
        "Merge Sub-indicators": "Fusionar subindicadores",
        "Merge SDG 15.3.1 Report": "Fusionar informe ODS 15.3.1",
        "Cancel": "Cancelar",
        "Submit All Cells": "Enviar todas las celdas",
        "Stop": "Detener",
        "Auto-detect recent sub-indicator jobs": "Detectar automáticamente trabajos recientes de subindicadores",
        "Load from grid_index.json...": "Cargar desde grid_index.json...",
        "Add GeoJSON files...": "Agregar archivos GeoJSON...",
        "Clear Submitted": "Limpiar enviados",

        # Group box titles
        "Area of Interest (country boundary)": "Área de interés (límite del país)",
        "Subdivision Mode": "Modo de subdivisión",
        "Grid Parameters": "Parámetros de cuadrícula",
        "EFT Layer Parameters": "Parámetros de capa EFT",
        "Output Folder": "Carpeta de salida",
        "Regional Sub-indicators Datasets": "Conjuntos de datos de subindicadores regionales",
        "Raster Approach (applies to TIF files)": "Enfoque ráster (aplica a archivos TIF)",
        "Table Statistics — Approach 3 (applies to Excel / JSON)": "Estadísticas de tabla — Enfoque 3 (aplica a Excel / JSON)",
        "Regional SDG 15.3.1 Report Datasets": "Conjuntos de datos del informe ODS 15.3.1 regional",
        "Step 1 — Template Job (parameter configuration)": "Paso 1 — Trabajo plantilla (configuración de parámetros)",
        "Step 2 — Cell GeoJSON Files to Submit": "Paso 2 — Archivos GeoJSON de celdas a enviar",
        "Step 3 — Submission Settings": "Paso 3 — Configuración de envío",

        # Labels
        "or use QGIS layer:": "o usar capa QGIS:",
        "Target cell area (km²):": "Área objetivo de celda (km²):",
        "Min cell coverage (%):": "Cobertura mínima de celda (%):",
        "(edge cells below this coverage are discarded)": "(las celdas de borde por debajo de esta cobertura se descartan)",
        "EFT layer:": "Capa EFT:",
        "EFT class field (vector only):": "Campo de clase EFT (solo vectorial):",
        "Min patch area to keep (km²):": "Área mínima de parche a conservar (km²):",
        "Max cell area before subdivision (km², 0 = off):": "Área máxima de celda antes de subdivisión (km², 0 = desactivado):",
        "  subdivide with:": "  subdividir con:",
        "Task name:": "Nombre de tarea:",
        "Job file:": "Archivo de trabajo:",
        "Task name prefix:": "Prefijo de nombre de tarea:",
        "Delay between submissions (seconds):": "Retraso entre envíos (segundos):",
        "0 cells queued": "0 celdas en cola",
        "No template selected.": "Ninguna plantilla seleccionada.",
        "Add to QGIS canvas": "Agregar al lienzo QGIS",
        "Automatically load merged layers into the QGIS map canvas": "Cargar automáticamente las capas fusionadas en el lienzo de mapa QGIS",
        "Select output folder for merged dataset...": "Seleccionar carpeta de salida para el conjunto de datos fusionado...",
        "Path to GeoJSON / Shapefile boundary...": "Ruta al límite GeoJSON / Shapefile...",
        "Path to EFT raster (.tif) or vector (.shp / .gpkg / .geojson)...": "Ruta al ráster EFT (.tif) o vector (.shp / .gpkg / .geojson)...",
        "Leave empty to auto-detect first integer field": "Dejar vacío para detectar automáticamente el primer campo entero",
        "Save to ~/trends_earth_data/datasets/": "Guardar en ~/trends_earth_data/datasets/",

        # Radio buttons / checkboxes
        "Hexagonal": "Hexagonal",
        "Rectangular": "Rectangular",
        "EFT-based (Ecosystem Functional Types)": "Basado en EFT (Tipos Funcionales de Ecosistema)",
        "Hex": "Hex",
        "Rect": "Rect",

        # Approach labels
        "Approach 1 — Mosaic as-is (fastest)\nDirect mosaic of all regional rasters. No recomputation.\nBest for large cells (≥ 5,000 km²) with ecologically coherent regions.":
            "Enfoque 1 — Mosaico tal cual (más rápido)\nMosaico directo de todos los rásteres regionales. Sin recálculo.\nMejor para celdas grandes (≥ 5.000 km²) con regiones ecológicamente coherentes.",
        "Approach 2 — Recompute Performance nationally (recommended)\nAfter mosaicing, recomputes the national 90th-percentile reference\nfor Productivity Performance. Eliminates boundary artefacts.\nRequires Mean_annual_NDVI_integral and Productivity_performance_units bands.":
            "Enfoque 2 — Recalcular rendimiento nacional (recomendado)\nTras el mosaico, recalcula la referencia nacional del percentil 90\npara el Rendimiento de Productividad. Elimina artefactos de límite.\nRequiere las bandas Mean_annual_NDVI_integral y Productivity_performance_units.",
        "Approach 3 — Weighted area statistics (always applied to tables)\nArea totals are summed; percentages recalculated from totals.\nAlways applied to Excel and JSON outputs regardless of raster approach.":
            "Enfoque 3 — Estadísticas ponderadas por área (siempre aplicado a tablas)\nLos totales de área se suman; los porcentajes se recalculan desde los totales.\nSiempre aplicado a las salidas Excel y JSON independientemente del enfoque ráster.",

        # Description texts
        "Select regional sub-indicator dataset folders to merge.\nEach folder should contain *_Int16.tif and *_Float32.tif files.":
            "Seleccionar carpetas de conjuntos de datos de subindicadores regionales para fusionar.\nCada carpeta debe contener archivos *_Int16.tif y *_Float32.tif.",
        "Select regional SDG 15.3.1 report dataset folders to merge.\nEach folder should contain *_baseline.tif, *_report_1.tif, etc.":
            "Seleccionar carpetas de conjuntos de datos del informe ODS 15.3.1 regional para fusionar.\nCada carpeta debe contener *_baseline.tif, *_report_1.tif, etc.",
        "Subdivide an Area of Interest into cells for parallel GEE task submission via Trends.Earth.\nEach cell is exported as a GeoJSON file ready to load as AOI in Trends.Earth.":
            "Subdivide un área de interés en celdas para el envío paralelo de tareas GEE a través de Trends.Earth.\nCada celda se exporta como archivo GeoJSON listo para cargar como AOI en Trends.Earth.",

        # Tooltips
        "Exports the currently selected polygon layer from the QGIS layers panel":
            "Exporta la capa de polígono seleccionada actualmente del panel de capas QGIS",
        "Regular flat-top hexagonal grid. Compact, no directional bias.\nRecommended for geographic grids.":
            "Cuadrícula hexagonal regular de techo plano. Compacta, sin sesgo direccional.\nRecomendada para cuadrículas geográficas.",
        "Regular rectangular grid aligned with lat/lon. Simple, but cells\nhave slightly different areas at different latitudes.":
            "Cuadrícula rectangular regular alineada con lat/lon. Simple, pero las celdas\ntienen áreas ligeramente diferentes a distintas latitudes.",
        "Uses an existing EFT raster or vector layer to define cell boundaries.\nEach EFT class becomes one GEE task.":
            "Usa una capa ráster o vectorial EFT existente para definir los límites de celda.\nCada clase EFT se convierte en una tarea GEE.",
        "EFT patches smaller than this threshold are discarded.":
            "Los parches EFT más pequeños que este umbral se descartan.",
        "If an EFT cell exceeds this area, it is subdivided into smaller hex/rect cells.":
            "Si una celda EFT supera esta área, se subdivide en celdas hex/rect más pequeñas.",
        "Remove cells already marked as submitted":
            "Eliminar celdas ya marcadas como enviadas",

        # Progress / status messages
        "Ready": "Listo",
        "Generating {mode_label} grid...": "Generando cuadrícula {mode_label}...",
        "Grid ready: {n} cells": "Cuadrícula lista: {n} celdas",
        "Grid generation failed": "Error al generar la cuadrícula",
        "Submitting cells to GEE...": "Enviando celdas a GEE...",
        "Stopping after current submission...": "Deteniendo después del envío actual...",
        "Batch submission error": "Error en el envío por lotes",
        "Merge completed successfully!": "¡Fusión completada con éxito!",
        "Merge cancelled": "Fusión cancelada",
        "Error during merge": "Error durante la fusión",
        "Cancelling...": "Cancelando...",
        "Starting sub-indicators merge...": "Iniciando fusión de subindicadores...",
        "Merging metadata...": "Fusionando metadatos...",
        "Starting SDG 15.3.1 report merge...": "Iniciando fusión del informe ODS 15.3.1...",
        "Merging Excel reports (Approach 3: weighted statistics)...": "Fusionando informes Excel (Enfoque 3: estadísticas ponderadas)...",
        "Merging summary statistics...": "Fusionando estadísticas de resumen...",
        "Merging dataset metadata...": "Fusionando metadatos del conjunto de datos...",
        "SDG 15.3.1 report merge complete!": "¡Fusión del informe ODS 15.3.1 completada!",
        "Sub-indicators merge complete!": "¡Fusión de subindicadores completada!",
        "Approach 2: recomputing Productivity Performance nationally...": "Enfoque 2: recalculando el Rendimiento de Productividad a nivel nacional...",

        # Message box titles
        "No Jobs Found": "No se encontraron trabajos",
        "Grid Ready": "Cuadrícula lista",
        "Batch Submit Complete": "Envío por lotes completado",
        "Success": "Éxito",
        "No Datasets": "Sin conjuntos de datos",
        "Warning": "Advertencia",
        "No AOI": "Sin AOI",
        "File Not Found": "Archivo no encontrado",
        "No Output Folder": "Sin carpeta de salida",
        "Preview Not Found": "Vista previa no encontrada",
        "No EFT Layer": "Sin capa EFT",
        "EFT File Not Found": "Archivo EFT no encontrado",
        "No Template": "Sin plantilla",
        "No Cells": "Sin celdas",
        "Not Found": "No encontrado",
        "Not Enough Datasets": "Conjuntos de datos insuficientes",
        "No Output": "Sin salida",
        "Type Mismatch": "Discrepancia de tipo",
        "No active vector layer": "Sin capa vectorial activa",
        "AOI Load Error": "Error al cargar AOI",
        "Grid Error": "Error de cuadrícula",
        "Load Failed": "Error de carga",
        "Export Failed": "Error de exportación",
        "Load Error": "Error de carga",
        "Template Error": "Error de plantilla",
        "Batch Submit Error": "Error de envío por lotes",
        "Merge Error": "Error de fusión",
        "Confirm Batch Submission": "Confirmar envío por lotes",

        # Message box bodies
        "No recent sub-indicator job files found in:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nPlease submit at least one cell manually via the Trends.Earth plugin first.":
            "No se encontraron archivos de trabajo de subindicadores recientes en:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nEnvíe al menos una celda manualmente a través del complemento Trends.Earth primero.",
        "Generated {n} cells.\n\nOutput folder:\n{output_dir}\n\n{perf_note}\n\nClick 'Preview in QGIS' to visualise the grid.":
            "Se generaron {n} celdas.\n\nCarpeta de salida:\n{output_dir}\n\n{perf_note}\n\nHaga clic en 'Vista previa en QGIS' para visualizar la cuadrícula.",
        "Submitted {n_submitted} cells to GEE.\n{n_failed} failed.\nJobs will appear in the Trends.Earth 'Running Jobs' panel.":
            "Se enviaron {n_submitted} celdas a GEE.\n{n_failed} fallaron.\nLos trabajos aparecerán en el panel 'Trabajos en ejecución' de Trends.Earth.",
        "Merge completed successfully!\n\nCheck the output folder for merged files.":
            "¡Fusión completada con éxito!\n\nRevise la carpeta de salida para ver los archivos fusionados.",
        "Merged AOI saved as:": "AOI fusionada guardada como:",
        "Load it in Trends.Earth as AOI to run the SDG 15.3.1 report.":
            "Cárgala en Trends.Earth como AOI para generar el informe del ODS 15.3.1.",
        "No {merge_type} datasets found in:\n{dir}":
            "No se encontraron conjuntos de datos de {merge_type} en:\n{dir}",
        "Plugin not running inside QGIS.":
            "El complemento no se está ejecutando dentro de QGIS.",
        "Please select an AOI file or active layer.":
            "Seleccione un archivo AOI o una capa activa.",
        "AOI file not found:\n{aoi_path}":
            "Archivo AOI no encontrado:\n{aoi_path}",
        "Please select an output folder.":
            "Seleccione una carpeta de salida.",
        "grid_preview.geojson not found in:\n{output_dir}\n\nGenerate the grid first.":
            "grid_preview.geojson no encontrado en:\n{output_dir}\n\nGenere la cuadrícula primero.",
        "Please provide an EFT raster or vector file path.":
            "Proporcione la ruta de un archivo ráster o vectorial EFT.",
        "EFT file not found:\n{eft_path}":
            "Archivo EFT no encontrado:\n{eft_path}",
        "Please select a valid template job JSON file.\n\nUse 'Auto-detect' to find recently submitted jobs.":
            "Seleccione un archivo JSON de trabajo plantilla válido.\n\nUse 'Detección automática' para encontrar trabajos enviados recientemente.",
        "Please add at least one cell GeoJSON file to submit.":
            "Agregue al menos un archivo GeoJSON de celda para enviar.",
        "Trends.Earth data directory not found:\n{dir}":
            "Directorio de datos de Trends.Earth no encontrado:\n{dir}",
        "Please add at least 2 regional datasets to merge.":
            "Agregue al menos 2 conjuntos de datos regionales para fusionar.",
        "Please select an output folder.":
            "Seleccione una carpeta de salida.",
        "This folder appears to be a '{dataset_type}' dataset, not '{expected_type}'. Add it anyway?":
            "Esta carpeta parece ser un conjunto de datos de tipo '{dataset_type}', no '{expected_type}'. ¿Agregarla de todas formas?",
        "Please select a polygon layer in the QGIS layers panel first.":
            "Seleccione primero una capa de polígono en el panel de capas QGIS.",
        "Could not read AOI file:\n{e}":
            "No se pudo leer el archivo AOI:\n{e}",
        "Grid generation failed:\n\n{error_msg}":
            "Error al generar la cuadrícula:\n\n{error_msg}",
        "Could not load grid_preview.geojson as a QGIS layer.":
            "No se pudo cargar grid_preview.geojson como capa QGIS.",
        "Could not export layer to GeoJSON:\n{msg}":
            "No se pudo exportar la capa a GeoJSON:\n{msg}",
        "Could not read grid_index.json:\n{e}":
            "No se pudo leer grid_index.json:\n{e}",
        "Could not read template job:\n{e}":
            "No se pudo leer el trabajo plantilla:\n{e}",
        "Batch submission failed:\n\n{error_msg}":
            "Error en el envío por lotes:\n\n{error_msg}",
        "An error occurred during merge:\n\n{error_msg}":
            "Ocurrió un error durante la fusión:\n\n{error_msg}",
        "Submit {n} cells to Trends.Earth / GEE?\n\nScript: {script_name}\nPeriod: {period}\nDelay: {delay:.1f} s\n\nSubmitted jobs appear in the Trends.Earth 'Running Jobs' panel.":
            "¿Enviar {n} celdas a Trends.Earth / GEE?\n\nScript: {script_name}\nPeríodo: {period}\nRetraso: {delay:.1f} s\n\nLos trabajos enviados aparecen en el panel 'Trabajos en ejecución' de Trends.Earth.",

        # Plugin menu / toolbar
        "&Trends.Earth Merger": "&Fusionador de Trends.Earth",
        "Trends.Earth Regional Merger": "Fusionador Regional de Trends.Earth",
        "Merge regional Trends.Earth datasets": "Fusionar conjuntos de datos regionales de Trends.Earth",

        # Log messages
        "Loaded {n} cells from grid_index.json": "Se cargaron {n} celdas desde grid_index.json",
        "Active layer exported to temp GeoJSON.": "Capa activa exportada a GeoJSON temporal.",
        "Grid preview loaded into QGIS.": "Vista previa de cuadrícula cargada en QGIS.",
        "Merge cancelled by user.": "Fusión cancelada por el usuario.",
        "All cells submitted.": "Todas las celdas enviadas.",
        "▶  Log": "▶  Registro",
        "▼  Log": "▼  Registro",
    },

    # ------------------------------------------------------------------ #
    # French (fr)
    # ------------------------------------------------------------------ #
    "fr": {
        # Tab names
        "Prepare Grid": "Préparer la grille",
        "Sub-indicators Merge": "Fusion des sous-indicateurs",
        "SDG 15.3.1 Report Merge": "Fusion du rapport ODD 15.3.1",
        "Batch Submit": "Soumission en lot",
        "Help": "Aide",

        # Window title
        "Trends.Earth Regional Merger": "Fusion régionale Trends.Earth",

        # Buttons
        "Browse...": "Parcourir...",
        "Use Active Layer": "Utiliser la couche active",
        "Generate Grid": "Générer la grille",
        "Preview in QGIS": "Aperçu dans QGIS",
        "Add Folder...": "Ajouter un dossier...",
        "Add from Trends.Earth data...": "Ajouter depuis les données Trends.Earth...",
        "Remove Selected": "Supprimer la sélection",
        "Merge Sub-indicators": "Fusionner les sous-indicateurs",
        "Merge SDG 15.3.1 Report": "Fusionner le rapport ODD 15.3.1",
        "Cancel": "Annuler",
        "Submit All Cells": "Soumettre toutes les cellules",
        "Stop": "Arrêter",
        "Auto-detect recent sub-indicator jobs": "Détecter automatiquement les tâches récentes de sous-indicateurs",
        "Load from grid_index.json...": "Charger depuis grid_index.json...",
        "Add GeoJSON files...": "Ajouter des fichiers GeoJSON...",
        "Clear Submitted": "Effacer les soumis",

        # Group box titles
        "Area of Interest (country boundary)": "Zone d'intérêt (limite du pays)",
        "Subdivision Mode": "Mode de subdivision",
        "Grid Parameters": "Paramètres de la grille",
        "EFT Layer Parameters": "Paramètres de la couche EFT",
        "Output Folder": "Dossier de sortie",
        "Regional Sub-indicators Datasets": "Jeux de données de sous-indicateurs régionaux",
        "Raster Approach (applies to TIF files)": "Approche raster (s'applique aux fichiers TIF)",
        "Table Statistics — Approach 3 (applies to Excel / JSON)": "Statistiques tabulaires — Approche 3 (s'applique à Excel / JSON)",
        "Regional SDG 15.3.1 Report Datasets": "Jeux de données du rapport ODD 15.3.1 régional",
        "Step 1 — Template Job (parameter configuration)": "Étape 1 — Tâche modèle (configuration des paramètres)",
        "Step 2 — Cell GeoJSON Files to Submit": "Étape 2 — Fichiers GeoJSON de cellules à soumettre",
        "Step 3 — Submission Settings": "Étape 3 — Paramètres de soumission",

        # Labels
        "or use QGIS layer:": "ou utiliser la couche QGIS :",
        "Target cell area (km²):": "Surface cible de cellule (km²) :",
        "Min cell coverage (%):": "Couverture minimale de cellule (%) :",
        "(edge cells below this coverage are discarded)": "(les cellules de bord en dessous de cette couverture sont ignorées)",
        "EFT layer:": "Couche EFT :",
        "EFT class field (vector only):": "Champ de classe EFT (vecteur uniquement) :",
        "Min patch area to keep (km²):": "Surface minimale de patch à conserver (km²) :",
        "Max cell area before subdivision (km², 0 = off):": "Surface maximale de cellule avant subdivision (km², 0 = désactivé) :",
        "  subdivide with:": "  subdiviser avec :",
        "Task name:": "Nom de la tâche :",
        "Job file:": "Fichier de tâche :",
        "Task name prefix:": "Préfixe du nom de tâche :",
        "Delay between submissions (seconds):": "Délai entre les soumissions (secondes) :",
        "0 cells queued": "0 cellule en file d'attente",
        "No template selected.": "Aucun modèle sélectionné.",
        "Add to QGIS canvas": "Ajouter au canevas QGIS",
        "Automatically load merged layers into the QGIS map canvas": "Charger automatiquement les couches fusionnées dans le canevas cartographique QGIS",
        "Select output folder for merged dataset...": "Sélectionner le dossier de sortie pour le jeu de données fusionné...",
        "Path to GeoJSON / Shapefile boundary...": "Chemin vers la limite GeoJSON / Shapefile...",
        "Path to EFT raster (.tif) or vector (.shp / .gpkg / .geojson)...": "Chemin vers le raster EFT (.tif) ou vecteur (.shp / .gpkg / .geojson)...",
        "Leave empty to auto-detect first integer field": "Laisser vide pour détecter automatiquement le premier champ entier",
        "Save to ~/trends_earth_data/datasets/": "Enregistrer dans ~/trends_earth_data/datasets/",

        # Radio buttons / checkboxes
        "Hexagonal": "Hexagonal",
        "Rectangular": "Rectangulaire",
        "EFT-based (Ecosystem Functional Types)": "Basé sur EFT (Types fonctionnels d'écosystème)",
        "Hex": "Hex",
        "Rect": "Rect",

        # Approach labels
        "Approach 1 — Mosaic as-is (fastest)\nDirect mosaic of all regional rasters. No recomputation.\nBest for large cells (≥ 5,000 km²) with ecologically coherent regions.":
            "Approche 1 — Mosaïque telle quelle (la plus rapide)\nMosaïque directe de tous les rasters régionaux. Sans recalcul.\nIdéale pour les grandes cellules (≥ 5 000 km²) avec des régions écologiquement cohérentes.",
        "Approach 2 — Recompute Performance nationally (recommended)\nAfter mosaicing, recomputes the national 90th-percentile reference\nfor Productivity Performance. Eliminates boundary artefacts.\nRequires Mean_annual_NDVI_integral and Productivity_performance_units bands.":
            "Approche 2 — Recalculer la performance au niveau national (recommandée)\nAprès la mosaïque, recalcule la référence nationale du 90e percentile\npour la performance de productivité. Élimine les artefacts de frontière.\nNécessite les bandes Mean_annual_NDVI_integral et Productivity_performance_units.",
        "Approach 3 — Weighted area statistics (always applied to tables)\nArea totals are summed; percentages recalculated from totals.\nAlways applied to Excel and JSON outputs regardless of raster approach.":
            "Approche 3 — Statistiques pondérées par superficie (toujours appliquées aux tableaux)\nLes totaux de superficie sont sommés ; les pourcentages sont recalculés à partir des totaux.\nToujours appliquée aux sorties Excel et JSON quelle que soit l'approche raster.",

        # Description texts
        "Select regional sub-indicator dataset folders to merge.\nEach folder should contain *_Int16.tif and *_Float32.tif files.":
            "Sélectionner les dossiers de jeux de données de sous-indicateurs régionaux à fusionner.\nChaque dossier doit contenir des fichiers *_Int16.tif et *_Float32.tif.",
        "Select regional SDG 15.3.1 report dataset folders to merge.\nEach folder should contain *_baseline.tif, *_report_1.tif, etc.":
            "Sélectionner les dossiers de jeux de données du rapport ODD 15.3.1 régional à fusionner.\nChaque dossier doit contenir *_baseline.tif, *_report_1.tif, etc.",
        "Subdivide an Area of Interest into cells for parallel GEE task submission via Trends.Earth.\nEach cell is exported as a GeoJSON file ready to load as AOI in Trends.Earth.":
            "Subdivise une zone d'intérêt en cellules pour la soumission parallèle de tâches GEE via Trends.Earth.\nChaque cellule est exportée en fichier GeoJSON prêt à charger comme AOI dans Trends.Earth.",

        # Tooltips
        "Exports the currently selected polygon layer from the QGIS layers panel":
            "Exporte la couche de polygones actuellement sélectionnée depuis le panneau des couches QGIS",
        "Regular flat-top hexagonal grid. Compact, no directional bias.\nRecommended for geographic grids.":
            "Grille hexagonale régulière à sommet plat. Compacte, sans biais directionnel.\nRecommandée pour les grilles géographiques.",
        "Regular rectangular grid aligned with lat/lon. Simple, but cells\nhave slightly different areas at different latitudes.":
            "Grille rectangulaire régulière alignée sur la lat/lon. Simple, mais les cellules\nont des superficies légèrement différentes selon les latitudes.",
        "Uses an existing EFT raster or vector layer to define cell boundaries.\nEach EFT class becomes one GEE task.":
            "Utilise une couche raster ou vecteur EFT existante pour définir les limites des cellules.\nChaque classe EFT devient une tâche GEE.",
        "EFT patches smaller than this threshold are discarded.":
            "Les patches EFT plus petits que ce seuil sont ignorés.",
        "If an EFT cell exceeds this area, it is subdivided into smaller hex/rect cells.":
            "Si une cellule EFT dépasse cette superficie, elle est subdivisée en cellules hex/rect plus petites.",
        "Remove cells already marked as submitted":
            "Supprimer les cellules déjà marquées comme soumises",

        # Progress / status messages
        "Ready": "Prêt",
        "Generating {mode_label} grid...": "Génération de la grille {mode_label}...",
        "Grid ready: {n} cells": "Grille prête : {n} cellules",
        "Grid generation failed": "Échec de la génération de la grille",
        "Submitting cells to GEE...": "Soumission des cellules à GEE...",
        "Stopping after current submission...": "Arrêt après la soumission en cours...",
        "Batch submission error": "Erreur de soumission en lot",
        "Merge completed successfully!": "Fusion réalisée avec succès !",
        "Merge cancelled": "Fusion annulée",
        "Error during merge": "Erreur lors de la fusion",
        "Cancelling...": "Annulation en cours...",
        "Starting sub-indicators merge...": "Démarrage de la fusion des sous-indicateurs...",
        "Merging metadata...": "Fusion des métadonnées...",
        "Starting SDG 15.3.1 report merge...": "Démarrage de la fusion du rapport ODD 15.3.1...",
        "Merging Excel reports (Approach 3: weighted statistics)...": "Fusion des rapports Excel (Approche 3 : statistiques pondérées)...",
        "Merging summary statistics...": "Fusion des statistiques récapitulatives...",
        "Merging dataset metadata...": "Fusion des métadonnées du jeu de données...",
        "SDG 15.3.1 report merge complete!": "Fusion du rapport ODD 15.3.1 terminée !",
        "Sub-indicators merge complete!": "Fusion des sous-indicateurs terminée !",
        "Approach 2: recomputing Productivity Performance nationally...": "Approche 2 : recalcul de la performance de productivité au niveau national...",

        # Message box titles
        "No Jobs Found": "Aucune tâche trouvée",
        "Grid Ready": "Grille prête",
        "Batch Submit Complete": "Soumission en lot terminée",
        "Success": "Succès",
        "No Datasets": "Aucun jeu de données",
        "Warning": "Avertissement",
        "No AOI": "Aucune zone d'intérêt",
        "File Not Found": "Fichier introuvable",
        "No Output Folder": "Aucun dossier de sortie",
        "Preview Not Found": "Aperçu introuvable",
        "No EFT Layer": "Aucune couche EFT",
        "EFT File Not Found": "Fichier EFT introuvable",
        "No Template": "Aucun modèle",
        "No Cells": "Aucune cellule",
        "Not Found": "Introuvable",
        "Not Enough Datasets": "Jeux de données insuffisants",
        "No Output": "Aucune sortie",
        "Type Mismatch": "Incompatibilité de type",
        "No active vector layer": "Aucune couche vecteur active",
        "AOI Load Error": "Erreur de chargement de la zone d'intérêt",
        "Grid Error": "Erreur de grille",
        "Load Failed": "Échec du chargement",
        "Export Failed": "Échec de l'exportation",
        "Load Error": "Erreur de chargement",
        "Template Error": "Erreur de modèle",
        "Batch Submit Error": "Erreur de soumission en lot",
        "Merge Error": "Erreur de fusion",
        "Confirm Batch Submission": "Confirmer la soumission en lot",

        # Message box bodies
        "No recent sub-indicator job files found in:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nPlease submit at least one cell manually via the Trends.Earth plugin first.":
            "Aucun fichier de tâche de sous-indicateur récent trouvé dans :\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nVeuillez soumettre au moins une cellule manuellement via le plugin Trends.Earth d'abord.",
        "Generated {n} cells.\n\nOutput folder:\n{output_dir}\n\n{perf_note}\n\nClick 'Preview in QGIS' to visualise the grid.":
            "{n} cellules générées.\n\nDossier de sortie :\n{output_dir}\n\n{perf_note}\n\nCliquez sur « Aperçu dans QGIS » pour visualiser la grille.",
        "Submitted {n_submitted} cells to GEE.\n{n_failed} failed.\nJobs will appear in the Trends.Earth 'Running Jobs' panel.":
            "{n_submitted} cellules soumises à GEE.\n{n_failed} ont échoué.\nLes tâches apparaîtront dans le panneau « Tâches en cours » de Trends.Earth.",
        "Merge completed successfully!\n\nCheck the output folder for merged files.":
            "Fusion réalisée avec succès !\n\nConsultez le dossier de sortie pour les fichiers fusionnés.",
        "Merged AOI saved as:": "Zone d'intérêt fusionnée enregistrée sous :",
        "Load it in Trends.Earth as AOI to run the SDG 15.3.1 report.":
            "Chargez-la dans Trends.Earth comme zone d'intérêt pour générer le rapport ODD 15.3.1.",
        "No {merge_type} datasets found in:\n{dir}":
            "Aucun jeu de données de type {merge_type} trouvé dans :\n{dir}",
        "Plugin not running inside QGIS.":
            "Le plugin ne s'exécute pas dans QGIS.",
        "Please select an AOI file or active layer.":
            "Veuillez sélectionner un fichier AOI ou une couche active.",
        "AOI file not found:\n{aoi_path}":
            "Fichier AOI introuvable :\n{aoi_path}",
        "Please select an output folder.":
            "Veuillez sélectionner un dossier de sortie.",
        "grid_preview.geojson not found in:\n{output_dir}\n\nGenerate the grid first.":
            "grid_preview.geojson introuvable dans :\n{output_dir}\n\nGénérez d'abord la grille.",
        "Please provide an EFT raster or vector file path.":
            "Veuillez fournir le chemin d'un fichier raster ou vecteur EFT.",
        "EFT file not found:\n{eft_path}":
            "Fichier EFT introuvable :\n{eft_path}",
        "Please select a valid template job JSON file.\n\nUse 'Auto-detect' to find recently submitted jobs.":
            "Veuillez sélectionner un fichier JSON de tâche modèle valide.\n\nUtilisez « Détection automatique » pour trouver les tâches soumises récemment.",
        "Please add at least one cell GeoJSON file to submit.":
            "Veuillez ajouter au moins un fichier GeoJSON de cellule à soumettre.",
        "Trends.Earth data directory not found:\n{dir}":
            "Répertoire de données Trends.Earth introuvable :\n{dir}",
        "Please add at least 2 regional datasets to merge.":
            "Veuillez ajouter au moins 2 jeux de données régionaux à fusionner.",
        "This folder appears to be a '{dataset_type}' dataset, not '{expected_type}'. Add it anyway?":
            "Ce dossier semble être un jeu de données de type « {dataset_type} », et non « {expected_type} ». L'ajouter quand même ?",
        "Please select a polygon layer in the QGIS layers panel first.":
            "Veuillez d'abord sélectionner une couche de polygones dans le panneau des couches QGIS.",
        "Could not read AOI file:\n{e}":
            "Impossible de lire le fichier AOI :\n{e}",
        "Grid generation failed:\n\n{error_msg}":
            "Échec de la génération de la grille :\n\n{error_msg}",
        "Could not load grid_preview.geojson as a QGIS layer.":
            "Impossible de charger grid_preview.geojson comme couche QGIS.",
        "Could not export layer to GeoJSON:\n{msg}":
            "Impossible d'exporter la couche en GeoJSON :\n{msg}",
        "Could not read grid_index.json:\n{e}":
            "Impossible de lire grid_index.json :\n{e}",
        "Could not read template job:\n{e}":
            "Impossible de lire la tâche modèle :\n{e}",
        "Batch submission failed:\n\n{error_msg}":
            "Échec de la soumission en lot :\n\n{error_msg}",
        "An error occurred during merge:\n\n{error_msg}":
            "Une erreur s'est produite lors de la fusion :\n\n{error_msg}",
        "Submit {n} cells to Trends.Earth / GEE?\n\nScript: {script_name}\nPeriod: {period}\nDelay: {delay:.1f} s\n\nSubmitted jobs appear in the Trends.Earth 'Running Jobs' panel.":
            "Soumettre {n} cellules à Trends.Earth / GEE ?\n\nScript : {script_name}\nPériode : {period}\nDélai : {delay:.1f} s\n\nLes tâches soumises apparaissent dans le panneau « Tâches en cours » de Trends.Earth.",

        # Plugin menu / toolbar
        "&Trends.Earth Merger": "&Fusion Trends.Earth",
        "Trends.Earth Regional Merger": "Fusion régionale Trends.Earth",
        "Merge regional Trends.Earth datasets": "Fusionner les jeux de données régionaux Trends.Earth",

        # Log messages
        "Loaded {n} cells from grid_index.json": "{n} cellules chargées depuis grid_index.json",
        "Active layer exported to temp GeoJSON.": "Couche active exportée en GeoJSON temporaire.",
        "Grid preview loaded into QGIS.": "Aperçu de la grille chargé dans QGIS.",
        "Merge cancelled by user.": "Fusion annulée par l'utilisateur.",
        "All cells submitted.": "Toutes les cellules soumises.",
        "▶  Log": "▶  Journal",
        "▼  Log": "▼  Journal",
    },

    # ------------------------------------------------------------------ #
    # Russian (ru)
    # ------------------------------------------------------------------ #
    "ru": {
        # Tab names
        "Prepare Grid": "Подготовить сетку",
        "Sub-indicators Merge": "Объединение субиндикаторов",
        "SDG 15.3.1 Report Merge": "Объединение отчёта ЦУР 15.3.1",
        "Batch Submit": "Пакетная отправка",
        "Help": "Справка",

        # Window title
        "Trends.Earth Regional Merger": "Региональное объединение Trends.Earth",

        # Buttons
        "Browse...": "Обзор...",
        "Use Active Layer": "Использовать активный слой",
        "Generate Grid": "Создать сетку",
        "Preview in QGIS": "Предпросмотр в QGIS",
        "Add Folder...": "Добавить папку...",
        "Add from Trends.Earth data...": "Добавить из данных Trends.Earth...",
        "Remove Selected": "Удалить выбранное",
        "Merge Sub-indicators": "Объединить субиндикаторы",
        "Merge SDG 15.3.1 Report": "Объединить отчёт ЦУР 15.3.1",
        "Cancel": "Отмена",
        "Submit All Cells": "Отправить все ячейки",
        "Stop": "Стоп",
        "Auto-detect recent sub-indicator jobs": "Автоопределение последних задач субиндикаторов",
        "Load from grid_index.json...": "Загрузить из grid_index.json...",
        "Add GeoJSON files...": "Добавить файлы GeoJSON...",
        "Clear Submitted": "Очистить отправленные",

        # Group box titles
        "Area of Interest (country boundary)": "Область интереса (граница страны)",
        "Subdivision Mode": "Режим разбивки",
        "Grid Parameters": "Параметры сетки",
        "EFT Layer Parameters": "Параметры слоя ФТЭ",
        "Output Folder": "Папка вывода",
        "Regional Sub-indicators Datasets": "Региональные наборы данных субиндикаторов",
        "Raster Approach (applies to TIF files)": "Растровый подход (применяется к файлам TIF)",
        "Table Statistics — Approach 3 (applies to Excel / JSON)": "Табличная статистика — Подход 3 (применяется к Excel / JSON)",
        "Regional SDG 15.3.1 Report Datasets": "Региональные наборы данных отчёта ЦУР 15.3.1",
        "Step 1 — Template Job (parameter configuration)": "Шаг 1 — Шаблонная задача (конфигурация параметров)",
        "Step 2 — Cell GeoJSON Files to Submit": "Шаг 2 — Файлы GeoJSON ячеек для отправки",
        "Step 3 — Submission Settings": "Шаг 3 — Настройки отправки",

        # Labels
        "or use QGIS layer:": "или использовать слой QGIS:",
        "Target cell area (km²):": "Целевая площадь ячейки (км²):",
        "Min cell coverage (%):": "Минимальное покрытие ячейки (%):",
        "(edge cells below this coverage are discarded)": "(краевые ячейки с покрытием ниже этого значения отбрасываются)",
        "EFT layer:": "Слой ФТЭ:",
        "EFT class field (vector only):": "Поле класса ФТЭ (только вектор):",
        "Min patch area to keep (km²):": "Минимальная площадь участка для сохранения (км²):",
        "Max cell area before subdivision (km², 0 = off):": "Максимальная площадь ячейки до разбивки (км², 0 = откл.):",
        "  subdivide with:": "  разбить с помощью:",
        "Task name:": "Название задачи:",
        "Job file:": "Файл задачи:",
        "Task name prefix:": "Префикс названия задачи:",
        "Delay between submissions (seconds):": "Задержка между отправками (секунды):",
        "0 cells queued": "0 ячеек в очереди",
        "No template selected.": "Шаблон не выбран.",
        "Add to QGIS canvas": "Добавить на холст QGIS",
        "Automatically load merged layers into the QGIS map canvas": "Автоматически загружать объединённые слои на картографический холст QGIS",
        "Select output folder for merged dataset...": "Выбрать папку вывода для объединённого набора данных...",
        "Path to GeoJSON / Shapefile boundary...": "Путь к границе GeoJSON / Shapefile...",
        "Path to EFT raster (.tif) or vector (.shp / .gpkg / .geojson)...": "Путь к растру ФТЭ (.tif) или вектору (.shp / .gpkg / .geojson)...",
        "Leave empty to auto-detect first integer field": "Оставьте пустым для автоопределения первого целочисленного поля",
        "Save to ~/trends_earth_data/datasets/": "Сохранить в ~/trends_earth_data/datasets/",

        # Radio buttons / checkboxes
        "Hexagonal": "Шестиугольная",
        "Rectangular": "Прямоугольная",
        "EFT-based (Ecosystem Functional Types)": "На основе ФТЭ (функциональные типы экосистем)",
        "Hex": "Шест.",
        "Rect": "Прям.",

        # Approach labels
        "Approach 1 — Mosaic as-is (fastest)\nDirect mosaic of all regional rasters. No recomputation.\nBest for large cells (≥ 5,000 km²) with ecologically coherent regions.":
            "Подход 1 — Мозаика как есть (самый быстрый)\nПрямая мозаика всех региональных растров. Без пересчёта.\nЛучший вариант для крупных ячеек (≥ 5 000 км²) с экологически однородными регионами.",
        "Approach 2 — Recompute Performance nationally (recommended)\nAfter mosaicing, recomputes the national 90th-percentile reference\nfor Productivity Performance. Eliminates boundary artefacts.\nRequires Mean_annual_NDVI_integral and Productivity_performance_units bands.":
            "Подход 2 — Пересчёт производительности на национальном уровне (рекомендуется)\nПосле создания мозаики пересчитывает национальный эталон 90-го перцентиля\nдля показателя продуктивности. Устраняет граничные артефакты.\nТребуются диапазоны Mean_annual_NDVI_integral и Productivity_performance_units.",
        "Approach 3 — Weighted area statistics (always applied to tables)\nArea totals are summed; percentages recalculated from totals.\nAlways applied to Excel and JSON outputs regardless of raster approach.":
            "Подход 3 — Взвешенная статистика площадей (всегда применяется к таблицам)\nОбщие площади суммируются; проценты пересчитываются из итогов.\nВсегда применяется к выходным файлам Excel и JSON независимо от растрового подхода.",

        # Description texts
        "Select regional sub-indicator dataset folders to merge.\nEach folder should contain *_Int16.tif and *_Float32.tif files.":
            "Выберите папки с региональными наборами данных субиндикаторов для объединения.\nКаждая папка должна содержать файлы *_Int16.tif и *_Float32.tif.",
        "Select regional SDG 15.3.1 report dataset folders to merge.\nEach folder should contain *_baseline.tif, *_report_1.tif, etc.":
            "Выберите папки с региональными наборами данных отчёта ЦУР 15.3.1 для объединения.\nКаждая папка должна содержать *_baseline.tif, *_report_1.tif и т. д.",
        "Subdivide an Area of Interest into cells for parallel GEE task submission via Trends.Earth.\nEach cell is exported as a GeoJSON file ready to load as AOI in Trends.Earth.":
            "Разбейте область интереса на ячейки для параллельной отправки задач GEE через Trends.Earth.\nКаждая ячейка экспортируется в файл GeoJSON, готовый к загрузке в качестве AOI в Trends.Earth.",

        # Tooltips
        "Exports the currently selected polygon layer from the QGIS layers panel":
            "Экспортирует выбранный в данный момент слой полигонов из панели слоёв QGIS",
        "Regular flat-top hexagonal grid. Compact, no directional bias.\nRecommended for geographic grids.":
            "Правильная шестиугольная сетка с плоским верхом. Компактная, без направленного смещения.\nРекомендуется для географических сеток.",
        "Regular rectangular grid aligned with lat/lon. Simple, but cells\nhave slightly different areas at different latitudes.":
            "Правильная прямоугольная сетка, выровненная по шир./дол. Простая, но ячейки\nимеют несколько разную площадь на разных широтах.",
        "Uses an existing EFT raster or vector layer to define cell boundaries.\nEach EFT class becomes one GEE task.":
            "Использует существующий растровый или векторный слой ФТЭ для определения границ ячеек.\nКаждый класс ФТЭ становится одной задачей GEE.",
        "EFT patches smaller than this threshold are discarded.":
            "Участки ФТЭ меньше этого порога отбрасываются.",
        "If an EFT cell exceeds this area, it is subdivided into smaller hex/rect cells.":
            "Если ячейка ФТЭ превышает эту площадь, она разбивается на более мелкие шест./прям. ячейки.",
        "Remove cells already marked as submitted":
            "Удалить ячейки, уже помеченные как отправленные",

        # Progress / status messages
        "Ready": "Готово",
        "Generating {mode_label} grid...": "Генерация сетки {mode_label}...",
        "Grid ready: {n} cells": "Сетка готова: {n} ячеек",
        "Grid generation failed": "Ошибка генерации сетки",
        "Submitting cells to GEE...": "Отправка ячеек в GEE...",
        "Stopping after current submission...": "Остановка после текущей отправки...",
        "Batch submission error": "Ошибка пакетной отправки",
        "Merge completed successfully!": "Объединение успешно завершено!",
        "Merge cancelled": "Объединение отменено",
        "Error during merge": "Ошибка при объединении",
        "Cancelling...": "Отмена...",
        "Starting sub-indicators merge...": "Запуск объединения субиндикаторов...",
        "Merging metadata...": "Объединение метаданных...",
        "Starting SDG 15.3.1 report merge...": "Запуск объединения отчёта ЦУР 15.3.1...",
        "Merging Excel reports (Approach 3: weighted statistics)...": "Объединение отчётов Excel (Подход 3: взвешенная статистика)...",
        "Merging summary statistics...": "Объединение сводной статистики...",
        "Merging dataset metadata...": "Объединение метаданных набора данных...",
        "SDG 15.3.1 report merge complete!": "Объединение отчёта ЦУР 15.3.1 завершено!",
        "Sub-indicators merge complete!": "Объединение субиндикаторов завершено!",
        "Approach 2: recomputing Productivity Performance nationally...": "Подход 2: пересчёт показателя продуктивности на национальном уровне...",

        # Message box titles
        "No Jobs Found": "Задачи не найдены",
        "Grid Ready": "Сетка готова",
        "Batch Submit Complete": "Пакетная отправка завершена",
        "Success": "Успех",
        "No Datasets": "Нет наборов данных",
        "Warning": "Предупреждение",
        "No AOI": "Нет AOI",
        "File Not Found": "Файл не найден",
        "No Output Folder": "Нет папки вывода",
        "Preview Not Found": "Предпросмотр не найден",
        "No EFT Layer": "Нет слоя ФТЭ",
        "EFT File Not Found": "Файл ФТЭ не найден",
        "No Template": "Нет шаблона",
        "No Cells": "Нет ячеек",
        "Not Found": "Не найдено",
        "Not Enough Datasets": "Недостаточно наборов данных",
        "No Output": "Нет вывода",
        "Type Mismatch": "Несоответствие типов",
        "No active vector layer": "Нет активного векторного слоя",
        "AOI Load Error": "Ошибка загрузки AOI",
        "Grid Error": "Ошибка сетки",
        "Load Failed": "Ошибка загрузки",
        "Export Failed": "Ошибка экспорта",
        "Load Error": "Ошибка загрузки",
        "Template Error": "Ошибка шаблона",
        "Batch Submit Error": "Ошибка пакетной отправки",
        "Merge Error": "Ошибка объединения",
        "Confirm Batch Submission": "Подтвердить пакетную отправку",

        # Message box bodies
        "No recent sub-indicator job files found in:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nPlease submit at least one cell manually via the Trends.Earth plugin first.":
            "Недавние файлы задач субиндикаторов не найдены в:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nСначала отправьте хотя бы одну ячейку вручную через плагин Trends.Earth.",
        "Generated {n} cells.\n\nOutput folder:\n{output_dir}\n\n{perf_note}\n\nClick 'Preview in QGIS' to visualise the grid.":
            "Создано {n} ячеек.\n\nПапка вывода:\n{output_dir}\n\n{perf_note}\n\nНажмите «Предпросмотр в QGIS» для визуализации сетки.",
        "Submitted {n_submitted} cells to GEE.\n{n_failed} failed.\nJobs will appear in the Trends.Earth 'Running Jobs' panel.":
            "{n_submitted} ячеек отправлено в GEE.\n{n_failed} завершились с ошибкой.\nЗадачи появятся на панели «Выполняющиеся задачи» Trends.Earth.",
        "Merge completed successfully!\n\nCheck the output folder for merged files.":
            "Объединение успешно завершено!\n\nПроверьте папку вывода на наличие объединённых файлов.",
        "Merged AOI saved as:": "Объединённая AOI сохранена как:",
        "Load it in Trends.Earth as AOI to run the SDG 15.3.1 report.":
            "Загрузите её в Trends.Earth как AOI для формирования отчёта ЦУР 15.3.1.",
        "No {merge_type} datasets found in:\n{dir}":
            "Наборы данных типа {merge_type} не найдены в:\n{dir}",
        "Plugin not running inside QGIS.":
            "Плагин не запущен внутри QGIS.",
        "Please select an AOI file or active layer.":
            "Выберите файл AOI или активный слой.",
        "AOI file not found:\n{aoi_path}":
            "Файл AOI не найден:\n{aoi_path}",
        "Please select an output folder.":
            "Выберите папку вывода.",
        "grid_preview.geojson not found in:\n{output_dir}\n\nGenerate the grid first.":
            "Файл grid_preview.geojson не найден в:\n{output_dir}\n\nСначала создайте сетку.",
        "Please provide an EFT raster or vector file path.":
            "Укажите путь к файлу растра или вектора ФТЭ.",
        "EFT file not found:\n{eft_path}":
            "Файл ФТЭ не найден:\n{eft_path}",
        "Please select a valid template job JSON file.\n\nUse 'Auto-detect' to find recently submitted jobs.":
            "Выберите действительный файл JSON шаблонной задачи.\n\nИспользуйте «Автоопределение» для поиска недавно отправленных задач.",
        "Please add at least one cell GeoJSON file to submit.":
            "Добавьте хотя бы один файл GeoJSON ячейки для отправки.",
        "Trends.Earth data directory not found:\n{dir}":
            "Каталог данных Trends.Earth не найден:\n{dir}",
        "Please add at least 2 regional datasets to merge.":
            "Добавьте не менее 2 региональных наборов данных для объединения.",
        "This folder appears to be a '{dataset_type}' dataset, not '{expected_type}'. Add it anyway?":
            "Эта папка похоже является набором данных типа «{dataset_type}», а не «{expected_type}». Добавить всё равно?",
        "Please select a polygon layer in the QGIS layers panel first.":
            "Сначала выберите слой полигонов на панели слоёв QGIS.",
        "Could not read AOI file:\n{e}":
            "Не удалось прочитать файл AOI:\n{e}",
        "Grid generation failed:\n\n{error_msg}":
            "Ошибка генерации сетки:\n\n{error_msg}",
        "Could not load grid_preview.geojson as a QGIS layer.":
            "Не удалось загрузить grid_preview.geojson как слой QGIS.",
        "Could not export layer to GeoJSON:\n{msg}":
            "Не удалось экспортировать слой в GeoJSON:\n{msg}",
        "Could not read grid_index.json:\n{e}":
            "Не удалось прочитать grid_index.json:\n{e}",
        "Could not read template job:\n{e}":
            "Не удалось прочитать шаблонную задачу:\n{e}",
        "Batch submission failed:\n\n{error_msg}":
            "Ошибка пакетной отправки:\n\n{error_msg}",
        "An error occurred during merge:\n\n{error_msg}":
            "Произошла ошибка при объединении:\n\n{error_msg}",
        "Submit {n} cells to Trends.Earth / GEE?\n\nScript: {script_name}\nPeriod: {period}\nDelay: {delay:.1f} s\n\nSubmitted jobs appear in the Trends.Earth 'Running Jobs' panel.":
            "Отправить {n} ячеек в Trends.Earth / GEE?\n\nСкрипт: {script_name}\nПериод: {period}\nЗадержка: {delay:.1f} с\n\nОтправленные задачи отображаются на панели «Выполняющиеся задачи» Trends.Earth.",

        # Plugin menu / toolbar
        "&Trends.Earth Merger": "&Объединитель Trends.Earth",
        "Trends.Earth Regional Merger": "Региональное объединение Trends.Earth",
        "Merge regional Trends.Earth datasets": "Объединить региональные наборы данных Trends.Earth",

        # Log messages
        "Loaded {n} cells from grid_index.json": "Загружено {n} ячеек из grid_index.json",
        "Active layer exported to temp GeoJSON.": "Активный слой экспортирован во временный GeoJSON.",
        "Grid preview loaded into QGIS.": "Предпросмотр сетки загружен в QGIS.",
        "Merge cancelled by user.": "Объединение отменено пользователем.",
        "All cells submitted.": "Все ячейки отправлены.",
        "▶  Log": "▶  Журнал",
        "▼  Log": "▼  Журнал",
    },

    # ------------------------------------------------------------------ #
    # Arabic (ar)
    # ------------------------------------------------------------------ #
    "ar": {
        # Tab names
        "Prepare Grid": "إعداد الشبكة",
        "Sub-indicators Merge": "دمج المؤشرات الفرعية",
        "SDG 15.3.1 Report Merge": "دمج تقرير هدف التنمية المستدامة 15.3.1",
        "Batch Submit": "الإرسال الدُفعي",
        "Help": "مساعدة",

        # Window title
        "Trends.Earth Regional Merger": "الدامج الإقليمي لـ Trends.Earth",

        # Buttons
        "Browse...": "استعراض...",
        "Use Active Layer": "استخدام الطبقة النشطة",
        "Generate Grid": "توليد الشبكة",
        "Preview in QGIS": "معاينة في QGIS",
        "Add Folder...": "إضافة مجلد...",
        "Add from Trends.Earth data...": "إضافة من بيانات Trends.Earth...",
        "Remove Selected": "إزالة المحدد",
        "Merge Sub-indicators": "دمج المؤشرات الفرعية",
        "Merge SDG 15.3.1 Report": "دمج تقرير هدف التنمية المستدامة 15.3.1",
        "Cancel": "إلغاء",
        "Submit All Cells": "إرسال جميع الخلايا",
        "Stop": "إيقاف",
        "Auto-detect recent sub-indicator jobs": "الاكتشاف التلقائي لمهام المؤشرات الفرعية الأخيرة",
        "Load from grid_index.json...": "تحميل من grid_index.json...",
        "Add GeoJSON files...": "إضافة ملفات GeoJSON...",
        "Clear Submitted": "مسح المُرسَلة",

        # Group box titles
        "Area of Interest (country boundary)": "منطقة الاهتمام (حدود الدولة)",
        "Subdivision Mode": "وضع التقسيم",
        "Grid Parameters": "معاملات الشبكة",
        "EFT Layer Parameters": "معاملات طبقة النوع الوظيفي للنظام البيئي",
        "Output Folder": "مجلد الإخراج",
        "Regional Sub-indicators Datasets": "مجموعات بيانات المؤشرات الفرعية الإقليمية",
        "Raster Approach (applies to TIF files)": "نهج البيانات النقطية (يُطبَّق على ملفات TIF)",
        "Table Statistics — Approach 3 (applies to Excel / JSON)": "إحصاءات الجداول — النهج 3 (يُطبَّق على Excel / JSON)",
        "Regional SDG 15.3.1 Report Datasets": "مجموعات بيانات تقرير هدف التنمية المستدامة 15.3.1 الإقليمية",
        "Step 1 — Template Job (parameter configuration)": "الخطوة 1 — المهمة النموذجية (تهيئة المعاملات)",
        "Step 2 — Cell GeoJSON Files to Submit": "الخطوة 2 — ملفات GeoJSON للخلايا المراد إرسالها",
        "Step 3 — Submission Settings": "الخطوة 3 — إعدادات الإرسال",

        # Labels
        "or use QGIS layer:": "أو استخدام طبقة QGIS:",
        "Target cell area (km²):": "مساحة الخلية المستهدفة (كم²):",
        "Min cell coverage (%):": "الحد الأدنى لتغطية الخلية (%):",
        "(edge cells below this coverage are discarded)": "(خلايا الحافة التي تقل تغطيتها عن هذه القيمة تُستبعد)",
        "EFT layer:": "طبقة النوع الوظيفي للنظام البيئي:",
        "EFT class field (vector only):": "حقل فئة النوع الوظيفي للنظام البيئي (المتجهات فقط):",
        "Min patch area to keep (km²):": "الحد الأدنى لمساحة الرقعة للإبقاء عليها (كم²):",
        "Max cell area before subdivision (km², 0 = off):": "الحد الأقصى لمساحة الخلية قبل التقسيم (كم²، 0 = معطّل):",
        "  subdivide with:": "  تقسيم باستخدام:",
        "Task name:": "اسم المهمة:",
        "Job file:": "ملف المهمة:",
        "Task name prefix:": "بادئة اسم المهمة:",
        "Delay between submissions (seconds):": "التأخير بين عمليات الإرسال (بالثواني):",
        "0 cells queued": "0 خلية في قائمة الانتظار",
        "No template selected.": "لم يُحدَّد أي نموذج.",
        "Add to QGIS canvas": "إضافة إلى لوحة QGIS",
        "Automatically load merged layers into the QGIS map canvas": "تحميل الطبقات المدمجة تلقائياً في لوحة خرائط QGIS",
        "Select output folder for merged dataset...": "تحديد مجلد الإخراج لمجموعة البيانات المدمجة...",
        "Path to GeoJSON / Shapefile boundary...": "المسار إلى حدود GeoJSON / Shapefile...",
        "Path to EFT raster (.tif) or vector (.shp / .gpkg / .geojson)...": "المسار إلى بيانات نقطية لنوع النظام البيئي (.tif) أو متجهات (.shp / .gpkg / .geojson)...",
        "Leave empty to auto-detect first integer field": "اتركه فارغاً للكشف التلقائي عن أول حقل صحيح",
        "Save to ~/trends_earth_data/datasets/": "حفظ في ~/trends_earth_data/datasets/",

        # Radio buttons / checkboxes
        "Hexagonal": "سداسي",
        "Rectangular": "مستطيل",
        "EFT-based (Ecosystem Functional Types)": "قائم على الأنواع الوظيفية للنظام البيئي",
        "Hex": "سداسي",
        "Rect": "مستطيل",

        # Approach labels
        "Approach 1 — Mosaic as-is (fastest)\nDirect mosaic of all regional rasters. No recomputation.\nBest for large cells (≥ 5,000 km²) with ecologically coherent regions.":
            "النهج 1 — فسيفساء كما هي (الأسرع)\nفسيفساء مباشرة لجميع البيانات النقطية الإقليمية. بدون إعادة حساب.\nالأفضل للخلايا الكبيرة (≥ 5,000 كم²) ذات المناطق المتجانسة بيئياً.",
        "Approach 2 — Recompute Performance nationally (recommended)\nAfter mosaicing, recomputes the national 90th-percentile reference\nfor Productivity Performance. Eliminates boundary artefacts.\nRequires Mean_annual_NDVI_integral and Productivity_performance_units bands.":
            "النهج 2 — إعادة حساب الأداء على المستوى الوطني (موصى به)\nبعد إنشاء الفسيفساء، يُعيد حساب المرجع الوطني للمئين التسعين\nلأداء الإنتاجية. يُزيل التشوهات الحدودية.\nيتطلب نطاقَي Mean_annual_NDVI_integral وProductivity_performance_units.",
        "Approach 3 — Weighted area statistics (always applied to tables)\nArea totals are summed; percentages recalculated from totals.\nAlways applied to Excel and JSON outputs regardless of raster approach.":
            "النهج 3 — إحصاءات المساحة الموزونة (تُطبَّق دائماً على الجداول)\nتُجمع إجماليات المساحة؛ وتُعاد حسابات النسب المئوية من الإجماليات.\nتُطبَّق دائماً على مخرجات Excel وJSON بصرف النظر عن نهج البيانات النقطية.",

        # Description texts
        "Select regional sub-indicator dataset folders to merge.\nEach folder should contain *_Int16.tif and *_Float32.tif files.":
            "حدد مجلدات مجموعات بيانات المؤشرات الفرعية الإقليمية للدمج.\nيجب أن يحتوي كل مجلد على ملفات *_Int16.tif و*_Float32.tif.",
        "Select regional SDG 15.3.1 report dataset folders to merge.\nEach folder should contain *_baseline.tif, *_report_1.tif, etc.":
            "حدد مجلدات مجموعات بيانات تقرير هدف التنمية المستدامة 15.3.1 الإقليمية للدمج.\nيجب أن يحتوي كل مجلد على *_baseline.tif و*_report_1.tif وما إلى ذلك.",
        "Subdivide an Area of Interest into cells for parallel GEE task submission via Trends.Earth.\nEach cell is exported as a GeoJSON file ready to load as AOI in Trends.Earth.":
            "قسّم منطقة الاهتمام إلى خلايا لإرسال مهام GEE بالتوازي عبر Trends.Earth.\nيُصدَّر كل خلية كملف GeoJSON جاهز للتحميل كمنطقة اهتمام في Trends.Earth.",

        # Tooltips
        "Exports the currently selected polygon layer from the QGIS layers panel":
            "يُصدِّر طبقة المضلع المحددة حالياً من لوحة طبقات QGIS",
        "Regular flat-top hexagonal grid. Compact, no directional bias.\nRecommended for geographic grids.":
            "شبكة سداسية منتظمة بقمة مستوية. مدمجة، بدون تحيز اتجاهي.\nمُوصى بها للشبكات الجغرافية.",
        "Regular rectangular grid aligned with lat/lon. Simple, but cells\nhave slightly different areas at different latitudes.":
            "شبكة مستطيلة منتظمة محاذية لخطوط العرض/الطول. بسيطة، لكن الخلايا\nتتفاوت مساحاتها قليلاً عند خطوط عرض مختلفة.",
        "Uses an existing EFT raster or vector layer to define cell boundaries.\nEach EFT class becomes one GEE task.":
            "يستخدم طبقة بيانات نقطية أو متجهية موجودة للأنواع الوظيفية للنظام البيئي لتحديد حدود الخلايا.\nتصبح كل فئة من فئات الأنواع الوظيفية مهمة GEE واحدة.",
        "EFT patches smaller than this threshold are discarded.":
            "تُستبعد رقع الأنواع الوظيفية للنظام البيئي الأصغر من هذا الحد.",
        "If an EFT cell exceeds this area, it is subdivided into smaller hex/rect cells.":
            "إذا تجاوزت خلية الأنواع الوظيفية هذه المساحة، تُقسَّم إلى خلايا سداسية/مستطيلة أصغر.",
        "Remove cells already marked as submitted":
            "إزالة الخلايا المُعلَّمة بالفعل كمُرسَلة",

        # Progress / status messages
        "Ready": "جاهز",
        "Generating {mode_label} grid...": "جارٍ توليد شبكة {mode_label}...",
        "Grid ready: {n} cells": "الشبكة جاهزة: {n} خلية",
        "Grid generation failed": "فشل توليد الشبكة",
        "Submitting cells to GEE...": "جارٍ إرسال الخلايا إلى GEE...",
        "Stopping after current submission...": "جارٍ الإيقاف بعد الإرسال الحالي...",
        "Batch submission error": "خطأ في الإرسال الدُفعي",
        "Merge completed successfully!": "اكتمل الدمج بنجاح!",
        "Merge cancelled": "تم إلغاء الدمج",
        "Error during merge": "خطأ أثناء الدمج",
        "Cancelling...": "جارٍ الإلغاء...",
        "Starting sub-indicators merge...": "جارٍ بدء دمج المؤشرات الفرعية...",
        "Merging metadata...": "جارٍ دمج البيانات الوصفية...",
        "Starting SDG 15.3.1 report merge...": "جارٍ بدء دمج تقرير هدف التنمية المستدامة 15.3.1...",
        "Merging Excel reports (Approach 3: weighted statistics)...": "جارٍ دمج تقارير Excel (النهج 3: إحصاءات موزونة)...",
        "Merging summary statistics...": "جارٍ دمج الإحصاءات الملخصة...",
        "Merging dataset metadata...": "جارٍ دمج البيانات الوصفية لمجموعة البيانات...",
        "SDG 15.3.1 report merge complete!": "اكتمل دمج تقرير هدف التنمية المستدامة 15.3.1!",
        "Sub-indicators merge complete!": "اكتمل دمج المؤشرات الفرعية!",
        "Approach 2: recomputing Productivity Performance nationally...": "النهج 2: جارٍ إعادة حساب أداء الإنتاجية على المستوى الوطني...",

        # Message box titles
        "No Jobs Found": "لم تُعثَر على مهام",
        "Grid Ready": "الشبكة جاهزة",
        "Batch Submit Complete": "اكتمل الإرسال الدُفعي",
        "Success": "نجاح",
        "No Datasets": "لا توجد مجموعات بيانات",
        "Warning": "تحذير",
        "No AOI": "لا توجد منطقة اهتمام",
        "File Not Found": "الملف غير موجود",
        "No Output Folder": "لا يوجد مجلد إخراج",
        "Preview Not Found": "المعاينة غير موجودة",
        "No EFT Layer": "لا توجد طبقة للأنواع الوظيفية",
        "EFT File Not Found": "ملف الأنواع الوظيفية غير موجود",
        "No Template": "لا يوجد نموذج",
        "No Cells": "لا توجد خلايا",
        "Not Found": "غير موجود",
        "Not Enough Datasets": "مجموعات البيانات غير كافية",
        "No Output": "لا يوجد إخراج",
        "Type Mismatch": "عدم تطابق الأنواع",
        "No active vector layer": "لا توجد طبقة متجهات نشطة",
        "AOI Load Error": "خطأ في تحميل منطقة الاهتمام",
        "Grid Error": "خطأ في الشبكة",
        "Load Failed": "فشل التحميل",
        "Export Failed": "فشل التصدير",
        "Load Error": "خطأ في التحميل",
        "Template Error": "خطأ في النموذج",
        "Batch Submit Error": "خطأ في الإرسال الدُفعي",
        "Merge Error": "خطأ في الدمج",
        "Confirm Batch Submission": "تأكيد الإرسال الدُفعي",

        # Message box bodies
        "No recent sub-indicator job files found in:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nPlease submit at least one cell manually via the Trends.Earth plugin first.":
            "لم يُعثَر على ملفات مهام مؤشرات فرعية حديثة في:\n~/trends_earth_data/running-jobs/\n~/trends_earth_data/finished-jobs/\n\nيرجى إرسال خلية واحدة على الأقل يدوياً عبر مكوّن Trends.Earth الإضافي أولاً.",
        "Generated {n} cells.\n\nOutput folder:\n{output_dir}\n\n{perf_note}\n\nClick 'Preview in QGIS' to visualise the grid.":
            "تم توليد {n} خلية.\n\nمجلد الإخراج:\n{output_dir}\n\n{perf_note}\n\nانقر على «معاينة في QGIS» لتصور الشبكة.",
        "Submitted {n_submitted} cells to GEE.\n{n_failed} failed.\nJobs will appear in the Trends.Earth 'Running Jobs' panel.":
            "تم إرسال {n_submitted} خلية إلى GEE.\nفشلت {n_failed}.\nستظهر المهام في لوحة «المهام الجارية» في Trends.Earth.",
        "Merge completed successfully!\n\nCheck the output folder for merged files.":
            "اكتمل الدمج بنجاح!\n\nتحقق من مجلد الإخراج للاطلاع على الملفات المدمجة.",
        "Merged AOI saved as:": "تم حفظ منطقة الاهتمام المدمجة باسم:",
        "Load it in Trends.Earth as AOI to run the SDG 15.3.1 report.":
            "حمِّلها في Trends.Earth كمنطقة اهتمام لإنشاء تقرير هدف التنمية المستدامة 15.3.1.",
        "No {merge_type} datasets found in:\n{dir}":
            "لم يُعثَر على مجموعات بيانات {merge_type} في:\n{dir}",
        "Plugin not running inside QGIS.":
            "المكوّن الإضافي لا يعمل داخل QGIS.",
        "Please select an AOI file or active layer.":
            "يرجى تحديد ملف منطقة اهتمام أو طبقة نشطة.",
        "AOI file not found:\n{aoi_path}":
            "ملف منطقة الاهتمام غير موجود:\n{aoi_path}",
        "Please select an output folder.":
            "يرجى تحديد مجلد إخراج.",
        "grid_preview.geojson not found in:\n{output_dir}\n\nGenerate the grid first.":
            "لم يُعثَر على grid_preview.geojson في:\n{output_dir}\n\nيرجى توليد الشبكة أولاً.",
        "Please provide an EFT raster or vector file path.":
            "يرجى توفير مسار ملف بيانات نقطية أو متجهية للأنواع الوظيفية للنظام البيئي.",
        "EFT file not found:\n{eft_path}":
            "ملف الأنواع الوظيفية للنظام البيئي غير موجود:\n{eft_path}",
        "Please select a valid template job JSON file.\n\nUse 'Auto-detect' to find recently submitted jobs.":
            "يرجى تحديد ملف JSON صالح لمهمة نموذجية.\n\nاستخدم «الاكتشاف التلقائي» للعثور على المهام المُرسَلة مؤخراً.",
        "Please add at least one cell GeoJSON file to submit.":
            "يرجى إضافة ملف GeoJSON واحد على الأقل لخلية للإرسال.",
        "Trends.Earth data directory not found:\n{dir}":
            "لم يُعثَر على دليل بيانات Trends.Earth:\n{dir}",
        "Please add at least 2 regional datasets to merge.":
            "يرجى إضافة مجموعتَي بيانات إقليميتَين على الأقل للدمج.",
        "This folder appears to be a '{dataset_type}' dataset, not '{expected_type}'. Add it anyway?":
            "يبدو أن هذا المجلد مجموعة بيانات من نوع «{dataset_type}» وليس «{expected_type}». هل تريد إضافته على أي حال؟",
        "Please select a polygon layer in the QGIS layers panel first.":
            "يرجى تحديد طبقة مضلعات في لوحة طبقات QGIS أولاً.",
        "Could not read AOI file:\n{e}":
            "تعذّر قراءة ملف منطقة الاهتمام:\n{e}",
        "Grid generation failed:\n\n{error_msg}":
            "فشل توليد الشبكة:\n\n{error_msg}",
        "Could not load grid_preview.geojson as a QGIS layer.":
            "تعذّر تحميل grid_preview.geojson كطبقة QGIS.",
        "Could not export layer to GeoJSON:\n{msg}":
            "تعذّر تصدير الطبقة إلى GeoJSON:\n{msg}",
        "Could not read grid_index.json:\n{e}":
            "تعذّر قراءة grid_index.json:\n{e}",
        "Could not read template job:\n{e}":
            "تعذّر قراءة المهمة النموذجية:\n{e}",
        "Batch submission failed:\n\n{error_msg}":
            "فشل الإرسال الدُفعي:\n\n{error_msg}",
        "An error occurred during merge:\n\n{error_msg}":
            "حدث خطأ أثناء الدمج:\n\n{error_msg}",
        "Submit {n} cells to Trends.Earth / GEE?\n\nScript: {script_name}\nPeriod: {period}\nDelay: {delay:.1f} s\n\nSubmitted jobs appear in the Trends.Earth 'Running Jobs' panel.":
            "هل تريد إرسال {n} خلية إلى Trends.Earth / GEE؟\n\nالبرنامج النصي: {script_name}\nالفترة: {period}\nالتأخير: {delay:.1f} ث\n\nتظهر المهام المُرسَلة في لوحة «المهام الجارية» في Trends.Earth.",

        # Plugin menu / toolbar
        "&Trends.Earth Merger": "&دامج Trends.Earth",
        "Trends.Earth Regional Merger": "الدامج الإقليمي لـ Trends.Earth",
        "Merge regional Trends.Earth datasets": "دمج مجموعات البيانات الإقليمية لـ Trends.Earth",

        # Log messages
        "Loaded {n} cells from grid_index.json": "تم تحميل {n} خلية من grid_index.json",
        "Active layer exported to temp GeoJSON.": "تم تصدير الطبقة النشطة إلى GeoJSON مؤقت.",
        "Grid preview loaded into QGIS.": "تم تحميل معاينة الشبكة في QGIS.",
        "Merge cancelled by user.": "تم إلغاء الدمج من قِبَل المستخدم.",
        "All cells submitted.": "تم إرسال جميع الخلايا.",
        "▶  Log": "▶  السجل",
        "▼  Log": "▼  السجل",
    },
}
