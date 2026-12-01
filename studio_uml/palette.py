"""Tool palette (left panel), StarUML-style: click then click on the canvas, or drag & drop."""
from PyQt5.QtCore import QMimeData, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QDrag
from PyQt5.QtWidgets import (QButtonGroup, QGridLayout, QLabel, QScrollArea, QToolButton, QVBoxLayout,
                             QWidget)

from . import model as M
from .icons import tool_icon
from .scene import MIME_NODE

PALETTES = {
    "class": (["class", "abstract", "interface", "enum", "object", "note", "text"],
              ["association", "navigable", "aggregation", "composition", "generalization", "realization",
               "dependency", "assoc_class", "anchor"]),
    "object": (["object", "class", "note", "text"], ["link", "anchor"]),
    "usecase": (["actor", "usecase", "system", "note", "text"],
                ["uc_assoc", "include", "extend", "generalization", "anchor"]),
    "activity": (["initial", "action", "decision", "fork", "forkv", "final", "flowfinal", "swimlane", "note",
                  "text"], ["flow", "anchor"]),
    "state": (["initial", "state", "choice", "final", "note", "text"], ["transition", "anchor"]),
    "sequence": (["lifeline", "actorline", "activation", "fragment", "note", "text"],
                 ["msg_sync", "msg_async", "msg_return", "anchor"]),
}

SHORT = {
    "select": "Sélection",
    "class": "Classe", "abstract": "Abstraite", "interface": "Interface", "enum": "Énumér.",
    "object": "Objet", "note": "Note", "text": "Texte", "actor": "Acteur", "usecase": "Cas d'util.",
    "system": "Système", "initial": "Début", "final": "Fin", "flowfinal": "Fin de flot",
    "action": "Action", "decision": "Décision", "fork": "Barre", "forkv": "Barre vert.",
    "swimlane": "Couloir", "state": "État", "choice": "Choix", "lifeline": "Participant",
    "actorline": "Acteur", "activation": "Activation", "fragment": "Fragment",
    "association": "Association", "navigable": "Navigable", "aggregation": "Agrégation",
    "composition": "Composition", "generalization": "Héritage", "realization": "Réalisation",
    "dependency": "Dépendance", "assoc_class": "Cl. d'assoc.", "link": "Lien", "anchor": "Lien note",
    "uc_assoc": "Association", "include": "«include»", "extend": "«extend»", "flow": "Flux",
    "transition": "Transition", "msg_sync": "Synchrone", "msg_async": "Asynchrone", "msg_return": "Retour",
}


class ToolButton(QToolButton):
    def __init__(self, kind, is_edge, parent=None):
        super().__init__(parent)
        self.kind, self.is_edge = kind, is_edge
        self.setProperty("class", "tool")
        self.setCheckable(True)
        self.setIcon(tool_icon(kind, 64))
        self.setIconSize(QSize(30, 30))
        self.setText(SHORT.get(kind, kind))
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setFixedSize(QSize(86, 62))
        if kind == "select":
            tip = "Sélection (Échap)"
        elif is_edge:
            tip = f"<b>{M.EDGE_KINDS[kind]['label']}</b><br>{M.EDGE_KINDS[kind]['hint']}"
        else:
            tip = (f"<b>{M.NODE_KINDS[kind]['label']}</b><br>Clique ici puis sur le diagramme, "
                   "ou glisse-dépose.<br>Double-clic : garder l'outil actif.")
        self.setToolTip(tip)
        self._press = None

    def mousePressEvent(self, ev):
        self._press = ev.pos()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if (self._press is not None and not self.is_edge and self.kind != "select"
                and (ev.pos() - self._press).manhattanLength() > 8):
            self._press = None
            drag = QDrag(self)
            md = QMimeData()
            md.setData(MIME_NODE, self.kind.encode())
            drag.setMimeData(md)
            drag.setPixmap(self.icon().pixmap(36, 36))
            self.setDown(False)
            drag.exec_(Qt.CopyAction)
            return
        super().mouseMoveEvent(ev)


class Palette(QScrollArea):
    tool_selected = pyqtSignal(str, str, bool)  # mode ('select'|'node'|'edge'), kind, locked

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(292)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = {}
        self.inner = None
        self.set_type("class")

    def set_type(self, dtype):
        self.dtype = dtype
        inner = QWidget()
        inner.setObjectName("palette")
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(8, 4, 8, 8)
        lay.setSpacing(2)
        for b in list(self.group.buttons()):
            self.group.removeButton(b)
        self.buttons = {}
        title = QLabel(M.DIAGRAM_TYPES[dtype]["label"].upper())
        title.setProperty("class", "section")
        title.setWordWrap(True)
        lay.addWidget(title)
        nodes, edges = PALETTES[dtype]
        sel = ToolButton("select", False)
        self._add_grid(lay, [sel], None)
        self._add_grid(lay, [ToolButton(k, False) for k in nodes], "ÉLÉMENTS")
        self._add_grid(lay, [ToolButton(k, True) for k in edges], "RELATIONS")
        tip = QLabel("Astuce : double-clic sur un outil pour le garder actif. "
                     "Double-clic sur un élément pour écrire dedans.")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#6B7280; font-size:8pt; padding:10px 4px;")
        lay.addWidget(tip)
        lay.addStretch(1)
        self.setWidget(inner)
        self.inner = inner
        self.buttons["select"].setChecked(True)

    def _add_grid(self, lay, buttons, title):
        if title:
            lbl = QLabel(title)
            lbl.setProperty("class", "section")
            lay.addWidget(lbl)
        g = QGridLayout()
        g.setSpacing(4)
        for i, b in enumerate(buttons):
            g.addWidget(b, i // 3, i % 3)
            self.group.addButton(b)
            self.buttons[b.kind if not (b.is_edge and b.kind in self.buttons) else b.kind + "_e"] = b
            b.clicked.connect(lambda _c, btn=b: self._clicked(btn, False))
            b.mouseDoubleClickEvent = (lambda ev, btn=b: self._clicked(btn, True))
        lay.addLayout(g)

    def _clicked(self, btn, locked):
        btn.setChecked(True)
        if btn.kind == "select":
            self.tool_selected.emit("select", "", False)
        else:
            self.tool_selected.emit("edge" if btn.is_edge else "node", btn.kind, locked)

    def reflect(self, tool):
        mode, kind = tool
        key = "select" if mode == "select" else kind
        for k, b in self.buttons.items():
            if (b.kind == key and (mode == "select" or b.is_edge == (mode == "edge"))):
                b.setChecked(True)
                return
