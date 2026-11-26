# -*- coding: utf-8 -*-
"""QGIS-Plugin Schutzzonen-Check."""


def classFactory(iface):
    from .schutzzonen_check import SchutzzonenCheckPlugin
    return SchutzzonenCheckPlugin(iface)
