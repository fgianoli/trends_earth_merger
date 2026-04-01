# Note : traduction automatique — pour l'original voir README.md

# Trends.Earth Regional Merger

**Plugin QGIS — v1.2.0**

Un plugin QGIS pour découper les charges de travail Trends.Earth des grands pays
en tâches Google Earth Engine gérables et fusionner les résultats régionaux
en un jeu de données national unique et statistiquement cohérent.

---

## Pourquoi Ce Plugin Existe

[Trends.Earth](https://trends.earth) calcule les indicateurs de l'ODD 15.3.1
(Neutralité en matière de dégradation des terres) via Google Earth Engine (GEE).
Pour les pays de très grande superficie (Russie, Canada, Brésil, Chine, …),
une seule tâche GEE dépasse les limites de délai d'expiration de la plateforme
et échoue.

La solution habituelle consiste à **diviser le pays en régions plus petites** et
à exécuter chacune comme une tâche GEE distincte. Ce plugin prend en charge
les deux extrémités de ce flux de travail :

1. **Préparer la grille** — découpe les frontières du pays en cellules hexagonales
   ou rectangulaires et exporte chaque cellule sous forme de fichier GeoJSON prêt
   à charger dans Trends.Earth comme zone d'intérêt (AOI).
2. **Fusionner** — une fois toutes les tâches GEE terminées et les résultats
   téléchargés, fusionne les résultats régionaux en un seul jeu de données
   national.

> **Important** : ce plugin fonctionne *avec* Trends.Earth et GEE, et non à
> leur place. Tous les calculs d'indicateurs s'effectuent toujours dans GEE via
> Trends.Earth.

---

## Installation

1. Copiez le dossier `trends_earth_merger/` dans le répertoire des plugins QGIS :
   ```
   Windows : %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\
   Linux   : ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
   macOS   : ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/
   ```
2. Dans QGIS, allez dans **Extensions → Installer/Gérer les extensions**, trouvez
   *Trends.Earth Regional Merger* et activez-le.
3. Le plugin apparaît sous **Extensions → Trends.Earth Merger → Open Merger**.

**Dépendances** (fournies avec QGIS / OSGeo4W) :
- GDAL (mosaïquage raster) — toujours disponible dans QGIS
- `openpyxl` (fusion Excel) — installez si absent : `pip install openpyxl`
- NumPy (recalcul de l'Approche 2) — disponible dans OSGeo4W

---

## Flux de Travail Complet

### Étape 1 — Préparer la Grille

1. Chargez les limites de votre pays dans QGIS (n'importe quelle couche
   polygonale, un GeoJSON ou un shapefile).
2. Ouvrez le plugin et allez dans l'onglet **Prepare Grid**.
3. Sélectionnez l'AOI (chemin de fichier ou couche QGIS active).
4. Définissez la **superficie cible de cellule** (km²). Consultez le
   [guide de taille de cellule](#guide-de-taille-de-cellule) ci-dessous.
5. Choisissez une grille **Hexagonale** (recommandée) ou **Rectangulaire**.
6. Définissez le dossier de sortie et cliquez sur **Generate Grid**.
7. Cliquez sur **Preview in QGIS** pour visualiser la grille sur la carte.

Fichiers écrits dans le dossier de sortie :

| Fichier | Description |
|---------|-------------|
| `te_cell_001.geojson` … `te_cell_NNN.geojson` | Un fichier par cellule — chargez chacun comme AOI dans Trends.Earth |
| `grid_index.json` | Résumé de toutes les cellules (superficie, centre, couverture, notes de flux de travail) |
| `grid_preview.geojson` | Toutes les cellules en un seul FeatureCollection pour la prévisualisation QGIS |

### Étape 2 — Soumettre une Tâche Modèle

Avant la soumission par lot, soumettez **une cellule manuellement** pour créer
un fichier de tâche modèle :

1. Ouvrez Trends.Earth dans QGIS.
2. Allez dans **SDG 15.3.1 → Calculate Sub-indicators**.
3. Lorsque la zone d'intérêt vous est demandée, choisissez **Load from file** et
   sélectionnez `te_cell_001.geojson`.
4. Configurez tous les paramètres (période, options du jeu de données, etc.) et
   soumettez.
5. Trends.Earth enregistre le travail dans `~/trends_earth_data/running-jobs/`.

### Étape 3 — Soumettre en Lot les Cellules Restantes

Utilisez l'onglet **Batch Submit** pour automatiser les N−1 soumissions restantes :

1. Ouvrez le plugin → onglet **Batch Submit**.
2. Cliquez sur **Auto-detect** pour charger automatiquement la tâche modèle la
   plus récente (ou sur **Browse…** pour sélectionner manuellement le JSON de
   la tâche).
3. Cliquez sur **Add cells from grid folder…** et sélectionnez le dossier où
   vous avez généré les cellules à l'Étape 1.
4. Définissez le **préfixe du nom de tâche** et le **délai entre soumissions**
   (par défaut 2 s).
5. Cliquez sur **Submit All Cells**. La liste se met à jour en temps réel :
   - ⏳ en attente / en cours
   - ✓ soumis (vert) — affiche l'identifiant de la tâche GEE
   - ✗ échec (rouge) — affiche le message d'erreur

### Étape 4 — Fusionner les Résultats Régionaux

Une fois tous les jeux de données régionaux téléchargés :

1. Ouvrez le plugin et allez dans l'onglet **Sub-indicators Merge** ou
   **SDG 15.3.1 Report Merge**.
2. Cliquez sur **Add Folder** pour chaque dossier de jeu de données régional.
3. Sélectionnez l'**Approche d'Agrégation** (voir ci-dessous).
4. Choisissez un dossier de sortie et cliquez sur **Merge**.

---

## Approches d'Agrégation

### Approche 1 — Mosaïque Telle Quelle *(la plus rapide)*

Assemble directement tous les rasters régionaux sans aucun recalcul.

**Quand l'utiliser :**
- Les régions sont écologiquement cohérentes (chacune couvre un biome ou une
  zone climatique distincte).
- Les cellules sont grandes (≥ 5 000 km²) de sorte que la distribution de
  référence GEE est stable.

### Approche 2 — Recalcul de la Performance à l'Échelle Nationale *(recommandée pour les petites cellules)*

Après la mosaïque, recalcule le sous-indicateur de Performance de la Productivité
en utilisant le **90e percentile national** comme référence.

**Quand l'utiliser :**
- Fusion à usage général lorsque des résultats de Performance cohérents à
  l'échelle nationale sont nécessaires.
- Petites cellules (< 5 000 km²) où la distribution de référence par cellule
  est instable.

### Approche 3 — Statistiques de Superficie Pondérée *(toujours appliquée)*

Pour les **tableaux récapitulatifs Excel** et les **statistiques JSON**, les
totaux de superficie sont **additionnés** et les colonnes de pourcentage sont
**recalculées** à partir des totaux additionnés.

| Métrique | Opération |
|----------|-----------|
| Superficie (km²) | SOMME |
| Comptage de population | SOMME |
| Pourcentage (% dégradé, etc.) | RECALCULÉ à partir des superficies additionnées |

---

## Guide de Taille de Cellule

| Superficie de cellule | Qualité de la performance | Recommandation |
|-----------------------|--------------------------|----------------|
| ≥ 5 000 km² | Référence stable | Sûr pour tous les sous-indicateurs |
| 1 000 – 5 000 km² | Biais mineur possible | Acceptable ; utilisez l'Approche 2 après la fusion |
| < 500 km² | Référence instable | Déconseillé |

---

## Utilisation en Console (PyQGIS)

```python
# Fusionner les sous-indicateurs
from trends_earth_merger.raster_merger import merge_subindicators
result = merge_subindicators(
    ['/path/to/region1', '/path/to/region2'],
    '/path/to/output'
)

# Approche 2 : recalculer la Performance à l'échelle nationale après la fusion
from trends_earth_merger.performance_recompute import recompute_performance
stats = recompute_performance('/path/to/output/merged_Int16.tif')

# Générer une grille hexagonale
from trends_earth_merger.grid_generator import GridGenerator
gen = GridGenerator()
cells = gen.generate(aoi_geojson=my_polygon, target_area_km2=10_000)
gen.export(cells, output_dir='/path/to/cells')
```

---

## Licence

Licence MIT — voir le fichier [LICENSE](LICENSE).

## Auteur

GISWork — info@giswork.com
