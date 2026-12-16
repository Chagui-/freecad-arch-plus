# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Opening a panel accepts the one already open, as if OK were pressed. A panel
# that stays open after its accept (an invalid value, say) must block the new
# one rather than be stacked on or thrown away.

import pytest

from archplus.common import panels
from archplus.common.panels import acceptActivePanel


def test_nothing_open_is_ready(fake_control):
    assert acceptActivePanel() is True
    assert fake_control.accepts == 0


def test_open_panel_is_accepted_and_closed(fake_control):
    fake_control.open(closes_on_accept=True)

    assert acceptActivePanel() is True
    assert fake_control.accepts == 1 and fake_control.rejects == 0


def test_panel_that_stays_open_blocks(fake_control):
    fake_control.open(closes_on_accept=False)

    assert acceptActivePanel() is False
    assert fake_control.accepts == 1


def test_accept_raising_blocks_without_propagating(fake_control):
    fake_control.open(accept_raises=True)

    assert acceptActivePanel() is False


# FreeCAD 1.1's activeTaskDialog().accept() does nothing for a dialog without
# standard buttons (the walkthrough's), so the ArchPlus panel behind it is
# found from the dialog's content - a TaskBox wrapping the panel's form - and
# accepted directly.

class _Widget:
    def __init__(self, parent=None):
        self._parent = parent

    def parentWidget(self):
        return self._parent


class _Panel:
    def __init__(self, control, closes=True):
        self.form = _Widget(parent=_Widget())
        self._control = control
        self._closes = closes
        self.accepts = 0

    def accept(self):
        self.accepts += 1
        if self._closes:
            self._control.dialog = None
        return True


def _show(fake_control, panel, buttons):
    dialog = fake_control.open(closes_on_accept=False)
    dialog.getStandardButtons = lambda: buttons
    dialog.getDialogContent = lambda: [panel.form.parentWidget()]
    return dialog


@pytest.fixture
def registry(monkeypatch):
    monkeypatch.setattr(panels, "_PANELS", set())
    monkeypatch.setattr(panels, "_cppPointer", id)
    return panels._PANELS


def test_buttonless_panel_is_accepted_directly(fake_control, registry):
    panel = _Panel(fake_control)
    registry.add(panel)
    _show(fake_control, panel, buttons=0)

    assert acceptActivePanel() is True
    assert panel.accepts == 1


def test_panel_with_buttons_that_stays_open_is_not_asked_twice(
        fake_control, registry):
    panel = _Panel(fake_control)
    registry.add(panel)
    _show(fake_control, panel, buttons=1)

    assert acceptActivePanel() is False
    assert fake_control.accepts == 1 and panel.accepts == 0


def test_buttonless_dialog_of_someone_else_stays_open(fake_control, registry):
    registry.add(_Panel(fake_control))
    _show(fake_control, _Panel(fake_control), buttons=0)

    assert acceptActivePanel() is False
