"""Studio UML — main window."""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

from PyQt5.QtCore import QMarginsF, QRectF, QSettings, QSize, QSizeF, Qt, QTimer
from PyQt5.QtGui import (QColor, QIcon, QImage, QKeySequence, QLinearGradient, QPageSize,
                         QPainter, QPainterPath, QPdfWriter, QPixmap)
from PyQt5.QtWidgets import (QAction, QApplication, QButtonGroup, QComboBox, QDialog, QDialogButtonBox,
                             QDockWidget, QFileDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
                             QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
                             QMenu, QMessageBox, QPlainTextEdit, QPushButton, QSizePolicy,
                             QSpinBox, QStackedWidget, QStatusBar, QTabWidget, QToolBar, QToolButton,
                             QVBoxLayout, QWidget)

from . import checks, examples
from . import model as M
from .icons import app_icon, diagram_pixmap, ui_icon
from .items import EdgeItem
from .palette import Palette
from .props import PropertiesPanel
from .scene import DiagramScene, DiagramView
from .theme import SLATE, ACCENT, ACCENT_DARK, ACCENT_LIGHT, STYLE, STYLESHEET

from . import __version__

APP = "Studio UML"
VERSION = __version__
EXT = ".huml"
FONTS_DIR = Path(__file__).resolve().parent / "fonts"


def data_dir():
    """Per-user writable folder: ~/.local/share/studio-uml (Linux), %APPDATA%/studio-uml (Windows)."""
    from PyQt5.QtCore import QStandardPaths
    base = QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation)
    return Path(base or Path.home()) / "studio-uml"


def recovery_file():
    return data_dir() / "recuperation.huml"


def load_fonts():
    """Bundle DejaVu Sans so diagrams look identical on Windows and Linux."""
    from PyQt5.QtGui import QFontDatabase
    if FONTS_DIR.is_dir():
        for f in sorted(FONTS_DIR.glob("*.ttf")):
            QFontDatabase.addApplicationFont(str(f))

try:
    from PyQt5.QtSvg import QSvgGenerator
    HAS_SVG = True
except Exception:  # python3-pyqt5.qtsvg not installed
    HAS_SVG = False


def _pictures_dir():
    from PyQt5.QtCore import QStandardPaths
    return Path(QStandardPaths.writableLocation(QStandardPaths.PicturesLocation) or Path.home())


def slugify(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_") or "diagramme"


# ═════════════════════════════════ rendering ═════════════════════════════════

def render_to(scene, painter_factory, scale=1.0, margin=20, bg="white", style_mode=None):
    """Render the diagram content. painter_factory(w, h) -> (device, painter, target_rect)."""
    old_mode = STYLE.mode
    if style_mode and style_mode != old_mode:
        STYLE.set_mode(style_mode)
        for n in scene.nodes.values():
            n.update()
        for e in scene.edges.values():
            e.update_path()
    sel = scene.selectedItems()
    scene.clearSelection()
    rect = scene.content_rect()
    if rect.isEmpty():
        rect = QRectF(0, 0, 200, 100)
    rect = rect.adjusted(-margin, -margin, margin, margin)
    w, h = math.ceil(rect.width() * scale), math.ceil(rect.height() * scale)
    device, p, target = painter_factory(w, h, rect)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
    if bg:
        p.fillRect(target, QColor(bg))
    scene.render(p, target, rect)
    p.end()
    for it in sel:
        it.setSelected(True)
    if style_mode and style_mode != old_mode:
        STYLE.set_mode(old_mode)
        for n in scene.nodes.values():
            n.update()
        for e in scene.edges.values():
            e.update_path()
    return device


def render_image(scene, scale=2.0, transparent=False, style_mode=None, margin=20):
    holder = {}

    def factory(w, h, rect):
        img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        dpm = int(96 * scale / 0.0254)
        img.setDotsPerMeterX(dpm)
        img.setDotsPerMeterY(dpm)
        holder["img"] = img
        return img, QPainter(img), QRectF(0, 0, w, h)
    render_to(scene, factory, scale, margin, None if transparent else "white", style_mode)
    return holder["img"]


# ═════════════════════════════════ dialogs ═════════════════════════════════

class ExportDialog(QDialog):
    def __init__(self, parent, name):
        super().__init__(parent)
        self.setWindowTitle("Exporter le diagramme")
        s = parent.settings
        lay = QVBoxLayout(self)
        title = QLabel(f"<b>Exporter « {name} »</b>")
        title.setStyleSheet("font-size:12pt;")
        lay.addWidget(title)
        form = QFormLayout()
        self.fmt = QComboBox()
        self.fmt.addItem("PNG (image)", "png")
        if HAS_SVG:
            self.fmt.addItem("SVG (vectoriel)", "svg")
        self.fmt.addItem("PDF", "pdf")
        self.fmt.setCurrentIndex(max(0, self.fmt.findData(s.value("export/fmt", "png"))))
        self.scale = QComboBox()
        for v, t in ((1, "1× (écran)"), (2, "2× (net, recommandé)"), (3, "3× (impression)"), (4, "4× (très grand)")):
            self.scale.addItem(t, v)
        self.scale.setCurrentIndex(max(0, self.scale.findData(int(s.value("export/scale", 2)))))
        self.style = QComboBox()
        self.style.addItem("Couleurs HELHa", "helha")
        self.style.addItem("Noir et blanc (comme sur papier)", "nb")
        self.style.setCurrentIndex(max(0, self.style.findData(s.value("export/style", STYLE.mode))))
        self.bg = QComboBox()
        self.bg.addItem("Blanc", False)
        self.bg.addItem("Transparent", True)
        self.margin = QSpinBox()
        self.margin.setRange(0, 200)
        self.margin.setValue(int(s.value("export/margin", 20)))
        self.margin.setSuffix(" px")
        form.addRow("Format", self.fmt)
        form.addRow("Taille", self.scale)
        form.addRow("Couleurs", self.style)
        form.addRow("Fond", self.bg)
        form.addRow("Marge", self.margin)
        lay.addLayout(form)
        self.fmt.currentIndexChanged.connect(self._fmt)
        self._fmt()
        btns = QHBoxLayout()
        self.copy_btn = QPushButton("Copier l'image")
        cancel = QPushButton("Annuler")
        ok = QPushButton("Enregistrer…")
        ok.setProperty("class", "primary")
        ok.setDefault(True)
        btns.addWidget(self.copy_btn)
        btns.addStretch(1)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        lay.addLayout(btns)
        self.result_action = None
        ok.clicked.connect(lambda: self._done("save"))
        self.copy_btn.clicked.connect(lambda: self._done("copy"))
        cancel.clicked.connect(self.reject)

    def _fmt(self):
        png = self.fmt.currentData() == "png"
        self.scale.setEnabled(png)
        self.bg.setEnabled(png)
        self.copy_btn.setEnabled(png)

    def _done(self, action):
        s = self.parent().settings
        s.setValue("export/fmt", self.fmt.currentData())
        s.setValue("export/scale", self.scale.currentData())
        s.setValue("export/style", self.style.currentData())
        s.setValue("export/margin", self.margin.value())
        self.result_action = action
        self.accept()


class NewDiagramDialog(QDialog):
    def __init__(self, parent, default_type="class"):
        super().__init__(parent)
        self.setWindowTitle("Nouveau diagramme")
        self.setMinimumWidth(720)
        lay = QVBoxLayout(self)
        h = QLabel("QUEL DIAGRAMME VEUX-TU DESSINER ?")
        h.setProperty("class", "h2")
        lay.addWidget(h)
        grid = QGridLayout()
        grid.setSpacing(10)
        self.group = QButtonGroup(self)
        self.choice = default_type
        for i, (t, info) in enumerate(M.DIAGRAM_TYPES.items()):
            b = QToolButton()
            b.setCheckable(True)
            b.setIcon(QIcon(diagram_pixmap(t, 96)))
            b.setIconSize(QSize(46, 46))
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.setText(f" {info['short']}\n {info['question'][:52]}{'…' if len(info['question']) > 52 else ''}")
            b.setToolTip(info["desc"])
            b.setMinimumSize(QSize(330, 64))
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.setStyleSheet(f"QToolButton {{ background:white; border:1px solid #D9DCE1; border-radius:10px;"
                            f" text-align:left; padding:6px; }} QToolButton:hover {{ border-color:{ACCENT}; }}"
                            f" QToolButton:checked {{ border:2px solid {ACCENT}; background:#E3F4F3; }}")
            b.setChecked(t == default_type)
            b.clicked.connect(lambda _c, t=t: self._pick(t))
            b.mouseDoubleClickEvent = lambda ev, t=t: (self._pick(t), self.accept())
            self.group.addButton(b)
            grid.addWidget(b, i // 2, i % 2)
        lay.addLayout(grid)
        form = QFormLayout()
        self.name = QLineEdit()
        self.name.setPlaceholderText("ex. Exercice 3.6.1 — La note d'une inscription")
        form.addRow("Nom du diagramme", self.name)
        lay.addLayout(form)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setText("Créer")
        btns.button(QDialogButtonBox.Ok).setProperty("class", "primary")
        btns.button(QDialogButtonBox.Cancel).setText("Annuler")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _pick(self, t):
        self.choice = t


class VerifyDialog(QDialog):
    def __init__(self, main, scene, view):
        super().__init__(main)
        self.setWindowTitle("Vérification du diagramme")
        self.resize(620, 440)
        self.scene, self.view = scene, view
        lay = QVBoxLayout(self)
        cnt = checks.counts(scene)
        lbl = QLabel("<b>Contrôle :</b> " + " · ".join(f"{k} : <b>{v}</b>" for k, v in cnt))
        lbl.setWordWrap(True)
        lay.addWidget(lbl)
        probs = checks.problems(scene)
        self.list = QListWidget()
        icons = {"erreur": "⛔", "attention": "⚠️", "conseil": "💡"}
        for level, msg, iid in probs:
            it = QListWidgetItem(f"{icons[level]}  {msg}")
            it.setData(Qt.UserRole, iid)
            it.setToolTip(level.capitalize() + (" — clique pour sélectionner l'élément" if iid else ""))
            self.list.addItem(it)
        if not probs:
            it = QListWidgetItem("✅  Rien à signaler : le diagramme respecte les règles vérifiées.")
            self.list.addItem(it)
        self.list.itemClicked.connect(self._goto)
        lay.addWidget(self.list, 1)
        note = QLabel("La vérification repère les oublis fréquents (multiplicités, gardes, acteurs dans le "
                      "système…). Elle ne remplace pas la relecture de l'énoncé ; compare aussi avec la "
                      "ligne « Contrôle » de l'exercice.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#6B7280; font-size:8.5pt;")
        lay.addWidget(note)
        b = QDialogButtonBox(QDialogButtonBox.Close)
        b.button(QDialogButtonBox.Close).setText("Fermer")
        b.rejected.connect(self.reject)
        lay.addWidget(b)

    def _goto(self, it):
        iid = it.data(Qt.UserRole)
        target = self.scene.nodes.get(iid) or self.scene.edges.get(iid)
        if target is not None:
            self.scene.clearSelection()
            target.setSelected(True)
            self.view.centerOn(target.sceneBoundingRect().center())


# ═════════════════════════════════ start page ═════════════════════════════════

class Banner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(190)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0, QColor("#1BAEA6"))
        g.setColorAt(0.55, QColor("#009790"))
        g.setColorAt(1, QColor("#00736E"))
        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(w, 0)
        path.lineTo(w, h - 40)
        path.cubicTo(w * 0.72, h - 5, w * 0.45, h - 70, 0, h - 22)
        path.closeSubpath()
        p.fillPath(path, g)
        p.setPen(QColor("white"))
        f = self.font()
        f.setPointSize(9)
        f.setBold(True)
        f.setLetterSpacing(f.AbsoluteSpacing, 1.5)
        p.setFont(f)
        p.drawText(QRectF(40, 28, w - 80, 20), Qt.AlignLeft, "FORMALISATION ET MODÉLISATION · UML")
        f.setPointSize(26)
        f.setLetterSpacing(f.AbsoluteSpacing, 0)
        p.setFont(f)
        p.drawText(QRectF(40, 50, w - 80, 50), Qt.AlignLeft, APP)
        f.setPointSize(11)
        f.setBold(False)
        p.setFont(f)
        p.drawText(QRectF(42, 102, w - 360, 40), Qt.AlignLeft | Qt.TextWordWrap,
                   "Dessine tes diagrammes comme dans StarUML, vérifie-les avec les règles du cours, "
                   "exporte-les en PNG.")
        pm = QPixmap.fromImage(app_icon(240).toImage())
        p.setOpacity(0.25)
        p.drawPixmap(int(w - 230), -20, pm)


class StartPage(QWidget):
    def __init__(self, main):
        super().__init__()
        self.main = main
        self.setObjectName("start")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(Banner())
        body = QHBoxLayout()
        body.setContentsMargins(40, 10, 40, 30)
        body.setSpacing(30)
        left = QVBoxLayout()
        h = QLabel("NOUVEAU DIAGRAMME")
        h.setProperty("class", "h2")
        left.addWidget(h)
        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (t, info) in enumerate(M.DIAGRAM_TYPES.items()):
            grid.addWidget(self._card(t, info), i // 3, i % 3)
        left.addLayout(grid)
        left.addStretch(1)
        body.addLayout(left, 3)
        right = QVBoxLayout()
        h2 = QLabel("CONTINUER")
        h2.setProperty("class", "h2")
        right.addWidget(h2)
        ob = QPushButton("  Ouvrir un projet…")
        ob.setIcon(ui_icon("open", 20, SLATE))
        ob.clicked.connect(main.open_dialog)
        right.addWidget(ob)
        self.recent = QListWidget()
        self.recent.setMaximumHeight(170)
        self.recent.itemActivated.connect(lambda it: main.open_project(it.data(Qt.UserRole)))
        self.recent.itemClicked.connect(lambda it: main.open_project(it.data(Qt.UserRole)))
        right.addWidget(QLabel("Projets récents"))
        right.addWidget(self.recent)
        h3 = QLabel("EXEMPLES DU SYLLABUS")
        h3.setProperty("class", "h2")
        right.addWidget(h3)
        ex = QListWidget()
        for key, (title, _) in examples.EXAMPLES.items():
            it = QListWidgetItem(title)
            it.setData(Qt.UserRole, key)
            ex.addItem(it)
        ex.setMaximumHeight(190)
        ex.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        ex.setWordWrap(True)
        ex.itemClicked.connect(lambda it: main.open_example(it.data(Qt.UserRole)))
        right.addWidget(ex)
        right.addStretch(1)
        body.addLayout(right, 1)
        outer.addLayout(body, 1)

    def _card(self, t, info):
        card = QFrame()
        card.setObjectName("card")
        card.setCursor(Qt.PointingHandCursor)
        card.setMinimumSize(QSize(230, 150))
        v = QVBoxLayout(card)
        v.setContentsMargins(16, 14, 16, 14)
        top = QHBoxLayout()
        ic = QLabel()
        ic.setPixmap(diagram_pixmap(t, 104).scaled(52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top.addWidget(ic)
        top.addStretch(1)
        v.addLayout(top)
        tl = QLabel(info["short"])
        tl.setObjectName("cardTitle")
        v.addWidget(tl)
        q = QLabel(info["question"])
        q.setObjectName("cardQuestion")
        q.setWordWrap(True)
        v.addWidget(q)
        dsc = QLabel(info["desc"])
        dsc.setObjectName("cardDesc")
        dsc.setWordWrap(True)
        v.addWidget(dsc)
        v.addStretch(1)
        card.mousePressEvent = lambda ev, t=t: self.main.new_diagram(t, ask_name=True)
        return card

    def refresh_recent(self, files):
        self.recent.clear()
        for f in files:
            it = QListWidgetItem(f"{Path(f).stem}   —   {Path(f).parent}")
            it.setData(Qt.UserRole, f)
            it.setToolTip(f)
            self.recent.addItem(it)
        if not files:
            it = QListWidgetItem("(aucun pour l'instant)")
            it.setFlags(Qt.NoItemFlags)
            self.recent.addItem(it)


# ═════════════════════════════════ main window ═════════════════════════════════

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("studio-uml", "studio-uml")
        STYLE.set_mode(self.settings.value("style", "helha"))
        self.path = None
        self.modified = False
        self.setWindowIcon(QIcon(QPixmap.fromImage(app_icon(256).toImage())))
        self.resize(1500, 920)
        self._build()
        self._update_title()
        self.autosave = QTimer(self, interval=60000)
        self.autosave.timeout.connect(self._write_recovery)
        self.autosave.start()
        geo = self.settings.value("geometry")
        if geo:
            self.restoreGeometry(geo)
        st = self.settings.value("windowState")
        if st:
            self.restoreState(st)
        self._refresh_ui_state()

    # ── layout ────────────────────────────────────────────────────────
    def _build(self):
        self.tabs = QTabWidget()
        self.tabs.setObjectName("diagrams")
        self.tabs.setDocumentMode(True)
        self.tabs.setElideMode(Qt.ElideRight)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(False)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.tabs.tabBar().setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabs.tabBar().customContextMenuRequested.connect(self._tab_menu)
        self.tabs.tabBar().tabMoved.connect(lambda *_: self._set_modified())
        plus = QToolButton()
        plus.setText("  +  Nouveau diagramme  ")
        plus.setStyleSheet(f"QToolButton {{ color:{ACCENT_DARK}; font-weight:bold; border:0; padding:6px; }}"
                           f"QToolButton:hover {{ background:#E3F4F3; border-radius:6px; }}")
        plus.clicked.connect(lambda: self.new_diagram(None, ask_name=True))
        self.tabs.setCornerWidget(plus, Qt.TopRightCorner)
        self.start = StartPage(self)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.start)
        self.stack.addWidget(self.tabs)
        self.setCentralWidget(self.stack)

        # docks
        self.palette = Palette()
        self.palette.tool_selected.connect(self._tool_selected)
        self.dock_palette = QDockWidget("Boîte à outils", self)
        self.dock_palette.setObjectName("dock_palette")
        self.dock_palette.setWidget(self.palette)
        self.dock_palette.setFeatures(QDockWidget.DockWidgetMovable)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.dock_palette)

        self.props = PropertiesPanel(self)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Colle ici l'énoncé de l'exercice pour l'avoir sous les yeux pendant que "
                                      "tu dessines.\n\nAstuce : souligne les noms (classes), les verbes "
                                      "(associations, méthodes) et les quantités (multiplicités).")
        self.notes.textChanged.connect(self._notes_changed)
        self.right_tabs = QTabWidget()
        self.right_tabs.addTab(self.props, "Propriétés")
        self.right_tabs.addTab(self.notes, "Énoncé")
        self.dock_props = QDockWidget("Inspecteur", self)
        self.dock_props.setObjectName("dock_props")
        self.dock_props.setWidget(self.right_tabs)
        self.dock_props.setFeatures(QDockWidget.DockWidgetMovable)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock_props)
        self.resizeDocks([self.dock_palette, self.dock_props], [300, 380], Qt.Horizontal)

        # status bar
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.hint = QLabel()
        self.control = QLabel()
        self.control.setObjectName("control")
        self.zoom_label = QLabel("100 %")
        sb.addWidget(self.hint, 1)
        sb.addPermanentWidget(self.control)
        sb.addPermanentWidget(self.zoom_label)

        self._actions()

    def _act(self, text, slot, shortcut=None, icon=None, tip=None):
        a = QAction(text, self)
        if icon:
            a.setIcon(ui_icon(icon))
        a.triggered.connect(slot)
        if shortcut:
            a.setShortcuts([QKeySequence(s) for s in (shortcut if isinstance(shortcut, (list, tuple)) else [shortcut])])
        a.setToolTip(f"{tip or text}" + (f"  ({a.shortcut().toString(QKeySequence.NativeText)})" if shortcut else ""))
        self.addAction(a)
        return a

    def _actions(self):
        A = self._act
        self.a_new_proj = A("Nouveau projet", self.new_project, "Ctrl+Shift+N", "new")
        self.a_open = A("Ouvrir…", self.open_dialog, "Ctrl+O", "open", "Ouvrir un projet")
        self.a_save = A("Enregistrer", self.save, "Ctrl+S", "save")
        self.a_save_as = A("Enregistrer sous…", self.save_as, "Ctrl+Shift+S")
        self.a_new_diag = A("Nouveau diagramme…", lambda: self.new_diagram(None, ask_name=True), "Ctrl+N",
                            "diagram")
        self.a_export = A("Exporter…", self.export_png, "Ctrl+E", "export", "Exporter en PNG / SVG / PDF")
        self.a_copy_img = A("Copier l'image du diagramme", self.copy_image, "Ctrl+Shift+C")
        self.a_export_all = A("Exporter tous les diagrammes en PNG…", self.export_all)
        self.a_quit = A("Quitter", self.close, "Ctrl+Q")
        self.a_undo = A("Annuler", lambda: self._sc_call("undo"), "Ctrl+Z", "undo")
        self.a_redo = A("Rétablir", lambda: self._sc_call("redo"), ["Ctrl+Y", "Ctrl+Shift+Z"], "redo")
        self.a_copy = A("Copier", lambda: self._sc_call("copy_selection"), "Ctrl+C")
        self.a_cut = A("Couper", self.cut, "Ctrl+X")
        self.a_paste = A("Coller", lambda: self._sc_call("paste"), "Ctrl+V")
        self.a_dup = A("Dupliquer", lambda: self._sc_call("duplicate"), "Ctrl+D")
        self.a_del = A("Supprimer la sélection", lambda: self._sc_call("delete_selection"), None, "delete",
                       "Supprimer (Suppr)")
        self.a_all = A("Tout sélectionner", self.select_all, "Ctrl+A")
        self.a_zoom_in = A("Zoom avant", lambda: self._view_call("zoom_by", 1.2), ["Ctrl++", "Ctrl+="], "zoomin")
        self.a_zoom_out = A("Zoom arrière", lambda: self._view_call("zoom_by", 1 / 1.2), "Ctrl+-", "zoomout")
        self.a_fit = A("Tout voir", lambda: self._view_call("fit"), "Ctrl+0", "fit", "Ajuster à la fenêtre")
        self.a_100 = A("Taille réelle (100 %)", lambda: self._view_call("set_zoom", 1.0), "Ctrl+1")
        self.a_grid = A("Grille et magnétisme", self.toggle_grid, "Ctrl+G", "grid")
        self.a_grid.setCheckable(True)
        self.a_grid.setChecked(self.settings.value("grid", "true") == "true")
        self.a_verify = A("Vérifier", self.verify, "F7", "check", "Vérifier le diagramme avec les règles du cours")
        self.a_help = A("Aide", self.show_help, "F1", "help")
        self.a_rename = A("Renommer le diagramme…", self.rename_dialog, "F2")
        self.a_dup_diag = A("Dupliquer le diagramme", self.duplicate_diagram)
        self.a_del_diag = A("Supprimer le diagramme…", self.delete_diagram)
        self.a_style_helha = A("Couleurs HELHa", lambda: self.set_style("helha"))
        self.a_style_nb = A("Noir et blanc", lambda: self.set_style("nb"))
        for a in (self.a_style_helha, self.a_style_nb):
            a.setCheckable(True)
        self.a_style_helha.setChecked(STYLE.mode == "helha")
        self.a_style_nb.setChecked(STYLE.mode == "nb")

        mb = self.menuBar()
        m = mb.addMenu("&Fichier")
        for a in (self.a_new_proj, self.a_open):
            m.addAction(a)
        self.recent_menu = m.addMenu("Projets récents")
        m.addSeparator()
        for a in (self.a_save, self.a_save_as, None, self.a_export, self.a_copy_img, self.a_export_all, None,
                  self.a_quit):
            m.addSeparator() if a is None else m.addAction(a)
        m = mb.addMenu("&Édition")
        for a in (self.a_undo, self.a_redo, None, self.a_cut, self.a_copy, self.a_paste, self.a_dup, self.a_del,
                  None, self.a_all):
            m.addSeparator() if a is None else m.addAction(a)
        m = mb.addMenu("&Diagramme")
        sub = m.addMenu("Nouveau diagramme")
        for t, info in M.DIAGRAM_TYPES.items():
            sub.addAction(QIcon(diagram_pixmap(t, 64)), info["label"], lambda t=t: self.new_diagram(t, True))
        for a in (self.a_rename, self.a_dup_diag, self.a_del_diag, None, self.a_verify):
            m.addSeparator() if a is None else m.addAction(a)
        m = mb.addMenu("&Affichage")
        for a in (self.a_zoom_in, self.a_zoom_out, self.a_fit, self.a_100, None, self.a_grid, None,
                  self.a_style_helha, self.a_style_nb):
            m.addSeparator() if a is None else m.addAction(a)
        m = mb.addMenu("Ai&de")
        m.addAction(self.a_help)
        ex = m.addMenu("Exemples du syllabus")
        for key, (title, _) in examples.EXAMPLES.items():
            ex.addAction(title, lambda k=key: self.open_example(k))
        m.addAction("Page d'accueil", self.show_start)
        m.addAction("À propos", self.about)

        tb = QToolBar("Barre d'outils")
        tb.setObjectName("header")
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setToolButtonStyle(Qt.ToolButtonIconOnly)
        brand = QLabel(APP)
        brand.setObjectName("brand")
        tag = QLabel("HELHa")
        tag.setObjectName("brandTag")
        home = QToolButton()
        home.setIcon(QIcon(QPixmap.fromImage(app_icon(64).toImage())))
        home.setIconSize(QSize(26, 26))
        home.setToolTip("Page d'accueil")
        home.clicked.connect(self.show_start)
        tb.addWidget(home)
        tb.addWidget(brand)
        tb.addWidget(tag)
        for a in (self.a_open, self.a_save, None, self.a_new_diag, None, self.a_undo, self.a_redo, self.a_del,
                  None, self.a_zoom_out, self.a_fit, self.a_zoom_in, self.a_grid, None, self.a_verify):
            tb.addSeparator() if a is None else tb.addAction(a)
        for a in (self.a_open, self.a_save, self.a_new_diag, self.a_verify):
            tb.widgetForAction(a).setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tb.addWidget(spacer)
        exp = QToolButton()
        exp.setDefaultAction(self.a_export)
        exp.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        exp.setStyleSheet(f"QToolButton {{ background:{ACCENT}; color:white; font-weight:bold; border-radius:6px;"
                          f" padding:6px 14px; }} QToolButton:hover {{ background:{ACCENT_LIGHT}; }}")
        tb.addWidget(exp)
        tb.addAction(self.a_help)
        self.addToolBar(Qt.TopToolBarArea, tb)
        self._refresh_recent()

    # ── helpers ────────────────────────────────────────────────────────
    def scene(self):
        v = self.tabs.currentWidget()
        if v is None or self.stack.currentWidget() is not self.tabs:
            return None
        sc = v.scene()
        return sc if isinstance(sc, DiagramScene) else None

    def view(self):
        return self.tabs.currentWidget() if self.stack.currentWidget() is self.tabs else None

    def scenes(self):
        return [self.tabs.widget(i).scene() for i in range(self.tabs.count())]

    def _sc_call(self, name, *args):
        sc = self.scene()
        if sc is not None:
            getattr(sc, name)(*args)

    def _view_call(self, name, *args):
        v = self.view()
        if v is not None:
            getattr(v, name)(*args)

    def cut(self):
        sc = self.scene()
        if sc and sc.copy_selection():
            sc.delete_selection()

    def select_all(self):
        sc = self.scene()
        if sc:
            for it in list(sc.nodes.values()) + list(sc.edges.values()):
                it.setSelected(True)

    def _set_modified(self, v=True):
        self.modified = v
        self._update_title()

    def _update_title(self):
        name = Path(self.path).stem if self.path else "Sans titre"
        self.setWindowTitle(f"{'● ' if self.modified else ''}{name} — {APP}")

    def _refresh_ui_state(self):
        has = self.tabs.count() > 0 and self.stack.currentWidget() is self.tabs
        for a in (self.a_undo, self.a_redo, self.a_del, self.a_zoom_in, self.a_zoom_out, self.a_fit, self.a_verify,
                  self.a_export, self.a_copy_img, self.a_rename, self.a_dup_diag, self.a_del_diag, self.a_100,
                  self.a_copy, self.a_paste, self.a_cut, self.a_dup, self.a_all):
            a.setEnabled(has)
        self.dock_palette.setVisible(has)
        self.dock_props.setVisible(has)
        if not has:
            self.hint.setText("Choisis un type de diagramme pour commencer.")
            self.control.setText("")

    def show_start(self):
        self.start.refresh_recent(self._recent())
        self.stack.setCurrentWidget(self.start)
        self._refresh_ui_state()

    def show_tabs(self):
        if self.tabs.count():
            self.stack.setCurrentWidget(self.tabs)
        self._refresh_ui_state()
        self._tab_changed(self.tabs.currentIndex())

    # ── diagrams ───────────────────────────────────────────────────────
    def _add_scene(self, data, select=True):
        sc = DiagramScene(data)
        sc.snap_on = self.a_grid.isChecked()
        view = DiagramView(sc)
        view.show_grid = self.a_grid.isChecked()
        sc.model_changed.connect(lambda: (self._set_modified(), self._update_control()))
        sc.message.connect(lambda m: self.statusBar().showMessage(m, 6000))
        sc.tool_changed.connect(self._tool_changed)
        sc.selectionChanged.connect(self._selection_changed)
        view.zoom_changed.connect(lambda z: self.zoom_label.setText(f"{round(z * 100)} %"))
        view.context_menu.connect(lambda item, sp, gp: sc.build_context_menu(item, sp, self).exec_(gp))
        idx = self.tabs.addTab(view, QIcon(diagram_pixmap(sc.meta["type"], 48)), sc.meta["name"])
        if select:
            self.tabs.setCurrentIndex(idx)
        return sc, view

    def new_diagram(self, dtype=None, ask_name=False):
        if dtype is None or ask_name:
            dlg = NewDiagramDialog(self, dtype or "class")
            if dlg.exec_() != QDialog.Accepted:
                return
            dtype = dlg.choice
            name = dlg.name.text().strip()
        else:
            name = ""
        if not name:
            n = sum(1 for s in self.scenes() if s.meta["type"] == dtype) + 1
            name = f"{M.DIAGRAM_TYPES[dtype]['short']} {n}"
        sc, view = self._add_scene({"id": M.new_id(), "name": name, "type": dtype, "notes": "",
                                    "nodes": [], "edges": []})
        self.show_tabs()
        self._set_modified()
        self.statusBar().showMessage("Choisis un élément dans la boîte à outils à gauche, puis clique sur la "
                                     "feuille (ou glisse-le).", 8000)
        view.setFocus()

    def _tab_changed(self, idx):
        sc = self.scene()
        if sc is None:
            self.props.set_scene(None)
            return
        self.palette.set_type(sc.meta["type"])
        self.palette.reflect(sc.tool)
        self.props.set_scene(sc)
        self.notes.blockSignals(True)
        self.notes.setPlainText(sc.meta.get("notes", ""))
        self.notes.blockSignals(False)
        self._update_control()
        self.zoom_label.setText(f"{round(self.view().zoom * 100)} %")
        self._tool_changed(sc.tool)

    def _tab_menu(self, pos):
        idx = self.tabs.tabBar().tabAt(pos)
        if idx < 0:
            return
        self.tabs.setCurrentIndex(idx)
        m = QMenu(self)
        m.addAction(self.a_rename)
        m.addAction(self.a_dup_diag)
        m.addAction(self.a_export)
        m.addSeparator()
        m.addAction(self.a_del_diag)
        m.exec_(self.tabs.tabBar().mapToGlobal(pos))

    def rename_current(self, name):
        sc = self.scene()
        name = name.strip()
        if sc and name and name != sc.meta["name"]:
            sc.meta["name"] = name
            self.tabs.setTabText(self.tabs.currentIndex(), name)
            sc.commit()

    def rename_dialog(self):
        sc = self.scene()
        if not sc:
            return
        name, ok = QInputDialog.getText(self, "Renommer", "Nom du diagramme :", text=sc.meta["name"])
        if ok:
            self.rename_current(name)
            self.props.rebuild()

    def duplicate_diagram(self):
        sc = self.scene()
        if not sc:
            return
        data = sc.to_dict()
        data["id"] = M.new_id()
        data["name"] = sc.meta["name"] + " (copie)"
        self._add_scene(data)
        self._set_modified()

    def delete_diagram(self):
        sc = self.scene()
        if not sc:
            return
        if QMessageBox.question(self, APP, f"Supprimer le diagramme « {sc.meta['name']} » ?\n"
                                "(Cette action ne peut pas être annulée.)") != QMessageBox.Yes:
            return
        w = self.tabs.currentWidget()
        self.tabs.removeTab(self.tabs.currentIndex())
        w.deleteLater()
        self._set_modified()
        if not self.tabs.count():
            self.show_start()

    def _notes_changed(self):
        sc = self.scene()
        if sc is not None:
            sc.meta["notes"] = self.notes.toPlainText()
            sc.commit_later()

    # ── tools / status ────────────────────────────────────────────────
    def _tool_selected(self, mode, kind, locked):
        sc = self.scene()
        if sc is None:
            return
        sc.set_tool(mode, kind or None, locked)
        if self.view():
            self.view().setFocus()

    def _tool_changed(self, tool):
        self.palette.reflect(tool)
        mode, kind = tool
        sc = self.scene()
        lock = " (outil verrouillé — Échap pour arrêter)" if sc and sc.tool_locked else ""
        if mode == "node":
            self.hint.setText(f"➕ {M.NODE_KINDS[kind]['label']} : clique sur la feuille pour le placer.{lock}")
        elif mode == "edge":
            self.hint.setText(f"↗ {M.EDGE_KINDS[kind]['label']} : {M.EDGE_KINDS[kind]['hint']}{lock}")
        else:
            self._selection_changed()

    def _selection_changed(self):
        sc = self.scene()
        if sc is None or sc.tool[0] != "select":
            return
        sel = sc.selectedItems()
        if not sel:
            self.hint.setText("Double-clic sur un élément pour écrire dedans · clic droit pour plus d'options · "
                              "Ctrl+molette pour zoomer · molette (clic) pour se déplacer.")
        elif len(sel) == 1 and isinstance(sel[0], EdgeItem):
            self.hint.setText("Relation : double-clic pour écrire le nom/la garde · tire sur le trait pour le plier · "
                              "glisse les textes pour les placer.")
        else:
            self.hint.setText("Glisse pour déplacer · poignées pour redimensionner · flèches du clavier pour "
                              "ajuster · Suppr pour effacer.")

    def _update_control(self):
        sc = self.scene()
        if sc is None:
            return
        cnt = checks.counts(sc)
        self.control.setText("Contrôle : " + " · ".join(f"{k} {v}" for k, v in cnt))

    def toggle_grid(self):
        on = self.a_grid.isChecked()
        self.settings.setValue("grid", "true" if on else "false")
        for i in range(self.tabs.count()):
            v = self.tabs.widget(i)
            v.show_grid = on
            v.scene().snap_on = on
            v.viewport().update()

    def set_style(self, mode):
        STYLE.set_mode(mode)
        self.settings.setValue("style", mode)
        self.a_style_helha.setChecked(mode == "helha")
        self.a_style_nb.setChecked(mode == "nb")
        for sc in self.scenes():
            for n in sc.nodes.values():
                n.update()
            for e in sc.edges.values():
                e.update_path()
            sc.update()

    def verify(self):
        sc = self.scene()
        if sc:
            VerifyDialog(self, sc, self.view()).exec_()

    # ── project files ──────────────────────────────────────────────────
    def project_data(self):
        return {"format": "studio-uml", "version": 1,
                "active": self.tabs.currentIndex(),
                "diagrams": [s.to_dict() for s in self.scenes()]}

    def _clear_tabs(self):
        while self.tabs.count():
            w = self.tabs.widget(0)
            self.tabs.removeTab(0)
            w.deleteLater()

    def load_project_data(self, data, path=None):
        self._clear_tabs()
        for d in data.get("diagrams", []):
            if d.get("type") in M.DIAGRAM_TYPES:
                self._add_scene(d, select=False)
        self.path = path
        self._set_modified(False)
        if self.tabs.count():
            self.tabs.setCurrentIndex(min(max(0, data.get("active", 0)), self.tabs.count() - 1))
            self.show_tabs()
            QTimer.singleShot(50, lambda: self._view_call("fit"))
        else:
            self.show_start()

    def maybe_save(self):
        if not self.modified or not self.tabs.count():
            return True
        r = QMessageBox.question(self, APP, "Le projet a été modifié. Enregistrer les changements ?",
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
        if r == QMessageBox.Save:
            return self.save()
        return r == QMessageBox.Discard

    def new_project(self):
        if not self.maybe_save():
            return
        self._clear_tabs()
        self.path = None
        self._set_modified(False)
        self.show_start()

    def open_dialog(self):
        if not self.maybe_save():
            return
        start = self.settings.value("last_dir", str(Path.home()))
        p, _ = QFileDialog.getOpenFileName(self, "Ouvrir un projet", start, f"Projets Studio UML (*{EXT});;Tous (*)")
        if p:
            self.open_project(p, ask=False)

    def open_project(self, path, ask=True):
        if not path:
            return
        if ask and not self.maybe_save():
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if data.get("format") != "studio-uml":
                raise ValueError("ce n'est pas un projet Studio UML")
        except Exception as e:
            QMessageBox.warning(self, APP, f"Impossible d'ouvrir le fichier :\n{path}\n\n{e}")
            self._remove_recent(path)
            return
        self.load_project_data(data, str(path))
        self._add_recent(str(path))
        self.settings.setValue("last_dir", str(Path(path).parent))

    def open_example(self, key):
        if not self.maybe_save():
            return
        title, data = examples.EXAMPLES[key]
        self.load_project_data(json.loads(json.dumps(data)), None)
        self._set_modified(False)
        self.statusBar().showMessage(f"Exemple ouvert : {title}. Modifie-le librement, puis Enregistrer sous.", 8000)

    def save(self):
        if not self.path:
            return self.save_as()
        return self._write(self.path)

    def save_as(self):
        start = self.path or str(Path(self.settings.value("last_dir", str(Path.home()))) /
                                 (slugify(self.scene().meta["name"]) + EXT if self.scene() else "projet" + EXT))
        p, _ = QFileDialog.getSaveFileName(self, "Enregistrer le projet", start, f"Projets Studio UML (*{EXT})")
        if not p:
            return False
        if not p.endswith(EXT):
            p += EXT
        ok = self._write(p)
        if ok:
            self.path = p
            self._add_recent(p)
            self.settings.setValue("last_dir", str(Path(p).parent))
            self._update_title()
        return ok

    def _write(self, path):
        for s in self.scenes():
            s.commit()
        try:
            tmp = Path(str(path) + ".tmp")
            tmp.write_text(json.dumps(self.project_data(), ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(path)
        except OSError as e:
            QMessageBox.warning(self, APP, f"Enregistrement impossible :\n{e}")
            return False
        self._set_modified(False)
        self.statusBar().showMessage(f"Enregistré : {path}", 4000)
        if recovery_file().exists():
            recovery_file().unlink()
        return True

    def _write_recovery(self):
        if not self.modified or not self.tabs.count():
            return
        try:
            data_dir().mkdir(parents=True, exist_ok=True)
            data = self.project_data()
            data["recovered_from"] = self.path
            recovery_file().write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def check_recovery(self):
        if not recovery_file().exists():
            return False
        r = QMessageBox.question(self, APP, "Studio UML ne s'est pas fermé correctement la dernière fois.\n"
                                 "Récupérer le travail non enregistré ?")
        try:
            data = json.loads(recovery_file().read_text(encoding="utf-8"))
        except Exception:
            recovery_file().unlink()
            return False
        recovery_file().unlink()
        if r == QMessageBox.Yes:
            self.load_project_data(data, data.get("recovered_from"))
            self._set_modified(True)
            return True
        return False

    def _recent(self):
        r = self.settings.value("recent", []) or []
        if isinstance(r, str):
            r = [r]
        return [p for p in r if Path(p).exists()]

    def _add_recent(self, p):
        r = [x for x in self._recent() if x != p]
        r.insert(0, p)
        self.settings.setValue("recent", r[:8])
        self._refresh_recent()

    def _remove_recent(self, p):
        self.settings.setValue("recent", [x for x in self._recent() if x != p])
        self._refresh_recent()

    def _refresh_recent(self):
        files = self._recent()
        self.recent_menu.clear()
        for f in files:
            self.recent_menu.addAction(Path(f).name, lambda f=f: self.open_project(f))
        self.recent_menu.setEnabled(bool(files))
        self.start.refresh_recent(files)

    # ── export ─────────────────────────────────────────────────────────
    def export_png(self):
        sc = self.scene()
        if sc is None:
            return
        dlg = ExportDialog(self, sc.meta["name"])
        if dlg.exec_() != QDialog.Accepted:
            return
        fmt, scale = dlg.fmt.currentData(), dlg.scale.currentData()
        style, transparent, margin = dlg.style.currentData(), dlg.bg.currentData(), dlg.margin.value()
        if dlg.result_action == "copy":
            QApplication.clipboard().setImage(render_image(sc, scale, transparent, style, margin))
            self.statusBar().showMessage("Image copiée : colle-la dans ton document (Ctrl+V).", 5000)
            return
        start_dir = Path(self.settings.value("export_dir", str(_pictures_dir())))
        if not start_dir.exists():
            start_dir = Path.home()
        default = str(start_dir / f"{slugify(sc.meta['name'])}.{fmt}")
        filters = {"png": "Image PNG (*.png)", "svg": "Image SVG (*.svg)", "pdf": "Document PDF (*.pdf)"}
        p, _ = QFileDialog.getSaveFileName(self, "Exporter", default, filters[fmt])
        if not p:
            return
        if not p.lower().endswith("." + fmt):
            p += "." + fmt
        self.settings.setValue("export_dir", str(Path(p).parent))
        try:
            self._export_file(sc, p, fmt, scale, transparent, style, margin)
        except Exception as e:
            QMessageBox.warning(self, APP, f"Export impossible : {e}")
            return
        self.statusBar().showMessage(f"Exporté : {p}", 8000)

    def _export_file(self, sc, path, fmt, scale=2, transparent=False, style=None, margin=20):
        if fmt == "png":
            img = render_image(sc, scale, transparent, style, margin)
            if not img.save(path, "PNG"):
                raise OSError("écriture du PNG refusée")
        elif fmt == "svg":
            gen = QSvgGenerator()

            def factory(w, h, rect):
                gen.setFileName(path)
                gen.setSize(QSize(w, h))
                gen.setViewBox(QRectF(0, 0, w, h))
                gen.setTitle(sc.meta["name"])
                return gen, QPainter(gen), QRectF(0, 0, w, h)
            render_to(sc, factory, 1.0, margin, "white", style)
        elif fmt == "pdf":
            writer = QPdfWriter(path)

            def factory(w, h, rect):
                writer.setPageSize(QPageSize(QSizeF(w, h), QPageSize.Point))
                writer.setPageMargins(QMarginsF(0, 0, 0, 0))
                writer.setResolution(72)
                writer.setTitle(sc.meta["name"])
                return writer, QPainter(writer), QRectF(0, 0, w, h)
            render_to(sc, factory, 1.0, margin, "white", style)

    def copy_image(self):
        sc = self.scene()
        if sc:
            QApplication.clipboard().setImage(render_image(sc, float(self.settings.value("export/scale", 2)),
                                                           False, self.settings.value("export/style", STYLE.mode)))
            self.statusBar().showMessage("Image du diagramme copiée dans le presse-papiers.", 4000)

    def export_all(self):
        if not self.tabs.count():
            return
        d = QFileDialog.getExistingDirectory(self, "Dossier où enregistrer les PNG",
                                             self.settings.value("export_dir", str(Path.home())))
        if not d:
            return
        self.settings.setValue("export_dir", d)
        scale = int(self.settings.value("export/scale", 2))
        style = self.settings.value("export/style", STYLE.mode)
        names = []
        for sc in self.scenes():
            p = Path(d) / f"{slugify(sc.meta['name'])}.png"
            self._export_file(sc, str(p), "png", scale, False, style)
            names.append(p.name)
        QMessageBox.information(self, APP, f"{len(names)} image(s) exportée(s) dans\n{d}")

    # ── misc ───────────────────────────────────────────────────────────
    def show_help(self):
        QMessageBox.about(self, "Aide — " + APP, """
<h3>Dessiner</h3>
<p><b>Ajouter un élément</b> : clique sur un outil à gauche puis sur la feuille, ou glisse-le sur la feuille.
Double-clic sur un outil pour le garder actif (Échap pour arrêter).</p>
<p><b>Relier</b> : choisis une relation, appuie sur le premier élément et relâche sur le second.
Le sens compte (ex. héritage : de la fille vers la mère ; composition : du tout vers la partie).</p>
<p><b>Écrire</b> : double-clic sur un élément (nom, attribut, méthode, garde…) ou panneau
<i>Propriétés</i> à droite. Dans une classe, double-clic sous la dernière ligne pour ajouter un membre.
Préfixe <code>-</code>, <code>+</code>, <code>#</code> pour la visibilité ; <code>static</code> pour souligner.</p>
<p><b>Plier un trait</b> : sélectionne-le puis tire dessus. Double-clic sur un coude pour le retirer.
Les textes (multiplicités, rôles, gardes) se déplacent à la souris.</p>
<h3>Raccourcis</h3>
<table cellspacing=3>
<tr><td><b>Ctrl+N</b></td><td>Nouveau diagramme</td><td><b>Ctrl+S</b></td><td>Enregistrer</td></tr>
<tr><td><b>Ctrl+Z / Ctrl+Y</b></td><td>Annuler / rétablir</td><td><b>Ctrl+E</b></td><td>Exporter (PNG…)</td></tr>
<tr><td><b>Ctrl+C / V / D</b></td><td>Copier / coller / dupliquer</td><td><b>Ctrl+Shift+C</b></td><td>Copier l'image</td></tr>
<tr><td><b>Suppr</b></td><td>Supprimer</td><td><b>F7</b></td><td>Vérifier</td></tr>
<tr><td><b>Entrée / F2</b></td><td>Écrire dans l'élément</td><td><b>Flèches</b></td><td>Déplacer (Maj : fin)</td></tr>
<tr><td><b>Ctrl+molette</b></td><td>Zoom</td><td><b>Ctrl+0</b></td><td>Tout voir</td></tr>
<tr><td><b>Clic molette</b></td><td>Se déplacer</td><td><b>Ctrl+G</b></td><td>Grille / magnétisme</td></tr>
</table>
<p>Un <i>projet</i> (.huml) contient plusieurs diagrammes (onglets). L'onglet <b>Énoncé</b> à droite
garde le texte de l'exercice avec le diagramme.</p>""")

    def about(self):
        QMessageBox.about(self, APP, f"<h3>{APP} {VERSION}</h3><p>Éditeur de diagrammes UML pour le cours "
                          "<i>Formalisation et modélisation</i> (Informatique industrielle).</p>"
                          "<p>Classes · objets · cas d'utilisation · activité · états-transitions · séquence."
                          "</p><p>Outil personnel, non officiel ; thème inspiré des couleurs HELHa.</p>")

    def closeEvent(self, ev):
        if not self.maybe_save():
            ev.ignore()
            return
        if recovery_file().exists():
            recovery_file().unlink()
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("windowState", self.saveState())
        super().closeEvent(ev)


def selftest(out_dir=None):
    """Render every syllabus example to PNG/SVG/PDF; used by CI on each built binary."""
    import tempfile
    out = Path(out_dir or tempfile.mkdtemp(prefix="studio-uml-selftest-"))
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for key, (title, proj) in examples.EXAMPLES.items():
        for i, d in enumerate(proj["diagrams"]):
            sc = DiagramScene(json.loads(json.dumps(d)))
            DiagramView(sc)
            img = render_image(sc, 2.0, False, "helha")
            if img.isNull() or img.width() < 100 or not img.save(str(out / f"{key}_{i}.png")):
                print(f"FAIL render {key}/{i}")
                return 1
            problems = checks.problems(sc)
            count += 1
            print(f"ok  {key}_{i}.png  {img.width()}x{img.height()}  ({len(problems)} remarque(s))")
    w = MainWindow()
    sc = DiagramScene(examples.EXAMPLES["classes"][1]["diagrams"][0])
    DiagramView(sc)
    w._export_file(sc, str(out / "export.pdf"), "pdf")
    if HAS_SVG:
        w._export_file(sc, str(out / "export.svg"), "svg")
    for f in ("export.pdf",) + (("export.svg",) if HAS_SVG else ()):
        if not (out / f).exists() or (out / f).stat().st_size < 500:
            print(f"FAIL {f}")
            return 1
        print(f"ok  {f}")
    data = json.dumps(examples.EXAMPLES["state"][1])
    if json.loads(data)["format"] != "studio-uml":
        return 1
    w.modified = False
    print(f"SELFTEST OK — {count} diagrammes, SVG={'oui' if HAS_SVG else 'non'}, sortie : {out}")
    return 0


def main():
    if "--version" in sys.argv:
        print(f"{APP} {VERSION}")
        return
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    if sys.platform == "win32":
        try:  # own taskbar icon instead of the Python one
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("helha.studio-uml")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setOrganizationName("studio-uml")
    load_fonts()
    app.setDesktopFileName("studio-uml")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    if "--selftest" in sys.argv:
        i = sys.argv.index("--selftest")
        target = sys.argv[i + 1] if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("-") else None
        sys.exit(selftest(target))
    w = MainWindow()
    w.show()
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if args and Path(args[0]).exists():
        w.open_project(args[0], ask=False)
    elif not w.check_recovery():
        w.show_start()
    sys.exit(app.exec_())
