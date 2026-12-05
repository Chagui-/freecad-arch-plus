# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Switching task panels in one step.
#
# FreeCAD shows one task dialog at a time, so opening an edit panel while
# another is up used to be refused. Instead, the open one is accepted first -
# exactly as if its OK button were pressed - and only then does the new one
# open. A panel whose accept leaves it open (it rejected a value) keeps the
# user where they were: nothing is stacked on it and nothing is thrown away.

import weakref


def acceptActivePanel():
    """Accept the open task dialog. True when none is open afterwards.

    FreeCAD 1.1's activeTaskDialog().accept() runs a Python panel's own
    accept() and works on C++ dialogs (Transform, the sketcher) too - but
    only for a dialog with an OK button. A panel without standard buttons
    (the walkthrough's) is left open untouched, so an ArchPlus one gets its
    accept() called directly. A panel with buttons that stays open has
    already refused, and is not asked twice."""
    import FreeCAD
    import FreeCADGui

    control = FreeCADGui.Control
    # activeDialog() answers False, not None, with nothing open.
    if not control.activeDialog():
        return True
    try:
        dialog = control.activeTaskDialog()
        buttons = _standardButtons(dialog)
        dialog.accept()
        if not buttons and control.activeDialog():
            panel = _openPanel(control.activeTaskDialog())
            if panel is not None:
                panel.accept()
    except Exception as exc:
        FreeCAD.Console.PrintError(
            "ArchPlus: could not accept the open task panel: %s\n" % exc)
        return False
    return not control.activeDialog()


# Every ArchPlus panel that called acceptWhenDropped, so acceptActivePanel
# can find the one behind a task dialog. Weak: a closed panel drops out.
_PANELS = weakref.WeakSet()


def _standardButtons(dialog):
    """The dialog's standard buttons; a dialog that cannot say is taken to
    have some, which keeps the plain accept() path."""
    try:
        return dialog.getStandardButtons()
    except Exception:
        return True


def _cppPointer(widget):
    try:
        import shiboken6 as shiboken
    except ImportError:
        import shiboken2 as shiboken
    return shiboken.getCppPointer(widget)[0]


def _openPanel(dialog):
    """The registered ArchPlus panel whose form `dialog` shows, or None."""
    if dialog is None:
        return None
    try:
        shown = {_cppPointer(w) for w in dialog.getDialogContent()}
    except Exception:
        return None
    for panel in list(_PANELS):
        # FreeCAD wraps a plain form in a TaskBox, so the dialog shows the
        # form or one of its ancestors.
        try:
            widget = panel.form
            while widget is not None:
                if _cppPointer(widget) in shown:
                    return panel
                widget = widget.parentWidget()
        except Exception:
            continue  # its form is already gone
    return None


def acceptWhenDropped(panel, isOpen=None):
    """Accept `panel` if FreeCAD closes it without pressing OK or Cancel.

    FreeCAD 26.3 opens Transform over any task panel by closing that panel
    outright: neither accept() nor reject() runs, so a panel's live edits
    would sit in a transaction nobody commits. Treat that close as OK, the
    outcome 1.1 gave through transform_switch: when the panel's form is
    torn down while the panel still has work open, run its accept(). Call
    this right after creating panel.form, before connecting any widgets.

    That accept() still calls closeDialog(), which is safe only because
    FreeCAD drops the old dialog before it shows the new one: at this moment
    no dialog is active, so the call has nothing to close. If one is active
    anyway, the panel is left alone rather than risk closing the wrong one.

    By the time the form is torn down its widgets cannot be read: PySide has
    already let go of the FreeCAD-made ones (Gui::QuantitySpinBox), though
    the C++ widgets still stand. So a panel with a _collect() has it
    snapshotted on every edit (through _schedule, which every edit already
    calls) and once after construction, and accept() reads that snapshot
    when the panel is dropped. That is what carries values accept() alone
    applies - the wall panel's Fallback - and an edit still waiting on the
    debounce.

    `isOpen` answers whether the panel still has work to finish; by default,
    whether it still holds an object (every edit panel clears self.obj in
    accept and reject, so a normal close finds nothing to do here)."""
    from PySide import QtCore

    if isOpen is None:
        def isOpen():
            return getattr(panel, "obj", None) is not None

    collect = getattr(panel, "_collect", None)
    schedule = getattr(panel, "_schedule", None)
    if collect is not None and schedule is not None:
        def snapshot():
            try:
                panel._collectedOnDrop = collect()
            except Exception:
                pass  # mid-construction: a later edit or the timer retakes it

        def scheduled(*args):
            snapshot()
            return schedule(*args)

        # The panel connects its widgets to self._schedule after this runs,
        # so they reach the wrapper.
        panel._schedule = scheduled
        QtCore.QTimer.singleShot(0, snapshot)

    def dropped(*_args):
        import FreeCAD
        import FreeCADGui

        try:
            if not isOpen():
                return
            obj = getattr(panel, "obj", None)
            if obj is not None:
                # A closing document takes its panel with it: nothing to
                # keep there, and the panels commit on ActiveDocument.
                doc = obj.Document
                active = FreeCAD.ActiveDocument
                if (doc.Name not in FreeCAD.listDocuments()
                        or active is None or active.Name != doc.Name):
                    return
            if FreeCADGui.Control.activeDialog():
                return
        except Exception as exc:
            FreeCAD.Console.PrintLog(
                "ArchPlus: not finishing a closed %s: %s\n"
                % (type(panel).__name__, exc))
            return
        collected = getattr(panel, "_collectedOnDrop", None)
        if collected is not None:
            panel._collect = lambda: collected
        try:
            panel.accept()
        except Exception as exc:
            # A panel without a snapshot whose accept() reads its widgets.
            # The live edits are in the document already; commit them as
            # they stand (losing at most a value still waiting on the
            # debounce) rather than leave the transaction open for the next
            # tool to swallow.
            FreeCAD.Console.PrintLog(
                "ArchPlus: %s could not accept on close (%s); committing "
                "its live edits\n" % (type(panel).__name__, exc))
            _commitLiveEdits(panel)

    _PANELS.add(panel)
    panel.form.destroyed.connect(dropped)
    # Kept on the panel too, so the slot lives exactly as long as it does.
    panel._acceptWhenDropped = dropped


def _commitLiveEdits(panel):
    """The part of an edit panel's accept() that needs no widgets: stop the
    debounce, commit the open transaction, recompute, let go of the object."""
    import FreeCAD

    timer = getattr(panel, "_timer", None)
    try:
        if timer is not None:
            timer.stop()
    except Exception:
        pass
    obj = getattr(panel, "obj", None)
    panel.obj = None
    if obj is None:
        return
    try:
        doc = obj.Document
        doc.commitTransaction()
        doc.recompute()
    except Exception as exc:
        FreeCAD.Console.PrintWarning(
            "ArchPlus: could not commit a closed task panel's edits: %s\n"
            % exc)
