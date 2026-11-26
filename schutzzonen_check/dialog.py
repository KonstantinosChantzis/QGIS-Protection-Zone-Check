# -*- coding: utf-8 -*-
"""Dialog ohne .ui-Datei."""

from qgis.core import QgsSettings, QgsProject, QgsVectorLayer
from qgis.gui import QgsMapLayerComboBox, QgsFieldComboBox
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox, QCheckBox,
    QPushButton, QTabWidget, QTableWidget, QLabel, QAbstractItemView,
    QHeaderView,
)

from .i18n import tr

try:
    from qgis.core import Qgis
    POLYGON_FILTER = Qgis.LayerFilter.PolygonLayer
    LINE_FILTER = Qgis.LayerFilter.LineLayer
    POINT_FILTER = Qgis.LayerFilter.PointLayer
except AttributeError:
    from qgis.core import QgsMapLayerProxyModel
    POLYGON_FILTER = QgsMapLayerProxyModel.PolygonLayer
    LINE_FILTER = QgsMapLayerProxyModel.LineLayer
    POINT_FILTER = QgsMapLayerProxyModel.PointLayer

try:
    SELECT_ROWS = QAbstractItemView.SelectionBehavior.SelectRows
    NO_EDIT = QAbstractItemView.EditTrigger.NoEditTriggers
except AttributeError:
    SELECT_ROWS = QAbstractItemView.SelectRows
    NO_EDIT = QAbstractItemView.NoEditTriggers

try:
    STRETCH = QHeaderView.ResizeMode.Stretch
except AttributeError:
    STRETCH = QHeaderView.Stretch

SETTINGS_PREFIX = "schutzzonen_check/"


class SchutzzonenDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Schutzzonen-Check"))
        self.resize(820, 640)

        layout = QVBoxLayout(self)

        # --- Eingaben ---
        box = QGroupBox(tr("Eingaben"))
        form = QFormLayout(box)

        self.zone_layer = QgsMapLayerComboBox()
        self.zone_layer.setFilters(POLYGON_FILTER)
        self.zone_field = QgsFieldComboBox()
        self.zone_layer.layerChanged.connect(self.zone_field.setLayer)
        self.only_selected = QCheckBox(tr("Nur ausgewählte Zonen"))

        self.line_layer = QgsMapLayerComboBox()
        self.line_layer.setFilters(LINE_FILTER)
        self.line_layer.setAllowEmptyLayer(True)
        self.line_field = QgsFieldComboBox()
        self.line_field.setAllowEmptyFieldName(True)
        self.line_layer.layerChanged.connect(self.line_field.setLayer)

        self.point_layer = QgsMapLayerComboBox()
        self.point_layer.setFilters(POINT_FILTER)
        self.point_layer.setAllowEmptyLayer(True)
        self.point_field = QgsFieldComboBox()
        self.point_field.setAllowEmptyFieldName(True)
        self.point_layer.layerChanged.connect(self.point_field.setLayer)

        self.add_layers = QCheckBox(tr("Ergebnislayer zum Projekt hinzufügen"))
        self.add_layers.setChecked(True)

        form.addRow(tr("Zonen-Layer (Polygone):"), self.zone_layer)
        form.addRow(tr("Feld Zonenname:"), self.zone_field)
        form.addRow("", self.only_selected)
        form.addRow(tr("Linien-Layer (optional):"), self.line_layer)
        form.addRow(tr("ID-Feld Linien:"), self.line_field)
        form.addRow(tr("Punkt-Layer (optional):"), self.point_layer)
        form.addRow(tr("ID-Feld Punkte:"), self.point_field)
        form.addRow("", self.add_layers)
        layout.addWidget(box)

        # --- Knöpfe ---
        buttons = QHBoxLayout()
        self.run_button = QPushButton(tr("Prüfung starten"))
        self.export_button = QPushButton(tr("Exportieren …"))
        self.export_button.setEnabled(False)
        self.close_button = QPushButton(tr("Schließen"))
        self.close_button.clicked.connect(self.close)
        buttons.addWidget(self.run_button)
        buttons.addWidget(self.export_button)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # --- Ergebnis-Tabellen ---
        self.tabs = QTabWidget()
        self.summary_table = self._make_table([
            tr("Zone"), tr("Anzahl Linien"), tr("Länge in Zone [m]"), tr("Anzahl Punkte")])
        self.detail_table = self._make_table([
            tr("Zone"), tr("Art"), tr("Objekt-ID"), tr("Länge in Zone [m]"),
            tr("Gesamtlänge [m]"), tr("Anteil [%]")])
        self.tabs.addTab(self.summary_table, tr("Übersicht je Zone"))
        self.tabs.addTab(self.detail_table, tr("Objekte in Zonen"))
        layout.addWidget(self.tabs, 1)
        layout.addWidget(QLabel(tr("Doppelklick auf eine Zeile zoomt zum Objekt.")))

        self.load_settings()

    @staticmethod
    def _make_table(headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setSelectionBehavior(SELECT_ROWS)
        table.setEditTriggers(NO_EDIT)
        table.horizontalHeader().setSectionResizeMode(STRETCH)
        table.verticalHeader().setVisible(False)
        return table

    # --- Einstellungen merken ---
    def load_settings(self):
        s = QgsSettings()
        project = QgsProject.instance()
        for combo, field_combo, key in (
                (self.zone_layer, self.zone_field, "zone"),
                (self.line_layer, self.line_field, "line"),
                (self.point_layer, self.point_field, "point")):
            layer_id = s.value(SETTINGS_PREFIX + key + "_layer", "")
            layer = project.mapLayer(layer_id) if layer_id else None
            if isinstance(layer, QgsVectorLayer):
                combo.setLayer(layer)
            field_combo.setLayer(combo.currentLayer())
            field_name = s.value(SETTINGS_PREFIX + key + "_field", "")
            if field_name:
                field_combo.setField(field_name)
        self.only_selected.setChecked(
            str(s.value(SETTINGS_PREFIX + "only_selected", "false")).lower() == "true")
        self.add_layers.setChecked(
            str(s.value(SETTINGS_PREFIX + "add_layers", "true")).lower() == "true")

    def save_settings(self):
        s = QgsSettings()
        for combo, field_combo, key in (
                (self.zone_layer, self.zone_field, "zone"),
                (self.line_layer, self.line_field, "line"),
                (self.point_layer, self.point_field, "point")):
            layer = combo.currentLayer()
            s.setValue(SETTINGS_PREFIX + key + "_layer", layer.id() if layer else "")
            s.setValue(SETTINGS_PREFIX + key + "_field", field_combo.currentField())
        s.setValue(SETTINGS_PREFIX + "only_selected", self.only_selected.isChecked())
        s.setValue(SETTINGS_PREFIX + "add_layers", self.add_layers.isChecked())
