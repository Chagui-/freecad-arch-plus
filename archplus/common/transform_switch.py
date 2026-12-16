# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Opening Transform over another task panel.
#
# FreeCAD 1.1 refuses to show the Transform dialog while another task dialog
# is up ("Can't show Gui::TaskTransformDialog since there is already an active
# task dialog"), yet it still puts the object into Transform edit - leaving it
# stuck with no panel to close it. A Gui document observer spots that moment
# and switches properly: accept the old panel (as if OK were pressed), reset
# the stranded edit, and run Transform again on the same object.
#
# The order is load-bearing: resetEdit() closes whatever dialog is up WITHOUT
# accepting it, so it only runs once the old panel has accepted and closed. A
# panel that will not close is left as it is, edit and all, rather than have
# its work thrown away.
#
# FreeCAD 26.3 no longer refuses: it closes the open panel itself and shows
# Transform, so this never sees a stuck state there. Its panels finish
# through panels.acceptWhenDropped instead.

from archplus.common import panels

# Gui document EditMode while an object is in Transform edit.
TRANSFORM_EDIT_MODE = 1
# The Transform dialog's content widget class.
TRANSFORM_CONTENT = "Gui::TaskTransform"

_observer = None
# True while recover() runs. Its own Transform re-run fires slotInEdit
# synchronously; that call is never answered, so a view provider that meets
# Transform with its own panel cannot send the switch round in a loop.
_recovering = False


def isStuckTransform(edit_mode, content_classes):
    """True when an object is in Transform edit but the dialog showing is
    some other panel's - the refused-Transform state."""
    return (edit_mode == TRANSFORM_EDIT_MODE
            and bool(content_classes)
            and TRANSFORM_CONTENT not in content_classes)


def _contentClasses():
    import FreeCADGui

    dialog = FreeCADGui.Control.activeTaskDialog()
    if dialog is None:
        return []
    return [w.metaObject().className() for w in dialog.getDialogContent()]


def _stuck(doc_name):
    import FreeCADGui

    gui_doc = FreeCADGui.getDocument(doc_name)
    return gui_doc is not None and isStuckTransform(
        gui_doc.EditMode, _contentClasses())


def recover(doc_name, obj_name):
    """Switch a stuck Transform edit over properly. Runs from the event loop,
    so it re-checks that the document, the object and the stuck state are all
    still there."""
    import FreeCAD
    import FreeCADGui

    if doc_name not in FreeCAD.listDocuments():
        return
    obj = FreeCAD.getDocument(doc_name).getObject(obj_name)
    if obj is None or not _stuck(doc_name):
        return
    if not panels.acceptActivePanel():
        FreeCAD.Console.PrintWarning(
            "ArchPlus: the open task panel did not close; close it to "
            "transform %s\n" % obj_name)
        return
    global _recovering
    _recovering = True
    try:
        FreeCADGui.getDocument(doc_name).resetEdit()
        FreeCADGui.Selection.clearSelection()
        FreeCADGui.Selection.addSelection(obj)
        FreeCADGui.runCommand("Std_TransformManip", 0)
    finally:
        _recovering = False


class _TransformSwitchObserver:
    def slotInEdit(self, vobj):
        # Never act inside FreeCAD's setEdit: note the state and come back
        # from the event loop. recover()'s own re-run is left alone.
        if _recovering:
            return
        try:
            obj = vobj.Object
            doc_name, obj_name = obj.Document.Name, obj.Name
            if not _stuck(doc_name):
                return
        except Exception:
            return
        from PySide import QtCore

        QtCore.QTimer.singleShot(0, lambda: recover(doc_name, obj_name))


def install():
    """Register the observer once per session (InitGui runs at most once;
    a second call is a no-op)."""
    global _observer
    if _observer is not None:
        return
    import FreeCADGui

    _observer = _TransformSwitchObserver()
    FreeCADGui.addDocumentObserver(_observer)
