"""Hand-drawn icons for the palette, the diagram types and the toolbar."""
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF

from .theme import SLATE, ACCENT, ACCENT_PALE

INK = QColor(SLATE)
ACC = QColor(ACCENT)
PALE = QColor(ACCENT_PALE)
BLUE = QColor("#EEF2F5")


def _canvas(size):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 32.0, size / 32.0)
    return pm, p


def _pen(c=INK, w=1.6, dash=False):
    pn = QPen(c, w)
    pn.setCapStyle(Qt.RoundCap)
    pn.setJoinStyle(Qt.RoundJoin)
    if dash:
        pn.setDashPattern([2.5, 2])
    return pn


def _arrow(p, a, b, head, dash=False, color=INK):
    p.setPen(_pen(color, 1.6, dash))
    p.drawLine(a, b)
    v = b - a
    ln = (v.x() ** 2 + v.y() ** 2) ** 0.5
    u = QPointF(v.x() / ln, v.y() / ln)
    n = QPointF(-u.y(), u.x())
    p.setPen(_pen(color, 1.6))
    if head == "open":
        p.drawPolyline(QPolygonF([b - u * 7 + n * 4, b, b - u * 7 - n * 4]))
    elif head in ("triangle", "filled"):
        p.setBrush(Qt.white if head == "triangle" else color)
        p.drawPolygon(QPolygonF([b, b - u * 8 + n * 5, b - u * 8 - n * 5]))
    elif head in ("diamond", "diamond_filled"):
        m = a + u * 6
        p.setBrush(color if head == "diamond_filled" else Qt.white)
        p.drawPolygon(QPolygonF([a, m + n * 4, a + u * 12, m - n * 4]))


def _stick(p, cx, top, scale=1.0, color=INK):
    s = scale
    p.setPen(_pen(color, 1.5))
    p.setBrush(Qt.white)
    p.drawEllipse(QPointF(cx, top + 4 * s), 3.5 * s, 3.5 * s)
    p.drawLine(QPointF(cx, top + 7.5 * s), QPointF(cx, top + 17 * s))
    p.drawLine(QPointF(cx - 6 * s, top + 11 * s), QPointF(cx + 6 * s, top + 11 * s))
    p.drawLine(QPointF(cx, top + 17 * s), QPointF(cx - 5 * s, top + 24 * s))
    p.drawLine(QPointF(cx, top + 17 * s), QPointF(cx + 5 * s, top + 24 * s))


def _klass(p, r, head=PALE, lines=2, label=None):
    p.setPen(_pen())
    p.setBrush(Qt.white)
    p.drawRect(r)
    hh = r.height() * 0.36
    p.fillRect(QRectF(r.left() + 0.8, r.top() + 0.8, r.width() - 1.6, hh - 0.8), head)
    p.drawLine(QPointF(r.left(), r.top() + hh), QPointF(r.right(), r.top() + hh))
    if lines > 1:
        y2 = r.top() + hh + (r.height() - hh) / 2
        p.drawLine(QPointF(r.left(), y2), QPointF(r.right(), y2))
    if label:
        f = QFont("DejaVu Sans")
        f.setPixelSize(5)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(r.left(), r.top(), r.width(), hh), Qt.AlignCenter, label)


def draw_tool(p, kind):
    """Draw a 32x32 glyph for a palette tool kind."""
    if kind == "select":
        p.setPen(_pen(INK, 1.4))
        p.setBrush(Qt.white)
        p.drawPolygon(QPolygonF([QPointF(9, 5), QPointF(9, 25), QPointF(14, 20), QPointF(18, 28),
                                 QPointF(21, 27), QPointF(17, 19), QPointF(24, 19)]))
    elif kind in ("class", "abstract"):
        _klass(p, QRectF(5, 5, 22, 22))
        if kind == "abstract":
            f = QFont("DejaVu Sans")
            f.setPixelSize(7)
            f.setItalic(True)
            f.setBold(True)
            p.setFont(f)
            p.setPen(INK)
            p.drawText(QRectF(5, 5, 22, 8), Qt.AlignCenter, "A")
    elif kind == "interface":
        _klass(p, QRectF(5, 7, 22, 20), lines=1)
        f = QFont("DejaVu Sans")
        f.setPixelSize(6)
        p.setFont(f)
        p.setPen(INK)
        p.drawText(QRectF(0, 0, 32, 8), Qt.AlignCenter, "«I»")
    elif kind == "enum":
        _klass(p, QRectF(5, 5, 22, 22), lines=1)
        f = QFont("DejaVu Sans")
        f.setPixelSize(5)
        p.setFont(f)
        p.setPen(INK)
        p.drawText(QRectF(5, 14, 22, 13), Qt.AlignCenter, "A\nB")
    elif kind == "object":
        p.setPen(_pen())
        p.setBrush(Qt.white)
        p.drawRect(QRectF(4, 7, 24, 18))
        p.fillRect(QRectF(4.8, 7.8, 22.4, 6.2), BLUE)
        p.drawLine(QPointF(4, 14), QPointF(28, 14))
        p.drawLine(QPointF(9, 12), QPointF(23, 12))
        p.setPen(_pen(INK, 1))
        p.drawLine(QPointF(8, 18), QPointF(22, 18))
        p.drawLine(QPointF(8, 21.5), QPointF(19, 21.5))
    elif kind == "note":
        p.setPen(_pen(QColor("#B08A2E")))
        p.setBrush(QColor("#FFF7E1"))
        p.drawPolygon(QPolygonF([QPointF(6, 5), QPointF(21, 5), QPointF(26, 10), QPointF(26, 27), QPointF(6, 27)]))
        p.drawPolyline(QPolygonF([QPointF(21, 5), QPointF(21, 10), QPointF(26, 10)]))
        p.setPen(_pen(QColor("#B08A2E"), 1))
        for y in (14, 18, 22):
            p.drawLine(QPointF(10, y), QPointF(22, y))
    elif kind == "text":
        f = QFont("DejaVu Serif")
        f.setPixelSize(20)
        f.setBold(True)
        p.setFont(f)
        p.setPen(INK)
        p.drawText(QRectF(0, 0, 32, 32), Qt.AlignCenter, "T")
    elif kind == "actor":
        _stick(p, 16, 3, 1.1)
    elif kind == "usecase":
        p.setPen(_pen())
        p.setBrush(PALE)
        p.drawEllipse(QRectF(3, 9, 26, 14))
    elif kind == "system":
        p.setPen(_pen(QColor("#8A8F98")))
        p.setBrush(QColor("#F7F6F3"))
        p.drawRoundedRect(QRectF(4, 4, 24, 24), 2, 2)
        p.setPen(_pen())
        p.setBrush(PALE)
        p.drawEllipse(QRectF(8, 14, 16, 8))
        p.setPen(_pen(INK, 1.4))
        p.drawLine(QPointF(7, 9), QPointF(16, 9))
    elif kind == "initial":
        p.setPen(Qt.NoPen)
        p.setBrush(INK)
        p.drawEllipse(QPointF(16, 16), 7, 7)
    elif kind == "final":
        p.setPen(_pen(INK, 1.6))
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(16, 16), 9, 9)
        p.setPen(Qt.NoPen)
        p.setBrush(INK)
        p.drawEllipse(QPointF(16, 16), 5, 5)
    elif kind == "flowfinal":
        p.setPen(_pen(INK, 1.6))
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(16, 16), 9, 9)
        p.drawLine(QPointF(10, 10), QPointF(22, 22))
        p.drawLine(QPointF(10, 22), QPointF(22, 10))
    elif kind == "action":
        p.setPen(_pen(QColor("#3F4A56")))
        p.setBrush(BLUE)
        p.drawRoundedRect(QRectF(3, 9, 26, 14), 6, 6)
    elif kind in ("decision", "choice"):
        p.setPen(_pen())
        p.setBrush(PALE)
        p.drawPolygon(QPolygonF([QPointF(16, 5), QPointF(27, 16), QPointF(16, 27), QPointF(5, 16)]))
    elif kind == "fork":
        p.setPen(_pen(INK, 1.2))
        p.drawLine(QPointF(16, 4), QPointF(16, 13))
        p.drawLine(QPointF(10, 17), QPointF(10, 27))
        p.drawLine(QPointF(22, 17), QPointF(22, 27))
        p.fillRect(QRectF(5, 13, 22, 4), INK)
    elif kind == "forkv":
        p.fillRect(QRectF(14, 5, 4, 22), INK)
        p.setPen(_pen(INK, 1.2))
        p.drawLine(QPointF(4, 16), QPointF(14, 16))
        p.drawLine(QPointF(18, 10), QPointF(28, 10))
        p.drawLine(QPointF(18, 22), QPointF(28, 22))
    elif kind == "swimlane":
        p.setPen(_pen())
        p.setBrush(Qt.white)
        p.drawRect(QRectF(4, 4, 12, 24))
        p.drawRect(QRectF(16, 4, 12, 24))
        p.fillRect(QRectF(4.8, 4.8, 22.4, 4.5), QColor("#E3E5E8"))
        p.drawLine(QPointF(4, 9.5), QPointF(28, 9.5))
    elif kind == "state":
        p.setPen(_pen(QColor("#3F4A56")))
        p.setBrush(BLUE)
        p.drawRoundedRect(QRectF(3, 7, 26, 18), 6, 6)
        p.drawLine(QPointF(3, 14), QPointF(29, 14))
    elif kind in ("lifeline", "actorline"):
        if kind == "actorline":
            _stick(p, 16, 1, 0.55)
            top = 15
        else:
            p.setPen(_pen())
            p.setBrush(Qt.white)
            p.drawRect(QRectF(6, 3, 20, 9))
            top = 12
        p.setPen(_pen(INK, 1.3, dash=True))
        p.drawLine(QPointF(16, top), QPointF(16, 30))
    elif kind == "activation":
        p.setPen(_pen(INK, 1, dash=True))
        p.drawLine(QPointF(16, 2), QPointF(16, 30))
        p.setPen(_pen())
        p.setBrush(BLUE)
        p.drawRect(QRectF(13, 8, 6, 16))
    elif kind == "fragment":
        p.setPen(_pen())
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(3, 5, 26, 22))
        p.setBrush(PALE)
        p.drawPolygon(QPolygonF([QPointF(3, 5), QPointF(15, 5), QPointF(15, 9), QPointF(13, 11), QPointF(3, 11)]))
        p.setPen(_pen(INK, 1, dash=True))
        p.drawLine(QPointF(3, 18), QPointF(29, 18))
    # relations
    elif kind in ("association", "uc_assoc", "link"):
        p.setPen(_pen())
        p.drawLine(QPointF(5, 25), QPointF(27, 7))
    elif kind == "navigable":
        _arrow(p, QPointF(5, 25), QPointF(27, 7), "open")
    elif kind == "aggregation":
        _arrow(p, QPointF(5, 25), QPointF(27, 7), None)
        _arrow(p, QPointF(5, 25), QPointF(27, 7), "diamond")
    elif kind == "composition":
        _arrow(p, QPointF(5, 25), QPointF(27, 7), "diamond_filled")
    elif kind == "generalization":
        _arrow(p, QPointF(16, 29), QPointF(16, 4), "triangle")
    elif kind == "realization":
        _arrow(p, QPointF(16, 29), QPointF(16, 4), "triangle", dash=True)
    elif kind == "dependency":
        _arrow(p, QPointF(4, 24), QPointF(28, 8), "open", dash=True)
    elif kind == "assoc_class":
        p.setPen(_pen())
        p.drawLine(QPointF(3, 8), QPointF(29, 8))
        p.setPen(_pen(INK, 1.4, dash=True))
        p.drawLine(QPointF(16, 8), QPointF(16, 19))
        p.setPen(_pen())
        p.setBrush(Qt.white)
        p.drawRect(QRectF(9, 19, 14, 9))
    elif kind == "anchor":
        p.setPen(_pen(INK, 1.4, dash=True))
        p.drawLine(QPointF(4, 26), QPointF(28, 6))
    elif kind in ("include", "extend"):
        _arrow(p, QPointF(3, 22), QPointF(29, 22), "open", dash=True)
        f = QFont("DejaVu Sans")
        f.setPixelSize(7)
        f.setBold(True)
        p.setFont(f)
        p.setPen(ACC)
        p.drawText(QRectF(0, 3, 32, 14), Qt.AlignCenter, "inc" if kind == "include" else "ext")
    elif kind in ("flow", "transition"):
        _arrow(p, QPointF(4, 16), QPointF(28, 16), "open")
    elif kind == "msg_sync":
        _arrow(p, QPointF(4, 16), QPointF(28, 16), "filled")
    elif kind == "msg_async":
        _arrow(p, QPointF(4, 16), QPointF(28, 16), "open")
    elif kind == "msg_return":
        _arrow(p, QPointF(28, 16), QPointF(4, 16), "open", dash=True)


def tool_icon(kind, size=32):
    pm, p = _canvas(size)
    draw_tool(p, kind)
    p.end()
    return QIcon(pm)


def diagram_pixmap(dtype, size=64):
    """Larger illustration for a diagram type (start page, tabs)."""
    pm, p = _canvas(size)
    if dtype == "class":
        _klass(p, QRectF(10, 2, 12, 11), lines=2)
        _klass(p, QRectF(2, 20, 11, 10), lines=2)
        _klass(p, QRectF(19, 20, 11, 10), lines=2)
        p.setPen(_pen(INK, 1))
        p.drawLine(QPointF(16, 16), QPointF(16, 17.5))
        p.drawLine(QPointF(7.5, 17.5), QPointF(24.5, 17.5))
        p.drawLine(QPointF(7.5, 17.5), QPointF(7.5, 20))
        p.drawLine(QPointF(24.5, 17.5), QPointF(24.5, 20))
        p.setBrush(Qt.white)
        p.drawPolygon(QPolygonF([QPointF(16, 13), QPointF(14, 16), QPointF(18, 16)]))
    elif dtype == "object":
        for x, y in ((2, 4), (18, 18)):
            p.setPen(_pen(INK, 1.2))
            p.setBrush(Qt.white)
            p.drawRect(QRectF(x, y, 12, 10))
            p.fillRect(QRectF(x + 0.6, y + 0.6, 10.8, 3.6), BLUE)
            p.drawLine(QPointF(x + 2.5, y + 3.4), QPointF(x + 9.5, y + 3.4))
        p.setPen(_pen(INK, 1.2))
        p.drawLine(QPointF(14, 11), QPointF(18, 21))
    elif dtype == "usecase":
        _stick(p, 6, 8, 0.65)
        p.setPen(_pen(QColor("#8A8F98"), 1))
        p.setBrush(QColor("#F7F6F3"))
        p.drawRect(QRectF(12, 3, 18, 26))
        p.setPen(_pen(INK, 1.2))
        p.setBrush(PALE)
        p.drawEllipse(QRectF(14, 7, 14, 7))
        p.drawEllipse(QRectF(14, 18, 14, 7))
        p.drawLine(QPointF(9, 15), QPointF(14, 10.5))
        p.drawLine(QPointF(9, 17), QPointF(14, 21.5))
    elif dtype == "activity":
        p.setPen(Qt.NoPen)
        p.setBrush(INK)
        p.drawEllipse(QPointF(16, 3.5), 2.5, 2.5)
        p.setPen(_pen(QColor("#3F4A56"), 1.2))
        p.setBrush(BLUE)
        p.drawRoundedRect(QRectF(8, 8, 16, 6), 3, 3)
        p.setBrush(PALE)
        p.setPen(_pen(INK, 1.2))
        p.drawPolygon(QPolygonF([QPointF(16, 17), QPointF(20, 21), QPointF(16, 25), QPointF(12, 21)]))
        p.drawLine(QPointF(16, 6), QPointF(16, 8))
        p.drawLine(QPointF(16, 14), QPointF(16, 17))
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(16, 29), 2.4, 2.4)
        p.setBrush(INK)
        p.drawEllipse(QPointF(16, 29), 1.2, 1.2)
    elif dtype == "state":
        p.setPen(Qt.NoPen)
        p.setBrush(INK)
        p.drawEllipse(QPointF(4, 16), 2.5, 2.5)
        p.setPen(_pen(QColor("#3F4A56"), 1.2))
        p.setBrush(BLUE)
        p.drawRoundedRect(QRectF(8, 11, 9, 10), 3, 3)
        p.drawRoundedRect(QRectF(21, 11, 9, 10), 3, 3)
        _arrow(p, QPointF(17, 14), QPointF(21, 14), "open")
        _arrow(p, QPointF(21, 19), QPointF(17, 19), "open")
    elif dtype == "sequence":
        for x in (7, 25):
            p.setPen(_pen(INK, 1.2))
            p.setBrush(Qt.white)
            p.drawRect(QRectF(x - 5, 2, 10, 6))
            p.setPen(_pen(INK, 1, dash=True))
            p.drawLine(QPointF(x, 8), QPointF(x, 30))
        _arrow(p, QPointF(7, 14), QPointF(25, 14), "filled")
        _arrow(p, QPointF(25, 22), QPointF(7, 22), "open", dash=True)
    p.end()
    return pm


def app_icon(size=256):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 64.0
    p.scale(s, s)
    from PyQt5.QtGui import QLinearGradient
    g = QLinearGradient(0, 0, 64, 64)
    g.setColorAt(0, QColor("#1BAEA6"))
    g.setColorAt(1, QColor("#00736E"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    wp = QPen(Qt.white, 2.6)
    wp.setJoinStyle(Qt.RoundJoin)
    p.setPen(wp)
    p.setBrush(QColor(255, 255, 255, 40))
    p.drawRect(QRectF(21, 11, 22, 15))
    p.drawLine(QPointF(21, 17), QPointF(43, 17))
    p.drawRect(QRectF(10, 38, 18, 14))
    p.drawRect(QRectF(36, 38, 18, 14))
    p.drawLine(QPointF(10, 43.5), QPointF(28, 43.5))
    p.drawLine(QPointF(36, 43.5), QPointF(54, 43.5))
    p.drawLine(QPointF(32, 30), QPointF(32, 33))
    p.drawLine(QPointF(19, 33), QPointF(45, 33))
    p.drawLine(QPointF(19, 33), QPointF(19, 38))
    p.drawLine(QPointF(45, 33), QPointF(45, 38))
    p.setBrush(QColor("#009790"))
    p.drawPolygon(QPolygonF([QPointF(32, 26), QPointF(29, 30.5), QPointF(35, 30.5)]))
    p.end()
    return pm


def ui_icon(name, size=20, color="#E8EAED"):
    """Simple monochrome toolbar icons."""
    pm, p = _canvas(size)
    c = QColor(color)
    pn = _pen(c, 2.2)
    p.setPen(pn)
    p.setBrush(Qt.NoBrush)
    if name == "new":
        p.drawPolygon(QPolygonF([QPointF(8, 4), QPointF(19, 4), QPointF(25, 10), QPointF(25, 28), QPointF(8, 28)]))
        p.drawLine(QPointF(16.5, 13), QPointF(16.5, 23))
        p.drawLine(QPointF(11.5, 18), QPointF(21.5, 18))
    elif name == "open":
        p.drawPolyline(QPolygonF([QPointF(4, 26), QPointF(4, 7), QPointF(12, 7), QPointF(15, 10), QPointF(26, 10),
                                  QPointF(26, 14)]))
        p.drawPolygon(QPolygonF([QPointF(4, 26), QPointF(9, 14), QPointF(29, 14), QPointF(24, 26)]))
    elif name == "save":
        p.drawRoundedRect(QRectF(5, 5, 22, 22), 3, 3)
        p.drawRect(QRectF(10, 5, 11, 7))
        p.drawRect(QRectF(10, 18, 12, 9))
    elif name == "undo":
        p.drawArc(QRectF(8, 8, 18, 16), 90 * 16, -200 * 16)
        p.drawPolyline(QPolygonF([QPointF(13, 4), QPointF(8, 8.5), QPointF(13, 13)]))
    elif name == "redo":
        p.drawArc(QRectF(6, 8, 18, 16), 90 * 16, 200 * 16)
        p.drawPolyline(QPolygonF([QPointF(19, 4), QPointF(24, 8.5), QPointF(19, 13)]))
    elif name == "delete":
        p.drawLine(QPointF(6, 9), QPointF(26, 9))
        p.drawPolyline(QPolygonF([QPointF(9, 9), QPointF(10.5, 28), QPointF(21.5, 28), QPointF(23, 9)]))
        p.drawLine(QPointF(13, 9), QPointF(13.5, 5))
        p.drawLine(QPointF(13.5, 5), QPointF(18.5, 5))
        p.drawLine(QPointF(18.5, 5), QPointF(19, 9))
    elif name in ("zoomin", "zoomout"):
        p.drawEllipse(QPointF(14, 14), 8, 8)
        p.drawLine(QPointF(20, 20), QPointF(27, 27))
        p.drawLine(QPointF(10, 14), QPointF(18, 14))
        if name == "zoomin":
            p.drawLine(QPointF(14, 10), QPointF(14, 18))
    elif name == "fit":
        for a, b, cc in (((4, 11), (4, 4), (11, 4)), ((21, 4), (28, 4), (28, 11)),
                         ((28, 21), (28, 28), (21, 28)), ((11, 28), (4, 28), (4, 21))):
            p.drawPolyline(QPolygonF([QPointF(*a), QPointF(*b), QPointF(*cc)]))
        p.drawRect(QRectF(11, 11, 10, 10))
    elif name == "export":
        p.drawPolyline(QPolygonF([QPointF(9, 14), QPointF(5, 14), QPointF(5, 28), QPointF(27, 28),
                                  QPointF(27, 14), QPointF(23, 14)]))
        p.drawLine(QPointF(16, 4), QPointF(16, 20))
        p.drawPolyline(QPolygonF([QPointF(11, 9), QPointF(16, 4), QPointF(21, 9)]))
    elif name == "check":
        p.drawEllipse(QPointF(16, 16), 11, 11)
        p.drawPolyline(QPolygonF([QPointF(10.5, 16.5), QPointF(14.5, 20.5), QPointF(22, 12)]))
    elif name == "grid":
        for v in (6, 16, 26):
            for w in (6, 16, 26):
                p.drawPoint(QPointF(v, w))
        p.setPen(_pen(c, 3))
        for v in (6, 16, 26):
            for w in (6, 16, 26):
                p.drawPoint(QPointF(v, w))
    elif name == "diagram":
        p.drawRect(QRectF(4, 5, 11, 9))
        p.drawRect(QRectF(17, 18, 11, 9))
        p.drawPolyline(QPolygonF([QPointF(9.5, 14), QPointF(9.5, 22.5), QPointF(17, 22.5)]))
        p.drawLine(QPointF(25, 4), QPointF(25, 12))
        p.drawLine(QPointF(21, 8), QPointF(29, 8))
    elif name == "help":
        p.drawEllipse(QPointF(16, 16), 11, 11)
        f = QFont("DejaVu Sans")
        f.setPixelSize(15)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(0, 0, 32, 32), Qt.AlignCenter, "?")
    p.end()
    return QIcon(pm)
