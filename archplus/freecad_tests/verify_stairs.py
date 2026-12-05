# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Stairs: the create/edit task panel end to end - the toolbar command, the
# live preview, OK and Cancel in both modes, undo, a turn flight, and
# Transform opened over an edit with a value still waiting on the debounce.

import FreeCAD
import FreeCADGui

from archplus.common import widgets
from archplus.freecad_tests import _harness as h
from archplus.tools.stairs import gui as stairs_gui

# Long enough for the live-rebuild debounce to fire and the recompute to run.
_DEBOUNCE_WAIT = widgets.LIVE_REBUILD_DEBOUNCE_MS + 600


class _Capture:
    """Keeps the last StairsPlusTaskPanel built, without changing it."""

    def __init__(self):
        self.panel = None
        self._init = stairs_gui.StairsPlusTaskPanel.__init__
        capture = self

        def init(panel, *args, **kwargs):
            capture.panel = panel
            capture._init(panel, *args, **kwargs)

        stairs_gui.StairsPlusTaskPanel.__init__ = init

    def restore(self):
        stairs_gui.StairsPlusTaskPanel.__init__ = self._init


def _stairs(doc):
    return [o for o in doc.Objects
            if type(getattr(o, "Proxy", None)).__name__ == "_StairsPlus"]


def _valid(obj):
    shape = getattr(obj, "Shape", None)
    return (shape is not None and not shape.isNull() and shape.isValid()
            and shape.Volume > 0)


def _content():
    dialog = FreeCADGui.Control.activeTaskDialog()
    if dialog is None:
        return []
    return [w.metaObject().className() for w in dialog.getDialogContent()]


def _close_any():
    if FreeCADGui.Control.activeDialog():
        FreeCADGui.Control.activeTaskDialog().reject()
        h.process_events(100)
    if FreeCADGui.ActiveDocument.getInEdit() is not None:
        FreeCADGui.ActiveDocument.resetEdit()
    FreeCADGui.Control.closeDialog()
    h.process_events(100)


def _create_and_accept(doc, cap):
    before = len(_stairs(doc))
    FreeCADGui.runCommand("ArchPlus_Stairs", 0)
    h.process_events(300)
    panel = cap.panel
    made = _stairs(doc)
    h.check("ST1 the Stairs command opens its panel with a live preview",
            FreeCADGui.Control.activeDialog() and len(made) == before + 1
            and _valid(made[-1]),
            detail="dialog=%r stairs=%d" % (FreeCADGui.Control.activeDialog(),
                                            len(made)))
    obj = made[-1]

    panel.steps.setValue(15)
    widgets.set_mm(panel.height, 2800)
    h.process_events(_DEBOUNCE_WAIT)
    h.check("ST2 editing the panel rebuilds the preview live",
            obj.NumberOfSteps == 15
            and abs(obj.Height.Value - 2800) < 1e-6 and _valid(obj),
            detail="steps=%r height=%r" % (obj.NumberOfSteps, obj.Height))

    FreeCADGui.Control.activeTaskDialog().accept()
    h.process_events(300)
    h.check("ST3 OK keeps the stairs and closes the panel",
            not FreeCADGui.Control.activeDialog()
            and doc.getObject(obj.Name) is not None and _valid(obj)
            and obj.NumberOfSteps == 15,
            detail="dialog=%r" % (FreeCADGui.Control.activeDialog(),))
    h.check("ST3 creating the stairs is one undo step",
            doc.UndoNames[:1] == ["Create Stairs"],
            detail="undo=%r" % (doc.UndoNames[:3],))

    name = obj.Name
    doc.undo()
    gone = doc.getObject(name) is None
    doc.redo()
    h.check("ST4 undo removes the stairs and redo brings them back",
            gone and doc.getObject(name) is not None,
            detail="gone=%r back=%r" % (gone, doc.getObject(name)))
    return doc.getObject(name)


def _create_and_cancel(doc, cap):
    before = len(_stairs(doc))
    FreeCADGui.runCommand("ArchPlus_Stairs", 0)
    h.process_events(300)
    grew = len(_stairs(doc)) == before + 1
    FreeCADGui.Control.activeTaskDialog().reject()
    h.process_events(300)
    h.check("ST5 Cancel on a new stairs removes the preview",
            grew and len(_stairs(doc)) == before
            and not FreeCADGui.Control.activeDialog(),
            detail="grew=%r now=%d before=%d"
            % (grew, len(_stairs(doc)), before))


def _edit_cancel_and_accept(doc, cap, obj):
    width = obj.Width.Value
    obj.ViewObject.Proxy.doubleClicked(obj.ViewObject)
    h.process_events(300)
    panel = cap.panel
    h.check("ST6 double-clicking the stairs opens the edit panel",
            panel is not None and panel.editing and panel.obj is obj
            and FreeCADGui.Control.activeDialog(),
            detail="panel=%r" % (panel,))
    widgets.set_mm(panel.width, width + 200)
    h.process_events(_DEBOUNCE_WAIT)
    live = abs(obj.Width.Value - (width + 200)) < 1e-6
    FreeCADGui.Control.activeTaskDialog().reject()
    h.process_events(300)
    h.check("ST7 Cancel on an edit rolls the live change back",
            live and abs(obj.Width.Value - width) < 1e-6 and _valid(obj),
            detail="live=%r width=%r" % (live, obj.Width))

    obj.ViewObject.Proxy.doubleClicked(obj.ViewObject)
    h.process_events(300)
    panel = cap.panel
    widgets.set_mm(panel.width, width + 300)
    turn = panel._turnFlights[0] if panel._turnFlights else None
    if turn:
        panel.flight.setCurrentText(turn)
    h.process_events(_DEBOUNCE_WAIT)
    FreeCADGui.Control.activeTaskDialog().accept()
    h.process_events(300)
    h.check("ST8 OK on an edit keeps it as one undo step",
            abs(obj.Width.Value - (width + 300)) < 1e-6
            and doc.UndoNames[:1] == ["Edit Stairs"],
            detail="width=%r undo=%r" % (obj.Width, doc.UndoNames[:3]))
    h.check("ST9 a turn flight builds a valid solid",
            turn is not None and obj.Flight == turn and _valid(obj),
            detail="flight=%r valid=%r" % (obj.Flight, _valid(obj)))


def _transform_over_pending_edit(doc, cap, obj, box):
    """The value is typed and Transform opened before the debounce fires:
    the switch must still commit it (on 26.3 through the panel's snapshot,
    since FreeCAD drops the panel without asking it)."""
    width = obj.Width.Value
    obj.ViewObject.Proxy.doubleClicked(obj.ViewObject)
    h.process_events(300)
    panel = cap.panel
    widgets.set_mm(panel.width, width + 100)
    h.process_events(50)  # the change is in; the debounce has not fired
    pending = panel._timer.isActive()
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(box)
    FreeCADGui.runCommand("Std_TransformManip", 0)
    h.process_events(300)
    h.check("ST10 Transform over a stairs edit commits the pending value",
            pending and abs(obj.Width.Value - (width + 100)) < 1e-6
            and doc.UndoNames[:1] == ["Edit Stairs"]
            and "Gui::TaskTransform" in _content(),
            detail="pending=%r width=%r undo=%r content=%r"
            % (pending, obj.Width, doc.UndoNames[:2], _content()))
    _close_any()


def run():
    doc = h.fresh_doc()
    box = doc.addObject("Part::Box", "StairsBox")
    box.Placement.Base = FreeCAD.Vector(-3000, 0, 0)
    doc.recompute()
    cap = _Capture()
    try:
        obj = _create_and_accept(doc, cap)
        h.run_part("ST5", _create_and_cancel, doc, cap)
        if obj is not None:
            h.run_part("ST6", _edit_cancel_and_accept, doc, cap, obj)
            h.run_part("ST10", _transform_over_pending_edit, doc, cap, obj,
                       box)
    finally:
        cap.restore()
        _close_any()
