# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Switching task panels in one step, in a real FreeCAD GUI: opening Transform
# or an ArchPlus edit panel accepts whatever panel is open (as if OK were
# pressed) and opens the new one. Native objects (a sketch) already switch
# out of Transform on their own; S4 pins that it still does.

import FreeCAD
import FreeCADGui

from archplus.common import transform_switch
from archplus.freecad_tests import _harness as h
from archplus.freecad_tests.verify_doors import _door
from archplus.tools.doors import gui as doors_gui
from archplus.tools.stairs import gui as stairs_gui
from archplus.tools.walls import gui as walls_gui
from archplus.tools.walls import object as walls_object
from archplus.tools.windows import gui as windows_gui
from archplus.tools.windows import object as windows_object


class _Spy:
    """Counts a panel class's constructions and accepts, wrapping the real
    methods so the panels still behave exactly as they do for a user."""

    def __init__(self, cls):
        self.cls, self.made, self.accepted = cls, 0, 0
        self.last = None
        self._init, self._accept = cls.__init__, cls.accept
        spy = self

        def init(panel, *args, **kwargs):
            spy.made += 1
            spy.last = panel
            spy._init(panel, *args, **kwargs)

        def accept(panel, *args, **kwargs):
            spy.accepted += 1
            return spy._accept(panel, *args, **kwargs)

        cls.__init__, cls.accept = init, accept

    def restore(self):
        self.cls.__init__, self.cls.accept = self._init, self._accept


class _StubbornPanel:
    """A panel whose accept leaves it open, like one rejecting a value."""

    def __init__(self):
        from PySide import QtGui
        self.form = QtGui.QWidget()
        self.accepts = 0

    def accept(self):
        self.accepts += 1
        return False

    def reject(self):
        FreeCADGui.Control.closeDialog()
        return True


class _EditCounter:
    """Counts objects entering edit, to catch a switch that loops."""

    def __init__(self):
        self.count = 0

    def reset(self):
        self.count = 0

    def slotInEdit(self, vobj):
        self.count += 1


def _content():
    dialog = FreeCADGui.Control.activeTaskDialog()
    if dialog is None:
        return []
    return [w.metaObject().className() for w in dialog.getDialogContent()]


def _in_edit():
    vp = FreeCADGui.ActiveDocument.getInEdit()
    return getattr(vp, "Object", None)


def _transform(obj):
    h.mark("transform " + obj.Name)
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(obj)
    FreeCADGui.runCommand("Std_TransformManip", 0)
    h.process_events(300)
    h.mark("transform done; content %r" % _content())


def _double_click(obj):
    h.mark("double-click " + obj.Name)
    obj.ViewObject.Proxy.doubleClicked(obj.ViewObject)
    h.process_events(300)


def _clear():
    """Close whatever the previous scenario left open."""
    for _ in range(3):
        if not FreeCADGui.Control.activeDialog():
            break
        FreeCADGui.Control.activeTaskDialog().reject()
        h.process_events(100)
    if FreeCADGui.ActiveDocument.getInEdit() is not None:
        FreeCADGui.ActiveDocument.resetEdit()
    FreeCADGui.Control.closeDialog()
    h.process_events(100)


def run():
    transform_switch.install()
    doc = h.fresh_doc()
    box = doc.addObject("Part::Box", "Box")
    sketch = doc.addObject("Sketcher::SketchObject", "Sketch")
    door, _parts = _door(name="SwitchDoor")
    wsk, wparts = windows_gui._makeWindowGeometry(dict(
        shape="Rectangular", operation="Fixed", width=1000, height=1000,
        frameWidth=50, sashThk=45, frameDepth=100, swingSide="Left",
        swingDir="Inward", panelPos="Front"))
    doc.recompute()
    window = windows_object.makeWindow(wsk, 1000.0, 1000.0, wparts,
                                       name="SwitchWindow")
    stairs = stairs_gui.makeStairsPlus()
    import Part
    wall_sketch = doc.addObject("Sketcher::SketchObject", "WallSketch")
    wall_sketch.addGeometry(Part.LineSegment(FreeCAD.Vector(0, 3000, 0),
                                             FreeCAD.Vector(4000, 3000, 0)),
                            False)
    doc.recompute()
    wall = walls_object.makeWall(doc, sketch=wall_sketch)
    doc.recompute()
    segment = wall.Group[0]
    h.process_events(300)

    h.mark("objects built")
    doors = _Spy(doors_gui.DoorsPlusTaskPanel)
    windows = _Spy(windows_gui.WindowsPlusTaskPanel)
    stairs_spy = _Spy(stairs_gui.StairsPlusTaskPanel)
    wall_panels = _Spy(walls_gui.WallPlusTaskPanel)
    segment_panels = _Spy(walls_gui.WallSegmentTaskPanel)
    edits = _EditCounter()
    FreeCADGui.addDocumentObserver(edits)
    try:
        h.mark("S1")
        # S1 - Transform -> door: the move is kept, the door panel opens.
        _transform(box)
        box.Placement.Base = FreeCAD.Vector(250, 0, 0)
        _double_click(door)
        h.check("S1 double-clicking a door over Transform opens the door "
                "panel and keeps the move",
                doors.made == 1 and FreeCADGui.Control.activeDialog()
                and abs(box.Placement.Base.x - 250) < 1e-6
                and _in_edit() is not box,
                detail="made=%d content=%r x=%r in_edit=%r"
                % (doors.made, _content(), box.Placement.Base.x, _in_edit()))

        h.mark("S2")
        # S2 - door panel -> Transform: the door panel is accepted.
        _transform(box)
        h.check("S2 opening Transform over the door panel accepts it and "
                "shows Transform",
                doors.accepted == 1
                and _content() == [transform_switch.TRANSFORM_CONTENT]
                and _in_edit() is box,
                detail="accepted=%d content=%r in_edit=%r"
                % (doors.accepted, _content(), _in_edit()))
        _clear()

        h.mark("S3")
        # S3 - sketch edit -> Transform. During sketch edit nothing outside
        # the sketch can be selected, so Transform applies to the sketch
        # itself: the sketcher closes and Transform opens on it. FreeCAD does
        # this switch on its own; the check pins that it still does.
        FreeCADGui.ActiveDocument.setEdit(sketch, 0)
        h.process_events(300)
        _transform(box)
        h.check("S3 opening Transform over the sketcher closes the sketcher "
                "and shows Transform",
                _content() == [transform_switch.TRANSFORM_CONTENT]
                and FreeCADGui.ActiveDocument.EditMode
                == transform_switch.TRANSFORM_EDIT_MODE,
                detail="content=%r mode=%r"
                % (_content(), FreeCADGui.ActiveDocument.EditMode))
        _clear()

        h.mark("S4")
        # S4 - Transform -> sketch (FreeCAD's own switch, unchanged).
        _transform(box)
        box.Placement.Base = FreeCAD.Vector(500, 0, 0)
        sketch.ViewObject.doubleClicked()
        h.process_events(300)
        h.check("S4 double-clicking a sketch over Transform opens the "
                "sketcher and keeps the move",
                _in_edit() is sketch
                and abs(box.Placement.Base.x - 500) < 1e-6,
                detail="in_edit=%r x=%r" % (_in_edit(), box.Placement.Base.x))
        _clear()

        h.mark("S5")
        # S5 - a panel that will not close blocks both directions.
        made_before = doors.made
        stubborn = _StubbornPanel()
        FreeCADGui.Control.showDialog(stubborn)
        h.process_events(100)
        _double_click(door)
        blocked_door = (doors.made == made_before and stubborn.accepts == 1
                        and FreeCADGui.Control.activeDialog())
        if int(FreeCAD.Version()[0]) >= 26:
            # FreeCAD 26.3 opens Transform by closing whatever panel is up,
            # never asking it: a panel can no longer hold Transform off.
            h.check("S5 a panel that stays open blocks the door panel",
                    blocked_door,
                    detail="made=%d accepts=%d content=%r"
                    % (doors.made - made_before, stubborn.accepts,
                       _content()))
        else:
            _transform(box)
            h.check("S5 a panel that stays open blocks the door panel and "
                    "Transform, and keeps its own state",
                    blocked_door and stubborn.accepts == 2
                    and transform_switch.TRANSFORM_CONTENT not in _content()
                    and FreeCADGui.Control.activeDialog(),
                    detail="made=%d accepts=%d content=%r"
                    % (doors.made - made_before, stubborn.accepts,
                       _content()))
        _clear()

        h.mark("S6")
        # S6 - double-clicking the same door twice leaves one door panel.
        made_before, accepted_before = doors.made, doors.accepted
        _double_click(door)
        _double_click(door)
        h.check("S6 double-clicking the open door again reopens one panel",
                doors.made - made_before == 2
                and doors.accepted - accepted_before == 1
                and FreeCADGui.Control.activeDialog(),
                detail="made=%d accepted=%d"
                % (doors.made - made_before,
                   doors.accepted - accepted_before))
        _clear()

        h.mark("W1")
        # W1 - Transform -> window.
        _transform(box)
        _double_click(window)
        h.check("W1 double-clicking a window over Transform opens the "
                "window panel",
                windows.made == 1 and _in_edit() is not box,
                detail="made=%d content=%r in_edit=%r"
                % (windows.made, _content(), _in_edit()))
        _clear()

        h.mark("T1")
        # T1 - door panel -> stairs.
        accepted_before = doors.accepted
        _double_click(door)
        _double_click(stairs)
        h.check("T1 double-clicking stairs over the door panel accepts it "
                "and opens the stairs panel",
                stairs_spy.made == 1
                and doors.accepted - accepted_before == 1,
                detail="stairs made=%d door accepted=%d"
                % (stairs_spy.made, doors.accepted - accepted_before))
        _clear()
        # W2 - walls decline Transform (roots and segments keep an identity
        # placement; a wall moves with its sketch): nothing opens, nothing
        # enters edit, and above all the switch does not loop.
        for target, label in ((wall, "root"), (segment, "segment")):
            h.mark("W2 " + label)
            edits.reset()
            made = wall_panels.made + segment_panels.made
            _transform(target)
            h.process_events(700)
            h.check("W2 Transform on a wall %s is declined without a loop"
                    % label,
                    not FreeCADGui.Control.activeDialog()
                    and edits.count == 0 and _in_edit() is None
                    and wall_panels.made + segment_panels.made == made,
                    detail="content=%r in_edit_events=%d wall_panels=%d"
                    % (_content(), edits.count,
                       wall_panels.made + segment_panels.made - made))
            _clear()

        # W3 - wall panel -> Transform accepts the wall panel.
        h.mark("W3")
        accepted = wall_panels.accepted
        FreeCADGui.ActiveDocument.setEdit(wall, 0)
        h.process_events(300)
        # Fallback is applied by accept() alone, never live, so it shows
        # whether the switch really ran the panel's OK - FreeCAD 26.3 tears
        # the panel down before anything can read its widgets.
        fallback = wall_panels.last.fallback
        fallback.setCurrentIndex(fallback.findData(segment))
        _transform(box)
        h.check("W3 opening Transform over the wall panel accepts it",
                wall_panels.accepted - accepted == 1
                and _content() == [transform_switch.TRANSFORM_CONTENT]
                and _in_edit() is box,
                detail="accepted=%d content=%r in_edit=%r"
                % (wall_panels.accepted - accepted, _content(), _in_edit()))
        h.check("W3 the accepted wall panel applied its Fallback",
                getattr(segment, "Fallback", False) is True,
                detail="Fallback=%r" % (getattr(segment, "Fallback", None),))
        _clear()
        segment.Fallback = False

        # W4 - wall panel -> segment double-click accepts the wall panel.
        h.mark("W4")
        accepted, made = wall_panels.accepted, segment_panels.made
        FreeCADGui.ActiveDocument.setEdit(wall, 0)
        h.process_events(300)
        FreeCADGui.ActiveDocument.setEdit(segment, 0)
        h.process_events(300)
        h.check("W4 editing a segment over the wall panel accepts it",
                wall_panels.accepted - accepted == 1
                and segment_panels.made - made == 1
                and FreeCADGui.Control.activeDialog(),
                detail="accepted=%d made=%d"
                % (wall_panels.accepted - accepted,
                   segment_panels.made - made))
        _clear()

        # W5 - door panel -> wall, then wall -> door.
        h.mark("W5")
        accepted_door, made = doors.accepted, wall_panels.made
        _double_click(door)
        FreeCADGui.ActiveDocument.setEdit(wall, 0)
        h.process_events(300)
        wall_ok = (doors.accepted - accepted_door == 1
                   and wall_panels.made - made == 1)
        accepted_wall, made_door = wall_panels.accepted, doors.made
        _double_click(door)
        h.check("W5 door panel -> wall panel -> door panel, each accepting "
                "the last",
                wall_ok and wall_panels.accepted - accepted_wall == 1
                and doors.made - made_door == 1,
                detail="wall_ok=%r wall accepted=%d door made=%d"
                % (wall_ok, wall_panels.accepted - accepted_wall,
                   doors.made - made_door))
        _clear()
    finally:
        FreeCADGui.removeDocumentObserver(edits)
        wall_panels.restore()
        segment_panels.restore()
        doors.restore()
        windows.restore()
        stairs_spy.restore()
