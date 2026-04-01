"""
Main plugin class for Trends.Earth Regional Merger.
"""

import os

from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .i18n import tr


class TrendsEarthMergerPlugin:
    """QGIS Plugin Implementation."""

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.actions = []
        self.menu = "&Trends.Earth Merger"
        self.toolbar = self.iface.addToolBar("TrendsEarthMerger")
        self.toolbar.setObjectName("TrendsEarthMerger")
        self.dlg = None

    def initGui(self):
        icon_path = os.path.join(self.plugin_dir, "icon.png")
        if not os.path.exists(icon_path):
            icon = QIcon()
        else:
            icon = QIcon(icon_path)

        action = QAction(icon, tr("Trends.Earth Regional Merger"), self.iface.mainWindow())
        action.triggered.connect(self.run)
        action.setStatusTip(tr("Merge regional Trends.Earth datasets"))

        self.iface.addPluginToMenu(self.menu, action)
        self.toolbar.addAction(action)
        self.actions.append(action)

    def unload(self):
        for action in self.actions:
            self.iface.removePluginMenu(self.menu, action)
            self.iface.removeToolBarIcon(action)
        del self.toolbar

    def run(self):
        from .merger_dialog import TrendsEarthMergerDialog

        if self.dlg is None:
            self.dlg = TrendsEarthMergerDialog(iface=self.iface, parent=self.iface.mainWindow())
        self.dlg.show()
        self.dlg.raise_()
