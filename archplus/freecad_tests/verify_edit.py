# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Edit checks: opening a placed part in the edit task panel and editing its
# parameters - Part L of docs/PARTS-LIBRARY-VERIFICATION.md (L1-L6, L10-L11).
#
# Everything here goes through the same routing the double-click and the
# context-menu entry use (gui.editPart), so covering that one path covers
# all three.

from archplus.freecad_tests import _harness as h

import FreeCAD

from archplus.tools.partslib import object as partslib_object
from archplus.tools.partslib import gui as partslib_gui


def _facets():
    return partslib_object.libraryIndex()["facets"]


def _entry(part_id):
    return partslib_object.resolveEntry(part_id)[0]


def _make(part_id, placement=None):
    return partslib_object.makePart(_entry(part_id), _facets(),
                                    placement=placement)


def run():
    doc = h.fresh_doc()
    bed = _make("basic/king-bed")
    chest = _make("basic/chest-of-drawers")

    # L1 - entering edit loads the part's current values onto the task
    # panel. The king bed declares nothing derived, so nothing shows as
    # derived - the form must reflect the OBJECT, not guess.
    ok = partslib_gui.editPart(bed)
    panel = partslib_gui._editPanel
    h.process_events(100)
    displayed = panel.editForm.displayed() if panel is not None else {}
    auto = panel.editForm.autoNames() if panel is not None else set()
    h.check("L1 editPart opens a task panel with current values",
            ok and panel is not None and panel.obj is bed
            and abs(displayed.get("Width", 0.0) - 1800.0) < 0.1
            and abs(displayed.get("Length", 0.0) - 2000.0) < 0.1
            and auto == set(),
            detail="ok=%r panel=%r obj=%r displayed=%r auto=%r"
            % (ok, panel is not None, getattr(panel, "obj", None),
               displayed, auto))

    # L2 - editing a field rebuilds the placed part live, and pins the
    # field on the object.
    panel.editForm.setField("Width", 1600.0)
    h.process_events(2300)  # the live apply is debounced
    h.check("L2 editing a field rebuilds the placed part live",
            abs(bed.Width.Value - 1600.0) < 0.1
            and "Width" not in (bed.AutoParams or [])
            and abs(bed.Shape.BoundBox.XLength - 1600.0) < 0.1,
            detail="Width=%.1f AutoParams=%r XLength=%.1f"
            % (bed.Width.Value, bed.AutoParams,
               bed.Shape.BoundBox.XLength))

    # L3 - Reset puts the field back to the manifest's answer.
    panel.editForm.reset()
    h.process_events(2300)
    h.check("L3 Reset restores the manifest default",
            abs(bed.Width.Value - 1800.0) < 0.1,
            detail="Width=%.1f" % (bed.Width.Value,))

    # L4 - Apply commits the whole edit session as one undo step.
    panel.editForm.setField("Width", 1600.0)
    h.process_events(2300)
    panel._onApply()
    h.process_events(100)
    h.check("L4 Apply commits the edited value",
            abs(bed.Width.Value - 1600.0) < 0.1
            and "Width" not in (bed.AutoParams or [])
            and panel.obj is None,
            detail="Width=%.1f AutoParams=%r obj=%r"
            % (bed.Width.Value, bed.AutoParams, getattr(panel, "obj", None)))
    undoable = bool(doc.UndoNames)
    if undoable:
        doc.undo()
    h.check("L4 the committed edit is one undo step",
            undoable and abs(bed.Width.Value - 1800.0) < 0.1,
            detail="undoable=%r Width=%.1f"
            % (undoable, bed.Width.Value))
    if undoable:
        doc.redo()
        h.check("L4 redo restores the edited value",
                abs(bed.Width.Value - 1600.0) < 0.1,
                detail="Width=%.1f" % (bed.Width.Value,))

    # L5 - a derived field loads as derived, and Discard rolls the whole
    # session back: the pin is gone, the derived value is back.
    derived_before = chest.Height.Value
    partslib_gui.editPart(chest)
    panel = partslib_gui._editPanel
    h.process_events(100)
    displayed = panel.editForm.displayed() if panel is not None else {}
    auto = panel.editForm.autoNames() if panel is not None else set()
    # 1 mm of tolerance: the cm field rounds the property's 800.3866 mm to
    # a displayed 800.0, by design.
    h.check("L5 the chest's derived Height loads as derived",
            "Height" in auto
            and abs(displayed.get("Height", 0.0) - derived_before) < 1.0,
            detail="derived_before=%r auto=%r displayed=%r"
            % (derived_before, auto, displayed))
    panel.editForm.setField("Height", 700.0)
    h.process_events(2300)
    pinned_before_discard = abs(chest.Height.Value - 700.0) < 0.1
    panel._onDiscard()
    h.process_events(100)
    h.check("L5 Discard rolls the edit back and closes the panel",
            pinned_before_discard
            and abs(chest.Height.Value - derived_before) < 0.1
            and "Height" in (chest.AutoParams or [])
            and panel.obj is None,
            detail="pinned_before=%r Height=%.1f AutoParams=%r obj=%r"
            % (pinned_before_discard, chest.Height.Value,
               chest.AutoParams, getattr(panel, "obj", None)))

    # L6 - one edit at a time: opening a second part accepts the first
    # (as if Apply were pressed) and moves the session to the second.
    partslib_gui.editPart(bed)
    first = partslib_gui._editPanel
    second = partslib_gui.editPart(chest)
    h.process_events(100)
    panel = partslib_gui._editPanel
    h.check("L6 a second edit accepts the open one and takes over",
            second and panel is not first and panel.obj is chest,
            detail="second=%r same_panel=%r obj=%r"
            % (second, panel is first, getattr(panel, "obj", None)))
    panel._onDiscard()
    h.process_events(100)

    _ok_within_debounce(bed)
    _live_edit_leaves_drawings(doc, bed, chest)

    return h.failures()


def _ok_within_debounce(bed):
    """L10 - OK pressed before the debounce fires still commits the value.

    The live rebuild waits two seconds after the last change, so typing a
    value and pressing OK at once is ordinary use; the pending change has to
    be applied, not dropped with the timer."""
    partslib_gui.editPart(bed)
    panel = partslib_gui._editPanel
    h.process_events(100)
    before = bed.Width.Value
    target = 1400.0 if abs(before - 1400.0) > 1.0 else 1500.0
    panel.editForm.setField("Width", target)
    h.process_events(50)                    # well inside the 2 s debounce
    pending = panel._timer.isActive()
    panel.accept()
    h.process_events(100)
    h.check("L10 OK inside the debounce commits the pending value",
            pending and abs(bed.Width.Value - target) < 0.1
            and abs(bed.Shape.BoundBox.XLength - target) < 0.1
            and panel.obj is None,
            detail="pending=%r Width=%.1f XLength=%.1f (want %.1f) obj=%r"
            % (pending, bed.Width.Value, bed.Shape.BoundBox.XLength, target,
               getattr(panel, "obj", None)))


def _live_edit_leaves_drawings(doc, bed, chest):
    """L11 - a live edit rebuilds the part, not the section views.

    The drawings downstream of a part cost seconds per rebuild and only need
    the finished state, so the live path recomputes the part alone and OK
    recomputes the document once - the same bargain the wall and opening
    panels make (verify_walls W38, verify_openings)."""
    import Arch
    import Draft
    from draftobjects import shape2dview as s2dmod

    plane = Arch.makeSectionPlane([bed, chest])
    view = Draft.make_shape2dview(plane)
    doc.recompute()

    executed = []
    original_view_execute = s2dmod.Shape2DView.execute

    def counting_view_execute(self, obj):
        executed.append(obj.Name)
        return original_view_execute(self, obj)

    # Both parts sit at the origin and the bed is the wider, so the drawing
    # is as wide as the bed: what it shows can be read off its bounding box.
    def drawn_width():
        return view.Shape.BoundBox.XLength

    partslib_gui.editPart(bed)
    panel = partslib_gui._editPanel
    h.process_events(100)
    drawn_before = drawn_width()
    target = 1700.0 if abs(bed.Width.Value - 1700.0) > 1.0 else 1650.0
    s2dmod.Shape2DView.execute = counting_view_execute
    try:
        panel.editForm.setField("Width", target)
        h.process_events(2300)              # past the 2 s debounce
        live_views = list(executed)
        drawn_live = drawn_width()
        rebuilt = abs(bed.Shape.BoundBox.XLength - target) < 0.1
        panel.accept()
        h.process_events(100)
    finally:
        s2dmod.Shape2DView.execute = original_view_execute
    drawn_after = drawn_width()

    h.check("L11 a live edit rebuilds the part but not the section view",
            rebuilt and live_views == []
            and abs(drawn_live - drawn_before) < 0.1,
            detail="rebuilt=%r views re-run during the edit: %r drawing "
                   "%.1f -> %.1f" % (rebuilt, live_views, drawn_before,
                                     drawn_live))
    h.check("L11 OK brings the section view up to the edited part",
            panel.obj is None and abs(drawn_after - target) < 0.1,
            detail="obj=%r drawing %.1f wide after OK, part %.1f"
            % (getattr(panel, "obj", None), drawn_after, target))
