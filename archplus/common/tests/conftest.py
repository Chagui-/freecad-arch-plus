# SPDX-License-Identifier: LGPL-2.1-or-later
#
# A task view with at most one dialog, standing in for FreeCADGui.Control.
# It behaves the way FreeCAD 1.1's does where the panel-switching code leans
# on it: activeDialog() answers False (not None) when nothing is open, and
# activeTaskDialog().accept() runs the open dialog's own accept, which may or
# may not close it.

import FreeCADGui
import pytest


class _Dialog:
    def __init__(self, control, closes_on_accept, accept_raises):
        self._control = control
        self._closes = closes_on_accept
        self._raises = accept_raises

    def accept(self):
        self._control.accepts += 1
        if self._raises:
            raise RuntimeError("accept failed")
        if self._closes:
            self._control.dialog = None
        return True

    def reject(self):
        self._control.rejects += 1
        self._control.dialog = None
        return True


class FakeControl:
    def __init__(self):
        self.dialog = None
        self.accepts = 0
        self.rejects = 0
        self.shown = []

    def open(self, closes_on_accept=True, accept_raises=False):
        self.dialog = _Dialog(self, closes_on_accept, accept_raises)
        return self.dialog

    # FreeCADGui.Control surface
    def activeDialog(self):
        return self.dialog is not None

    def activeTaskDialog(self):
        return self.dialog

    def showDialog(self, panel):
        if self.dialog is not None:
            return None
        self.shown.append(panel)
        self.dialog = _Dialog(self, True, False)
        return panel

    def closeDialog(self):
        self.dialog = None


@pytest.fixture
def fake_control(monkeypatch):
    control = FakeControl()
    monkeypatch.setattr(FreeCADGui, "Control", control, raising=False)
    return control
