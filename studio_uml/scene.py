"""Diagram scene (model + tools + undo) and the view that displays it."""
import copy
import json

from PyQt5.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import (QGraphicsLineItem, QGraphicsScene,
                             QGraphicsView, QLineEdit, QMenu, QPlainTextEdit)

from . import model as M
from .items import NODE_CLASSES, EdgeItem, LabelItem, NodeItem, snap
from .theme import ACCENT, STYLE

MIME_NODE = "application/x-studio-uml-node"
_CLIPBOARD = {"data": None}


class DiagramScene(QGraphicsScene):
    model_changed = pyqtSignal()
    edit_requested = pyqtSignal(dict)
    message = pyqtSignal(str)
    tool_changed = pyqtSignal(object)

    def __init__(self, data):
        super().__init__()
        self.meta = {k: data.get(k) for k in ("id", "name", "type", "notes")}
        self.meta["id"] = self.meta["id"] or M.new_id()
        self.meta["notes"] = self.meta["notes"] or ""
        self.nodes, self.edges = {}, {}
        self.tool = ("select", None)
        self.tool_locked = False
        self.snap_on = True
        self.undo_stack, self.redo_stack = [], []
        self._temp = None
        self._edge_src = None
        self._press_state = None
        self._hover_target = None
        self._commit_timer = QTimer(self, singleShot=True, interval=500)
        self._commit_timer.timeout.connect(self.commit)
        self.load(data)
        self.last_state = self.serialize()

    # ── model ──────────────────────────────────────────────────────────
    def load(self, data, keep_selection=()):
        for it in list(self.items()):
            self.removeItem(it)
        self.nodes, self.edges = {}, {}
        for nd in data.get("nodes", []):
            self._add_node_item(copy.deepcopy(nd))
        self.align_activations()
        pending = [copy.deepcopy(e) for e in data.get("edges", [])]
        pending.sort(key=lambda e: e["kind"] == "assoc_class")
        for ed in pending:
            self._add_edge_item(ed)
        for i in keep_selection:
            it = self.nodes.get(i) or self.edges.get(i)
            if it:
                it.setSelected(True)
        self.update_scene_rect()

    def to_dict(self):
        return {**self.meta,
                "nodes": [copy.deepcopy(n.d) for n in self.nodes.values()],
                "edges": [copy.deepcopy(e.d) for e in self.edges.values()]}

    def serialize(self):
        return json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)

    def _add_node_item(self, d):
        cls = NODE_CLASSES.get(d["kind"])
        if not cls:
            return None
        it = cls(d)
        self.addItem(it)
        self.nodes[d["id"]] = it
        return it

    def _add_edge_item(self, d):
        src = self.nodes.get(d["src"])
        dst = self.nodes.get(d["dst"]) or self.edges.get(d["dst"])
        if not src or not dst:
            return None
        e = EdgeItem(d, src, dst)
        self.addItem(e)
        for k in e.label_keys():
            lbl = LabelItem(e, k)
            e.labels[k] = lbl
            self.addItem(lbl)
        self.edges[d["id"]] = e
        e.update_path()
        return e

    def _remove_edge_item(self, e):
        for a in list(e.attached):
            self._remove_edge_item(a)
        e.detach()
        for lbl in e.labels.values():
            self.removeItem(lbl)
        self.removeItem(e)
        self.edges.pop(e.d["id"], None)

    def _remove_node_item(self, n):
        for e in list(n.edges):
            if e.d["id"] in self.edges:
                self._remove_edge_item(e)
        self.removeItem(n)
        self.nodes.pop(n.d["id"], None)

    def update_scene_rect(self):
        r = QRectF(-200, -200, 2400, 1800)
        if self.nodes:
            r = r.united(self.itemsBoundingRect().adjusted(-600, -600, 600, 600))
        self.setSceneRect(r)

    def content_rect(self):
        r = QRectF()
        for it in list(self.nodes.values()) + list(self.edges.values()):
            r = r.united(it.sceneBoundingRect())
        for e in self.edges.values():
            for lbl in e.labels.values():
                if lbl.isVisible():
                    r = r.united(lbl.sceneBoundingRect())
        return r

    # ── undo / redo ────────────────────────────────────────────────────
    def commit(self):
        self._commit_timer.stop()
        s = self.serialize()
        if s != self.last_state:
            self.undo_stack.append(self.last_state)
            del self.undo_stack[:-200]
            self.redo_stack.clear()
            self.last_state = s
            self.update_scene_rect()
            self.model_changed.emit()

    def commit_later(self):
        self._commit_timer.start()

    def _restore(self, state):
        sel = [getattr(i, "d", {}).get("id") for i in self.selectedItems()]
        data = json.loads(state)
        self.meta.update({k: data.get(k) for k in ("name", "notes")})
        self.load(data, keep_selection=sel)
        self.last_state = state
        self.model_changed.emit()

    def undo(self):
        self.commit()
        if self.undo_stack:
            self.redo_stack.append(self.last_state)
            self._restore(self.undo_stack.pop())

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.last_state)
            self._restore(self.redo_stack.pop())

    # ── creation / deletion ────────────────────────────────────────────
    def set_tool(self, kind, value=None, locked=False):
        self.tool = (kind, value)
        self.tool_locked = locked
        self._cancel_temp()
        self.tool_changed.emit(self.tool)

    def create_node(self, kind, pos, edit=True):
        meta = M.NODE_KINDS[kind]
        x = snap(pos.x() - meta["w"] / 2, self.snap_on)
        y = snap(pos.y() - (18 if kind in ("lifeline", "actorline") else meta["h"] / 2), self.snap_on)
        d = M.default_node(kind, x, y)
        if d["kind"] == "swimlane":
            # line up with the last lane
            lanes = [n for n in self.nodes.values() if n.d["kind"] == "swimlane"]
            if lanes:
                last = max(lanes, key=lambda n: n.pos().x())
                if abs(pos.x() - (last.pos().x() + last.w)) < 150:
                    d["x"], d["y"], d["h"] = last.pos().x() + last.w, last.pos().y(), last.h
            d["name"] = f"Couloir {len(lanes) + 1}"
        if d["kind"] == "lifeline":
            lls = [n for n in self.nodes.values() if n.d["kind"] == "lifeline"]
            if lls:
                d["y"] = min(n.pos().y() for n in lls)
                d["h"] = max(n.h for n in lls)
        if d["kind"] == "activation":
            best = None
            for n in self.nodes.values():
                if n.d["kind"] == "lifeline":
                    dist = abs(n.center_x() - pos.x())
                    if dist < 60 and (best is None or dist < best[0]):
                        best = (dist, n)
            if best:
                d["x"] = best[1].center_x() - 7
        it = self._add_node_item(d)
        self.clearSelection()
        it.setSelected(True)
        self.commit()
        if edit and it.EDIT_ON_CREATE:
            info = it.edit_field_at(QPointF(it.w / 2, 4 if d["kind"] in ("class", "object", "swimlane",
                                                                          "system", "lifeline") else it.h / 2))
            if info:
                QTimer.singleShot(0, lambda: self.request_edit(it, info, select_all=True))
        return it

    def create_edge(self, kind, src, dst, y=None):
        sk = src.d["kind"]
        dk = "edge" if isinstance(dst, EdgeItem) else dst.d["kind"]
        why = M.can_connect(kind, sk, dk)
        if why:
            self.message.emit("⚠ " + why)
            return None
        if kind not in M.MESSAGE_KINDS and src is dst and kind not in ("transition", "association",
                                                                      "navigable", "dependency", "flow"):
            self.message.emit("⚠ Cette relation ne peut pas relier un élément à lui-même.")
            return None
        d = M.default_edge(kind, src.d["id"], dst.d["id"])
        if kind == "navigable":
            d["kind"], d["nav"] = "association", "dst"
        if kind in M.MESSAGE_KINDS:
            d["y"] = snap(y, self.snap_on)
            d["name"] = "" if kind == "msg_return" else "message()"
        e = self._add_edge_item(d)
        self.clearSelection()
        e.setSelected(True)
        self.commit()
        if kind in M.MESSAGE_KINDS or kind == "transition":
            QTimer.singleShot(0, lambda: self.request_label_edit(e, "name", select_all=True))
        return e

    def delete_selection(self):
        sel = self.selectedItems()
        if not sel:
            return
        for it in sel:
            if isinstance(it, EdgeItem) and it.d["id"] in self.edges:
                self._remove_edge_item(it)
        for it in sel:
            if isinstance(it, NodeItem) and it.d["id"] in self.nodes:
                self._remove_node_item(it)
        self.commit()

    # ── clipboard ──────────────────────────────────────────────────────
    def copy_selection(self):
        nodes = [n for n in self.nodes.values() if n.isSelected()]
        ids = {n.d["id"] for n in nodes}
        edges = [e for e in self.edges.values() if e.d["src"] in ids and e.d["dst"] in ids]
        eids = {e.d["id"] for e in edges}
        edges += [e for e in self.edges.values() if e.kind == "assoc_class" and e.d["src"] in ids
                  and e.d["dst"] in eids]
        if not nodes:
            return False
        _CLIPBOARD["data"] = {"nodes": [copy.deepcopy(n.d) for n in nodes],
                              "edges": [copy.deepcopy(e.d) for e in edges]}
        return True

    def paste(self, offset=30):
        data = _CLIPBOARD["data"]
        if not data:
            return
        remap = {}
        for nd in data["nodes"]:
            remap[nd["id"]] = M.new_id()
        for ed in data["edges"]:
            remap[ed["id"]] = M.new_id()
        self.clearSelection()
        new_items = []
        for nd in data["nodes"]:
            d = copy.deepcopy(nd)
            d["id"] = remap[nd["id"]]
            d["x"] += offset
            d["y"] += offset
            new_items.append(self._add_node_item(d))
        for ed in sorted(data["edges"], key=lambda e: e["kind"] == "assoc_class"):
            d = copy.deepcopy(ed)
            d["id"], d["src"], d["dst"] = remap[ed["id"]], remap[ed["src"]], remap.get(ed["dst"], ed["dst"])
            if "y" in d:
                d["y"] += offset
            d["points"] = [[x + offset, y + offset] for x, y in d.get("points", [])]
            new_items.append(self._add_edge_item(d))
        for it in new_items:
            if it:
                it.setSelected(True)
        # shift the clipboard so repeated pastes cascade
        for nd in data["nodes"]:
            nd["x"] += offset
            nd["y"] += offset
        for ed in data["edges"]:
            if "y" in ed:
                ed["y"] += offset
            ed["points"] = [[x + offset, y + offset] for x, y in ed.get("points", [])]
        self.commit()

    def duplicate(self):
        if self.copy_selection():
            self.paste()

    # ── layout helpers ─────────────────────────────────────────────────
    def nudge(self, dx, dy):
        for it in self.selectedItems():
            if isinstance(it, NodeItem):
                it.moveBy(dx, dy)
            elif isinstance(it, EdgeItem) and it.kind in M.MESSAGE_KINDS:
                it.d["y"] += dy
                it.update_path()
        self.commit_later()

    def align(self, mode):
        ns = [n for n in self.selectedItems() if isinstance(n, NodeItem)]
        if len(ns) < 2:
            return
        rs = [n.scene_rect() for n in ns]
        if mode == "left":
            v = min(r.left() for r in rs)
            for n in ns:
                n.setPos(v, n.pos().y())
        elif mode == "right":
            v = max(r.right() for r in rs)
            for n in ns:
                n.setPos(v - n.w, n.pos().y())
        elif mode == "hcenter":
            v = sum(r.center().x() for r in rs) / len(rs)
            for n in ns:
                n.setPos(v - n.w / 2, n.pos().y())
        elif mode == "top":
            v = min(r.top() for r in rs)
            for n in ns:
                n.setPos(n.pos().x(), v)
        elif mode == "bottom":
            v = max(r.bottom() for r in rs)
            for n in ns:
                n.setPos(n.pos().x(), v - n.h)
        elif mode == "vcenter":
            v = sum(r.center().y() for r in rs) / len(rs)
            for n in ns:
                n.setPos(n.pos().x(), v - n.h / 2)
        elif mode in ("hdist", "vdist") and len(ns) > 2:
            horiz = mode == "hdist"
            ns.sort(key=lambda n: n.pos().x() if horiz else n.pos().y())
            first, last = ns[0], ns[-1]
            total = sum(n.w if horiz else n.h for n in ns)
            span = (last.pos().x() + last.w - first.pos().x()) if horiz else (last.pos().y() + last.h - first.pos().y())
            gap = (span - total) / (len(ns) - 1)
            cur = first.pos().x() if horiz else first.pos().y()
            for n in ns:
                if horiz:
                    n.setPos(cur, n.pos().y())
                    cur += n.w + gap
                else:
                    n.setPos(n.pos().x(), cur)
                    cur += n.h + gap
        self.commit()

    def raise_lower(self, up):
        for it in self.selectedItems():
            if isinstance(it, NodeItem):
                zs = [n.zValue() for n in self.nodes.values()]
                z = (max(zs) + 1) if up else (min(zs) - 1)
                it.setZValue(z)
                it.d["z"] = z
        self.commit()

    def align_activations(self, lifelines=None):
        lls = lifelines or [n for n in self.nodes.values() if n.d["kind"] == "lifeline"]
        for a in self.nodes.values():
            if a.d["kind"] != "activation" or a._resizing:
                continue
            cx = a.pos().x() + a.w / 2
            for ll in lls:
                r = ll.scene_rect()
                if r.left() - 10 <= cx <= r.right() + 10 and abs(ll.center_x() - cx) > 0.5:
                    a.setPos(ll.center_x() - a.w / 2, a.pos().y())
                    break

    def node_geometry_changed(self, node):
        if node.d["kind"] == "lifeline" and not getattr(self, "_aligning", False):
            self._aligning = True
            self.align_activations([node])
            self._aligning = False
        if node.d["kind"] in ("activation", "lifeline"):
            for e in self.edges.values():
                if e.kind in M.MESSAGE_KINDS:
                    e.update_path()

    # ── inline editing ─────────────────────────────────────────────────
    def request_edit(self, item, info, select_all=True):
        key, rect, text, multiline = info
        r = item.mapRectToScene(rect)

        def apply(new_text):
            if new_text == text:
                return
            item.apply_edit(key, new_text)
            item.refresh()
            self.commit()
        self.edit_requested.emit({"rect": r, "text": text, "multiline": multiline, "apply": apply,
                                  "select_all": select_all})

    def request_label_edit(self, edge, key, select_all=True):
        if key == "name" and edge.kind in ("include", "extend"):
            self.message.emit("«include» / «extend» sont fixes ; tu peux ajouter une précision (condition).")
        lbl = edge.labels.get(key)
        text = edge.d.get(key, "")
        if lbl and lbl.isVisible():
            r = lbl.sceneBoundingRect().adjusted(-30, -2, 30, 2)
        else:
            c = edge.midpoint() if key == "name" else (edge.points[0] if key.startswith("src") else edge.points[-1])
            r = QRectF(c.x() - 60, c.y() - 22, 120, 20)

        def apply(new_text):
            if new_text == text:
                return
            edge.d[key] = new_text.strip()
            edge.update_path()
            self.commit()
        self.edit_requested.emit({"rect": r, "text": text, "multiline": False, "apply": apply,
                                  "select_all": select_all})

    # ── mouse (tools) ──────────────────────────────────────────────────
    def connectable_at(self, pos, allow_edge=False):
        for it in self.items(pos):
            if isinstance(it, NodeItem):
                return it
            if allow_edge and isinstance(it, EdgeItem) and it.kind in ("association", "aggregation",
                                                                       "composition"):
                return it
        return None

    def _cancel_temp(self):
        if self._temp is not None:
            self.removeItem(self._temp)
            self._temp = None
        self._edge_src = None
        self._set_hover(None)

    def _set_hover(self, item):
        if self._hover_target is item:
            return
        if self._hover_target is not None and self._hover_target.scene() is self:
            self._hover_target.setGraphicsEffect(None)
        self._hover_target = item
        if item is not None:
            from PyQt5.QtWidgets import QGraphicsDropShadowEffect
            eff = QGraphicsDropShadowEffect()
            eff.setColor(QColor(ACCENT))
            eff.setBlurRadius(18)
            eff.setOffset(0, 0)
            item.setGraphicsEffect(eff)

    def mousePressEvent(self, ev):
        kind, value = self.tool
        if ev.button() == Qt.RightButton and kind != "select":
            self.set_tool("select")
            ev.accept()
            return
        if ev.button() == Qt.LeftButton and kind == "node":
            self.create_node(value, ev.scenePos())
            if not self.tool_locked:
                self.set_tool("select")
            ev.accept()
            return
        if ev.button() == Qt.LeftButton and kind == "edge":
            src = self.connectable_at(ev.scenePos())
            if src is None:
                self.message.emit("Commence le trait SUR un élément, puis relâche sur l'autre.")
                ev.accept()
                return
            self._edge_src = src
            self._edge_y = ev.scenePos().y()
            start = QPointF(src.center_scene()) if value not in M.MESSAGE_KINDS else \
                QPointF(ev.scenePos())
            self._edge_start = start
            self._temp = QGraphicsLineItem(start.x(), start.y(), start.x(), start.y())
            p = QPen(QColor(ACCENT), 1.6, Qt.DashLine)
            self._temp.setPen(p)
            self._temp.setZValue(100)
            self.addItem(self._temp)
            ev.accept()
            return
        self._press_state = {i: (n.pos().x(), n.pos().y()) for i, n in self.nodes.items()}
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._temp is not None:
            p = ev.scenePos()
            if self.tool[1] in M.MESSAGE_KINDS:
                p = QPointF(p.x(), self._edge_start.y())
            self._temp.setLine(self._edge_start.x(), self._edge_start.y(), p.x(), p.y())
            tgt = self.connectable_at(ev.scenePos(), allow_edge=self.tool[1] == "assoc_class")
            self._set_hover(tgt if tgt is not None and tgt is not self._edge_src or
                            (tgt is self._edge_src and self.tool[1] in ("transition", "flow")) else None)
            ev.accept()
            return
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if self._temp is not None:
            kind = self.tool[1]
            tgt = self.connectable_at(ev.scenePos(), allow_edge=kind == "assoc_class")
            src = self._edge_src
            y = self._edge_y
            moved = (ev.scenePos() - self._edge_start).manhattanLength() > 6
            self._cancel_temp()
            if tgt is not None and (tgt is not src or moved or kind in M.MESSAGE_KINDS):
                if self.create_edge(kind, src, tgt, y) and not self.tool_locked:
                    self.set_tool("select")
            ev.accept()
            return
        super().mouseReleaseEvent(ev)
        if self._press_state is not None:
            moved = any(self._press_state.get(i) != (n.pos().x(), n.pos().y()) for i, n in self.nodes.items())
            self._press_state = None
            if moved:
                self.commit()

    def build_context_menu(self, item, scene_pos, main):
        m = QMenu()
        if isinstance(item, LabelItem):
            item = item.edge
        if item is not None and not item.isSelected():
            self.clearSelection()
            item.setSelected(True)
        if isinstance(item, NodeItem):
            info = item.edit_field_at(item.mapFromScene(scene_pos))
            if info:
                m.addAction("Modifier le texte", lambda: self.request_edit(item, info))
            if item.d["kind"] == "class":
                m.addAction("Ajouter un attribut", lambda: self._quick_member(item, "attr"))
                if item.d.get("stereotype") != "enumeration":
                    m.addAction("Ajouter une méthode", lambda: self._quick_member(item, "op"))
            if item.d["kind"] == "object":
                m.addAction("Ajouter une valeur d'attribut", lambda: self.request_edit(
                    item, ("slot_new", item.rect(), "", False)))
            m.addSeparator()
            m.addAction("Dupliquer\tCtrl+D", self.duplicate)
            m.addAction("Premier plan", lambda: self.raise_lower(True))
            m.addAction("Arrière-plan", lambda: self.raise_lower(False))
            m.addSeparator()
            m.addAction("Supprimer\tSuppr", self.delete_selection)
        elif isinstance(item, EdgeItem):
            m.addAction("Modifier le nom / la garde", lambda: self.request_label_edit(item, "name"))
            if item.kind in M.HAS_ENDS:
                m.addAction("Multiplicité côté départ", lambda: self.request_label_edit(item, "src_mult"))
                m.addAction("Multiplicité côté arrivée", lambda: self.request_label_edit(item, "dst_mult"))
            if item.kind not in M.MESSAGE_KINDS:
                m.addAction("Inverser le sens", lambda: (item.reverse(), self.commit()))
                m.addAction("Trait droit" if item.d.get("route") == "ortho" else "Trait à angles droits",
                            lambda: self._toggle_route(item))
                if item.d.get("points"):
                    m.addAction("Supprimer les coudes", lambda: self._clear_points(item))
                if item.d.get("labels"):
                    m.addAction("Replacer les textes", lambda: self._reset_labels(item))
            if item.kind in M.CLASS_RELATIONS or item.kind == "association":
                sub = m.addMenu("Changer en…")
                for k in ("association", "aggregation", "composition", "generalization", "realization",
                          "dependency"):
                    if k != item.kind:
                        sub.addAction(M.EDGE_KINDS[k]["label"], lambda k=k: main.props.change_edge_kind(item, k))
            m.addSeparator()
            m.addAction("Supprimer\tSuppr", self.delete_selection)
        else:
            if _CLIPBOARD["data"]:
                m.addAction("Coller\tCtrl+V", lambda: self.paste(0))
            m.addAction("Tout sélectionner\tCtrl+A", lambda: [it.setSelected(True) for it in
                                                              list(self.nodes.values()) + list(self.edges.values())])
            m.addSeparator()
            m.addAction("Exporter en PNG…", main.export_png)
        return m

    def _quick_member(self, item, kind):
        lst = item.d["attrs" if kind == "attr" else "ops"]
        if kind == "attr":
            item.d["show_attrs"] = True
        else:
            item.d["show_ops"] = True
        item.refresh()
        _, head_h, sections, lh, _, _ = item._geometry()
        for key, sy, ch, rows in sections:
            if key == kind:
                self.request_edit(item, (f"{kind}_new", QRectF(0, sy + 6 + len(lst) * lh, item.w, lh), "", False))

    def _toggle_route(self, e):
        e.d["route"] = "straight" if e.d.get("route") == "ortho" else "ortho"
        e.d["points"] = []
        e.update_path()
        self.commit()

    def _clear_points(self, e):
        e.d["points"] = []
        e.update_path()
        self.commit()

    def _reset_labels(self, e):
        e.d["labels"] = {}
        e.update_path()
        self.commit()


class DiagramView(QGraphicsView):
    zoom_changed = pyqtSignal(float)
    context_menu = pyqtSignal(object, object, object)  # item, scene pos, global pos

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.show_grid = True
        self.zoom = 1.0
        self._pan = None
        self.editor = None
        scene.edit_requested.connect(self.open_editor)
        scene.tool_changed.connect(self._tool_changed)
        self.centerOn(600, 400)

    def _tool_changed(self, tool):
        if tool[0] == "select":
            self.viewport().unsetCursor()
            self.setDragMode(QGraphicsView.RubberBandDrag)
        else:
            self.viewport().setCursor(Qt.CrossCursor)
            self.setDragMode(QGraphicsView.NoDrag)

    # background grid
    def drawBackground(self, p, rect):
        p.fillRect(rect, QColor("#FFFFFF"))
        if not self.show_grid or self.zoom < 0.45:
            return
        step = M.GRID * (2 if self.zoom < 0.8 else 1)
        left = int(rect.left()) - int(rect.left()) % step
        top = int(rect.top()) - int(rect.top()) % step
        minor = QPen(QColor("#E4E7EB"), 1.2 / self.zoom)
        major = QPen(QColor("#C9CED6"), 1.6 / self.zoom)
        x = left
        while x < rect.right():
            y = top
            big_x = x % 50 == 0
            while y < rect.bottom():
                p.setPen(major if big_x and y % 50 == 0 else minor)
                p.drawPoint(QPointF(x, y))
                y += step
            x += step

    # zoom & pan
    def set_zoom(self, z):
        z = max(0.2, min(4.0, z))
        self.setTransform(self.transform().fromScale(z, z))
        self.zoom = z
        self.zoom_changed.emit(z)

    def zoom_by(self, f):
        self.set_zoom(self.zoom * f)

    def fit(self):
        r = self.scene().content_rect()
        if r.isEmpty():
            self.set_zoom(1.0)
            return
        r = r.adjusted(-40, -40, 40, 40)
        z = min(self.viewport().width() / r.width(), self.viewport().height() / r.height(), 1.5)
        self.set_zoom(z)
        self.centerOn(r.center())

    def wheelEvent(self, ev):
        if ev.modifiers() & Qt.ControlModifier:
            self.zoom_by(1.12 if ev.angleDelta().y() > 0 else 1 / 1.12)
            return
        super().wheelEvent(ev)

    def mousePressEvent(self, ev):
        self.close_editor(commit=True)
        if ev.button() == Qt.MiddleButton:
            self._pan = ev.pos()
            self.viewport().setCursor(Qt.ClosedHandCursor)
            return
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._pan is not None:
            d = ev.pos() - self._pan
            self._pan = ev.pos()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - d.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - d.y())
            return
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MiddleButton and self._pan is not None:
            self._pan = None
            self._tool_changed(self.scene().tool)
            return
        super().mouseReleaseEvent(ev)

    def contextMenuEvent(self, ev):
        sp = self.mapToScene(ev.pos())
        item = None
        for it in self.items(ev.pos()):
            if isinstance(it, (NodeItem, EdgeItem, LabelItem)):
                item = it
                break
        self.context_menu.emit(item, sp, ev.globalPos())

    # drag & drop from the palette
    def dragEnterEvent(self, ev):
        if ev.mimeData().hasFormat(MIME_NODE):
            ev.acceptProposedAction()
        else:
            super().dragEnterEvent(ev)

    def dragMoveEvent(self, ev):
        if ev.mimeData().hasFormat(MIME_NODE):
            ev.acceptProposedAction()
        else:
            super().dragMoveEvent(ev)

    def dropEvent(self, ev):
        if ev.mimeData().hasFormat(MIME_NODE):
            kind = bytes(ev.mimeData().data(MIME_NODE)).decode()
            self.scene().create_node(kind, self.mapToScene(ev.pos()))
            self.scene().set_tool("select")
            self.setFocus()
            ev.acceptProposedAction()
        else:
            super().dropEvent(ev)

    def keyPressEvent(self, ev):
        sc = self.scene()
        k = ev.key()
        if k in (Qt.Key_Delete, Qt.Key_Backspace):
            sc.delete_selection()
            return
        if k == Qt.Key_Escape:
            if sc.tool[0] != "select":
                sc.set_tool("select")
            else:
                sc.clearSelection()
            return
        step = 1 if ev.modifiers() & Qt.ShiftModifier else M.GRID
        moves = {Qt.Key_Left: (-step, 0), Qt.Key_Right: (step, 0), Qt.Key_Up: (0, -step), Qt.Key_Down: (0, step)}
        if k in moves and sc.selectedItems():
            sc.nudge(*moves[k])
            return
        if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_F2):
            sel = sc.selectedItems()
            if len(sel) == 1:
                it = sel[0]
                if isinstance(it, NodeItem):
                    info = it.edit_field_at(QPointF(it.w / 2, 4))
                    if info:
                        sc.request_edit(it, info)
                elif isinstance(it, EdgeItem):
                    sc.request_label_edit(it, "name")
                return
        super().keyPressEvent(ev)

    # inline editor
    def open_editor(self, info):
        self.close_editor(commit=True)
        r = self.mapFromScene(info["rect"]).boundingRect()
        multi = info["multiline"]
        ed = QPlainTextEdit(self.viewport()) if multi else QLineEdit(self.viewport())
        f = STYLE.font()
        f.setPixelSize(max(11, round(STYLE.font_size * 96 / 72 * self.zoom)))
        ed.setFont(f)
        ed.setStyleSheet(f"background: white; border: 2px solid {ACCENT}; border-radius: 4px; padding: 1px 3px;")
        h = max(r.height(), 26) if not multi else max(r.height(), 70)
        w = max(r.width(), 140)
        ed.setGeometry(int(r.center().x() - w / 2), int(r.center().y() - h / 2) if not multi else r.top(),
                       int(w), int(h))
        if multi:
            ed.setPlainText(info["text"])
            ed.setToolTip("Ctrl+Entrée pour valider · Échap pour annuler")
            if info.get("select_all"):
                ed.selectAll()
        else:
            ed.setText(info["text"])
            if info.get("select_all"):
                ed.selectAll()
        ed.installEventFilter(self)
        self.editor = (ed, info)
        ed.show()
        ed.setFocus()

    def close_editor(self, commit=True):
        if not self.editor:
            return
        ed, info = self.editor
        self.editor = None
        text = ed.toPlainText() if isinstance(ed, QPlainTextEdit) else ed.text()
        ed.removeEventFilter(self)
        ed.hide()
        ed.deleteLater()
        self.setFocus()
        if commit:
            info["apply"](text)

    def eventFilter(self, obj, ev):
        if self.editor and obj is self.editor[0]:
            if ev.type() == QEvent.KeyPress:
                multi = isinstance(obj, QPlainTextEdit)
                if ev.key() == Qt.Key_Escape:
                    self.close_editor(commit=False)
                    return True
                if ev.key() in (Qt.Key_Return, Qt.Key_Enter) and (not multi or ev.modifiers() & Qt.ControlModifier):
                    self.close_editor(commit=True)
                    return True
            elif ev.type() == QEvent.FocusOut:
                QTimer.singleShot(0, lambda: self.close_editor(commit=True))
        return super().eventFilter(obj, ev)


def render_scene(scene, painter_target_size=None):
    """Helper used by exports: returns (rect) of drawable content."""
    return scene.content_rect()
