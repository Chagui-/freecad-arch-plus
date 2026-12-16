# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Walk Through in a real 3D view: arming and cancelling the placement pick,
# starting from a Snapper click, real Qt wheel and right-drag input reaching
# the walk through the scene graph, following the ground up a step, the
# panel's person height, and every way out (Esc, the toolbar toggle,
# Transform, closing the document) restoring the view.

import math

import FreeCAD
import FreeCADGui
from PySide import QtCore, QtGui

from archplus.freecad_tests import _harness as h
from archplus.tools.walk import gui as walk_gui
from archplus.tools.walk import kinematics as kin


class _Capture:
    """Keeps the last WalkTaskPanel built, without changing it."""

    def __init__(self):
        self.panel = None
        self._init = walk_gui.WalkTaskPanel.__init__
        capture = self

        def init(panel, *args, **kwargs):
            capture.panel = panel
            capture._init(panel, *args, **kwargs)

        walk_gui.WalkTaskPanel.__init__ = init

    def restore(self):
        walk_gui.WalkTaskPanel.__init__ = self._init


def _view():
    return FreeCADGui.ActiveDocument.ActiveView


def _gl_widget(view):
    """The widget that receives the 3D view's mouse and wheel input."""
    area = FreeCADGui.getMainWindow().findChild(QtGui.QMdiArea)
    window = area.activeSubWindow() if area is not None else None
    if window is None:
        return None
    best = None
    for w in window.findChildren(QtGui.QWidget):
        name = w.metaObject().className()
        if "GL" in name or "OpenGL" in name or "Quarter" in name:
            best = w
    return best


def _send_mouse(widget, kind, x, y, button, buttons):
    pos = QtCore.QPointF(x, y)
    glob = QtCore.QPointF(widget.mapToGlobal(pos.toPoint()))
    ev = QtGui.QMouseEvent(kind, pos, glob, button, buttons,
                           QtCore.Qt.NoModifier)
    QtGui.QApplication.sendEvent(widget, ev)


def _right_drag(widget, dx):
    x0, y0 = widget.width() / 2.0, widget.height() / 2.0
    right = QtCore.Qt.RightButton
    _send_mouse(widget, QtCore.QEvent.MouseMove, x0, y0,
                QtCore.Qt.NoButton, QtCore.Qt.NoButton)
    _send_mouse(widget, QtCore.QEvent.MouseButtonPress, x0, y0, right, right)
    for i in range(1, 6):
        _send_mouse(widget, QtCore.QEvent.MouseMove, x0 + dx * i / 5.0, y0,
                    QtCore.Qt.NoButton, right)
        h.process_events(40)
    _send_mouse(widget, QtCore.QEvent.MouseButtonRelease, x0 + dx, y0, right,
                QtCore.Qt.NoButton)


def _drive_pick(pos):
    """One mouse move + left click through the Snapper's own handlers, as
    verify_openings does it."""
    import pivy.coin as coin

    class _Event:
        def getPosition(self):
            return pos

        def wasCtrlDown(self):
            return False

        def wasShiftDown(self):
            return False

        def getButton(self):
            return 1

        def getState(self):
            return coin.SoMouseButtonEvent.DOWN

    class _Cb:
        def getEvent(self):
            return _Event()

        def setHandled(self):
            # FreeCAD 26.3's Snapper marks the click handled.
            pass

    FreeCADGui.Snapper.callbackMove(_Cb())
    FreeCADGui.Snapper.callbackClick(_Cb())
    h.process_events(500)


def _redirected(view):
    try:
        return bool(view.getViewer().isRedirectedToSceneGraph())
    except Exception:
        return None


def _stopped_cleanly(view, label):
    h.check("%s ends the walk and restores the view" % label,
            walk_gui._MODE is None
            and view.getCameraType() == "Orthographic"
            and _redirected(view) is False
            and not FreeCADGui.Control.activeDialog(),
            detail="mode=%r camera=%r redirected=%r dialog=%r"
            % (walk_gui._MODE, view.getCameraType(), _redirected(view),
               FreeCADGui.Control.activeDialog()))


def _start_at(view, point):
    walk_gui._start_walk(view, point, None)
    h.process_events(400)


def _pick_arm_and_cancel(view):
    FreeCADGui.runCommand("ArchPlus_WalkThrough", 0)
    h.process_events(200)
    human = walk_gui._HUMAN
    h.check("WK1 the command arms the placement pick and shows the figure",
            walk_gui._PICK and human is not None and human._attached
            and FreeCADGui.Snapper.callbackClick is not None,
            detail="pick=%r human=%r" % (walk_gui._PICK, human))
    FreeCADGui.runCommand("ArchPlus_WalkThrough", 0)
    h.process_events(200)
    h.check("WK2 running it again cancels the pick and hides the figure",
            not walk_gui._PICK and not human._attached
            and walk_gui._MODE is None,
            detail="pick=%r attached=%r" % (walk_gui._PICK, human._attached))


def _pick_starts_walk(view, cap):
    FreeCADGui.runCommand("ArchPlus_WalkThrough", 0)
    h.process_events(200)
    target = FreeCAD.Vector(0, 0, 0)
    px = view.getPointOnScreen(target)
    _drive_pick((int(px[0]), int(px[1])))
    mode = walk_gui._MODE
    pos = mode.controller.position if mode else None
    h.check("WK3 a click on the floor starts the walk at eye height",
            mode is not None and abs(pos[2] - walk_gui._SETTINGS["eye_height"])
            < 1.0 and math.hypot(pos[0], pos[1]) < 300.0,
            detail="mode=%r pos=%r" % (mode, pos))
    h.check("WK3 the walk shows its panel and a perspective camera",
            cap.panel is not None and FreeCADGui.Control.activeDialog()
            and view.getCameraType() == "Perspective"
            and _redirected(view) is True,
            detail="panel=%r dialog=%r camera=%r redirected=%r"
            % (cap.panel, FreeCADGui.Control.activeDialog(),
               view.getCameraType(), _redirected(view)))


def _real_input(view):
    mode = walk_gui._MODE
    widget = _gl_widget(view)
    if mode is None or widget is None:
        h.check("WK4 the 3D view widget is reachable", False,
                detail="mode=%r widget=%r" % (mode, widget))
        return
    # A wheel cannot be synthesized here: a QWheelEvent sent to the view
    # never reaches Coin (on 1.1 as on 26.3), and pivy wraps no
    # SoMouseWheelEvent to inject. So the wheel goes in as the event dict
    # FreeCAD's "SoEvent" callback hands the walk; a real notch stays a
    # manual check.
    x0, y0, _z = mode.controller.position
    mode._on_event({"Type": "SoMouseWheelEvent", "Delta": 120})
    h.process_events(300)
    x1, y1, _z = mode.controller.position
    moved = math.hypot(x1 - x0, y1 - y0)
    h.check("WK4 a wheel event steps the walk one notch",
            abs(moved - kin.WHEEL_STEP) < 1.0,
            detail="moved=%.1f" % (moved,))

    yaw = mode.controller.yaw
    _right_drag(widget, 120)
    h.process_events(200)
    h.check("WK5 a real right-drag in the 3D view turns the walk",
            abs(mode.controller.yaw - yaw) > 0.05
            and not mode.controller.looking,
            detail="yaw %.3f -> %.3f looking=%r"
            % (yaw, mode.controller.yaw, mode.controller.looking))


def _ground_following(view):
    mode = walk_gui._MODE
    eye = walk_gui._SETTINGS["eye_height"]
    # Face +Y on the floor, short of the 300 mm platform that starts at y=600.
    mode.controller.position = (0.0, 0.0, eye)
    mode.controller.yaw = 0.0
    mode.controller.pitch = 0.0
    mode.controller.ground_level = None
    h.process_events(200)
    for _ in range(3):
        mode.controller.on_event({"Type": "SoMouseWheelEvent", "Delta": 120})
        h.process_events(150)
    x, y, z = mode.controller.position
    h.check("WK6 walking onto a step raises the eye by the step",
            abs(y - 3 * kin.WHEEL_STEP) < 1.0 and abs(z - (300.0 + eye)) < 1.0,
            detail="pos=(%.0f, %.0f, %.0f)" % (x, y, z))


def _set_height(widget, mm):
    """The person-height field is metres in a metric unit schema and a
    FreeCAD quantity field in an imperial one (see _height_widget)."""
    if isinstance(widget, QtGui.QDoubleSpinBox):
        widget.setValue(mm / 1000.0)
    else:
        from archplus.common import widgets
        widgets.set_mm(widget, mm)


def _panel_height(view, cap):
    mode = walk_gui._MODE
    panel = cap.panel
    z0 = mode.controller.position[2]
    eye0 = walk_gui._SETTINGS["eye_height"]
    _set_height(panel.height, eye0 + 150.0)
    h.process_events(200)
    z1 = mode.controller.position[2]
    h.check("WK7 the panel's person height lifts the eye live",
            abs((z1 - z0) - 150.0) < 1.0
            and abs(walk_gui._SETTINGS["eye_height"] - (eye0 + 150.0)) < 1e-6,
            detail="z %.0f -> %.0f setting=%r"
            % (z0, z1, walk_gui._SETTINGS["eye_height"]))
    _set_height(panel.height, eye0)
    h.process_events(100)


def _escape(view):
    mode = walk_gui._MODE
    mode._on_event({"Type": "SoKeyboardEvent", "Key": "ESCAPE",
                    "State": "DOWN"})
    h.process_events(300)
    _stopped_cleanly(view, "WK8 Esc")


def _toggle(view):
    _start_at(view, FreeCAD.Vector(0, 0, 0))
    started = walk_gui._MODE is not None
    FreeCADGui.runCommand("ArchPlus_WalkThrough", 0)
    h.process_events(300)
    h.check("WK9 the walk restarts from a point", started)
    _stopped_cleanly(view, "WK9 the toolbar toggle")


def _transform(view, box):
    _start_at(view, FreeCAD.Vector(0, 0, 0))
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(box)
    FreeCADGui.runCommand("Std_TransformManip", 0)
    h.process_events(400)
    dialog = FreeCADGui.Control.activeTaskDialog()
    content = ([w.metaObject().className() for w in dialog.getDialogContent()]
               if dialog else [])
    h.check("WK10 Transform while walking ends the walk and shows Transform",
            walk_gui._MODE is None
            and view.getCameraType() == "Orthographic"
            and _redirected(view) is False
            and "Gui::TaskTransform" in content,
            detail="mode=%r camera=%r redirected=%r content=%r"
            % (walk_gui._MODE, view.getCameraType(), _redirected(view),
               content))
    if FreeCADGui.Control.activeDialog():
        FreeCADGui.Control.activeTaskDialog().reject()
        h.process_events(100)
    if FreeCADGui.ActiveDocument.getInEdit() is not None:
        FreeCADGui.ActiveDocument.resetEdit()
    h.process_events(100)


def _close_document(view):
    doc = FreeCAD.ActiveDocument
    _start_at(view, FreeCAD.Vector(0, 0, 0))
    started = walk_gui._MODE is not None
    FreeCAD.closeDocument(doc.Name)
    h.process_events(500)
    h.check("WK11 closing the document while walking ends the walk",
            started and walk_gui._MODE is None,
            detail="started=%r mode=%r" % (started, walk_gui._MODE))


def run():
    doc = h.fresh_doc()
    floor = doc.addObject("Part::Box", "WalkFloor")
    floor.Length, floor.Width, floor.Height = 8000, 8000, 200
    floor.Placement.Base = FreeCAD.Vector(-4000, -4000, -200)
    step = doc.addObject("Part::Box", "WalkStep")
    step.Length, step.Width, step.Height = 4000, 2400, 300
    step.Placement.Base = FreeCAD.Vector(-2000, 600, 0)
    box = doc.addObject("Part::Box", "WalkBox")
    box.Placement.Base = FreeCAD.Vector(-3500, -3500, 0)
    doc.recompute()
    view = _view()
    view.setCameraType("Orthographic")
    view.viewIsometric()
    view.fitAll()
    h.process_events(300)
    # The pick runs on Draft's Snapper, which a workbench loads; run on its
    # own, this module may be the first to need it.
    if getattr(FreeCADGui, "Snapper", None) is None:
        FreeCADGui.activateWorkbench("DraftWorkbench")
        h.process_events(300)

    settings = dict(walk_gui._SETTINGS)
    cap = _Capture()
    try:
        h.run_part("WK1", _pick_arm_and_cancel, view)
        h.run_part("WK3", _pick_starts_walk, view, cap)
        if walk_gui._MODE is None:
            _start_at(view, FreeCAD.Vector(0, 0, 0))
        h.run_part("WK4", _real_input, view)
        h.run_part("WK6", _ground_following, view)
        h.run_part("WK7", _panel_height, view, cap)
        h.run_part("WK8", _escape, view)
        h.run_part("WK9", _toggle, view)
        h.run_part("WK10", _transform, view, box)
        h.run_part("WK11", _close_document, view)
    finally:
        cap.restore()
        if walk_gui._MODE is not None:
            walk_gui._MODE.stop()
        walk_gui._SETTINGS.update(settings)
