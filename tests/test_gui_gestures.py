"""GUI test driven like a user (offscreen Qt). Run: python tests/test_gui_gestures.py"""
import os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt5.QtCore import Qt, QPointF, QEvent
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMessageBox, QLineEdit
from studio_uml import main as MM, checks
from studio_uml.theme import STYLESHEET
app = QApplication(sys.argv)
MM.load_fonts()
app.setStyleSheet(STYLESHEET)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard if len(a) > 3 else QMessageBox.Yes)
res = []


def check(n, ok):
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + n)


def pump(t=0.12):
    e = time.time() + t
    while time.time() < e:
        app.processEvents()
        time.sleep(0.01)


w = MM.MainWindow()
w.resize(1500, 900)
w.show()


def setup(t):
    w.new_diagram(t)
    pump()
    return w.scene(), w.view()


def vp(v, x, y):
    return v.mapFromScene(QPointF(x, y))


def drag(v, x1, y1, x2, y2, press_first_click=False):
    vpw = v.viewport()
    QTest.mousePress(vpw, Qt.LeftButton, Qt.NoModifier, vp(v, x1, y1))
    pump(0.03)
    for i in range(1, 7):
        app.sendEvent(vpw, QMouseEvent(QEvent.MouseMove, vp(v, x1 + (x2 - x1) * i / 6, y1 + (y2 - y1) * i / 6),
                                       Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
        pump(0.02)
    QTest.mouseRelease(vpw, Qt.LeftButton, Qt.NoModifier, vp(v, x2, y2))
    pump()


def tool(kind):
    b = [b for b in w.palette.group.buttons() if b.kind == kind][0]
    QTest.mouseClick(b, Qt.LeftButton)
    pump(0.05)


def place(v, kind, x, y, text=None):
    tool(kind)
    QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, vp(v, x, y))
    pump()
    if v.editor:
        ed = v.editor[0]
        if text is not None:
            ed.selectAll()
            (ed.insert(text) if isinstance(ed, QLineEdit) else ed.insertPlainText(text))
        QTest.keyClick(ed, Qt.Key_Return, Qt.NoModifier if isinstance(ed, QLineEdit) else Qt.ControlModifier)
        pump()
    sc = v.scene()
    return max(sc.nodes.values(), key=lambda n: list(sc.nodes).index(n.d["id"]))


def connect(v, kind, a, b):
    tool(kind)
    ca, cb = a.scene_rect().center(), b.scene_rect().center()
    drag(v, ca.x(), ca.y(), cb.x(), cb.y())
    if v.editor:
        QTest.keyClick(v.editor[0], Qt.Key_Escape)
        pump()
    sc = v.scene()
    return list(sc.edges.values())[-1] if sc.edges else None


# ── activity ──
sc, v = setup("activity")
ini = place(v, "initial", 300, 60)
act = place(v, "action", 300, 150, "Vérifier le stock")
dec = place(v, "decision", 300, 250)
a2 = place(v, "action", 150, 350, "Préparer le colis")
a3 = place(v, "action", 450, 350, "Prévenir le client")
fin = place(v, "final", 300, 470)
for x, y in ((ini, act), (act, dec), (dec, a2), (dec, a3), (a2, fin), (a3, fin)):
    connect(v, "flow", x, y)
check("activity flows", sum(1 for e in sc.edges.values() if e.kind == "flow") == 6)
probs = checks.problems(sc)
check("missing guards detected", sum(1 for p in probs if "garde" in p[1]) == 2)
e = [e for e in sc.edges.values() if e.src is dec and e.dst is a2][0]
sc.clearSelection()
sc.request_label_edit(e, "name")
pump()
ed = v.editor[0]
ed.insert("[oui]")
QTest.keyClick(ed, Qt.Key_Return)
pump()
check("guard written via label edit", e.d["name"] == "[oui]" and e.labels["name"].text() == "[oui]")
bad = connect(v, "flow", fin, act)
check("flow out of final refused", not any(x.src is fin for x in sc.edges.values()))

sc.set_tool("select")
pump()
# bend an edge: select then drag its middle
e2 = [e for e in sc.edges.values() if e.src is act and e.dst is dec][0]
mid = e2.midpoint()
sc.clearSelection()
e2.setSelected(True)
pump()
drag(v, mid.x(), mid.y(), mid.x() + 80, mid.y())
check("edge bent (waypoint added)", len(e2.d.get("points", [])) == 1)
# undo removes the bend
sc.undo()
pump()
e2 = [e for e in sc.edges.values() if e.d["src"] == act.d["id"] and e.d["dst"] == dec.d["id"]][0]
check("undo bend", not e2.d.get("points"))

# resize an action via its right handle
act = sc.nodes[act.d["id"]]
sc.clearSelection()
act.setSelected(True)
pump()
r = act.scene_rect()
w0 = act.w
drag(v, r.right(), r.center().y(), r.right() + 60, r.center().y())
check("resize via handle", act.w >= w0 + 50)

# fork orientation through model + layout
fk = place(v, "fork", 700, 200)
check("fork horizontal", fk.d["orient"] == "h" and fk.h == 8)

# ── state: self loop + label drag ──
sc, v = setup("state")
s1 = place(v, "state", 300, 200, "Allumée")
tool("transition")
c = s1.scene_rect().center()
drag(v, c.x() - 30, c.y(), c.x() + 30, c.y() + 5)
loops = [e for e in sc.edges.values() if e.src is e.dst]
check("self transition created", len(loops) == 1 and len(loops[0].points) == 5)
if v.editor:
    v.editor[0].insert("appuyer / clignoter")
    QTest.keyClick(v.editor[0], Qt.Key_Return)
    pump()
lbl = loops[0].labels["name"]
p0 = lbl.scenePos()
br = lbl.sceneBoundingRect()
drag(v, br.center().x(), br.center().y(), br.center().x() + 40, br.center().y() - 20)
check("label dragged and offset stored", loops[0].d["labels"].get("name") is not None and
      abs(lbl.scenePos().x() - p0.x() - 40) < 3)

# ── class: change relation kind, reverse ──
sc, v = setup("class")
a = place(v, "class", 200, 150, "Voiture")
b = place(v, "class", 200, 400, "Vehicule")
ed = connect(v, "association", a, b)
w.props.change_edge_kind(ed, "generalization")
pump()
ge = list(sc.edges.values())[0]
check("kind changed to generalization", ge.kind == "generalization" and ge.d["route"] == "ortho")
ge.reverse()
sc.commit()
check("reverse swaps ends", ge.d["src"] == b.d["id"])
# interface realization check
i = place(v, "interface", 600, 150, "Roulant")
re_ = connect(v, "realization", a, i)
check("realization to interface ok", re_ is not None and re_.kind == "realization" and
      not any("«interface»" in p[1] for p in checks.problems(sc)))
# navigability through properties
assoc = connect(v, "association", a, i)
assoc.d["nav"] = "dst"
assoc.update_path()
check("nav head", assoc.heads()[1] == "open")
w.grab().save(os.path.join(tempfile.gettempdir(), "s_class2.png"))
w.modified = False
print(f"\n{sum(res)}/{len(res)} passed")
sys.exit(0 if all(res) else 1)
