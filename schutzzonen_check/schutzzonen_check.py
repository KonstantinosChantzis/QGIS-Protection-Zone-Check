# -*- coding: utf-8 -*-
"""Schutzzonen-Check – Hauptklasse des QGIS-Plugins."""

import os

from qgis.core import (
    Qgis, QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY,
    QgsCoordinateTransform, QgsFeatureRequest, QgsVectorFileWriter,
    QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsSymbol,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon, QColor
from qgis.PyQt.QtWidgets import QFileDialog, QTableWidgetItem, QMessageBox

try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction

from . import core
from .dialog import SchutzzonenDialog
from .i18n import tr

try:
    WRITER_NO_ERROR = QgsVectorFileWriter.WriterError.NoError
except AttributeError:
    WRITER_NO_ERROR = QgsVectorFileWriter.NoError

try:
    OVERWRITE_FILE = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile
    OVERWRITE_LAYER = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
except AttributeError:
    OVERWRITE_FILE = QgsVectorFileWriter.CreateOrOverwriteFile
    OVERWRITE_LAYER = QgsVectorFileWriter.CreateOrOverwriteLayer

try:
    LEVEL_SUCCESS = Qgis.MessageLevel.Success
    LEVEL_WARNING = Qgis.MessageLevel.Warning
    LEVEL_CRITICAL = Qgis.MessageLevel.Critical
except AttributeError:
    LEVEL_SUCCESS = Qgis.Success
    LEVEL_WARNING = Qgis.Warning
    LEVEL_CRITICAL = Qgis.Critical

try:
    USER_ROLE = Qt.ItemDataRole.UserRole
    ALIGN_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
except AttributeError:
    USER_ROLE = Qt.UserRole
    ALIGN_RIGHT = Qt.AlignRight | Qt.AlignVCenter

ZONE_COLORS = [
    "#1f78b4", "#e31a1c", "#33a02c", "#ff7f00", "#6a3d9a",
    "#b15928", "#a6cee3", "#fb9a99", "#b2df8a", "#fdbf6f",
]


def _clean(value):
    """Feldwert als Text; NULL (QGIS 3 und 4) wird zu leerem Text."""
    if value is None:
        return ""
    if hasattr(value, "isNull") and value.isNull():
        return ""
    return str(value)


class SchutzzonenCheckPlugin:

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action = None
        self.dialog = None
        self.result = None
        self.result_crs = None
        self.layers = {}
        self.row_geometries = []

    # ------------------------------------------------------------------
    # Menü und Werkzeugleiste
    # ------------------------------------------------------------------
    def initGui(self):
        icon = QIcon(os.path.join(self.plugin_dir, "icon.png"))
        self.action = QAction(icon, tr("Schutzzonen-Check …"), self.iface.mainWindow())
        self.action.setToolTip(tr("Netzobjekte in Schutz- oder anderen Zonen auflisten"))
        self.action.triggered.connect(self.run)
        self.iface.addPluginToVectorMenu(tr("Schutzzonen-Check"), self.action)
        self.iface.addToolBarIcon(self.action)

    def unload(self):
        self.iface.removePluginVectorMenu(tr("Schutzzonen-Check"), self.action)
        self.iface.removeToolBarIcon(self.action)
        if self.dialog is not None:
            self.dialog.close()
            self.dialog = None

    def run(self):
        if self.dialog is None:
            self.dialog = SchutzzonenDialog(self.iface.mainWindow())
            self.dialog.run_button.clicked.connect(self.check)
            self.dialog.export_button.clicked.connect(self.export)
            self.dialog.detail_table.cellDoubleClicked.connect(self.zoom_to_row)
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    # ------------------------------------------------------------------
    # Geometrien in reine Python-Koordinaten umwandeln
    # ------------------------------------------------------------------
    @staticmethod
    def _straight(geom):
        g = QgsGeometry(geom)
        g.convertToStraightSegment()
        return g

    @staticmethod
    def _polygons(geom):
        polys = geom.asMultiPolygon() if geom.isMultipart() else [geom.asPolygon()]
        return [[[(p.x(), p.y()) for p in ring] for ring in poly] for poly in polys if poly]

    @staticmethod
    def _lines(geom):
        parts = geom.asMultiPolyline() if geom.isMultipart() else [geom.asPolyline()]
        return [[(p.x(), p.y()) for p in part] for part in parts if len(part) >= 2]

    @staticmethod
    def _points(geom):
        pts = geom.asMultiPoint() if geom.isMultipart() else [geom.asPoint()]
        return [(p.x(), p.y()) for p in pts]

    def _read_objects(self, layer, id_field, dest_crs, kind):
        transform = None
        if layer.crs() != dest_crs:
            transform = QgsCoordinateTransform(layer.crs(), dest_crs, QgsProject.instance())
        objects = []
        for feat in layer.getFeatures():
            geom = feat.geometry()
            if geom is None or geom.isEmpty():
                continue
            geom = self._straight(geom)
            if transform is not None:
                geom.transform(transform)
            obj_id = _clean(feat[id_field]) if id_field else ""
            obj_id = obj_id or str(feat.id())
            if kind == "line":
                parts = self._lines(geom)
                if parts:
                    objects.append({"fid": feat.id(), "obj_id": obj_id, "parts": parts})
            else:
                pts = self._points(geom)
                if pts:
                    objects.append({"fid": feat.id(), "obj_id": obj_id, "points": pts})
        return objects

    # ------------------------------------------------------------------
    # Ablauf der Prüfung
    # ------------------------------------------------------------------
    def check(self):
        dlg = self.dialog
        zone_layer = dlg.zone_layer.currentLayer()
        zone_field = dlg.zone_field.currentField()
        line_layer = dlg.line_layer.currentLayer()
        point_layer = dlg.point_layer.currentLayer()

        if zone_layer is None or not zone_field:
            QMessageBox.warning(dlg, tr("Schutzzonen-Check"),
                                tr("Bitte einen Zonen-Layer und ein Feld für den Zonennamen wählen."))
            return
        if line_layer is None and point_layer is None:
            QMessageBox.warning(dlg, tr("Schutzzonen-Check"),
                                tr("Bitte mindestens einen Linien- oder Punkt-Layer wählen."))
            return
        dlg.save_settings()

        crs = zone_layer.crs()
        if crs.isGeographic():
            self.iface.messageBar().pushMessage(
                tr("Schutzzonen-Check"),
                tr("Der Zonen-Layer hat ein geografisches KBS ({crs}). Längen werden in Grad berechnet – bitte ein projiziertes KBS (z. B. EPSG:25832) verwenden.",
                   crs=crs.authid()),
                level=LEVEL_WARNING, duration=10)

        if dlg.only_selected.isChecked():
            request = QgsFeatureRequest().setFilterFids(zone_layer.selectedFeatureIds())
            zone_features = zone_layer.getFeatures(request)
        else:
            zone_features = zone_layer.getFeatures()

        zones = []
        for feat in zone_features:
            geom = feat.geometry()
            if geom is None or geom.isEmpty():
                continue
            polygons = self._polygons(self._straight(geom))
            if not polygons:
                self.iface.messageBar().pushMessage(
                    tr("Schutzzonen-Check"),
                    tr("Geometrie von Objekt {fid} konnte nicht gelesen werden und wurde übersprungen.",
                       fid=feat.id()),
                    level=LEVEL_WARNING, duration=6)
                continue
            zones.append({"fid": feat.id(), "name": _clean(feat[zone_field]),
                          "polygons": polygons})
        if not zones:
            QMessageBox.warning(dlg, tr("Schutzzonen-Check"),
                                tr("Keine Zonen gefunden (leer oder keine Auswahl)."))
            return

        lines = self._read_objects(line_layer, dlg.line_field.currentField(), crs, "line") \
            if line_layer is not None else []
        points = self._read_objects(point_layer, dlg.point_field.currentField(), crs, "point") \
            if point_layer is not None else []

        self.result = core.check_zones(zones, lines, points)
        self.result_crs = crs
        self._build_layers()
        self._fill_tables()

        t = self.result["totals"]
        message = tr("{zones} Zonen geprüft: {lines} von {lines_total} Linien und {points} von {points_total} Punkten liegen in Zonen ({rows} Treffer).",
                     zones=t["zones"], lines=t["lines_in_zones"], lines_total=t["lines"],
                     points=t["points_in_zones"], points_total=t["points"], rows=t["detail_rows"])
        dlg.status_label.setText(message)
        dlg.export_button.setEnabled(True)
        self.iface.messageBar().pushMessage(tr("Schutzzonen-Check"), message,
                                            level=LEVEL_SUCCESS, duration=6)

    # ------------------------------------------------------------------
    # Ergebnislayer (Memory-Layer, kategorisiert nach Zone)
    # ------------------------------------------------------------------
    def _build_layers(self):
        project = QgsProject.instance()
        for layer_id in [lyr.id() for lyr in self.layers.values()
                         if lyr is not None]:
            if project.mapLayer(layer_id) is not None:
                project.removeMapLayer(layer_id)
        self.layers = {}

        fields = ("&field=zone:string(150)&field=zone_fid:long&field=obj_id:string(150)"
                  "&field=src_fid:long")
        line_layer = QgsVectorLayer(
            "MultiLineString?" + fields[1:] +
            "&field=len_in_m:double&field=len_tot_m:double&field=share_pct:double&index=yes",
            tr("Schutzzonen-Check – Linien in Zonen"), "memory")
        point_layer = QgsVectorLayer(
            "MultiPoint?" + fields[1:] + "&index=yes",
            tr("Schutzzonen-Check – Punkte in Zonen"), "memory")
        summary_layer = QgsVectorLayer(
            "None?field=zone:string(150)&field=n_lines:integer&field=len_m:double"
            "&field=n_points:integer",
            tr("Schutzzonen-Check – Übersicht"), "memory")
        line_layer.setCrs(self.result_crs)
        point_layer.setCrs(self.result_crs)

        line_feats, point_feats = [], []
        for d in self.result["details"]:
            if d["kind"] == "line":
                f = QgsFeature(line_layer.fields())
                f.setGeometry(QgsGeometry.fromMultiPolylineXY(
                    [[QgsPointXY(x, y) for (x, y) in part] for part in d["parts"]]))
                f.setAttributes([d["zone"], d["zone_fid"], d["obj_id"], d["fid"],
                                 round(d["length_in"], 2), round(d["length_total"], 2),
                                 round(d["share_pct"], 1)])
                line_feats.append(f)
            else:
                f = QgsFeature(point_layer.fields())
                f.setGeometry(QgsGeometry.fromMultiPointXY(
                    [QgsPointXY(x, y) for (x, y) in d["parts"]]))
                f.setAttributes([d["zone"], d["zone_fid"], d["obj_id"], d["fid"]])
                point_feats.append(f)
        line_layer.dataProvider().addFeatures(line_feats)
        point_layer.dataProvider().addFeatures(point_feats)

        summary_feats = []
        for s in self.result["summary"]:
            f = QgsFeature(summary_layer.fields())
            f.setAttributes([s["zone"], s["n_lines"], round(s["length"], 2), s["n_points"]])
            summary_feats.append(f)
        summary_layer.dataProvider().addFeatures(summary_feats)

        zone_names = [s["zone"] for s in self.result["summary"]]
        for layer, width in ((line_layer, 1.2), (point_layer, 3.0)):
            layer.updateExtents()
            self._categorize(layer, zone_names, width)

        self.layers = {"lines": line_layer, "points": point_layer, "summary": summary_layer}
        if self.dialog.add_layers.isChecked():
            for key in ("summary", "points", "lines"):
                project.addMapLayer(self.layers[key])

    @staticmethod
    def _categorize(layer, zone_names, size):
        categories = []
        for i, name in enumerate(zone_names):
            symbol = QgsSymbol.defaultSymbol(layer.geometryType())
            symbol.setColor(QColor(ZONE_COLORS[i % len(ZONE_COLORS)]))
            if hasattr(symbol, "setWidth"):
                symbol.setWidth(size * 0.6)
            if hasattr(symbol, "setSize"):
                symbol.setSize(size)
            categories.append(QgsRendererCategory(name, symbol, name))
        layer.setRenderer(QgsCategorizedSymbolRenderer("zone", categories))
        layer.triggerRepaint()

    # ------------------------------------------------------------------
    # Tabellen
    # ------------------------------------------------------------------
    @staticmethod
    def _item(value, number=False):
        item = QTableWidgetItem("" if value is None else str(value))
        if number:
            item.setTextAlignment(ALIGN_RIGHT)
        return item

    def _fill_tables(self):
        summary_table = self.dialog.summary_table
        summary_table.setRowCount(0)
        for s in self.result["summary"]:
            row = summary_table.rowCount()
            summary_table.insertRow(row)
            summary_table.setItem(row, 0, self._item(s["zone"]))
            summary_table.setItem(row, 1, self._item(s["n_lines"], True))
            summary_table.setItem(row, 2, self._item("{:.2f}".format(s["length"]), True))
            summary_table.setItem(row, 3, self._item(s["n_points"], True))

        detail_table = self.dialog.detail_table
        detail_table.setRowCount(0)
        self.row_geometries = []
        for d in self.result["details"]:
            row = detail_table.rowCount()
            detail_table.insertRow(row)
            is_line = d["kind"] == "line"
            detail_table.setItem(row, 0, self._item(d["zone"]))
            detail_table.setItem(row, 1, self._item(tr("Linie") if is_line else tr("Punkt")))
            detail_table.setItem(row, 2, self._item(d["obj_id"]))
            if is_line:
                detail_table.setItem(row, 3, self._item("{:.2f}".format(d["length_in"]), True))
                detail_table.setItem(row, 4, self._item("{:.2f}".format(d["length_total"]), True))
                detail_table.setItem(row, 5, self._item("{:.1f}".format(d["share_pct"]), True))
                geom = QgsGeometry.fromMultiPolylineXY(
                    [[QgsPointXY(x, y) for (x, y) in part] for part in d["parts"]])
            else:
                for col in (3, 4, 5):
                    detail_table.setItem(row, col, self._item(""))
                geom = QgsGeometry.fromMultiPointXY([QgsPointXY(x, y) for (x, y) in d["parts"]])
            self.row_geometries.append(geom)
            detail_table.item(row, 0).setData(USER_ROLE, row)
        self.dialog.tabs.setCurrentIndex(0)

    def zoom_to_row(self, row, column):
        if row < 0 or row >= len(self.row_geometries):
            return
        canvas = self.iface.mapCanvas()
        geom = QgsGeometry(self.row_geometries[row])
        dest_crs = canvas.mapSettings().destinationCrs()
        if dest_crs != self.result_crs:
            geom.transform(QgsCoordinateTransform(self.result_crs, dest_crs, QgsProject.instance()))
        rect = geom.boundingBox()
        if rect.width() == 0 and rect.height() == 0:
            canvas.setCenter(rect.center())
            canvas.zoomScale(1000)
        else:
            rect.scale(1.4)
            canvas.setExtent(rect)
        canvas.refresh()
        canvas.flashGeometries([geom], dest_crs)

    # ------------------------------------------------------------------
    # Export nach GeoPackage / Excel / CSV
    # ------------------------------------------------------------------
    def export(self):
        if not self.result or not self.layers:
            QMessageBox.information(self.dialog, tr("Schutzzonen-Check"),
                                    tr("Bitte zuerst die Prüfung starten."))
            return
        path, selected_filter = QFileDialog.getSaveFileName(
            self.dialog, tr("Ergebnis exportieren"), "schutzzonen_check",
            tr("GeoPackage (*.gpkg);;Excel (*.xlsx);;CSV (*.csv)"))
        if not path:
            return
        if "xlsx" in selected_filter or path.lower().endswith(".xlsx"):
            driver, ext = "XLSX", ".xlsx"
        elif "csv" in selected_filter.lower() or path.lower().endswith(".csv"):
            driver, ext = "CSV", ".csv"
        else:
            driver, ext = "GPKG", ".gpkg"
        if not path.lower().endswith(ext):
            path += ext

        jobs = [("summary", "uebersicht"), ("lines", "linien_in_zonen"), ("points", "punkte_in_zonen")]
        written = []
        for index, (key, layer_name) in enumerate(jobs):
            layer = self.layers[key]
            options = QgsVectorFileWriter.SaveVectorOptions()
            options.driverName = driver
            options.fileEncoding = "UTF-8"
            options.layerName = layer_name
            if driver == "CSV":
                target = path[:-4] + "_" + layer_name + ".csv"
                options.actionOnExistingFile = OVERWRITE_FILE
            else:
                target = path
                options.actionOnExistingFile = OVERWRITE_FILE if index == 0 else OVERWRITE_LAYER
            result = QgsVectorFileWriter.writeAsVectorFormatV3(
                layer, target, QgsProject.instance().transformContext(), options)
            error, message = result[0], result[1]
            if error != WRITER_NO_ERROR:
                self.iface.messageBar().pushMessage(
                    tr("Schutzzonen-Check"), tr("Export fehlgeschlagen: {msg}", msg=message),
                    level=LEVEL_CRITICAL, duration=10)
                return
            if target not in written:
                written.append(target)
        self.iface.messageBar().pushMessage(
            tr("Schutzzonen-Check"), tr("Export gespeichert: {path}", path=", ".join(written)),
            level=LEVEL_SUCCESS, duration=8)
