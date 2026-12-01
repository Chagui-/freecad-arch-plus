# SPDX-License-Identifier: LGPL-2.1-or-later
#
# The ArchPlus edit panels open over whatever is in the task view by
# accepting it first, instead of refusing. When the open panel will not close
# on accept, nothing opens - and a wall's setEdit says so, or FreeCAD would
# sit in edit mode with no panel to leave it.
#
# Doors, windows and stairs import FreeCAD's Arch modules at load time, so
# their openers are checked in FreeCAD by freecad_tests/verify_panel_switching.

import types

import pytest

from archplus.tools.partslib import gui as partslib_gui
from archplus.tools.partslib import manifest as partslib_manifest
from archplus.tools.partslib import object as partslib_object
from archplus.tools.walls import gui as walls_gui
from archplus.tools.walls import object as walls_object


class _StubPanel:
    def __init__(self, *args):
        self.args = args


@pytest.fixture
def stub_wall_panels(monkeypatch):
    monkeypatch.setattr(walls_gui, "WallPlusTaskPanel", _StubPanel)
    monkeypatch.setattr(walls_gui, "WallSegmentTaskPanel", _StubPanel)


def _wall(segment=False):
    proxy = types.SimpleNamespace(Type=walls_object.TYPE_WALL, Segment=segment)
    return types.SimpleNamespace(Proxy=proxy, Label="Wall")


@pytest.mark.parametrize("opener", ["showWallPanel", "showSegmentPanel"])
def test_wall_panel_accepts_open_panel_then_opens(fake_control,
                                                  stub_wall_panels, opener):
    fake_control.open(closes_on_accept=True)
    wall = _wall()

    assert getattr(walls_gui, opener)(wall) is True
    assert fake_control.accepts == 1
    assert len(fake_control.shown) == 1
    assert fake_control.shown[0].args == (wall,)


@pytest.mark.parametrize("opener", ["showWallPanel", "showSegmentPanel"])
def test_wall_panel_stays_put_when_open_panel_refuses(fake_control,
                                                      stub_wall_panels,
                                                      opener):
    fake_control.open(closes_on_accept=False)

    assert getattr(walls_gui, opener)(_wall()) is False
    assert fake_control.shown == []


@pytest.mark.parametrize("segment", [False, True])
def test_wall_set_edit_reports_a_refused_switch(fake_control,
                                                stub_wall_panels, segment):
    fake_control.open(closes_on_accept=False)
    wall = _wall(segment)
    vobj = types.SimpleNamespace(Object=wall)

    assert walls_object._ViewProviderWall.setEdit(None, vobj, 0) is False


@pytest.mark.parametrize("segment", [False, True])
def test_wall_set_edit_opens_the_panel_outside_edit_mode(fake_control,
                                                         stub_wall_panels,
                                                         segment):
    """Like doors: the panel opens and FreeCAD is told not to enter edit
    mode, so no edit reset can close the panel without accepting it."""
    fake_control.open(closes_on_accept=True)
    vobj = types.SimpleNamespace(Object=_wall(segment))

    assert walls_object._ViewProviderWall.setEdit(None, vobj, 0) is False
    assert fake_control.accepts == 1
    assert len(fake_control.shown) == 1


@pytest.mark.parametrize("segment", [False, True])
def test_wall_declines_transform(fake_control, stub_wall_panels, segment):
    """Roots and segments keep an identity placement - a wall moves with its
    sketch - so Transform's edit mode is declined and no panel opens."""
    vobj = types.SimpleNamespace(Object=_wall(segment))

    assert walls_object._ViewProviderWall.setEdit(None, vobj, 1) is False
    assert fake_control.shown == []


@pytest.fixture
def stub_part(monkeypatch):
    monkeypatch.setattr(partslib_object, "isLibraryPart", lambda obj: True)
    monkeypatch.setattr(partslib_object, "resolveEntry",
                        lambda part_id: ({"path": "x"}, None))
    monkeypatch.setattr(partslib_manifest, "load_manifest", lambda path: {})
    monkeypatch.setattr(partslib_manifest, "param_specs", lambda m: [])
    monkeypatch.setattr(partslib_gui, "PartEditTaskPanel", _StubPanel)
    return types.SimpleNamespace(Label="Bed", PartId="basic/king-bed")


def test_part_edit_accepts_open_panel_then_opens(fake_control, stub_part):
    fake_control.open(closes_on_accept=True)

    assert partslib_gui.editPart(stub_part) is True
    assert fake_control.accepts == 1
    assert len(fake_control.shown) == 1


def test_part_edit_stays_put_when_open_panel_refuses(fake_control, stub_part):
    fake_control.open(closes_on_accept=False)

    assert partslib_gui.editPart(stub_part) is False
    assert fake_control.shown == []
