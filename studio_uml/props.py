"""Right-hand properties panel: edits the selected element(s) or the diagram itself."""
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout,
                             QHeaderView, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QScrollArea,
                             QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from . import checks
from . import model as M
from .icons import tool_icon
from .items import EdgeItem, NodeItem

EDGE_NAME_LABEL = {
    "association": "Nom de l'association", "aggregation": "Nom", "composition": "Nom",
    "generalization": "Texte", "realization": "Texte", "dependency": "Étiquette",
    "assoc_class": "Texte", "link": "Rôle (nom de l'attribut)", "anchor": "Texte",
    "uc_assoc": "Texte", "include": "Précision", "extend": "Condition", "flow": "Garde [ … ]",
    "transition": "événement [garde] / action", "msg_sync": "Message", "msg_async": "Message",
    "msg_return": "Valeur retournée",
}
EDGE_NAME_HINT = {
    "flow": "[oui]", "transition": "evenement [garde] / action", "msg_sync": "payer(montant)",
    "msg_async": "notifier()", "msg_return": "true", "link": "adresse", "association": "possède",
    "extend": "si code promo",
}


class MembersEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, members, kind, enum=False, parent=None):
        super().__init__(parent)
        self.members, self.kind, self.enum = members, kind, enum
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Vis.", "Valeur" if enum else "nom : Type" if kind == "attr"
                                              else "nom(param : Type) : Retour", "static", "abstr."])
        self.table.verticalHeader().hide()
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Fixed)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.setColumnWidth(0, 48)
        if enum:
            for c in (0, 2, 3):
                self.table.setColumnHidden(c, True)
        if kind == "attr" and not enum:
            self.table.setColumnHidden(3, True)
        self.table.verticalHeader().setDefaultSectionSize(30)
        self.table.setMinimumHeight(60)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        for txt, fn, tip in (("+ Ajouter", self.add, "Ajouter une ligne"), ("Supprimer", self.remove, ""),
                             ("↑", lambda: self.move(-1), "Monter"), ("↓", lambda: self.move(1), "Descendre")):
            b = QPushButton(txt)
            b.setProperty("class", "small")
            b.setToolTip(tip)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self._loading = False
        self.load()
        self.table.cellChanged.connect(self._cell_changed)

    def load(self):
        self._loading = True
        self.table.setRowCount(len(self.members))
        for i, m in enumerate(self.members):
            cb = QComboBox()
            cb.addItems(M.VISIBILITIES)
            cb.setCurrentText(m.get("vis", ""))
            cb.currentTextChanged.connect(lambda v, i=i: self._vis(i, v))
            self.table.setCellWidget(i, 0, cb)
            self.table.setItem(i, 1, QTableWidgetItem(m.get("text", "")))
            for col, key in ((2, "static"), (3, "abstract")):
                it = QTableWidgetItem()
                it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                it.setCheckState(Qt.Checked if m.get(key) else Qt.Unchecked)
                self.table.setItem(i, col, it)
        h = self.table.horizontalHeader().sizeHint().height() + 30 * max(1, len(self.members)) + 4
        self.table.setFixedHeight(min(280, h))
        self._loading = False

    def _vis(self, i, v):
        if i < len(self.members):
            self.members[i]["vis"] = v
            self.changed.emit()

    def _cell_changed(self, r, c):
        if self._loading or r >= len(self.members):
            return
        it = self.table.item(r, c)
        if c == 1:
            self.members[r]["text"] = it.text().strip()
        elif c == 2:
            self.members[r]["static"] = it.checkState() == Qt.Checked
        elif c == 3:
            self.members[r]["abstract"] = it.checkState() == Qt.Checked
        self.changed.emit()

    def add(self):
        if self.enum:
            m = {"vis": "", "text": f"VALEUR_{len(self.members) + 1}", "static": False, "abstract": False}
        elif self.kind == "attr":
            m = {"vis": "-", "text": "attribut : Type", "static": False, "abstract": False}
        else:
            m = {"vis": "+", "text": "methode() : void", "static": False, "abstract": False}
        self.members.append(m)
        self.load()
        self.changed.emit()
        r = len(self.members) - 1
        self.table.setCurrentCell(r, 1)
        self.table.editItem(self.table.item(r, 1))

    def remove(self):
        r = self.table.currentRow()
        if 0 <= r < len(self.members):
            del self.members[r]
            self.load()
            self.changed.emit()

    def move(self, d):
        r = self.table.currentRow()
        j = r + d
        if 0 <= r < len(self.members) and 0 <= j < len(self.members):
            self.members[r], self.members[j] = self.members[j], self.members[r]
            self.load()
            self.table.setCurrentCell(j, 1)
            self.changed.emit()


class SlotsEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, slots, parent=None):
        super().__init__(parent)
        self.slots = slots
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Attribut", "Valeur"])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        for txt, fn in (("+ Ajouter", self.add), ("Supprimer", self.remove)):
            b = QPushButton(txt)
            b.setProperty("class", "small")
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self._loading = False
        self.load()
        self.table.cellChanged.connect(self._changed)

    def load(self):
        self._loading = True
        self.table.setRowCount(len(self.slots))
        for i, (a, v) in enumerate(self.slots):
            self.table.setItem(i, 0, QTableWidgetItem(a))
            self.table.setItem(i, 1, QTableWidgetItem(v))
        self.table.verticalHeader().setDefaultSectionSize(28)
        self.table.setFixedHeight(min(260, self.table.horizontalHeader().sizeHint().height()
                                      + 28 * max(1, len(self.slots)) + 4))
        self._loading = False

    def _changed(self, r, c):
        if self._loading:
            return
        self.slots[r][c] = self.table.item(r, c).text().strip()
        self.changed.emit()

    def add(self):
        self.slots.append(["attribut", "valeur"])
        self.load()
        self.changed.emit()
        self.table.editItem(self.table.item(len(self.slots) - 1, 0))

    def remove(self):
        r = self.table.currentRow()
        if 0 <= r < len(self.slots):
            del self.slots[r]
            self.load()
            self.changed.emit()


class PropertiesPanel(QScrollArea):
    def __init__(self, main, parent=None):
        super().__init__(parent)
        self.main = main
        self.scene = None
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(330)
        self._own = False
        self._notes_timer = QTimer(self, singleShot=True, interval=600)
        self._notes_timer.timeout.connect(lambda: self.scene and self._commit())
        self.rebuild()

    def set_scene(self, scene):
        if self.scene is not None:
            try:
                self.scene.selectionChanged.disconnect(self.rebuild)
                self.scene.model_changed.disconnect(self._model_changed)
            except (TypeError, RuntimeError):
                pass
        self.scene = scene
        if scene is not None:
            scene.selectionChanged.connect(self.rebuild)
            scene.model_changed.connect(self._model_changed)
        self.rebuild()

    def _model_changed(self):
        if not self._own:
            QTimer.singleShot(0, self.rebuild)

    def _commit(self):
        self._own = True
        try:
            self.scene.commit()
        finally:
            self._own = False

    # ── builders ──────────────────────────────────────────────────────
    def _page(self, title, icon_kind=None, subtitle=None):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(8)
        head = QHBoxLayout()
        if icon_kind:
            ic = QLabel()
            ic.setPixmap(tool_icon(icon_kind, 64).pixmap(30, 30))
            head.addWidget(ic)
        tl = QVBoxLayout()
        t = QLabel(title)
        t.setStyleSheet("font-weight:bold; font-size:11.5pt;")
        tl.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setWordWrap(True)
            s.setStyleSheet("color:#6B7280; font-size:8.5pt;")
            tl.addWidget(s)
        head.addLayout(tl, 1)
        lay.addLayout(head)
        return w, lay

    def _form(self, lay, title=None):
        box = QGroupBox(title.upper() if title else "")
        f = QFormLayout(box)
        f.setLabelAlignment(Qt.AlignLeft)
        f.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        f.setContentsMargins(10, 12, 10, 10)
        lay.addWidget(box)
        return f

    def _line(self, d, key, apply, placeholder=""):
        e = QLineEdit(str(d.get(key, "")))
        e.setPlaceholderText(placeholder)
        e.textEdited.connect(lambda t: (d.__setitem__(key, t), apply(False)))
        e.editingFinished.connect(lambda: apply(True))
        return e

    def _text(self, d, key, apply, placeholder="", height=90):
        e = QPlainTextEdit(d.get(key, ""))
        e.setPlaceholderText(placeholder)
        e.setFixedHeight(height)
        timer = QTimer(e, singleShot=True, interval=500)
        timer.timeout.connect(lambda: apply(True))
        e.textChanged.connect(lambda: (d.__setitem__(key, e.toPlainText()), apply(False), timer.start()))
        return e

    def _check(self, d, key, text, apply):
        c = QCheckBox(text)
        c.setChecked(bool(d.get(key)))
        c.toggled.connect(lambda v: (d.__setitem__(key, v), apply(True)))
        return c

    def _combo(self, d, key, items, apply, editable=False):
        c = QComboBox()
        c.setEditable(editable)
        for it in items:
            if isinstance(it, tuple):
                c.addItem(it[1], it[0])
            else:
                c.addItem(it, it)
        cur = d.get(key, "")
        idx = c.findData(cur)
        if idx >= 0:
            c.setCurrentIndex(idx)
        elif editable:
            c.setEditText(cur)
        if editable:
            c.lineEdit().textEdited.connect(lambda t: (d.__setitem__(key, t), apply(False)))
            c.lineEdit().editingFinished.connect(lambda: apply(True))
            c.activated.connect(lambda i: (d.__setitem__(key, c.itemData(i)), apply(True)))
        else:
            c.currentIndexChanged.connect(lambda i: (d.__setitem__(key, c.itemData(i)), apply(True)))
        return c

    def rebuild(self):
        old = self.takeWidget()
        sc = self.scene
        if sc is None:
            w, lay = self._page("Aucun diagramme")
            lay.addStretch(1)
        else:
            try:
                sel = sc.selectedItems()
            except RuntimeError:  # scene already destroyed (tab closed / app quitting)
                self.scene = None
                return
            nodes = [i for i in sel if isinstance(i, NodeItem)]
            edges = [i for i in sel if isinstance(i, EdgeItem)]
            if len(sel) == 1 and nodes:
                w = self._node_page(nodes[0])
            elif len(sel) == 1 and edges:
                w = self._edge_page(edges[0])
            elif sel:
                w = self._multi_page(nodes, edges)
            else:
                w = self._diagram_page()
        self.setWidget(w)
        if old is not None:
            old.deleteLater()

    def _node_apply(self, node):
        def apply(final):
            node.refresh()
            if final:
                self._commit()
        return apply

    def _color_row(self, f, d, apply):
        f.addRow("Couleur", self._combo(d, "fill", [(k, k or "Par défaut") for k in M.NODE_FILLS], apply))

    def _node_page(self, node):
        d = node.d
        k = d["kind"]
        apply = self._node_apply(node)
        label = M.NODE_KINDS.get(k, {}).get("label", k)
        icon = k
        if k == "class":
            st = d.get("stereotype")
            icon = {"interface": "interface", "enumeration": "enum"}.get(st, "abstract" if d.get("abstract") else "class")
            label = {"interface": "Interface", "enumeration": "Énumération"}.get(st, "Classe")
        if k == "fork" and d.get("orient") == "v":
            icon = "forkv"
        if k == "lifeline" and d.get("actor"):
            icon = "actorline"
        w, lay = self._page(label, icon, "Double-clic sur l'élément pour écrire directement dedans.")

        if k == "class":
            f = self._form(lay, "Classe")
            f.addRow("Nom", self._line(d, "name", apply))
            f.addRow("Stéréotype", self._combo(d, "stereotype", M.STEREOTYPES, self._class_restyle(node), True))
            if d.get("stereotype") != "enumeration":
                f.addRow("", self._check(d, "abstract", "Abstraite (nom en italique)", apply))
            f.addRow("", self._check(d, "show_attrs", "Compartiment attributs", apply))
            if d.get("stereotype") != "enumeration":
                f.addRow("", self._check(d, "show_ops", "Compartiment méthodes", apply))
            self._color_row(f, d, apply)
            enum = d.get("stereotype") == "enumeration"
            box = QGroupBox("VALEURS" if enum else "ATTRIBUTS")
            bl = QVBoxLayout(box)
            me = MembersEditor(d.setdefault("attrs", []), "attr", enum)
            me.changed.connect(lambda: apply(True))
            bl.addWidget(me)
            lay.addWidget(box)
            if not enum:
                box = QGroupBox("MÉTHODES")
                bl = QVBoxLayout(box)
                me2 = MembersEditor(d.setdefault("ops", []), "op")
                me2.changed.connect(lambda: apply(True))
                bl.addWidget(me2)
                lay.addWidget(box)
            hint = QLabel("Constructeur : <code>+ Livre(titre : String)</code> · "
                          "Static = souligné · Abstrait = italique.")
            hint.setWordWrap(True)
            hint.setStyleSheet("color:#6B7280; font-size:8.5pt;")
            lay.addWidget(hint)
        elif k == "object":
            f = self._form(lay, "Objet")
            f.addRow("Nom (variable)", self._line(d, "name", apply, "dune"))
            f.addRow("Classe", self._line(d, "classname", apply, "Livre"))
            self._color_row(f, d, apply)
            box = QGroupBox("VALEURS DES ATTRIBUTS")
            bl = QVBoxLayout(box)
            se = SlotsEditor(d.setdefault("slots", []))
            se.changed.connect(lambda: apply(True))
            bl.addWidget(se)
            lay.addWidget(box)
        elif k in ("note", "text"):
            f = self._form(lay, label)
            f.addRow("Texte", self._text(d, "text", apply, height=120))
            if k == "text":
                f.addRow("", self._check(d, "bold", "Gras", apply))
            else:
                self._color_row(f, d, apply)
        elif k in ("actor", "usecase", "system", "action", "swimlane"):
            f = self._form(lay, label)
            ph = {"usecase": "Retirer de l'argent", "action": "Vérifier le stock", "actor": "Client",
                  "system": "Distributeur de billets", "swimlane": "Vendeur"}[k]
            f.addRow("Nom", self._line(d, "name", apply, ph))
            self._color_row(f, d, apply)
        elif k in ("decision", "choice"):
            f = self._form(lay, label)
            f.addRow("Texte (facultatif)", self._line(d, "name", apply, "Article en stock ?"))
            tip = QLabel("Les gardes <b>[oui]</b> / <b>[non]</b> s'écrivent sur les flèches qui sortent.")
            tip.setWordWrap(True)
            f.addRow(tip)
        elif k == "fork":
            f = self._form(lay, label)
            f.addRow("Orientation", self._combo(d, "orient", [("h", "Horizontale"), ("v", "Verticale")],
                                                self._fork_orient(node)))
        elif k == "state":
            f = self._form(lay, "État")
            f.addRow("Nom", self._line(d, "name", apply, "Allumée"))
            te = self._text(d, "activities", apply, "entry / allumer le voyant\ndo / chauffer\nexit / …", 80)
            f.addRow("Actions internes", te)
            b = QPushButton("Insérer entry / do / exit")
            b.clicked.connect(lambda: te.setPlainText((te.toPlainText() + "\n" if te.toPlainText() else "")
                                                       + "entry / \ndo / \nexit / "))
            f.addRow("", b)
            self._color_row(f, d, apply)
        elif k == "lifeline":
            f = self._form(lay, "Participant")
            f.addRow("Nom", self._line(d, "name", apply, "panier"))
            f.addRow("Classe", self._line(d, "classname", apply, "Panier"))
            f.addRow("", self._check(d, "actor", "Dessiner comme un acteur (bonhomme)", apply))
        elif k == "fragment":
            f = self._form(lay, "Fragment combiné")
            f.addRow("Opérateur", self._combo(d, "operator", M.FRAGMENT_OPERATORS, apply, True))
            g = QPlainTextEdit("\n".join(d.get("guards", [])))
            g.setFixedHeight(80)

            def guards_changed():
                lines = g.toPlainText().split("\n")
                d["guards"] = [l.strip() for l in lines] or [""]
                apply(False)
                tmr.start()
            tmr = QTimer(g, singleShot=True, interval=500)
            tmr.timeout.connect(lambda: apply(True))
            g.textChanged.connect(guards_changed)
            f.addRow("Gardes", g)
            tip = QLabel("Une ligne par opérande, ex. <code>[solde ≥ montant]</code> puis <code>[sinon]</code>. "
                         "Glisse les lignes pointillées pour les déplacer.")
            tip.setWordWrap(True)
            tip.setStyleSheet("color:#6B7280; font-size:8.5pt;")
            f.addRow(tip)
        else:
            info = {"initial": "Le processus commence ici. Une seule flèche sort.",
                    "final": "Le processus se termine ici.",
                    "flowfinal": "Termine seulement cette branche.",
                    "activation": "Période pendant laquelle le participant traite un message. "
                                  "Elle se colle à la ligne de vie la plus proche ; tire ses poignées "
                                  "pour l'allonger."}.get(k, "")
            lbl = QLabel(info)
            lbl.setWordWrap(True)
            lay.addWidget(lbl)
        lay.addWidget(self._node_actions(node))
        lay.addStretch(1)
        return w

    def _node_actions(self, node):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 6, 0, 0)
        for txt, fn in (("Dupliquer", self.scene.duplicate), ("Premier plan", lambda: self.scene.raise_lower(True)),
                        ("Supprimer", self.scene.delete_selection)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            h.addWidget(b)
        return box

    def _class_restyle(self, node):
        def apply(final):
            d = node.d
            if d.get("stereotype") == "interface":
                d["show_attrs"] = bool(d.get("attrs"))
            if d.get("stereotype") == "enumeration":
                d["show_ops"] = False
            node.refresh()
            if final:
                self._commit()
                QTimer.singleShot(0, self.rebuild)
        return apply

    def _fork_orient(self, node):
        def apply(final):
            d = node.d
            if (d["orient"] == "v") != (d["h"] > d["w"]):
                d["w"], d["h"] = d["h"], d["w"]
            node.refresh()
            self._commit()
            QTimer.singleShot(0, self.rebuild)
        return apply

    # ── edges ─────────────────────────────────────────────────────────
    def _edge_apply(self, edge):
        def apply(final):
            edge.update_path()
            edge.update()
            if final:
                self._commit()
        return apply

    def change_edge_kind(self, edge, kind):
        sc = self.scene
        data = sc.to_dict()
        for ed in data["edges"]:
            if ed["id"] == edge.d["id"]:
                ed["kind"] = kind
                if kind in M.HAS_ENDS:
                    for k in ("src_mult", "src_role", "dst_mult", "dst_role"):
                        ed.setdefault(k, "")
                ed["route"] = "ortho" if kind in ("generalization", "realization") else "straight"
                if kind == "dependency" and not ed.get("name"):
                    ed["name"] = "«use»"
                if kind != "dependency" and ed.get("name") == "«use»":
                    ed["name"] = ""
                ed["points"] = []
        sc.load(data, keep_selection=[edge.d["id"]])
        sc.commit()
        self.rebuild()

    def _edge_page(self, edge):
        d = edge.d
        k = d["kind"]
        apply = self._edge_apply(edge)
        icon = "navigable" if k == "association" and d.get("nav") == "dst" else k
        src_n, dst_n = checks._name(edge.src), (checks._name(edge.dst) if isinstance(edge.dst, NodeItem)
                                               else "association")
        w, lay = self._page(M.EDGE_KINDS[k]["label"], icon, f"{src_n}  →  {dst_n}")
        hint = QLabel(M.EDGE_KINDS[k]["hint"])
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#6B7280; font-size:8.5pt;")
        lay.addWidget(hint)
        f = self._form(lay, "Relation")
        if k in ("association", "aggregation", "composition", "generalization", "realization", "dependency"):
            c = QComboBox()
            for kk in ("association", "aggregation", "composition", "generalization", "realization", "dependency"):
                c.addItem(tool_icon(kk), M.EDGE_KINDS[kk]["label"], kk)
            c.setCurrentIndex(c.findData(k))
            c.currentIndexChanged.connect(lambda i: self.change_edge_kind(edge, c.itemData(i)))
            f.addRow("Type", c)
        if k not in ("assoc_class", "anchor"):
            f.addRow(EDGE_NAME_LABEL.get(k, "Nom"), self._line(d, "name", apply, EDGE_NAME_HINT.get(k, "")))
        if k in ("association", "aggregation", "composition", "link"):
            nav = [("none", "Aucune (dans les deux sens)"), ("dst", f"Vers {dst_n}  →"),
                   ("src", f"Vers {src_n}  ←"), ("both", "Dans les deux sens (flèches)")]
            d.setdefault("nav", "none")
            f.addRow("Navigabilité", self._combo(d, "nav", nav, apply))
        if k in M.HAS_ENDS:
            for end, who in (("src", src_n), ("dst", dst_n)):
                ff = self._form(lay, f"Côté {who}")
                if k != "link":
                    ff.addRow("Multiplicité", self._combo(d, f"{end}_mult", M.MULTIPLICITIES, apply, True))
                ff.addRow("Rôle", self._line(d, f"{end}_role", apply, "livres"))
            if k != "link":
                tip = QLabel("La multiplicité se lit à l'autre bout : « un A, combien de B ? » s'écrit côté B.")
                tip.setWordWrap(True)
                tip.setStyleSheet("color:#6B7280; font-size:8.5pt;")
                lay.addWidget(tip)
        if k not in M.MESSAGE_KINDS:
            ff = self._form(lay, "Tracé")
            ff.addRow("Trait", self._combo(d, "route", [("straight", "Droit"), ("ortho", "Angles droits")],
                                           lambda final: (d.__setitem__("points", []), apply(final))))
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 0, 0, 0)
            for txt, fn in (("Inverser le sens", lambda: (edge.reverse(), self._commit(), self.rebuild())),
                            ("Sans coudes", lambda: (d.__setitem__("points", []), apply(True))),
                            ("Replacer textes", lambda: (d.__setitem__("labels", {}), apply(True)))):
                b = QPushButton(txt)
                b.clicked.connect(fn)
                h.addWidget(b)
            ff.addRow(row)
            tip = QLabel("Pour plier le trait : sélectionne-le puis tire dessus. Double-clic sur un coude "
                         "pour le retirer.")
            tip.setWordWrap(True)
            tip.setStyleSheet("color:#6B7280; font-size:8.5pt;")
            ff.addRow(tip)
        else:
            c = QComboBox()
            for kk in ("msg_sync", "msg_async", "msg_return"):
                c.addItem(tool_icon(kk), M.EDGE_KINDS[kk]["label"], kk)
            c.setCurrentIndex(c.findData(k))
            c.currentIndexChanged.connect(lambda i: self.change_edge_kind(edge, c.itemData(i)))
            f.insertRow(0, "Type", c)
        b = QPushButton("Supprimer la relation")
        b.clicked.connect(self.scene.delete_selection)
        lay.addWidget(b)
        lay.addStretch(1)
        return w

    # ── multi / diagram ───────────────────────────────────────────────
    def _multi_page(self, nodes, edges):
        w, lay = self._page(f"{len(nodes) + len(edges)} éléments sélectionnés", None,
                            f"{len(nodes)} élément(s), {len(edges)} relation(s)")
        if len(nodes) >= 2:
            box = QGroupBox("ALIGNER")
            g = QGridLayout(box)
            acts = [("⇤ Gauche", "left"), ("↔ Centre", "hcenter"), ("⇥ Droite", "right"),
                    ("⤒ Haut", "top"), ("↕ Milieu", "vcenter"), ("⤓ Bas", "bottom")]
            for i, (t, m) in enumerate(acts):
                b = QPushButton(t)
                b.clicked.connect(lambda _c, m=m: self.scene.align(m))
                g.addWidget(b, i // 3, i % 3)
            if len(nodes) >= 3:
                for i, (t, m) in enumerate((("Répartir horizontalement", "hdist"),
                                            ("Répartir verticalement", "vdist"))):
                    b = QPushButton(t)
                    b.clicked.connect(lambda _c, m=m: self.scene.align(m))
                    g.addWidget(b, 2, i * 2 if i == 0 else 1, 1, 2 if i == 0 else 2)
            lay.addWidget(box)
        row = QHBoxLayout()
        for txt, fn in (("Dupliquer", self.scene.duplicate), ("Supprimer", self.scene.delete_selection)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            row.addWidget(b)
        lay.addLayout(row)
        lay.addStretch(1)
        return w

    def _diagram_page(self):
        sc = self.scene
        t = sc.meta.get("type", "class")
        info = M.DIAGRAM_TYPES[t]
        w, lay = self._page(sc.meta.get("name", ""), None, info["label"])
        q = QLabel(f"<span style='color:#00736E'><b>Question :</b> {info['question']}</span>")
        q.setWordWrap(True)
        lay.addWidget(q)
        f = self._form(lay, "Diagramme")
        e = QLineEdit(sc.meta.get("name", ""))
        e.editingFinished.connect(lambda: self.main.rename_current(e.text()))
        f.addRow("Nom", e)
        box = QGroupBox("CONTRÔLE")
        bl = QVBoxLayout(box)
        txt = "<br>".join(f"{k} : <b>{v}</b>" for k, v in checks.counts(sc))
        lbl = QLabel(txt or "—")
        bl.addWidget(lbl)
        b = QPushButton("Vérifier le diagramme  (F7)")
        b.setProperty("class", "primary")
        b.clicked.connect(self.main.verify)
        bl.addWidget(b)
        lay.addWidget(box)
        help_box = QGroupBox("RAPPEL DE NOTATION")
        hl = QVBoxLayout(help_box)
        hlp = QLabel(checks.HELP.get(t, ""))
        hlp.setWordWrap(True)
        hlp.setTextFormat(Qt.RichText)
        hlp.setStyleSheet("font-size:9pt;")
        hl.addWidget(hlp)
        lay.addWidget(help_box)
        lay.addStretch(1)
        return w
