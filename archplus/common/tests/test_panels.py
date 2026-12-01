# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Opening a panel accepts the one already open, as if OK were pressed. A panel
# that stays open after its accept (an invalid value, say) must block the new
# one rather than be stacked on or thrown away.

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
