# QGIS Schutzzonen-Check – Network Objects in Protection Zones

[English](#english) | [Deutsch](#deutsch)

<a id="english"></a>
**Schutzzonen-Check** is a QGIS plugin (Python / PyQGIS), published in the [official QGIS Plugin Repository](https://plugins.qgis.org/plugins/schutzzonen_check/), that lists all **pipes/cables and network points inside protection zones** or any other polygon zones – for example water protection areas, nature reserves or railway protection strips. Lines are clipped at the zone boundary, so the plugin gives the exact length inside each zone, the share of the total length and the number of points per zone. The geometry is calculated in pure Python – no Shapely, GEOS calls or other extra libraries are needed, so the core logic runs and can be tested without QGIS.

![Test result preview](images/00_testergebnis_vorschau.png)

---

## Functions

| Function | Description |
|---|---|
| Zones | Any polygon layer (also multipolygons and polygons with holes); a field defines the zone name; optionally only selected zones |
| Lines | Optional line layer; every line is clipped at the zone boundary → length in zone, total length and share in % |
| Points | Optional point layer (e.g. valves, hydrants); the zone boundary counts as inside, a point in a hole is outside |
| Overlapping zones | An object inside two zones is listed once per zone |
| Coordinate systems | Line and point layers are transformed into the CRS of the zone layer; warning for a geographic CRS |
| Summary | Per zone: number of lines, length in zone [m], number of points |
| Result layers | Memory layers *Protection Zone Check – lines / points in zones* (clipped geometries) with categorized styling by zone, plus a summary table |
| Result table | Summary per zone and list of all objects in zones; double-click zooms to the feature |
| Export | GeoPackage, Excel (XLSX) or CSV via `QgsVectorFileWriter.writeAsVectorFormatV3` |
| Language | German or English, depending on the QGIS locale |

## Test result

Test data: `testdata/schutzzonen_testdaten.gpkg` (EPSG:25832, fictitious area in Essen, no real data) with the layers `schutzzonen` (3 zones, field `zone_name`: *Wasserschutzzone II* = multipolygon with 2 parts, *Naturschutzgebiet* = polygon with a hole, *Bahn-Schutzstreifen* = overlaps the nature reserve), `leitungen` (7 lines, ID field `leitung_id`, W-006 = multi-line) and `netzpunkte` (7 points, ID field `objekt_id`, S-02 deliberately inside the hole).

| Zone | Lines | Length in zone | Lines in zone | Points | Points in zone |
|---|---|---|---|---|---|
| Wasserschutzzone II | 4 | **750.71 m** | W-001 (400 m), W-002 (200 m), W-006 (80 m), W-007 (70.71 m) | **2** | S-01, H-06 |
| Naturschutzgebiet | 2 | **650.00 m** | W-003 (300 m, crosses the hole), W-004 (350 m) | **2** | S-03, S-04 |
| Bahn-Schutzstreifen | 2 | **80.00 m** | W-004 (40 m), W-006 (40 m) | **2** | S-04, H-07 |

Total: **14 hits** (8 line hits, 6 point hits); 6 of 7 lines and 5 of 7 points lie in zones. Outside all zones: W-005, S-02 (in the hole), H-05. The core logic (`core.py`) was tested with these data in pure Python and all lengths were checked against Shapely (`intersection().length`) with identical results; all `.py` files were checked with `py_compile`.

## Installation

**From the QGIS Plugin Repository (recommended):** QGIS → **Plugins → Manage and Install Plugins → All** → search for **Schutzzonen-Check** → **Install Plugin**

**From ZIP:**
1. Download `schutzzonen_check.zip` (or zip the folder `schutzzonen_check/`).
2. QGIS → *Plugins → Manage and Install Plugins → Install from ZIP*.
3. Start via *Vector → Protection Zone Check* or the toolbar button.

## Repository structure

```
QGIS-Protection-Zone-Check/
├── schutzzonen_check/
│   ├── __init__.py            # classFactory
│   ├── schutzzonen_check.py   # main class: menu, toolbar, result layers, table, export
│   ├── core.py                # clipping and point-in-polygon in pure Python (testable without QGIS)
│   ├── dialog.py              # input and result dialog (no .ui file)
│   ├── i18n.py                # German/English texts
│   ├── metadata.txt
│   ├── icon.png
│   └── LICENSE
├── testdata/
│   └── schutzzonen_testdaten.gpkg
├── images/
│   └── 00_testergebnis_vorschau.png
├── README.md
└── LICENSE
```

## Tools

QGIS 3.28 – 4.x · PyQGIS · Python 3 (line clipping and ray casting in pure Python) · Qt (PyQt5/PyQt6) · GeoPackage · Matplotlib (preview)

## License

MIT – see [LICENSE](LICENSE).

---
---
<a id="deutsch"></a>
# Deutsch

**Schutzzonen-Check** ist ein QGIS-Plugin (Python / PyQGIS), veröffentlicht im [offiziellen QGIS-Plugin-Repository](https://plugins.qgis.org/plugins/schutzzonen_check/), das alle **Leitungen und Netzpunkte innerhalb von Schutzzonen** oder anderen Polygon-Zonen auflistet – zum Beispiel Wasserschutzgebiete, Naturschutzgebiete oder Bahn-Schutzstreifen. Linien werden an der Zonengrenze geschnitten. So liefert das Plugin die genaue Länge in jeder Zone, den Anteil an der Gesamtlänge und die Anzahl der Punkte je Zone. Die Geometrie wird in reinem Python berechnet – ohne Shapely, GEOS-Aufrufe oder andere zusätzliche Bibliotheken, daher läuft und testet sich die Kernlogik auch ohne QGIS.

![Vorschau Testergebnis](images/00_testergebnis_vorschau.png)

---

## Funktionen

| Funktion | Beschreibung |
|---|---|
| Zonen | Beliebiger Polygonlayer (auch Multipolygone und Polygone mit Loch); ein Feld bestimmt den Zonennamen; optional nur ausgewählte Zonen |
| Linien | Optionaler Linienlayer; jede Leitung wird an der Zonengrenze geschnitten → Länge in Zone, Gesamtlänge und Anteil in % |
| Punkte | Optionaler Punktlayer (z. B. Schieber, Hydranten); der Zonenrand zählt als innerhalb, ein Punkt im Loch liegt außerhalb |
| Überlappende Zonen | Ein Objekt in zwei Zonen wird je Zone einmal aufgeführt |
| Koordinatensysteme | Linien- und Punktlayer werden in das KBS des Zonenlayers transformiert; Warnung bei geografischem KBS |
| Übersicht | Je Zone: Anzahl Linien, Länge in Zone [m], Anzahl Punkte |
| Ergebnislayer | Memory-Layer *Schutzzonen-Check – Linien / Punkte in Zonen* (geschnittene Geometrien) mit kategorisierter Darstellung nach Zone, dazu eine Übersichtstabelle |
| Ergebnistabelle | Übersicht je Zone und Liste aller Objekte in Zonen; Doppelklick zoomt zum Objekt |
| Export | GeoPackage, Excel (XLSX) oder CSV über `QgsVectorFileWriter.writeAsVectorFormatV3` |
| Sprache | Deutsch oder Englisch, je nach QGIS-Sprache |

## Testergebnis

Testdaten: `testdata/schutzzonen_testdaten.gpkg` (EPSG:25832, fiktives Gebiet in Essen, keine echten Daten) mit den Layern `schutzzonen` (3 Zonen, Feld `zone_name`: *Wasserschutzzone II* = Multipolygon mit 2 Teilen, *Naturschutzgebiet* = Polygon mit Loch, *Bahn-Schutzstreifen* = überlappt das Naturschutzgebiet), `leitungen` (7 Leitungen, ID-Feld `leitung_id`, W-006 = Multilinie) und `netzpunkte` (7 Punkte, ID-Feld `objekt_id`, S-02 absichtlich im Loch).

| Zone | Linien | Länge in Zone | Linien in der Zone | Punkte | Punkte in der Zone |
|---|---|---|---|---|---|
| Wasserschutzzone II | 4 | **750,71 m** | W-001 (400 m), W-002 (200 m), W-006 (80 m), W-007 (70,71 m) | **2** | S-01, H-06 |
| Naturschutzgebiet | 2 | **650,00 m** | W-003 (300 m, quert das Loch), W-004 (350 m) | **2** | S-03, S-04 |
| Bahn-Schutzstreifen | 2 | **80,00 m** | W-004 (40 m), W-006 (40 m) | **2** | S-04, H-07 |

Gesamt: **14 Treffer** (8 Linien-Treffer, 6 Punkt-Treffer); 6 von 7 Leitungen und 5 von 7 Punkten liegen in Zonen. Außerhalb aller Zonen: W-005, S-02 (im Loch), H-05. Die Kernlogik (`core.py`) wurde mit diesen Daten in reinem Python getestet und alle Längen wurden mit Shapely (`intersection().length`) kontrolliert – gleiche Ergebnisse; alle `.py`-Dateien wurden mit `py_compile` geprüft.

## Installation

**Aus dem QGIS-Plugin-Repository (empfohlen):** QGIS → **Erweiterungen → Erweiterungen verwalten und installieren → Alle** → nach **Schutzzonen-Check** suchen → **Erweiterung installieren**

**Aus ZIP:**
1. `schutzzonen_check.zip` herunterladen (oder den Ordner `schutzzonen_check/` zippen).
2. QGIS → *Erweiterungen → Erweiterungen verwalten und installieren → Aus ZIP installieren*.
3. Start über *Vektor → Schutzzonen-Check* oder den Knopf in der Werkzeugleiste.

## Repository-Struktur

```
QGIS-Protection-Zone-Check/
├── schutzzonen_check/
│   ├── __init__.py            # classFactory
│   ├── schutzzonen_check.py   # Hauptklasse: Menü, Werkzeugleiste, Ergebnislayer, Tabelle, Export
│   ├── core.py                # Schneiden und Punkt-in-Polygon in reinem Python (ohne QGIS testbar)
│   ├── dialog.py              # Eingabe- und Ergebnisdialog (ohne .ui-Datei)
│   ├── i18n.py                # Texte Deutsch/Englisch
│   ├── metadata.txt
│   ├── icon.png
│   └── LICENSE
├── testdata/
│   └── schutzzonen_testdaten.gpkg
├── images/
│   └── 00_testergebnis_vorschau.png
├── README.md
└── LICENSE
```

## Werkzeuge

QGIS 3.28 – 4.x · PyQGIS · Python 3 (Linien-Schnitt und Ray-Casting in reinem Python) · Qt (PyQt5/PyQt6) · GeoPackage · Matplotlib (Vorschau)

## Lizenz

MIT – siehe [LICENSE](LICENSE).
