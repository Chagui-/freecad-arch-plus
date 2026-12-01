# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Opening Transform over another task panel: FreeCAD refuses to show the
# Transform dialog yet still puts the object into Transform edit. The switch
# accepts the old panel, resets that edit and runs Transform again. The order
# matters - resetEdit() closes whatever dialog is up without accepting it - so
# a panel that will not close is left alone rather than thrown away.

import types

import FreeCAD
import FreeCADGui
import pytest

from archplus.common import transform_switch
from archplus.common.transform_switch import isStuckTransform, recover


def test_transform_with_its_own_panel_is_not_stuck():
    assert isStuckTransform(1, ["Gui::TaskTransform"]) is False


def test_transform_under_another_panel_is_stuck():
    assert isStuckTransform(1, ["Gui::TaskView::TaskBox"]) is True


def test_other_edit_modes_are_ignored():
    assert isStuckTransform(0, ["Gui::TaskView::TaskBox"]) is False


def test_no_dialog_at_all_is_not_stuck():
    assert isStuckTransform(1, []) is False


class _Widget:
    def __init__(self, cls):
        self._cls = cls

    def metaObject(self):
        return types.SimpleNamespace(className=lambda: self._cls)


class _FakeGui:
    """The FreeCAD/FreeCADGui surface recover() and install() touch, logging
    each action in order."""

    def __init__(self):
        self.calls = []
        self.objects = {"Box": object()}
        self.dialog_open = True
        self.dialog_closes_on_accept = True
        self.edit_mode = 1
        self.observers = []

    def delete(self, name):
        del self.objects[name]

    # Control
    def activeDialog(self):
        return self.dialog_open

    def activeTaskDialog(self):
        if not self.dialog_open:
            return None
        gui = self

        class _Dialog:
            def accept(self):
                gui.calls.append("accept")
                if gui.dialog_closes_on_accept:
                    gui.dialog_open = False

            def getDialogContent(self):
                return [_Widget("Gui::TaskView::TaskBox")]
        return _Dialog()

    # Gui document
    def getDocument(self, name):
        gui = self
        return types.SimpleNamespace(
            EditMode=self.edit_mode,
            resetEdit=lambda: gui.calls.append("resetEdit"))

    def runCommand(self, name, index=0):
        self.calls.append(name)

    def addDocumentObserver(self, observer):
        self.observers.append(observer)


@pytest.fixture
def fake_gui(monkeypatch):
    gui = _FakeGui()
    monkeypatch.setattr(FreeCADGui, "Control", gui, raising=False)
    monkeypatch.setattr(FreeCADGui, "getDocument", gui.getDocument,
                        raising=False)
    monkeypatch.setattr(FreeCADGui, "runCommand", gui.runCommand,
                        raising=False)
    monkeypatch.setattr(FreeCADGui, "addDocumentObserver",
                        gui.addDocumentObserver, raising=False)
    monkeypatch.setattr(FreeCADGui, "Selection", types.SimpleNamespace(
        clearSelection=lambda *a: None,
        addSelection=lambda obj: gui.calls.append(
            "select " + next(k for k, v in gui.objects.items() if v is obj))),
        raising=False)
    monkeypatch.setattr(FreeCAD, "listDocuments",
                        lambda: {"Doc": object()}, raising=False)
    monkeypatch.setattr(FreeCAD, "getDocument", lambda name:
                        types.SimpleNamespace(getObject=gui.objects.get),
                        raising=False)
    monkeypatch.setattr(transform_switch, "_observer", None)
    return gui


def test_recover_accepts_then_resets_then_reruns(fake_gui):
    recover("Doc", "Box")

    assert fake_gui.calls == ["accept", "resetEdit", "select Box",
                              "Std_TransformManip"]


def test_recover_leaves_a_panel_that_will_not_close(fake_gui):
    fake_gui.dialog_closes_on_accept = False

    recover("Doc", "Box")

    assert fake_gui.calls == ["accept"]


def test_recover_after_object_deleted_does_nothing(fake_gui):
    fake_gui.delete("Box")

    recover("Doc", "Box")

    assert fake_gui.calls == []


def test_recover_after_document_closed_does_nothing(fake_gui, monkeypatch):
    monkeypatch.setattr(FreeCAD, "listDocuments", lambda: {})

    recover("Doc", "Box")

    assert fake_gui.calls == []


def test_recover_when_no_longer_stuck_does_nothing(fake_gui):
    fake_gui.edit_mode = 0

    recover("Doc", "Box")

    assert fake_gui.calls == []


def test_install_twice_registers_one_observer(fake_gui):
    transform_switch.install()
    transform_switch.install()

    assert len(fake_gui.observers) == 1


def test_recover_does_not_answer_its_own_rerun(fake_gui, monkeypatch):
    """A view provider that answers Transform's edit with its own panel
    leaves the re-run stuck again; the switch must not chase it forever."""
    import sys
    scheduled = []
    monkeypatch.setattr(sys.modules["PySide.QtCore"], "QTimer",
                        types.SimpleNamespace(
                            singleShot=lambda ms, fn: scheduled.append(fn)),
                        raising=False)
    observer = transform_switch._TransformSwitchObserver()
    box = types.SimpleNamespace(
        Object=types.SimpleNamespace(
            Name="Box", Document=types.SimpleNamespace(Name="Doc")))

    def rerun(name, index=0):
        fake_gui.calls.append(name)
        fake_gui.dialog_open = True   # the object's own panel, not Transform
        observer.slotInEdit(box)

    fake_gui.runCommand = rerun
    monkeypatch.setattr(FreeCADGui, "runCommand", rerun)

    observer.slotInEdit(box)
    assert len(scheduled) == 1
    scheduled.pop()()

    assert fake_gui.calls.count("Std_TransformManip") == 1
    assert scheduled == []
