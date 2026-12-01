"""GUI test driven like a user (offscreen Qt). Run: python tests/test_gui_flows.py"""
"""Drive Studio UML like a user (offscreen) and check the main flows."""
import json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt5.QtCore import Qt, QPoint, QPointF, QTimer
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMessageBox, QFileDialog, QLineEdit, QPlainTextEdit, QDialog
from studio_uml import main as MM
from studio_uml.theme import STYLESHEET

HOME = Path(tempfile.mkdtemp(prefix="studio-uml-test-"))
app = QApplication(sys.argv)
MM.load_fonts()
app.setStyle("Fusion")
app.setStyleSheet(STYLESHEET)
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Discard if len(a) > 3 else QMessageBox.Yes)
QMessageBox.information = staticmethod(lambda *a, **k: print("INFO:", a[2]))
QMessageBox.warning = staticmethod(lambda *a, **k: print("WARN:", a[2]))
res = []


def check(name, ok):
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + name)


def pump(t=0.15):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


w = MM.MainWindow()
w.resize(1600, 960)
w.show()
w.show_start()
pump(0.3)
w.grab().save(str(HOME / "s_start.png"))

# new class diagram (bypass dialog)
w.new_diagram("class")
pump()
sc, view = w.scene(), w.view()
check("diagram created", sc is not None and sc.meta["type"] == "class")


def vp(x, y):
    return view.mapFromScene(QPointF(x, y))


def click_tool(kind):
    b = [b for b in w.palette.group.buttons() if b.kind == kind][0]
    QTest.mouseClick(b, Qt.LeftButton)
    pump(0.05)


def click_canvas(x, y, button=Qt.LeftButton):
    QTest.mouseClick(view.viewport(), button, Qt.NoModifier, vp(x, y))
    pump(0.1)


def drag_canvas(x1, y1, x2, y2):
    vpw = view.viewport()
    QTest.mousePress(vpw, Qt.LeftButton, Qt.NoModifier, vp(x1, y1))
    pump(0.03)
    for i in range(1, 6):
        x = x1 + (x2 - x1) * i / 5
        y = y1 + (y2 - y1) * i / 5
        from PyQt5.QtGui import QMouseEvent
        from PyQt5.QtCore import QEvent
        ev = QMouseEvent(QEvent.MouseMove, vp(x, y), Qt.NoButton, Qt.LeftButton, Qt.NoModifier)
        app.sendEvent(vpw, ev)
        pump(0.02)
    QTest.mouseRelease(vpw, Qt.LeftButton, Qt.NoModifier, vp(x2, y2))
    pump(0.1)


def type_in_editor(text):
    ed = view.editor[0] if view.editor else None
    if ed is None:
        return False
    if isinstance(ed, QLineEdit):
        ed.selectAll()
        QTest.keyClicks(ed, text)
        QTest.keyClick(ed, Qt.Key_Return)
    else:
        ed.selectAll()
        QTest.keyClicks(ed, text)
        QTest.keyClick(ed, Qt.Key_Return, Qt.ControlModifier)
    pump(0.1)
    return True


# place a class -> inline name editor opens
click_tool("class")
click_canvas(300, 200)
check("class placed", len(sc.nodes) == 1)
check("inline editor opened on creation", view.editor is not None)
type_in_editor("Bibliotheque")
lib = list(sc.nodes.values())[0]
check("class renamed inline", lib.d["name"] == "Bibliotheque")

# second class via drag & drop simulation (direct create_node path used by drop)
click_tool("class")
click_canvas(700, 200)
type_in_editor("Livre")
livre = [n for n in sc.nodes.values() if n.d.get("name") == "Livre"][0]

# double-click attribute row to edit it
r = livre.scene_rect()
_, head_h, sections, lh, _, _ = livre._geometry()
y_attr = r.top() + sections[0][1] + 6 + lh / 2
QTest.mouseDClick(view.viewport(), Qt.LeftButton, Qt.NoModifier, vp(r.center().x(), y_attr))
pump()
check("member editor opened", view.editor is not None)
type_in_editor("- titre : String")
check("attribute edited", livre.d["attrs"][0]["text"] == "titre : String" and livre.d["attrs"][0]["vis"] == "-")

# composition from Bibliotheque (whole) to Livre (part)
click_tool("composition")
drag_canvas(lib.scene_rect().center().x(), lib.scene_rect().center().y(),
            livre.scene_rect().center().x(), livre.scene_rect().center().y())
edges = list(sc.edges.values())
check("composition created", len(edges) == 1 and edges[0].kind == "composition")
check("tool back to select", sc.tool[0] == "select")
e = edges[0]

# properties panel edits multiplicity
pump(0.3)
combos = [c for c in w.props.widget().findChildren(__import__("PyQt5.QtWidgets", fromlist=["QComboBox"]).QComboBox)
          if c.isEditable()]
check("properties shows multiplicity combos", len(combos) >= 2)
if len(combos) >= 2:
    combos[0].setEditText("1")
    combos[0].lineEdit().textEdited.emit("1")
    combos[0].lineEdit().editingFinished.emit()
    combos[1].setEditText("0..*")
    combos[1].lineEdit().textEdited.emit("0..*")
    combos[1].lineEdit().editingFinished.emit()
pump()
check("multiplicities set", e.d.get("src_mult") == "1" and e.d.get("dst_mult") == "0..*")
check("mult label visible", e.labels["dst_mult"].isVisible() and e.labels["dst_mult"].text() == "0..*")

# invalid connection: generalization from class to nothing / association to note
click_tool("note")
click_canvas(500, 450)
type_in_editor("Une note")
note = [n for n in sc.nodes.values() if n.d["kind"] == "note"][0]
msgs = []
sc.message.connect(msgs.append)
click_tool("association")
drag_canvas(lib.scene_rect().center().x(), lib.scene_rect().center().y(),
            note.scene_rect().center().x(), note.scene_rect().center().y())
check("invalid connection refused with message", len(sc.edges) == 1 and msgs and "classes" in msgs[-1])
sc.set_tool("select")

# undo / redo
n_before = len(sc.nodes)
sc.undo()
pump()
sc.undo()
pump()
check("undo removed note", len(sc.nodes) == n_before - 1)
sc.redo()
sc.redo()
pump()
check("redo restored note", len(sc.nodes) == n_before)

# move a node by dragging -> commits
lib = [n for n in sc.nodes.values() if n.d.get("name") == "Bibliotheque"][0]
x0 = lib.pos().x()
st = len(sc.undo_stack)
c = lib.scene_rect()
drag_canvas(c.left() + 20, c.top() + 8, c.left() + 20 - 100, c.top() + 8 + 40)
check("drag moved node", abs(lib.pos().x() - (x0 - 100)) < 1)
check("move committed", len(sc.undo_stack) == st + 1)

# copy paste
sc.clearSelection()
lib.setSelected(True)
QTest.keyClick(view, Qt.Key_C, Qt.ControlModifier)  # handled by action
w.a_copy.trigger()
w.a_paste.trigger()
pump()
check("paste duplicated class", sum(1 for n in sc.nodes.values() if n.d.get("name") == "Bibliotheque") == 2)
sc.delete_selection()
pump()
check("delete selection", sum(1 for n in sc.nodes.values() if n.d.get("name") == "Bibliotheque") == 1)

# verify
from studio_uml import checks
probs = checks.problems(sc)
print("problems:", [p[1] for p in probs])
check("verify runs", isinstance(probs, list))

# usecase diagram + checks
w.new_diagram("usecase")
pump()
sc2, view = w.scene(), w.view()
click_tool("system")
click_canvas(500, 300)
type_in_editor("Banque")
click_tool("actor")
click_canvas(500, 300)   # inside system -> should be flagged
type_in_editor("Client")
click_tool("usecase")
click_canvas(420, 260)
type_in_editor("Virer de l'argent")
probs = checks.problems(sc2)
check("actor inside system flagged", any("frontière" in p[1] for p in probs))
w.grab().save(str(HOME / "s_usecase.png"))

# sequence: message creation with y
w.new_diagram("sequence")
pump()
sc3, view = w.scene(), w.view()
click_tool("lifeline")
click_canvas(200, 80)
type_in_editor("client : Client")
click_tool("lifeline")
click_canvas(480, 80)
type_in_editor(": Banque")
lls = [n for n in sc3.nodes.values() if n.d["kind"] == "lifeline"]
check("lifelines aligned on same y", len(lls) == 2 and lls[0].pos().y() == lls[1].pos().y())
check("lifeline parsed", lls[1].d["classname"] == "Banque")
click_tool("msg_sync")
drag_canvas(lls[0].center_x(), 220, lls[1].center_x(), 220)
type_in_editor("virer(montant)")
msgs3 = [e for e in sc3.edges.values()]
check("message created at y", len(msgs3) == 1 and msgs3[0].d["y"] == 220 and msgs3[0].d["name"] == "virer(montant)")
click_tool("activation")
click_canvas(lls[1].center_x() + 20, 260)
act = [n for n in sc3.nodes.values() if n.d["kind"] == "activation"][0]
check("activation snapped to lifeline", abs(act.pos().x() + act.w / 2 - lls[1].center_x()) < 0.5)
w.grab().save(str(HOME / "s_sequence.png"))

# save / reopen
p = HOME / "test.huml"
w.path = str(p)
check("save", w.save() and p.exists())
data = json.loads(p.read_text())
check("project has 3 diagrams", len(data["diagrams"]) == 3)
w.open_project(str(p), ask=False)
pump()
check("reopen", w.tabs.count() == 3)

# exports
w.tabs.setCurrentIndex(0)
pump()
sc = w.scene()
for fmt in ("png", "svg", "pdf"):
    out = HOME / f"exp.{fmt}"
    if fmt == "svg" and not MM.HAS_SVG:
        print("skip svg (QtSvg missing)")
        continue
    w._export_file(sc, str(out), fmt, 2, False, "nb")
    check(f"export {fmt}", out.exists() and out.stat().st_size > 500)
w.copy_image()
check("clipboard image", not QApplication.clipboard().image().isNull())

# examples open
w.open_example("classes")
pump(0.3)
check("example opened", w.tabs.count() == 3)
w.grab().save(str(HOME / "s_example.png"))
w.tabs.setCurrentIndex(0)
pump(0.2)
sc = w.scene()
pk = [n for n in sc.nodes.values() if n.d.get("name") == "Pokemon"][0]
sc.clearSelection()
pk.setSelected(True)
pump(0.3)
w.grab().save(str(HOME / "s_props.png"))
w.modified = False
print(f"\n{sum(res)}/{len(res)} passed")
sys.exit(0 if all(res) else 1)
