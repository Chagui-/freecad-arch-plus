# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Switching task panels in one step.
#
# FreeCAD shows one task dialog at a time, so opening an edit panel while
# another is up used to be refused. Instead, the open one is accepted first -
# exactly as if its OK button were pressed - and only then does the new one
# open. A panel whose accept leaves it open (it rejected a value) keeps the
# user where they were: nothing is stacked on it and nothing is thrown away.


def acceptActivePanel():
    """Accept the open task dialog. True when none is open afterwards.

    FreeCAD 1.1's activeTaskDialog().accept() runs a Python panel's own
    accept() and works on C++ dialogs (Transform, the sketcher) too."""
    import FreeCAD
    import FreeCADGui

    control = FreeCADGui.Control
    # activeDialog() answers False, not None, with nothing open.
    if not control.activeDialog():
        return True
    try:
        control.activeTaskDialog().accept()
    except Exception as exc:
        FreeCAD.Console.PrintError(
            "ArchPlus: could not accept the open task panel: %s\n" % exc)
        return False
    return not control.activeDialog()
