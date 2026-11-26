# -*- coding: utf-8 -*-
"""Einfache Übersetzung: Texte im Code sind deutsch, EN-Wörterbuch für alle anderen Sprachen."""

from qgis.core import QgsSettings
from qgis.PyQt.QtCore import QLocale

EN = {
    "Schutzzonen-Check": "Protection Zone Check",
    "Schutzzonen-Check …": "Protection Zone Check …",
    "Netzobjekte in Schutz- oder anderen Zonen auflisten":
        "List network objects inside protection or other zones",
    "Eingaben": "Inputs",
    "Zonen-Layer (Polygone):": "Zone layer (polygons):",
    "Feld Zonenname:": "Zone name field:",
    "Nur ausgewählte Zonen": "Selected zones only",
    "Linien-Layer (optional):": "Line layer (optional):",
    "ID-Feld Linien:": "Line ID field:",
    "Punkt-Layer (optional):": "Point layer (optional):",
    "ID-Feld Punkte:": "Point ID field:",
    "Ergebnislayer zum Projekt hinzufügen": "Add result layers to the project",
    "Prüfung starten": "Run check",
    "Exportieren …": "Export …",
    "Schließen": "Close",
    "Übersicht je Zone": "Summary per zone",
    "Objekte in Zonen": "Objects in zones",
    "Zone": "Zone",
    "Anzahl Linien": "Number of lines",
    "Länge in Zone [m]": "Length in zone [m]",
    "Anzahl Punkte": "Number of points",
    "Art": "Type",
    "Objekt-ID": "Object ID",
    "Gesamtlänge [m]": "Total length [m]",
    "Anteil [%]": "Share [%]",
    "Linie": "Line",
    "Punkt": "Point",
    "Doppelklick auf eine Zeile zoomt zum Objekt.": "Double-click a row to zoom to the object.",
    "Bitte einen Zonen-Layer und ein Feld für den Zonennamen wählen.":
        "Please select a zone layer and a zone name field.",
    "Bitte mindestens einen Linien- oder Punkt-Layer wählen.":
        "Please select at least one line or point layer.",
    "Der Zonen-Layer hat ein geografisches KBS ({crs}). Längen werden in Grad berechnet – bitte ein projiziertes KBS (z. B. EPSG:25832) verwenden.":
        "The zone layer has a geographic CRS ({crs}). Lengths are calculated in degrees – please use a projected CRS (e.g. EPSG:25832).",
    "Keine Zonen gefunden (leer oder keine Auswahl).": "No zones found (empty or no selection).",
    "{zones} Zonen geprüft: {lines} von {lines_total} Linien und {points} von {points_total} Punkten liegen in Zonen ({rows} Treffer).":
        "{zones} zones checked: {lines} of {lines_total} lines and {points} of {points_total} points are inside zones ({rows} hits).",
    "Schutzzonen-Check – Linien in Zonen": "Protection Zone Check – lines in zones",
    "Schutzzonen-Check – Punkte in Zonen": "Protection Zone Check – points in zones",
    "Schutzzonen-Check – Übersicht": "Protection Zone Check – summary",
    "Ergebnis exportieren": "Export result",
    "Bitte zuerst die Prüfung starten.": "Please run the check first.",
    "GeoPackage (*.gpkg);;Excel (*.xlsx);;CSV (*.csv)": "GeoPackage (*.gpkg);;Excel (*.xlsx);;CSV (*.csv)",
    "Export gespeichert: {path}": "Export saved: {path}",
    "Export fehlgeschlagen: {msg}": "Export failed: {msg}",
    "Geometrie von Objekt {fid} konnte nicht gelesen werden und wurde übersprungen.":
        "Geometry of feature {fid} could not be read and was skipped.",
}


def _is_german():
    settings = QgsSettings()
    locale = settings.value("locale/userLocale", "") or ""
    if not locale:
        locale = QLocale.system().name()
    return str(locale)[:2].lower() == "de"


GERMAN = _is_german()


def tr(text, **kwargs):
    result = text if GERMAN else EN.get(text, text)
    if kwargs:
        result = result.format(**kwargs)
    return result
