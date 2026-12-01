"""Graphics items: UML nodes, relations and their labels."""
import math

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QBrush, QColor, QFontMetricsF, QPainterPath, QPainterPathStroker, QPen,
                         QPolygonF)
from PyQt5.QtWidgets import QGraphicsItem, QGraphicsSimpleTextItem

from . import model as M
from .theme import STYLE

HANDLE = 7.0
PAD = 6.0


def snap(v, on=True):
    return round(v / M.GRID) * M.GRID if on else v


def text_size(text, font, wrap=None, align=Qt.AlignHCenter):
    fm = QFontMetricsF(font)
    t = text if text else " "
    if wrap:
        r = fm.boundingRect(QRectF(0, 0, wrap, 1e6), Qt.TextWordWrap | align, t)
    else:
        r = fm.boundingRect(QRectF(0, 0, 1e6, 1e6), Qt.AlignLeft, t)
    return r.width(), r.height()


def pen(color=None, width=1.2, dash=False):
    p = QPen(color or STYLE.line, width)
    p.setJoinStyle(Qt.RoundJoin)
    p.setCapStyle(Qt.RoundCap)
    if dash:
        p.setStyle(Qt.CustomDashLine)
        p.setDashPattern([5, 4])
    return p


def custom_colors(d, default_fill, default_border=None):
    c = M.NODE_FILLS.get(d.get("fill") or "")
    if c and STYLE.mode != "nb":
        return QColor(c[0]), QColor(c[1])
    return default_fill, (default_border or STYLE.line)


def member_display(m):
    vis = m.get("vis", "")
    return f"{vis} {m.get('text', '')}".strip() if vis else m.get("text", "")


def parse_member(text, old=None, default_vis="-"):
    s = text.strip()
    m = dict(old) if old else {"vis": default_vis, "text": "", "static": False, "abstract": False}
    if s[:1] in "+-#~" and len(s) > 1:
        m["vis"], s = s[0], s[1:].strip()
    elif old is None:
        m["vis"] = default_vis
    for word, key in (("static ", "static"), ("abstract ", "abstract")):
        if s.lower().startswith(word):
            m[key], s = True, s[len(word):].strip()
    m["text"] = s
    return m


# ═════════════════════════════════ nodes ═════════════════════════════════

class NodeItem(QGraphicsItem):
    HANDLES = ("tl", "t", "tr", "r", "br", "b", "bl", "l")
    Z = 0
    EDIT_ON_CREATE = "name"
    CONTAINER = False

    def __init__(self, d):
        super().__init__()
        self.d = d
        self.edges = []
        self._resizing = None
        self._children = []
        self._sep_drag = None
        self.setFlags(QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemIsMovable
                      | QGraphicsItem.ItemSendsGeometryChanges)
        self.setAcceptHoverEvents(True)
        self.setZValue(d.get("z", self.Z))
        self.layout()
        self.setPos(d["x"], d["y"])

    # geometry
    @property
    def w(self):
        return self.d["w"]

    @property
    def h(self):
        return self.d["h"]

    def rect(self):
        return QRectF(0, 0, self.w, self.h)

    def scene_rect(self):
        return self.rect().translated(self.pos())

    def boundingRect(self):
        return self.rect().adjusted(-HANDLE, -HANDLE, HANDLE, HANDLE)

    def outline(self):
        p = QPainterPath()
        p.addRect(self.rect())
        return p

    def shape(self):
        p = QPainterPath(self.outline())
        if self.isSelected():
            for r in self.handle_rects().values():
                p.addRect(r)
        return p

    def min_size(self):
        return 20, 20

    def layout(self):
        mw, mh = self.min_size()
        self.prepareGeometryChange()
        self.d["w"] = max(self.d["w"], mw)
        self.d["h"] = max(self.d["h"], mh)

    def refresh(self):
        self.layout()
        self.update()
        self.update_edges()

    def center_scene(self):
        return self.mapToScene(self.rect().center())

    def boundary_point(self, toward):
        c = self.center_scene()
        v = toward - c
        ln = math.hypot(v.x(), v.y())
        if ln < 1e-3:
            return c
        u = QPointF(v.x() / ln, v.y() / ln)
        path = self.mapToScene(self.outline())
        lo, hi = 0.0, self.w + self.h + 10
        for _ in range(22):
            mid = (lo + hi) / 2
            if path.contains(c + u * mid):
                lo = mid
            else:
                hi = mid
        return c + u * hi

    def update_edges(self):
        for e in list(self.edges):
            e.update_path()

    # handles
    def handle_rects(self):
        r, s = self.rect(), HANDLE
        pts = {"tl": r.topLeft(), "t": QPointF(r.center().x(), r.top()), "tr": r.topRight(),
               "r": QPointF(r.right(), r.center().y()), "br": r.bottomRight(),
               "b": QPointF(r.center().x(), r.bottom()), "bl": r.bottomLeft(),
               "l": QPointF(r.left(), r.center().y())}
        return {k: QRectF(p.x() - s / 2, p.y() - s / 2, s, s) for k, p in pts.items() if k in self.HANDLES}

    def handle_at(self, pos):
        for k, r in self.handle_rects().items():
            if r.adjusted(-2, -2, 2, 2).contains(pos):
                return k
        return None

    # painting
    def paint(self, p, option, widget=None):
        p.setRenderHint(p.Antialiasing)
        self.draw(p)
        if self.isSelected():
            p.setPen(QPen(STYLE.select, 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(self.rect().adjusted(-2, -2, 2, 2))
            p.setPen(QPen(STYLE.select, 1.2))
            p.setBrush(QBrush(Qt.white))
            for r in self.handle_rects().values():
                p.drawRect(r)

    def draw(self, p):
        pass

    def draw_center_text(self, p, rect, text, font, wrap=True, color=None):
        p.setFont(font)
        p.setPen(color or STYLE.text)
        flags = Qt.AlignCenter | (Qt.TextWordWrap if wrap else 0)
        p.drawText(rect, flags, text)

    # editing
    def edit_field_at(self, pos):
        if "name" in self.d:
            return ("name", self.rect(), self.d.get("name", ""), False)
        if "text" in self.d:
            return ("text", self.rect(), self.d.get("text", ""), True)
        return None

    def apply_edit(self, key, text):
        self.d[key] = text

    # interaction
    def mousePressEvent(self, ev):
        sc = self.scene()
        if ev.button() == Qt.LeftButton and self.isSelected() and len(sc.selectedItems()) == 1:
            h = self.handle_at(ev.pos())
            if h:
                self._resizing = h
                self._start = self.scene_rect()
                ev.accept()
                return
        self._children = []
        if ev.button() == Qt.LeftButton and (self.CONTAINER or self.d["kind"] == "state"):
            mine = self.scene_rect()
            for n in sc.nodes.values():
                if n is not self and not n.isSelected() and mine.contains(n.scene_rect()) \
                        and n.zValue() >= self.zValue():
                    self._children.append(n)
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._resizing:
            h, r = self._resizing, QRectF(self._start)
            mw, mh = self.min_size()
            sn = self.scene().snap_on
            x, y = snap(ev.scenePos().x(), sn), snap(ev.scenePos().y(), sn)
            if "l" in h:
                r.setLeft(min(x, r.right() - mw))
            if "r" in h:
                r.setRight(max(x, r.left() + mw))
            if "t" in h:
                r.setTop(min(y, r.bottom() - mh))
            if "b" in h:
                r.setBottom(max(y, r.top() + mh))
            self.prepareGeometryChange()
            self.d["w"], self.d["h"] = r.width(), r.height()
            self.setPos(r.topLeft())
            self.layout()
            self.update()
            self.update_edges()
            self.scene().node_geometry_changed(self)
            return
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if self._resizing:
            self._resizing = None
            self.scene().commit()
            return
        super().mouseReleaseEvent(ev)
        self._children = []

    def mouseDoubleClickEvent(self, ev):
        info = self.edit_field_at(ev.pos())
        if info:
            self.scene().request_edit(self, info)

    def hoverMoveEvent(self, ev):
        h = self.handle_at(ev.pos()) if self.isSelected() else None
        cur = {"tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor, "tr": Qt.SizeBDiagCursor,
               "bl": Qt.SizeBDiagCursor, "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor,
               "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor}.get(h)
        if cur is not None:
            self.setCursor(cur)
        else:
            self.unsetCursor()
        super().hoverMoveEvent(ev)

    def itemChange(self, change, value):
        sc = self.scene()
        if change == QGraphicsItem.ItemPositionChange and sc is not None and sc.snap_on \
                and not self._resizing:
            return QPointF(snap(value.x()), snap(value.y()))
        if change == QGraphicsItem.ItemPositionHasChanged:
            dx, dy = value.x() - self.d["x"], value.y() - self.d["y"]
            self.d["x"], self.d["y"] = value.x(), value.y()
            for c in self._children:
                c.moveBy(dx, dy)
            self.update_edges()
            if sc is not None:
                sc.node_geometry_changed(self)
        if change == QGraphicsItem.ItemSelectedHasChanged:
            self.prepareGeometryChange()
        return super().itemChange(change, value)


# ── class diagram ────────────────────────────────────────────────────────

class ClassItem(NodeItem):
    HANDLES = ("r", "l")

    def layout(self):
        mw, mh = self.min_size()
        self.prepareGeometryChange()
        self.d["w"] = max(self.d["w"], mw)
        self.d["h"] = mh  # height always follows the content (like StarUML)

    def _rows(self):
        d = self.d
        enum = d.get("stereotype") == "enumeration"
        head = []
        if d.get("stereotype"):
            head.append((f"«{d['stereotype']}»", STYLE.font(size_delta=-1)))
        head.append((d.get("name", ""), STYLE.font(bold=True, italic=bool(d.get("abstract")))))
        comps = []
        if d.get("show_attrs", True):
            comps.append(("attr", [(member_display(m) if not enum else m.get("text", ""),
                                    STYLE.font(underline=m.get("static"), italic=m.get("abstract")))
                                   for m in d.get("attrs", [])]))
        if d.get("show_ops", True):
            comps.append(("op", [(member_display(m),
                                  STYLE.font(underline=m.get("static"), italic=m.get("abstract")))
                                 for m in d.get("ops", [])]))
        return head, comps

    def _geometry(self):
        head, comps = self._rows()
        widths, head_h = [], PAD * 2
        for t, f in head:
            w, h = text_size(t, f)
            widths.append(w)
            head_h += h
        lh = QFontMetricsF(STYLE.font()).height() + 2
        sections = []
        y = head_h
        for key, rows in comps:
            for t, f in rows:
                widths.append(text_size(t, f)[0])
            ch = PAD + len(rows) * lh + PAD if rows else 16
            sections.append((key, y, ch, rows))
            y += ch
        minw = max([100.0] + [w + 2 * PAD + 6 for w in widths])
        return head, head_h, sections, lh, minw, y

    def min_size(self):
        _, _, _, _, minw, total = self._geometry()
        return minw, total

    def draw(self, p):
        head, head_h, sections, lh, _, total = self._geometry()
        fill, border = custom_colors(self.d, STYLE.class_fill, STYLE.line)
        r = self.rect()
        p.setPen(pen(border))
        p.setBrush(fill)
        p.drawRect(r)
        hfill = fill if self.d.get("fill") else STYLE.class_head
        p.fillRect(QRectF(r.left() + 0.6, r.top() + 0.6, r.width() - 1.2, head_h - 0.6), hfill)
        y = PAD
        for t, f in head:
            _, h = text_size(t, f)
            self.draw_center_text(p, QRectF(0, y, self.w, h), t, f, wrap=False)
            y += h
        for i, (key, sy, ch, rows) in enumerate(sections):
            p.setPen(pen(border))
            p.drawLine(QPointF(0, sy), QPointF(self.w, sy))
            ry = sy + PAD
            for t, f in rows:
                p.setFont(f)
                p.setPen(STYLE.text)
                p.drawText(QRectF(PAD + 2, ry, self.w - PAD * 2, lh), Qt.AlignLeft | Qt.AlignVCenter, t)
                ry += lh

    def edit_field_at(self, pos):
        head, head_h, sections, lh, _, total = self._geometry()
        if pos.y() < head_h:
            return ("name", QRectF(0, 0, self.w, head_h), self.d.get("name", ""), False)
        for i, (key, sy, ch, rows) in enumerate(sections):
            last = i == len(sections) - 1
            end = self.h if last else sy + ch
            if sy <= pos.y() < end:
                lst = self.d["attrs" if key == "attr" else "ops"]
                idx = int((pos.y() - sy - PAD) // lh)
                if 0 <= idx < len(lst):
                    m = lst[idx]
                    txt = m["text"] if self.d.get("stereotype") == "enumeration" else member_display(m)
                    return (f"{key}:{idx}", QRectF(0, sy + PAD + idx * lh, self.w, lh), txt, False)
                return (f"{key}_new", QRectF(0, sy + PAD + len(lst) * lh, self.w, lh), "", False)
        return ("name", QRectF(0, 0, self.w, head_h), self.d.get("name", ""), False)

    def apply_edit(self, key, text):
        if key == "name":
            self.d["name"] = text.strip()
            return
        kind, _, idx = key.partition(":")
        new = kind.endswith("_new")
        kind = kind.replace("_new", "")
        lst = self.d["attrs" if kind == "attr" else "ops"]
        enum = self.d.get("stereotype") == "enumeration"
        default_vis = "" if enum else ("-" if kind == "attr" else "+")
        if new:
            if text.strip():
                lst.append(parse_member(text, None, default_vis))
            return
        i = int(idx)
        if not text.strip():
            del lst[i]
        else:
            lst[i] = parse_member(text, lst[i], default_vis)


class ObjectItem(NodeItem):
    HANDLES = ("r", "l")

    def layout(self):
        mw, mh = self.min_size()
        self.prepareGeometryChange()
        self.d["w"] = max(self.d["w"], mw)
        self.d["h"] = mh

    def title(self):
        n, c = self.d.get("name", ""), self.d.get("classname", "")
        return f"{n} : {c}" if c else n

    def _geometry(self):
        f_head = STYLE.font(bold=True, underline=True)
        tw, th = text_size(self.title(), f_head)
        head_h = th + 2 * PAD
        lh = QFontMetricsF(STYLE.font()).height() + 2
        rows = [f"{a} = {v}" if a or v else "" for a, v in self.d.get("slots", [])]
        widths = [tw] + [text_size(r, STYLE.font())[0] for r in rows]
        body = PAD + len(rows) * lh + PAD if rows else 14
        return f_head, head_h, rows, lh, max(90.0, max(widths) + 2 * PAD + 6), head_h + body

    def min_size(self):
        g = self._geometry()
        return g[4], g[5]

    def draw(self, p):
        f_head, head_h, rows, lh, _, _ = self._geometry()
        fill, border = custom_colors(self.d, STYLE.object_fill, STYLE.line)
        p.setPen(pen(border))
        p.setBrush(fill)
        p.drawRect(self.rect())
        p.fillRect(QRectF(0.6, 0.6, self.w - 1.2, head_h - 0.6),
                   fill if self.d.get("fill") else STYLE.object_head)
        self.draw_center_text(p, QRectF(0, 0, self.w, head_h), self.title(), f_head, wrap=False)
        p.setPen(pen(border))
        p.drawLine(QPointF(0, head_h), QPointF(self.w, head_h))
        p.setFont(STYLE.font())
        p.setPen(STYLE.text)
        y = head_h + PAD
        for r in rows:
            p.drawText(QRectF(PAD + 2, y, self.w - 2 * PAD, lh), Qt.AlignLeft | Qt.AlignVCenter, r)
            y += lh

    def edit_field_at(self, pos):
        _, head_h, rows, lh, _, _ = self._geometry()
        if pos.y() < head_h:
            return ("title", QRectF(0, 0, self.w, head_h), self.title(), False)
        idx = int((pos.y() - head_h - PAD) // lh)
        slots = self.d.get("slots", [])
        if 0 <= idx < len(slots):
            a, v = slots[idx]
            return (f"slot:{idx}", QRectF(0, head_h + PAD + idx * lh, self.w, lh), f"{a} = {v}", False)
        return ("slot_new", QRectF(0, head_h + PAD + len(slots) * lh, self.w, lh), "", False)

    def apply_edit(self, key, text):
        if key == "title":
            n, sep, c = text.partition(":")
            self.d["name"], self.d["classname"] = n.strip(), c.strip()
            return
        slots = self.d.setdefault("slots", [])
        a, sep, v = text.partition("=")
        pair = [a.strip(), v.strip()]
        if key == "slot_new":
            if text.strip():
                slots.append(pair)
            return
        i = int(key.split(":")[1])
        if not text.strip():
            del slots[i]
        else:
            slots[i] = pair


class NoteItem(NodeItem):
    EDIT_ON_CREATE = "text"

    def _text_box(self):
        wrap = max(self.w - 2 * PAD - 8, 60)
        return text_size(self.d.get("text", ""), STYLE.font(size_delta=-0.5), wrap, Qt.AlignLeft)

    def min_size(self):
        tw, th = self._text_box()
        return 60, th + 2 * PAD + 4

    def outline(self):
        p = QPainterPath()
        p.addRect(self.rect())
        return p

    def draw(self, p):
        fill, border = custom_colors(self.d, STYLE.note_fill, STYLE.note_border)
        w, h, c = self.w, self.h, 10
        poly = QPolygonF([QPointF(0, 0), QPointF(w - c, 0), QPointF(w, c), QPointF(w, h), QPointF(0, h)])
        p.setPen(pen(border, 1))
        p.setBrush(fill)
        p.drawPolygon(poly)
        p.drawPolyline(QPolygonF([QPointF(w - c, 0), QPointF(w - c, c), QPointF(w, c)]))
        p.setFont(STYLE.font(size_delta=-0.5))
        p.setPen(STYLE.text)
        p.drawText(QRectF(PAD + 2, PAD, w - 2 * PAD - 8, h - 2 * PAD), Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
                   self.d.get("text", ""))

    def edit_field_at(self, pos):
        return ("text", self.rect(), self.d.get("text", ""), True)


class TextItem(NodeItem):
    HANDLES = ()
    EDIT_ON_CREATE = "text"

    def min_size(self):
        tw, th = text_size(self.d.get("text", ""), STYLE.font(bold=bool(self.d.get("bold"))))
        return tw + 6, th + 4

    def layout(self):
        mw, mh = self.min_size()
        self.prepareGeometryChange()
        self.d["w"], self.d["h"] = mw, mh

    def draw(self, p):
        p.setFont(STYLE.font(bold=bool(self.d.get("bold"))))
        p.setPen(STYLE.text)
        p.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self.d.get("text", ""))

    def edit_field_at(self, pos):
        return ("text", self.rect(), self.d.get("text", ""), True)


# ── use case diagram ────────────────────────────────────────────────────

class ActorItem(NodeItem):
    HANDLES = ()
    FIG_H = 50

    def min_size(self):
        tw, th = text_size(self.d.get("name", ""), STYLE.font(bold=True), 140)
        return max(44.0, tw + 6), self.FIG_H + 4 + th

    def layout(self):
        mw, mh = self.min_size()
        self.prepareGeometryChange()
        self.d["w"], self.d["h"] = mw, mh

    def draw(self, p):
        cx = self.w / 2
        p.setPen(pen(width=1.4))
        fill, _ = custom_colors(self.d, QColor(Qt.white))
        p.setBrush(fill)
        p.drawEllipse(QPointF(cx, 8), 7, 7)
        p.drawLine(QPointF(cx, 15), QPointF(cx, 33))
        p.drawLine(QPointF(cx - 12, 21), QPointF(cx + 12, 21))
        p.drawLine(QPointF(cx, 33), QPointF(cx - 10, 47))
        p.drawLine(QPointF(cx, 33), QPointF(cx + 10, 47))
        self.draw_center_text(p, QRectF(0, self.FIG_H + 2, self.w, self.h - self.FIG_H - 2),
                              self.d.get("name", ""), STYLE.font(bold=True))

    def outline(self):
        p = QPainterPath()
        p.addRect(QRectF(self.w / 2 - 15, 0, 30, self.FIG_H))
        p.addRect(QRectF(0, self.FIG_H, self.w, self.h - self.FIG_H))
        return p.simplified()

    def center_scene(self):
        return self.mapToScene(QPointF(self.w / 2, self.FIG_H / 2 + 4))


class UseCaseItem(NodeItem):
    def _wrap(self):
        return max(90.0, self.w * 0.74)

    def min_size(self):
        tw, th = text_size(self.d.get("name", ""), STYLE.font(), self._wrap())
        return max(110.0, tw / 0.74 + 8), max(46.0, th / 0.72 + 8)

    def outline(self):
        p = QPainterPath()
        p.addEllipse(self.rect())
        return p

    def draw(self, p):
        fill, border = custom_colors(self.d, STYLE.usecase_fill, STYLE.line)
        p.setPen(pen(border))
        p.setBrush(fill)
        p.drawEllipse(self.rect())
        wr = self._wrap()
        self.draw_center_text(p, QRectF((self.w - wr) / 2, 0, wr, self.h), self.d.get("name", ""), STYLE.font())


class SystemItem(NodeItem):
    Z = -10
    CONTAINER = True

    def min_size(self):
        tw, th = text_size(self.d.get("name", ""), STYLE.font(bold=True))
        return max(120.0, tw + 20), 80

    def outline(self):
        # only the frame is "solid" so clicks inside reach the elements
        p = QPainterPath()
        p.addRect(self.rect())
        return p

    def draw(self, p):
        fill, border = custom_colors(self.d, STYLE.system_fill, STYLE.system_border)
        p.setPen(pen(border, 1.2))
        p.setBrush(fill)
        p.drawRoundedRect(self.rect(), 4, 4)
        p.setFont(STYLE.font(bold=True))
        p.setPen(STYLE.text)
        p.drawText(QRectF(10, 6, self.w - 20, 22), Qt.AlignLeft | Qt.AlignVCenter, self.d.get("name", ""))

    def edit_field_at(self, pos):
        return ("name", QRectF(0, 0, self.w, 30), self.d.get("name", ""), False)


# ── activity / state diagrams ────────────────────────────────────────────

class InitialItem(NodeItem):
    HANDLES = ()
    EDIT_ON_CREATE = None

    def layout(self):
        self.prepareGeometryChange()
        self.d["w"] = self.d["h"] = 22

    def outline(self):
        p = QPainterPath()
        p.addEllipse(self.rect())
        return p

    def draw(self, p):
        p.setPen(Qt.NoPen)
        p.setBrush(STYLE.line)
        p.drawEllipse(self.rect().adjusted(1, 1, -1, -1))

    def edit_field_at(self, pos):
        return None


class FinalItem(InitialItem):
    def layout(self):
        self.prepareGeometryChange()
        self.d["w"] = self.d["h"] = 26

    def draw(self, p):
        p.setPen(pen(width=1.4))
        p.setBrush(Qt.white)
        p.drawEllipse(self.rect().adjusted(1, 1, -1, -1))
        p.setPen(Qt.NoPen)
        p.setBrush(STYLE.line)
        p.drawEllipse(self.rect().adjusted(6, 6, -6, -6))


class FlowFinalItem(InitialItem):
    def layout(self):
        self.prepareGeometryChange()
        self.d["w"] = self.d["h"] = 24

    def draw(self, p):
        p.setPen(pen(width=1.4))
        p.setBrush(Qt.white)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.drawEllipse(r)
        k = r.width() * 0.3536
        c = r.center()
        p.drawLine(QPointF(c.x() - k, c.y() - k), QPointF(c.x() + k, c.y() + k))
        p.drawLine(QPointF(c.x() - k, c.y() + k), QPointF(c.x() + k, c.y() - k))


class ActionItem(NodeItem):
    RADIUS = 10

    def _wrap(self):
        return max(self.w - 18, 110.0)

    def min_size(self):
        tw, th = text_size(self.d.get("name", ""), STYLE.font(), self._wrap())
        return max(60.0, tw + 22), max(34.0, th + 16)

    def outline(self):
        p = QPainterPath()
        p.addRoundedRect(self.rect(), self.RADIUS, self.RADIUS)
        return p

    def draw(self, p):
        fill, border = custom_colors(self.d, STYLE.action_fill, STYLE.action_border)
        p.setPen(pen(border))
        p.setBrush(fill)
        p.drawRoundedRect(self.rect(), self.RADIUS, self.RADIUS)
        self.draw_center_text(p, self.rect().adjusted(8, 4, -8, -4), self.d.get("name", ""), STYLE.font())


class DecisionItem(NodeItem):
    EDIT_ON_CREATE = None

    def min_size(self):
        name = self.d.get("name", "")
        if not name:
            return 36, 36
        tw, th = text_size(name, STYLE.font(size_delta=-0.5), 90)
        return max(40.0, tw * 2 + 8), max(36.0, th * 2 + 4)

    def outline(self):
        w, h = self.w, self.h
        p = QPainterPath()
        p.addPolygon(QPolygonF([QPointF(w / 2, 0), QPointF(w, h / 2), QPointF(w / 2, h), QPointF(0, h / 2)]))
        p.closeSubpath()
        return p

    def draw(self, p):
        fill, border = custom_colors(self.d, STYLE.decision_fill, STYLE.line)
        p.setPen(pen(border))
        p.setBrush(fill)
        p.drawPath(self.outline())
        if self.d.get("name"):
            self.draw_center_text(p, self.rect().adjusted(self.w / 4, self.h / 4, -self.w / 4, -self.h / 4),
                                  self.d["name"], STYLE.font(size_delta=-0.5))


class ChoiceItem(DecisionItem):
    def min_size(self):
        return 28, 28


class ForkItem(NodeItem):
    EDIT_ON_CREATE = None

    @property
    def HANDLES(self):
        return ("l", "r") if self.d.get("orient", "h") == "h" else ("t", "b")

    def min_size(self):
        return (30, 8) if self.d.get("orient", "h") == "h" else (8, 30)

    def layout(self):
        super().layout()
        if self.d.get("orient", "h") == "h":
            self.d["h"] = 8
        else:
            self.d["w"] = 8

    def draw(self, p):
        p.setPen(Qt.NoPen)
        p.setBrush(STYLE.line)
        p.drawRoundedRect(self.rect(), 1.5, 1.5)

    def edit_field_at(self, pos):
        return None


class SwimlaneItem(NodeItem):
    Z = -10
    CONTAINER = True
    HEAD = 30

    def min_size(self):
        tw, _ = text_size(self.d.get("name", ""), STYLE.font(bold=True))
        return max(100.0, tw + 20), 120

    def draw(self, p):
        fill, border = custom_colors(self.d, QColor(Qt.white), STYLE.line)
        p.setPen(pen(border, 1.2))
        p.setBrush(fill if self.d.get("fill") else Qt.NoBrush)
        p.drawRect(self.rect())
        p.setBrush(STYLE.lane_head)
        p.drawRect(QRectF(0, 0, self.w, self.HEAD))
        self.draw_center_text(p, QRectF(0, 0, self.w, self.HEAD), self.d.get("name", ""),
                              STYLE.font(bold=True), wrap=False)

    def edit_field_at(self, pos):
        return ("name", QRectF(0, 0, self.w, self.HEAD), self.d.get("name", ""), False)


class StateItem(NodeItem):
    RADIUS = 12

    def _geom(self):
        fn = STYLE.font(bold=True)
        tw, th = text_size(self.d.get("name", ""), fn)
        acts = self.d.get("activities", "").strip()
        aw, ah = text_size(acts, STYLE.font(size_delta=-1), None) if acts else (0, 0)
        name_h = th + 12
        return fn, tw, th, name_h, acts, aw, ah

    def min_size(self):
        fn, tw, th, name_h, acts, aw, ah = self._geom()
        return max(80.0, tw + 28, aw + 20), max(40.0, name_h + (ah + 12 if acts else 0))

    def outline(self):
        p = QPainterPath()
        p.addRoundedRect(self.rect(), self.RADIUS, self.RADIUS)
        return p

    def draw(self, p):
        fn, tw, th, name_h, acts, aw, ah = self._geom()
        fill, border = custom_colors(self.d, STYLE.state_fill, STYLE.action_border)
        p.setPen(pen(border))
        p.setBrush(fill)
        p.drawRoundedRect(self.rect(), self.RADIUS, self.RADIUS)
        if acts:
            self.draw_center_text(p, QRectF(0, 0, self.w, name_h), self.d.get("name", ""), fn, wrap=False)
            p.setPen(pen(border, 1))
            p.drawLine(QPointF(0, name_h), QPointF(self.w, name_h))
            p.setFont(STYLE.font(size_delta=-1))
            p.setPen(STYLE.text)
            p.drawText(QRectF(10, name_h + 5, self.w - 20, self.h - name_h - 8), Qt.AlignLeft | Qt.AlignTop, acts)
        elif self.h > 70:
            self.draw_center_text(p, QRectF(0, 0, self.w, name_h), self.d.get("name", ""), fn, wrap=False)
            p.setPen(pen(border, 1))
            p.drawLine(QPointF(0, name_h), QPointF(self.w, name_h))
        else:
            self.draw_center_text(p, self.rect(), self.d.get("name", ""), fn, wrap=False)

    def edit_field_at(self, pos):
        fn, tw, th, name_h, acts, aw, ah = self._geom()
        if pos.y() > name_h and (acts or self.h <= 70):
            return ("activities", QRectF(0, name_h, self.w, max(30, self.h - name_h)),
                    self.d.get("activities", ""), True)
        return ("name", QRectF(0, 0, self.w, max(name_h, 30) if acts or self.h > 70 else self.h),
                self.d.get("name", ""), False)


# ── sequence diagram ───────────────────────────────────────────────────

class LifelineItem(NodeItem):
    HANDLES = ("l", "r", "b")

    def title(self):
        n, c = self.d.get("name", ""), self.d.get("classname", "")
        if n and c:
            return f"{n} : {c}"
        return f": {c}" if c else n

    def head_h(self):
        _, th = text_size(self.title(), STYLE.font(bold=True))
        return (50 + th) if self.d.get("actor") else max(34.0, th + 16)

    def min_size(self):
        tw, _ = text_size(self.title(), STYLE.font(bold=True))
        return max(70.0, tw + 20), self.head_h() + 60

    def outline(self):
        hh = self.head_h()
        p = QPainterPath()
        p.addRect(QRectF(0, 0, self.w, hh))
        p.addRect(QRectF(self.w / 2 - 5, hh, 10, self.h - hh))
        return p.simplified()

    def center_scene(self):
        return self.mapToScene(QPointF(self.w / 2, self.head_h() / 2))

    def center_x(self):
        return self.pos().x() + self.w / 2

    def draw(self, p):
        hh = self.head_h()
        cx = self.w / 2
        p.setPen(pen(STYLE.muted, 1, dash=True))
        p.drawLine(QPointF(cx, hh), QPointF(cx, self.h))
        fill, border = custom_colors(self.d, STYLE.lifeline_head, STYLE.line)
        if self.d.get("actor"):
            p.setPen(pen(width=1.4))
            p.setBrush(Qt.white)
            p.drawEllipse(QPointF(cx, 8), 7, 7)
            p.drawLine(QPointF(cx, 15), QPointF(cx, 33))
            p.drawLine(QPointF(cx - 12, 21), QPointF(cx + 12, 21))
            p.drawLine(QPointF(cx, 33), QPointF(cx - 10, 47))
            p.drawLine(QPointF(cx, 33), QPointF(cx + 10, 47))
            self.draw_center_text(p, QRectF(0, 48, self.w, hh - 48), self.title(), STYLE.font(bold=True), False)
        else:
            p.setPen(pen(border))
            p.setBrush(fill)
            p.drawRect(QRectF(0, 0, self.w, hh))
            self.draw_center_text(p, QRectF(0, 0, self.w, hh), self.title(), STYLE.font(bold=True), False)

    def edit_field_at(self, pos):
        return ("title", QRectF(0, 0, self.w, self.head_h()), self.title(), False)

    def apply_edit(self, key, text):
        n, sep, c = text.partition(":")
        if sep:
            self.d["name"], self.d["classname"] = n.strip(), c.strip()
        else:
            self.d["name"], self.d["classname"] = text.strip(), ""


class ActivationItem(NodeItem):
    HANDLES = ("t", "b")
    Z = 1
    EDIT_ON_CREATE = None

    def min_size(self):
        return 14, 20

    def layout(self):
        super().layout()
        self.d["w"] = 14

    def draw(self, p):
        p.setPen(pen())
        p.setBrush(STYLE.activation_fill)
        p.drawRect(self.rect())

    def edit_field_at(self, pos):
        return None

    def itemChange(self, change, value):
        sc = self.scene()
        if change == QGraphicsItem.ItemPositionChange and sc is not None and not self._resizing:
            v = QPointF(value)
            if sc.snap_on:
                v.setY(snap(v.y()))
            cx = v.x() + self.w / 2
            best = None
            for n in sc.nodes.values():
                if n.d["kind"] == "lifeline":
                    dx = abs(n.center_x() - cx)
                    if dx < 30 and (best is None or dx < best[0]):
                        best = (dx, n)
            if best:
                v.setX(best[1].center_x() - self.w / 2)
            elif sc.snap_on:
                v.setX(snap(v.x()))
            return v
        return super().itemChange(change, value)


class FragmentItem(NodeItem):
    Z = -5
    CONTAINER = True
    EDIT_ON_CREATE = None

    def _norm(self):
        g = self.d.setdefault("guards", [""])
        if not g:
            g.append("")
        seps = self.d.setdefault("seps", [])
        n = len(g) - 1
        while len(seps) < n:
            seps.append(min(0.9, (seps[-1] if seps else 0.0) + (1 - (seps[-1] if seps else 0)) / 2))
        del seps[n:]
        seps.sort()

    def tag_rect(self):
        tw, th = text_size(self.d.get("operator", "alt"), STYLE.font(bold=True))
        return QRectF(0, 0, tw + 22, th + 8)

    def min_size(self):
        t = self.tag_rect()
        return max(120.0, t.width() + 60), 60

    def sep_ys(self):
        self._norm()
        return [s * self.h for s in self.d["seps"]]

    def outline(self):
        p = QPainterPath()
        p.addRect(self.rect())
        return p

    def draw(self, p):
        self._norm()
        fill, border = custom_colors(self.d, QColor(Qt.white), STYLE.line)
        p.setPen(pen(border, 1.2))
        p.setBrush(Qt.NoBrush if not self.d.get("fill") else fill)
        p.drawRect(self.rect())
        t = self.tag_rect()
        poly = QPolygonF([QPointF(0, 0), QPointF(t.width(), 0), QPointF(t.width(), t.height() - 6),
                          QPointF(t.width() - 6, t.height()), QPointF(0, t.height())])
        p.setBrush(STYLE.fragment_tag)
        p.drawPolygon(poly)
        self.draw_center_text(p, QRectF(0, 0, t.width() - 4, t.height()), self.d.get("operator", ""),
                              STYLE.font(bold=True), False)
        p.setFont(STYLE.font(size_delta=-0.5))
        p.setPen(STYLE.text)
        guards = self.d["guards"]
        p.drawText(QRectF(t.width() + 8, 2, self.w - t.width() - 12, t.height()), Qt.AlignLeft | Qt.AlignVCenter,
                   guards[0])
        for i, y in enumerate(self.sep_ys()):
            p.setPen(pen(border, 1, dash=True))
            p.drawLine(QPointF(0, y), QPointF(self.w, y))
            p.setPen(STYLE.text)
            p.drawText(QRectF(8, y + 3, self.w - 16, 18), Qt.AlignLeft | Qt.AlignVCenter, guards[i + 1])

    def edit_field_at(self, pos):
        t = self.tag_rect()
        if t.contains(pos):
            return ("operator", t, self.d.get("operator", ""), False)
        ys = [0.0] + self.sep_ys()
        idx = max(i for i, y in enumerate(ys) if pos.y() >= y)
        top = ys[idx]
        r = QRectF(t.width() + 8 if idx == 0 else 8, top + 2, self.w - t.width() - 12, 20)
        return (f"guard:{idx}", r, self.d["guards"][idx], False)

    def apply_edit(self, key, text):
        if key == "operator":
            self.d["operator"] = text.strip() or "alt"
        else:
            self.d["guards"][int(key.split(":")[1])] = text.strip()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton and self.isSelected():
            for i, y in enumerate(self.sep_ys()):
                if abs(ev.pos().y() - y) < 5:
                    self._sep_drag = i
                    ev.accept()
                    return
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._sep_drag is not None:
            r = min(0.95, max(0.05, ev.pos().y() / max(1.0, self.h)))
            self.d["seps"][self._sep_drag] = r
            self.update()
            return
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if self._sep_drag is not None:
            self._sep_drag = None
            self.d["seps"].sort()
            self.scene().commit()
            return
        super().mouseReleaseEvent(ev)

    def hoverMoveEvent(self, ev):
        if self.isSelected() and any(abs(ev.pos().y() - y) < 5 for y in self.sep_ys()):
            self.setCursor(Qt.SplitVCursor)
            return
        super().hoverMoveEvent(ev)


NODE_CLASSES = {
    "class": ClassItem, "object": ObjectItem, "note": NoteItem, "text": TextItem,
    "actor": ActorItem, "usecase": UseCaseItem, "system": SystemItem,
    "initial": InitialItem, "final": FinalItem, "flowfinal": FlowFinalItem,
    "action": ActionItem, "decision": DecisionItem, "fork": ForkItem, "swimlane": SwimlaneItem,
    "state": StateItem, "choice": ChoiceItem,
    "lifeline": LifelineItem, "activation": ActivationItem, "fragment": FragmentItem,
}


# ═════════════════════════════════ relations ═════════════════════════════════

def _unit(v):
    ln = math.hypot(v.x(), v.y())
    return QPointF(v.x() / ln, v.y() / ln) if ln > 1e-6 else QPointF(1, 0)


class LabelItem(QGraphicsSimpleTextItem):
    def __init__(self, edge, key):
        super().__init__()
        self.edge, self.key = edge, key
        self._updating = False
        self._moved = False
        self._anchor = QPointF()
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemSendsGeometryChanges)
        self.setZValue(4)
        self.setCursor(Qt.SizeAllCursor)
        self.setToolTip("Glisse pour déplacer · double-clic pour modifier")

    def place(self, anchor, text, font):
        self._updating = True
        self.setFont(font)
        self.setText(text)
        self.setBrush(QBrush(STYLE.text))
        self.setVisible(bool(text))
        br = self.boundingRect()
        off = self.edge.d.get("labels", {}).get(self.key, [0, 0])
        self._anchor = anchor
        self.setPos(anchor.x() - br.width() / 2 + off[0], anchor.y() - br.height() / 2 + off[1])
        self._updating = False

    def paint(self, p, option, widget=None):
        if self.edge.d["kind"] in ("flow", "transition") or self.edge.d["kind"] in M.MESSAGE_KINDS:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 215))
            p.drawRoundedRect(self.boundingRect().adjusted(-2, 0, 2, 0), 3, 3)
        super().paint(p, option, widget)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged and not self._updating:
            br = self.boundingRect()
            off = [round(value.x() + br.width() / 2 - self._anchor.x()),
                   round(value.y() + br.height() / 2 - self._anchor.y())]
            self.edge.d.setdefault("labels", {})[self.key] = off
            self._moved = True
        return super().itemChange(change, value)

    def mousePressEvent(self, ev):
        self._moved = False
        self.scene().clearSelection()
        self.edge.setSelected(True)
        super().mousePressEvent(ev)

    def mouseReleaseEvent(self, ev):
        super().mouseReleaseEvent(ev)
        if self._moved:
            self.scene().commit()

    def mouseDoubleClickEvent(self, ev):
        self.scene().request_label_edit(self.edge, self.key)


class EdgeItem(QGraphicsItem):
    def __init__(self, d, src, dst):
        super().__init__()
        self.d, self.src, self.dst = d, src, dst
        self.points = []
        self.path = QPainterPath()
        self.attached = []
        self.labels = {}
        self._drag = None
        self._was_selected = False
        self.setFlags(QGraphicsItem.ItemIsSelectable)
        self.setAcceptHoverEvents(True)
        self.setZValue(2)
        src.edges.append(self)
        if isinstance(dst, EdgeItem):
            dst.attached.append(self)
        else:
            dst.edges.append(self)

    @property
    def kind(self):
        return self.d["kind"]

    def detach(self):
        if self in self.src.edges:
            self.src.edges.remove(self)
        if isinstance(self.dst, EdgeItem):
            if self in self.dst.attached:
                self.dst.attached.remove(self)
        elif self in self.dst.edges:
            self.dst.edges.remove(self)

    def label_keys(self):
        keys = ["name"]
        if self.kind in M.HAS_ENDS:
            keys += ["src_mult", "src_role", "dst_mult", "dst_role"]
        return keys

    def midpoint(self):
        return self.path.pointAtPercent(0.5) if not self.path.isEmpty() else QPointF()

    # geometry
    def _endpoint_x(self, node, other_x, y):
        sc = self.scene()
        if node.d["kind"] == "activation":
            return node.pos().x() + (node.w if other_x > node.pos().x() + node.w / 2 else 0)
        cx = node.center_x()
        if sc is not None:
            for a in sc.nodes.values():
                if a.d["kind"] == "activation" and abs(a.pos().x() + a.w / 2 - cx) < 2 \
                        and a.pos().y() - 1 <= y <= a.pos().y() + a.h + 1:
                    return cx + (a.w / 2 if other_x > cx else -a.w / 2)
        return cx

    def _node_cx(self, node):
        return node.center_x() if node.d["kind"] == "lifeline" else node.pos().x() + node.w / 2

    def _message_points(self):
        y = self.d.get("y", 0)
        if self.src is self.dst or (self._node_cx(self.src) == self._node_cx(self.dst)):
            x = self._endpoint_x(self.src, 1e9, y)
            x2 = self._endpoint_x(self.dst, 1e9, y + 24)
            return [QPointF(x, y), QPointF(x + 42, y), QPointF(x + 42, y + 24), QPointF(x2, y + 24)]
        sx0, dx0 = self._node_cx(self.src), self._node_cx(self.dst)
        return [QPointF(self._endpoint_x(self.src, dx0, y), y), QPointF(self._endpoint_x(self.dst, sx0, y), y)]

    def _ortho(self, c1, c2):
        dx, dy = c2.x() - c1.x(), c2.y() - c1.y()
        if abs(dx) < 2 or abs(dy) < 2:
            return []
        sr, dr = self.src.scene_rect(), self.dst.scene_rect()
        v_gap = sr.top() > dr.bottom() + 10 or dr.top() > sr.bottom() + 10
        h_gap = sr.left() > dr.right() + 10 or dr.left() > sr.right() + 10
        vertical = v_gap if v_gap != h_gap else abs(dy) >= abs(dx)
        if self.kind in ("generalization", "realization") and v_gap:
            vertical = True
        if vertical:
            my = (c1.y() + c2.y()) / 2
            if self.kind in ("generalization", "realization") and not isinstance(self.dst, EdgeItem):
                pr, sr = self.dst.scene_rect(), self.src.scene_rect()
                if dy < 0 and pr.bottom() + 25 < sr.top() - 5:
                    my = pr.bottom() + 25
                elif dy > 0 and pr.top() - 25 > sr.bottom() + 5:
                    my = pr.top() - 25
            return [QPointF(c1.x(), my), QPointF(c2.x(), my)]
        mx = (c1.x() + c2.x()) / 2
        return [QPointF(mx, c1.y()), QPointF(mx, c2.y())]

    def _self_loop(self):
        r = self.src.scene_rect()
        x0 = r.right() - min(30, r.width() * 0.3)
        y1 = r.top() + min(20, r.height() * 0.4)
        return [QPointF(x0, r.top()), QPointF(x0, r.top() - 30), QPointF(r.right() + 30, r.top() - 30),
                QPointF(r.right() + 30, y1), QPointF(r.right(), y1)]

    def auto_waypoints(self):
        if self.d.get("points"):
            return [QPointF(*p) for p in self.d["points"]]
        if self.kind not in M.MESSAGE_KINDS and self.d.get("route") == "ortho" and not isinstance(self.dst, EdgeItem) \
                and self.src is not self.dst:
            return self._ortho(self.src.center_scene(), self.dst.center_scene())
        return []

    def update_path(self):
        if self.kind in M.MESSAGE_KINDS:
            pts = self._message_points()
        elif self.src is self.dst and not self.d.get("points"):
            pts = self._self_loop()
        else:
            wps = self.auto_waypoints()
            dst_pt = self.dst.midpoint() if isinstance(self.dst, EdgeItem) else self.dst.center_scene()
            start = self.src.boundary_point(wps[0] if wps else dst_pt)
            end = dst_pt if isinstance(self.dst, EdgeItem) else self.dst.boundary_point(
                wps[-1] if wps else self.src.center_scene())
            pts = [start] + wps + [end]
        self.prepareGeometryChange()
        self.points = pts
        path = QPainterPath(pts[0])
        for q in pts[1:]:
            path.lineTo(q)
        self.path = path
        self.update_labels()
        for a in self.attached:
            a.update_path()

    def update_labels(self):
        if not self.labels or len(self.points) < 2:
            return
        pts = self.points
        f = STYLE.font(size_delta=-0.5)
        st = M.EDGE_STYLE[self.kind]
        name = st.get("stereo") or self.d.get("name", "")
        if self.kind in ("include", "extend") and self.d.get("name"):
            name = f"{st['stereo']} {self.d['name']}"
        if self.kind in M.MESSAGE_KINDS:
            if len(pts) == 4:
                anchor = QPointF(pts[1].x() + 6, (pts[1].y() + pts[2].y()) / 2)
                br = QFontMetricsF(f).boundingRect(name or " ")
                anchor = QPointF(anchor.x() + br.width() / 2 + 4, anchor.y())
            else:
                anchor = QPointF((pts[0].x() + pts[1].x()) / 2, pts[0].y() - 10)
        else:
            mid = self.path.pointAtPercent(0.5)
            ang = math.radians(self.path.angleAtPercent(0.5))
            n = QPointF(-math.sin(ang), -math.cos(ang))  # left normal in screen coords
            if n.y() > 0 or (abs(n.y()) < 1e-6 and n.x() < 0):
                n = -n
            anchor = mid + n * 11
        self.labels["name"].place(anchor, name, f)
        if self.kind in M.HAS_ENDS:
            for end in ("src", "dst"):
                p0, p1 = (pts[0], pts[1]) if end == "src" else (pts[-1], pts[-2])
                v = _unit(p1 - p0)
                nrm = QPointF(-v.y(), v.x())
                base = p0 + v * 20
                self.labels[f"{end}_mult"].place(base + nrm * 11, self.d.get(f"{end}_mult", ""), f)
                self.labels[f"{end}_role"].place(base - nrm * 11, self.d.get(f"{end}_role", ""), f)

    def heads(self):
        st = M.EDGE_STYLE[self.kind]
        src, dst = st.get("src"), st.get("dst")
        nav = self.d.get("nav", "dst" if self.kind == "navigable" else "none")
        if self.kind in ("association", "navigable", "aggregation", "composition", "link"):
            if nav in ("dst", "both"):
                dst = "open"
            if nav in ("src", "both") and src is None:
                src = "open"
        return src, dst

    def boundingRect(self):
        return self.path.boundingRect().adjusted(-14, -14, 14, 14)

    def shape(self):
        s = QPainterPathStroker()
        s.setWidth(10)
        p = s.createStroke(self.path)
        if self.isSelected():
            for q in self.points[1:-1]:
                p.addRect(QRectF(q.x() - 5, q.y() - 5, 10, 10))
        return p

    def paint(self, p, option, widget=None):
        if len(self.points) < 2:
            return
        p.setRenderHint(p.Antialiasing)
        st = M.EDGE_STYLE[self.kind]
        sel = self.isSelected()
        color = STYLE.select if sel else STYLE.line
        width = (1.0 if st.get("thin") else 1.2) + (0.8 if sel else 0)
        src_head, dst_head = self.heads()
        pts = list(self.points)
        # trim the line under closed heads
        trim = {"triangle": 12, "filled": 0, "diamond": 16, "diamond_filled": 16, "open": 0, None: 0}
        if trim[dst_head]:
            pts[-1] = pts[-1] + _unit(pts[-2] - pts[-1]) * trim[dst_head]
        if trim[src_head]:
            pts[0] = pts[0] + _unit(pts[1] - pts[0]) * trim[src_head]
        p.setPen(pen(color, width, dash=st["dash"]))
        p.setBrush(Qt.NoBrush)
        p.drawPolyline(QPolygonF(pts))
        self._draw_head(p, self.points[-1], self.points[-2], dst_head, color)
        self._draw_head(p, self.points[0], self.points[1], src_head, color)
        if sel:
            p.setPen(QPen(STYLE.select, 1.2))
            p.setBrush(Qt.white)
            for q in self.points[1:-1] if self.d.get("points") else []:
                p.drawRect(QRectF(q.x() - 4, q.y() - 4, 8, 8))

    def _draw_head(self, p, tip, prev, head, color):
        if not head:
            return
        u = _unit(tip - prev)
        n = QPointF(-u.y(), u.x())
        p.setPen(pen(color, 1.2))
        if head == "open":
            a = tip - u * 11 + n * 5.5
            b = tip - u * 11 - n * 5.5
            p.drawPolyline(QPolygonF([a, tip, b]))
        elif head in ("triangle", "filled"):
            a = tip - u * 12 + n * 7
            b = tip - u * 12 - n * 7
            p.setBrush(Qt.white if head == "triangle" else color)
            p.drawPolygon(QPolygonF([tip, a, b]))
        elif head.startswith("diamond"):
            m = tip - u * 8
            a, b, back = m + n * 5.5, m - n * 5.5, tip - u * 16
            p.setBrush(color if head == "diamond_filled" else Qt.white)
            p.drawPolygon(QPolygonF([tip, a, back, b]))

    # interaction
    def _waypoint_at(self, pos):
        for i, q in enumerate(self.d.get("points", [])):
            if abs(q[0] - pos.x()) <= 6 and abs(q[1] - pos.y()) <= 6:
                return i
        return None

    def mousePressEvent(self, ev):
        self._was_selected = self.isSelected()
        self._drag = None
        if ev.button() == Qt.LeftButton:
            sp = ev.scenePos()
            if self.kind in M.MESSAGE_KINDS:
                self._drag = ("msg", sp.y() - self.d.get("y", 0))
            elif self._was_selected:
                i = self._waypoint_at(sp)
                if i is not None:
                    self._drag = ("wp", i)
                elif self.src is not self.dst or self.d.get("points"):
                    self._drag = ("bend", sp)
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if not self._drag:
            return
        sn = self.scene().snap_on
        sp = ev.scenePos()
        if self._drag[0] == "msg":
            self.d["y"] = snap(sp.y() - self._drag[1], sn)
        elif self._drag[0] == "bend":
            if (sp - self._drag[1]).manhattanLength() < 4:
                return
            # materialise automatic waypoints, then insert a new one on the nearest segment
            pts = [[q.x(), q.y()] for q in self.points[1:-1]] if not self.d.get("points") else self.d["points"]
            best, idx = None, 0
            for i in range(len(self.points) - 1):
                d_ = self._dist_to_segment(self._drag[1], self.points[i], self.points[i + 1])
                if best is None or d_ < best:
                    best, idx = d_, i
            pts.insert(idx, [snap(sp.x(), sn), snap(sp.y(), sn)])
            self.d["points"] = pts
            self._drag = ("wp", idx)
        if self._drag[0] == "wp":
            self.d["points"][self._drag[1]] = [snap(sp.x(), sn), snap(sp.y(), sn)]
        self.update_path()

    @staticmethod
    def _dist_to_segment(p, a, b):
        ab = b - a
        l2 = ab.x() ** 2 + ab.y() ** 2
        if l2 == 0:
            return math.hypot(p.x() - a.x(), p.y() - a.y())
        t = max(0, min(1, ((p.x() - a.x()) * ab.x() + (p.y() - a.y()) * ab.y()) / l2))
        q = a + ab * t
        return math.hypot(p.x() - q.x(), p.y() - q.y())

    def mouseReleaseEvent(self, ev):
        drag = self._drag
        self._drag = None
        super().mouseReleaseEvent(ev)
        if drag and drag[0] != "bend":
            self.scene().commit()

    def mouseDoubleClickEvent(self, ev):
        i = self._waypoint_at(ev.scenePos())
        if i is not None:
            del self.d["points"][i]
            self.update_path()
            self.scene().commit()
            return
        self.scene().request_label_edit(self, "name")

    def hoverMoveEvent(self, ev):
        if self.kind in M.MESSAGE_KINDS:
            self.setCursor(Qt.SizeVerCursor)
        elif self.isSelected() and self._waypoint_at(ev.scenePos()) is not None:
            self.setCursor(Qt.SizeAllCursor)
        elif self.isSelected():
            self.setCursor(Qt.CrossCursor)
        else:
            self.unsetCursor()

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemSelectedHasChanged:
            self.prepareGeometryChange()
        return super().itemChange(change, value)

    def reverse(self):
        d = self.d
        if isinstance(self.dst, EdgeItem):
            return
        self.detach()
        d["src"], d["dst"] = d["dst"], d["src"]
        self.src, self.dst = self.dst, self.src
        self.src.edges.append(self)
        self.dst.edges.append(self)
        d["points"] = list(reversed(d.get("points", [])))
        for a, b in (("src_mult", "dst_mult"), ("src_role", "dst_role")):
            if a in d:
                d[a], d[b] = d.get(b, ""), d.get(a, "")
        lab = d.get("labels", {})
        swapped = {}
        for k, v in lab.items():
            k2 = k.replace("src_", "@").replace("dst_", "src_").replace("@", "dst_")
            swapped[k2] = v
        d["labels"] = swapped
        nav = d.get("nav")
        if nav in ("src", "dst"):
            d["nav"] = "dst" if nav == "src" else "src"
        self.update_path()
