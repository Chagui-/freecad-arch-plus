# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Wall checks: creation, claims, config inheritance, split, sketch edits,
# hosted openings, reload. Mirrors the spec's verify list.

import os
import tempfile

from archplus.freecad_tests import _harness as h

import FreeCAD
import Part

from archplus.tools.walls import object as walls_object


def _line_sketch(doc, lines, name="FloorPlan"):
    sk = doc.addObject("Sketcher::SketchObject", name)
    for (x1, y1), (x2, y2), construction in lines:
        sk.addGeometry(Part.LineSegment(FreeCAD.Vector(x1, y1, 0),
                                        FreeCAD.Vector(x2, y2, 0)),
                       construction)
    return sk


def _expected_volume(width, height, lengths):
    return width * height * sum(lengths)


def _vp_name(obj):
    return getattr(getattr(getattr(obj, "ViewObject", None), "Proxy", None),
                   "__class__", None).__name__


def _w1_creation(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
        ((0, 6000), (4000, 6000), True),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    h.check("W1 root type and single child",
            wall.Proxy.Type == "Wall" and len(wall.Group) == 1)
    seg = wall.Group[0]
    h.check("W1 fallback child defaults",
            seg.Proxy.Type == "Wall" and seg.Proxy.Segment and seg.Fallback
            and seg.Wall is wall)
    import Draft
    h.check("W1 both roles report Draft type Wall (FuseArch fuse filter)",
            Draft.getType(wall) == "Wall" and Draft.getType(seg) == "Wall")
    h.check("W1 fallback child builds 2 edges, construction excluded",
            abs(seg.Shape.Volume - _expected_volume(300, 2800, [4000, 4000])) < 1e-3)
    return wall, sk


def _w2_inheritance(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    wall.Width = "400 mm"
    doc.recompute()
    fallback = wall.Group[0]
    h.check("W2 root width change reaches the fallback child",
            abs(fallback.Shape.Volume
                - _expected_volume(400, 2800, [4000, 4000])) < 1e-3)
    ext = walls_object.makeSegment(wall, name="exterior")
    ext.Edges = [(sk, ("Edge2",))]
    doc.recompute()
    h.check("W2 explicit claim removed from the fallback",
            abs(fallback.Shape.Volume
                - _expected_volume(400, 2800, [4000])) < 1e-3)
    h.check("W2 new sibling builds its claim",
            abs(ext.Shape.Volume - _expected_volume(400, 2800, [4000])) < 1e-3)
    short = walls_object.makeSegment(ext, name="short")
    short.Edges = [(sk, ("Edge1",))]
    short.Height = "2200 mm"
    doc.recompute()
    h.check("W2 nested child overrides height and inherits width",
            abs(short.Shape.Volume - _expected_volume(400, 2200, [4000])) < 1e-3)
    h.check("W2 ancestor excludes descendant claims (fallback builds nothing)",
            fallback.Shape.Volume < 1e-3)
    h.check("W2 sibling unaffected by nested child",
            abs(ext.Shape.Volume - _expected_volume(400, 2800, [4000])) < 1e-3)
    return wall, sk


def _w3_sketch_edits(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    sk.addGeometry(Part.LineSegment(FreeCAD.Vector(0, 6000, 0),
                                    FreeCAD.Vector(4000, 6000, 0)), False)
    doc.recompute()
    h.check("W3 new sketch edge lands in the rest child",
            abs(rest.Shape.Volume - _expected_volume(300, 2800, [4000] * 3)) < 1e-3)
    sk.delGeometry(2)
    doc.recompute()
    h.check("W3 deleted edge drops from the rest child",
            abs(rest.Shape.Volume - _expected_volume(300, 2800, [4000, 4000])) < 1e-3)
    sk.moveGeometry(0, 2, FreeCAD.Vector(5000, 0, 0))
    doc.recompute()
    h.check("W3 moved vertex: claim follows the edge",
            abs(rest.Shape.Volume - _expected_volume(300, 2800, [5000, 4000])) < 1e-3)
    return wall, sk


def _w4_panel(doc):
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    from archplus.tools.walls import gui as walls_gui
    panel = walls_gui.WallPlusTaskPanel(wall)
    panel._loadFromObject()
    from archplus.common import widgets
    widgets.set_mm(panel.width, 450.0)
    panel.align.setCurrentText("Left")
    panel._apply()
    doc.recompute()
    h.check("W4 panel edits reach the wall and its child",
            abs(wall.Width.Value - 450.0) < 1e-9
            and wall.Align == "Left"
            and abs(wall.Group[0].Shape.Volume
                    - _expected_volume(450, 2800, [4000])) < 1e-3)
    h.check("W4 the panel offers Fuse, off for a wall that has none",
            panel.fuse.isChecked() is False)
    panel.fuse.setChecked(True)
    panel._apply()
    doc.recompute()
    h.check("W4 ticking Fuse gives the panel's wall a body",
            wall.Fuse is True and not wall.Shape.isNull()
            and abs(wall.Shape.Volume - wall.Group[0].Shape.Volume) < 1e-3,
            "root=%.1f segments=%.1f"
            % (wall.Shape.Volume, wall.Group[0].Shape.Volume))
    panel._loadFromObject()
    h.check("W4 a reloaded panel reads Fuse back",
            panel.fuse.isChecked() is True)
    panel.reject()


def _w5_split(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    walls_object.splitSegment(rest, ["Edge1"], name="exterior")
    doc.recompute()
    new = [o for o in wall.Group if o is not rest][0]
    h.check("W5 split moved the claim",
            abs(new.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3)
    h.check("W5 source keeps the remainder",
            abs(rest.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3)
    h.check("W5 split-created segment carries the wall view provider",
            _vp_name(new) == "_ViewProviderWall"
            and _vp_name(wall) == "_ViewProviderWall"
            and _vp_name(rest) == "_ViewProviderWall")
    nested = walls_object.makeSegment(new, name="short")
    nested.Edges = [(sk, ("Edge2",))]
    nested.Height = "2200 mm"
    doc.recompute()
    h.check("W5 nesting after split inherits the group",
            abs(nested.Shape.Volume - _expected_volume(300, 2200, [4000])) < 1e-3
            and rest.Shape.Volume < 1e-3
            and abs(new.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3)
    wall.addObject(new)
    doc.recompute()
    h.check("W5 re-parenting preserves geometry",
            abs(nested.Shape.Volume - _expected_volume(300, 2200, [4000])) < 1e-3)
    from archplus.tools.walls import gui as walls_gui
    from archplus.tools.walls import model
    polys = walls_gui._claimedEdgePolylines(new)
    picked = model.match_edge([pts for _sub, pts in polys],
                              (2000.0, 0.0, 0.0), tol=5.0)
    h.check("W5 split helper matches a face pick to its edge",
            len(polys) == 1 and picked == 0 and polys[picked][0] == "Edge1")
    new.Width = "200 mm"
    doc.recompute()
    h.check("W5 nested child inherits the group width override",
            abs(nested.Shape.Volume - _expected_volume(200, 2200, [4000])) < 1e-3)
    new.removeObject(nested)
    wall.addObject(nested)
    h.check("W5 re-parenting marks the moved child for rebuild",
            "Touched" in nested.State)
    doc.recompute()
    h.check("W5 real re-parenting re-derives the inherited config",
            nested.Wall is wall
            and abs(nested.Shape.Volume - _expected_volume(300, 2200, [4000])) < 1e-3
            and abs(new.Shape.Volume - _expected_volume(200, 2800, [4000])) < 1e-3)
    return wall, sk


def _w6_hosting(doc):
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    full = seg.Shape.Volume

    from archplus.tools.windows import gui as wg
    from archplus.tools.windows import object as wo
    spec = dict(shape="Rectangular", operation="Fixed", width=1000,
                height=1000, frameWidth=50, sashThk=45, frameDepth=100,
                swingSide="Left", swingDir="Inward", panelPos="Front")
    wsk, wp = wg._makeWindowGeometry(spec)
    win = wo.makeWindow(wsk, 1000, 1000, wp, name="Win")
    wsk.Placement = FreeCAD.Placement(
        FreeCAD.Vector(1500, 0, 0),
        FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    win.Hosts = [wall]
    wall.Subtractions = [win]
    doc.recompute()

    h.check("W6 hosted window cuts its segment",
            seg.Shape.Volume < full - 1000 * 300 * 1000 * 0.5)
    wsk.Placement = FreeCAD.Placement(
        FreeCAD.Vector(500, 0, 0),
        FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    wg._recomputeWithHosts(win)
    h.check("W6 moved window re-cuts its segment",
            not seg.Shape.isInside(FreeCAD.Vector(1000, 0, 500), 1e-6, True)
            and seg.Shape.isInside(FreeCAD.Vector(2000, 0, 500), 1e-6, True))
    wall.Subtractions = []
    win.Hosts = []
    doc.recompute()
    h.check("W6 unhosting restores the segment",
            abs(seg.Shape.Volume - full) < 1e-3)

    sk2 = _line_sketch(doc, [
        ((0, 5000), (2000, 5000), False),
        ((2000, 5000), (4000, 5000), False),
    ], name="SplitRun")
    wall2 = walls_object.makeWall(doc, sketch=sk2, name="Wall2")
    doc.recompute()
    a, b = wall2.Group[0], walls_object.makeSegment(wall2, name="b")
    a.Edges = [(sk2, ("Edge1",))]
    a.Fallback = False
    b.Edges = [(sk2, ("Edge2",))]
    doc.recompute()
    fa, fb = a.Shape.Volume, b.Shape.Volume
    wsk2, wp2 = wg._makeWindowGeometry(spec)
    win2 = wo.makeWindow(wsk2, 1000, 1000, wp2, name="Win2")
    wsk2.Placement = FreeCAD.Placement(
        FreeCAD.Vector(1500, 5000, 0),
        FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    win2.Hosts = [wall2]
    wall2.Subtractions = [win2]
    doc.recompute()
    h.check("W6 spanning window cuts both collinear segments",
            a.Shape.Volume < fa - 100 and b.Shape.Volume < fb - 100)
    gb = b.Shape.Volume
    wsk3, wp3 = wg._makeWindowGeometry(spec)
    win3 = wo.makeWindow(wsk3, 1000, 1000, wp3, name="Win3")
    wsk3.Placement = FreeCAD.Placement(
        FreeCAD.Vector(3500, 5000, 0),
        FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    win3.Hosts = [wall2]
    doc.recompute()
    h.check("W6 Hosts-only window cuts its segment",
            b.Shape.Volume < gb)
    return wall, sk


def _w7_reload(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    walls_object.splitSegment(wall.Group[0], ["Edge1"], name="exterior")
    doc.recompute()
    import os
    import tempfile
    path = os.path.join(tempfile.gettempdir(), "archplus_walls_reload.FCStd")
    if os.path.exists(path):
        os.remove(path)
    doc.saveAs(path)
    FreeCAD.closeDocument(doc.Name)
    doc2 = FreeCAD.openDocument(path)
    doc2.recompute()
    wall2 = doc2.getObject("Wall")
    ok = wall2 is not None and len(wall2.Group) == 2
    for seg in (wall2.Group if ok else []):
        ok = ok and abs(seg.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3
        ok = ok and seg.Proxy.Type == "Wall" and seg.Proxy.Segment and seg.Wall is wall2
    h.check("W7 reload preserves tree, claims and inheritance", ok)
    h.check("W7 restored view provider nests the segments",
            wall2 is not None
            and _vp_name(wall2) == "_ViewProviderWall"
            and wall2.ViewObject.Proxy.claimChildren() == list(wall2.Group))


def _w32_stateless_proxy_restore(doc):
    """A wall whose proxy carries no state restores with an empty __dict__,
    which is what an older build's save produced (and what the 1984
    document shows: 17 walls, none migrated). Restoring must repair the
    role from the object instead of reading a missing Type, or every wall
    callback fails and the fallback migration never runs."""
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    wall.Proxy = object.__new__(walls_object._Wall)
    seg.Proxy = object.__new__(walls_object._Wall)
    path = os.path.join(tempfile.gettempdir(), "archplus_walls_stateless.FCStd")
    if os.path.exists(path):
        os.remove(path)
    doc.saveAs(path)
    FreeCAD.closeDocument(doc.Name)
    doc2 = FreeCAD.openDocument(path)
    doc2.recompute()
    wall2 = doc2.getObject("Wall")
    seg2 = wall2.Group[0] if wall2 is not None and wall2.Group else None
    h.check("W32 a stateless proxy restores its role from the object",
            wall2 is not None and seg2 is not None
            and getattr(wall2.Proxy, "Type", None) == "Wall"
            and getattr(wall2.Proxy, "Segment", None) is False
            and getattr(seg2.Proxy, "Type", None) == "Wall"
            and getattr(seg2.Proxy, "Segment", None) is True
            and seg2.Wall is wall2)
    h.check("W32 a stateless wall still builds after restore",
            seg2 is not None
            and getattr(seg2, "Shape", None) is not None
            and not seg2.Shape.isNull() and seg2.Shape.Volume > 0)
    FreeCAD.closeDocument(doc2.Name)


def _w8_placed_sketch(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    sk.Placement = FreeCAD.Placement(FreeCAD.Vector(0, 0, 2800),
                                     FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    doc.recompute()
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    bb = seg.Shape.BoundBox
    h.check("W8 placed sketch: volume and placement match the sketch",
            abs(seg.Shape.Volume - _expected_volume(300, 2800, [4000, 4000])) < 1e-3
            and abs(bb.XMin) < 1.0 and abs(bb.XMax - 4000) < 1.0
            and abs(bb.YMin + 2800) < 1.0 and abs(bb.YMax) < 1.0
            and abs(bb.ZMin - 2650) < 1.0 and abs(bb.ZMax - 5950) < 1.0,
            "bbox %s" % bb)


def _w9_align_offset(doc):
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    wall.Align = "Left"
    wall.Offset = "100 mm"
    doc.recompute()
    bb = seg.Shape.BoundBox
    h.check("W9 Left builds left of travel with offset",
            abs(seg.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(bb.YMin - 100) < 1.0 and abs(bb.YMax - 400) < 1.0,
            "bbox %s" % bb)
    wall.Align = "Right"
    doc.recompute()
    bb = seg.Shape.BoundBox
    h.check("W9 Right builds right of travel with offset",
            abs(seg.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(bb.YMin + 400) < 1.0 and abs(bb.YMax + 100) < 1.0,
            "bbox %s" % bb)
    rev = _line_sketch(doc, [((4000, 0), (0, 0), False)], name="RevPlan")
    wall2 = walls_object.makeWall(doc, sketch=rev, name="Wall2")
    wall2.Align = "Left"
    doc.recompute()
    bb = wall2.Group[0].Shape.BoundBox
    h.check("W9 Left follows the edge travel direction",
            abs(bb.YMin + 300) < 1.0 and abs(bb.YMax) < 1.0,
            "bbox %s" % bb)


def _w10_arc(doc):
    import math
    sk = doc.addObject("Sketcher::SketchObject", "ArcPlan")
    sk.addGeometry(Part.ArcOfCircle(
        Part.Circle(FreeCAD.Vector(0, 0, 0), FreeCAD.Vector(0, 0, 1), 2000),
        0.0, math.pi / 2), False)
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    area = (math.pi / 2) / 2.0 * (2150.0 ** 2 - 1850.0 ** 2)
    expected = area * 2800.0
    h.check("W10 arc wall matches the annular-sector volume",
            abs(seg.Shape.Volume - expected) < 1e-6 * expected,
            "volume %.3f vs expected %.3f" % (seg.Shape.Volume, expected))


def _w11_delete_segment(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    ext = walls_object.makeSegment(wall, name="exterior")
    ext.Edges = [(sk, ("Edge2",))]
    doc.recompute()
    h.check("W11 explicit sibling and rest child each build one edge",
            len(wall.Group) == 2
            and abs(ext.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(rest.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3)
    doc.removeObject(ext.Name)
    doc.recompute()
    h.check("W11 deleting a segment frees its edge for the rest child",
            len(wall.Group) == 1
            and abs(rest.Shape.Volume
                    - _expected_volume(300, 2800, [4000, 4000])) < 1e-3)


def _w12_closed_corner(doc):
    L, W, H = 4000.0, 300.0, 2800.0
    sk = _line_sketch(doc, [
        ((-2000, -2000), (2000, -2000), False),
        ((2000, -2000), (2000, 2000), False),
        ((2000, 2000), (-2000, 2000), False),
        ((-2000, 2000), (-2000, -2000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    expected = ((L + W) ** 2 - (L - W) ** 2) * H
    bb = seg.Shape.BoundBox
    h.check("W12 closed square: one mitered ring solid",
            len(seg.Shape.Solids) == 1
            and abs(seg.Shape.Volume - expected) < 1e-6 * expected,
            "volume %.3f expected %.3f solids %d"
            % (seg.Shape.Volume, expected, len(seg.Shape.Solids)))
    h.check("W12 closed square: bbox (L+W) per side, centered on sketch",
            abs(bb.XMin + (L + W) / 2) < 1e-3
            and abs(bb.XMax - (L + W) / 2) < 1e-3
            and abs(bb.YMin + (L + W) / 2) < 1e-3
            and abs(bb.YMax - (L + W) / 2) < 1e-3,
            "bbox %s" % bb)


def _w13_closed_align(doc):
    L, W, H = 4000.0, 300.0, 2800.0
    sk = _line_sketch(doc, [
        ((-2000, -2000), (-2000, 2000), False),
        ((-2000, 2000), (2000, 2000), False),
        ((2000, 2000), (2000, -2000), False),
        ((2000, -2000), (-2000, -2000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    wall.Align = "Left"
    doc.recompute()
    seg = wall.Group[0]
    expected = ((L + 2 * W) ** 2 - L ** 2) * H
    bb = seg.Shape.BoundBox
    h.check("W13 closed square Left: outward ring, no gaps",
            len(seg.Shape.Solids) == 1
            and abs(seg.Shape.Volume - expected) < 1e-6 * expected
            and abs(bb.XMin + (L + 2 * W) / 2) < 1e-3
            and abs(bb.XMax - (L + 2 * W) / 2) < 1e-3
            and abs(bb.YMin + (L + 2 * W) / 2) < 1e-3
            and abs(bb.YMax - (L + 2 * W) / 2) < 1e-3,
            "volume %.3f expected %.3f bbox %s"
            % (seg.Shape.Volume, expected, bb))


def _w14_view_provider(doc):
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    h.check("W14 factory-built wall and segment carry the wall view provider",
            _vp_name(wall) == "_ViewProviderWall"
            and _vp_name(seg) == "_ViewProviderWall")
    h.check("W14 view provider nests segments under the wall",
            wall.ViewObject.Proxy.claimChildren() == list(wall.Group)
            and seg.ViewObject.Proxy.claimChildren() == [])


def _w15_split_gate(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    from archplus.tools.walls import gui as walls_gui
    import FreeCADGui
    FreeCADGui.Selection.clearSelection()
    h.check("W15 split command inactive without a segment selection",
            not walls_gui.WallSplitCommand().IsActive())
    FreeCADGui.Selection.addSelection(seg)
    h.check("W15 split command active with a segment selected",
            walls_gui.WallSplitCommand().IsActive())
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(seg, "Face1")
    h.check("W15 split command active with a segment face selected",
            walls_gui.WallSplitCommand().IsActive())
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(wall)
    h.check("W15 split command active with the wall root selected",
            walls_gui.WallSplitCommand().IsActive())
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(seg, "Face1")
    h.check("W15 selection gate accepts a picked segment face",
            walls_gui.wall_segment_selected())
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(wall)
    h.check("W15 selection gate accepts the wall root (3D picks of claimed "
            "children select it)",
            walls_gui.wall_segment_selected())
    FreeCADGui.Selection.clearSelection()
    h.check("W15 selection gate rejects an empty selection",
            not walls_gui.wall_segment_selected())
    h.check("W15 view provider offers no tree context-menu entry "
            "(the split entry is toolbar-only)",
            not hasattr(walls_object._ViewProviderWall, "setupContextMenu")
            and not hasattr(wall.ViewObject.Proxy, "setupContextMenu")
            and not hasattr(seg.ViewObject.Proxy, "setupContextMenu"))


def _w16_split_ux(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (4000, 0), False),
    ], name="SplitUX")
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    import FreeCADGui
    from archplus.tools.walls import gui as walls_gui
    cmd = walls_gui.WallSplitCommand()

    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(rest)
    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        cmd.Activated()
    finally:
        FreeCAD.Console.PrintWarning = orig
    h.check("W16 split without faces warns and creates nothing",
            any("Click one or more wall faces" in m for m in captured)
            and len(wall.Group) == 1
            and abs(rest.Shape.Volume
                    - _expected_volume(300, 2800, [2000, 2000])) < 1e-3)

    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(rest, "Face1", 500.0, 0.0, 0.0)
    h.check("W16 split command active with a picked face", cmd.IsActive())
    cmd._chooseTarget = lambda sources: walls_gui.NEW_SEGMENT
    cmd.Activated()
    doc.recompute()
    new = [o for o in wall.Group if o is not rest]
    h.check("W16 picked-face split moves the picked run into a new sibling",
            len(new) == 1
            and abs(new[0].Shape.Volume
                    - _expected_volume(300, 2800, [2000])) < 1e-3
            and abs(rest.Shape.Volume
                    - _expected_volume(300, 2800, [2000])) < 1e-3)
    h.check("W16 split-created segment gets the wall view provider",
            _vp_name(new[0]) == "_ViewProviderWall")
    FreeCADGui.Selection.clearSelection()

    sk2 = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (4000, 0), False),
    ], name="SplitUX2")
    wall2 = walls_object.makeWall(doc, sketch=sk2)
    doc.recompute()
    a = walls_object.makeSegment(wall2, name="a")
    a.Edges = [(sk2, ("Edge1",))]
    a.Fallback = False
    b = walls_object.makeSegment(wall2, name="b")
    b.Edges = [(sk2, ("Edge2",))]
    doc.recompute()
    rest2 = wall2.Group[0]
    h.check("W16 two explicit segments and a dormant rest child",
            abs(a.Shape.Volume - _expected_volume(300, 2800, [2000])) < 1e-3
            and abs(b.Shape.Volume - _expected_volume(300, 2800, [2000])) < 1e-3
            and rest2.Shape.Volume < 1e-3)
    options = cmd._targetOptions([(a, ("Edge1",))])
    h.check("W16 move targets list the other top-level segments only",
            b in options and rest2 in options and a not in options)
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(a, "Face1", 500.0, 0.0, 0.0)
    cmd._chooseTarget = lambda sources: b
    cmd.Activated()
    doc.recompute()
    h.check("W16 move to existing: source empties, target joins the runs",
            a.Shape.Volume < 1e-3
            and len(b.Shape.Solids) == 1
            and abs(b.Shape.Volume
                    - _expected_volume(300, 2800, [2000, 2000])) < 1e-3)
    FreeCADGui.Selection.clearSelection()

    sk3 = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (4000, 0), False),
    ], name="SplitUX3")
    wall3 = walls_object.makeWall(doc, sketch=sk3)
    doc.recompute()
    fallback3 = wall3.Group[0]
    d = walls_object.makeSegment(wall3, name="d")
    d.Edges = [(sk3, ("Edge2",))]
    doc.recompute()
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(fallback3, "Face1", 500.0, 0.0, 0.0)
    cmd._chooseTarget = lambda sources: d
    cmd.Activated()
    doc.recompute()
    h.check("W16 moving out of a fallback source frees only the moved run",
            abs(d.Shape.Volume
                - _expected_volume(300, 2800, [2000, 2000])) < 1e-3
            and fallback3.Shape.Volume < 1e-3
            and fallback3.Fallback)
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(b, "Face1", 2500.0, 0.0, 0.0)
    FreeCADGui.Selection.addSelection(d, "Face1", 500.0, 0.0, 0.0)
    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        cmd.Activated()
    finally:
        FreeCAD.Console.PrintWarning = orig
    h.check("W16 selection across walls aborts with a warning",
            any("several walls" in m for m in captured)
            and len(b.Shape.Solids) == 1
            and abs(b.Shape.Volume
                    - _expected_volume(300, 2800, [2000, 2000])) < 1e-3
            and abs(d.Shape.Volume
                    - _expected_volume(300, 2800, [2000, 2000])) < 1e-3)
    FreeCADGui.Selection.clearSelection()

    sk4 = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (4000, 0), False),
    ], name="SplitUX4")
    wall4 = walls_object.makeWall(doc, sketch=sk4)
    doc.recompute()
    a4 = walls_object.makeSegment(wall4, name="a4")
    a4.Edges = [(sk4, ("Edge1",))]
    a4.Fallback = False
    b4 = walls_object.makeSegment(wall4, name="b4")
    b4.Edges = [(sk4, ("Edge2",))]
    doc.recompute()
    fallback4 = wall4.Group[0]
    pnt = _facePoint(a4)
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(wall4, "Face1", pnt.x, pnt.y, pnt.z)
    h.check("W16 split command active with a picked root face", cmd.IsActive())
    cmd._chooseTarget = lambda sources: walls_gui.NEW_SEGMENT
    cmd.Activated()
    doc.recompute()
    new4 = [o for o in wall4.Group
            if o is not fallback4 and o is not a4 and o is not b4]
    h.check("W16 root-face pick resolves to the owning segment and splits",
            len(new4) == 1
            and abs(new4[0].Shape.Volume
                    - _expected_volume(300, 2800, [2000])) < 1e-3
            and a4.Shape.Volume < 1e-3
            and abs(b4.Shape.Volume
                    - _expected_volume(300, 2800, [2000])) < 1e-3)
    FreeCADGui.Selection.clearSelection()

    sk5 = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (2000, 2000), False),
        ((2000, 2000), (0, 2000), False),
        ((0, 2000), (0, 0), False),
    ], name="SplitUX5")
    wall5 = walls_object.makeWall(doc, sketch=sk5)
    doc.recompute()
    a5 = walls_object.makeSegment(wall5, name="a5")
    a5.Edges = [(sk5, ("Edge1",))]
    a5.Fallback = False
    b5 = walls_object.makeSegment(wall5, name="b5")
    b5.Edges = [(sk5, ("Edge2",))]
    b5.Fallback = False
    doc.recompute()
    fallback5 = wall5.Group[0]
    p_a = _facePoint(a5)
    p_b = _facePoint(b5)
    FreeCADGui.Selection.addSelection(wall5, "Face1", p_a.x, p_a.y, p_a.z)
    FreeCADGui.Selection.addSelection(wall5, "Face2", p_b.x, p_b.y, p_b.z)
    cmd._chooseTarget = lambda sources: walls_gui.NEW_SEGMENT
    cmd.Activated()
    doc.recompute()
    new5 = [o for o in wall5.Group
            if o is not fallback5 and o is not a5 and o is not b5]
    h.check("W16 two root faces resolve to their own segments",
            len(new5) == 2
            and a5.Shape.Volume < 1e-3
            and b5.Shape.Volume < 1e-3
            and abs(sum(o.Shape.Volume for o in new5)
                    - 2 * _expected_volume(300, 2800, [2000])) < 1e-3)
    FreeCADGui.Selection.clearSelection()


def _facePoint(seg):
    """An interior point of the segment's largest face: well away from
    shared seams, where two segments' faces coincide and a pick point
    cannot distinguish them."""
    return max(seg.Shape.Faces, key=lambda f: f.Area).CenterOfGravity


def _segment_claims(seg):
    out = []
    for _link, subs in getattr(seg, "Edges", None) or []:
        out.extend(subs)
    return out


def _w18_segment_miter(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (1000, 0), False),
        ((1000, 0), (1000, 1000), False),
        ((1000, 1000), (0, 1000), False),
        ((0, 1000), (0, 0), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    walls_object.splitSegment(rest, ["Edge2"])
    doc.recompute()
    segs = walls_object.all_segments(wall)
    seg_new = [s for s in segs if _segment_claims(s) == ["Edge2"]][0]
    seg_rest = [s for s in segs if s is not seg_new][0]
    height = 2800.0
    h.check("W18 split corner builds valid solids",
            seg_new.Shape.isValid() and seg_rest.Shape.isValid())
    h.check("W18 split segment volume is exact",
            abs(seg_new.Shape.Volume - 300000.0 * height) < 1.0)
    h.check("W18 rest volume is exact",
            abs(seg_rest.Shape.Volume - 900000.0 * height) < 1.0)
    common = seg_new.Shape.common(seg_rest.Shape).Volume
    h.check("W18 corner seam leaves no overlap", common < 1e-6,
            detail="overlap volume %s" % common)
    empty = 0
    for gx in range(-4, 5):
        for gy in range(-4, 5):
            p = FreeCAD.Vector(1000 + gx * 25.0, gy * 25.0, height / 2.0)
            if not (seg_new.Shape.isInside(p, 1e-7, True)
                    or seg_rest.Shape.isInside(p, 1e-7, True)):
                empty += 1
    h.check("W18 corner region has no gap", empty == 0,
            detail="%d empty grid points" % empty)


def _w19_mixed_width_miter(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (1000, 0), False),
        ((1000, 0), (1000, 1000), False),
        ((1000, 1000), (0, 1000), False),
        ((0, 1000), (0, 0), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    walls_object.splitSegment(rest, ["Edge2"])
    doc.recompute()
    segs = walls_object.all_segments(wall)
    seg_new = [s for s in segs if _segment_claims(s) == ["Edge2"]][0]
    seg_rest = [s for s in segs if s is not seg_new][0]
    seg_new.Width = 200
    doc.recompute()
    height = 2800.0
    h.check("W19 narrowed segment volume is exact",
            abs(seg_new.Shape.Volume - 200000.0 * height) < 1.0)
    h.check("W19 rest area is invariant to the neighbor width",
            abs(seg_rest.Shape.Volume - 900000.0 * height) < 1.0)
    common = seg_new.Shape.common(seg_rest.Shape).Volume
    h.check("W19 mixed-width seam leaves no overlap", common < 1e-6,
            detail="overlap volume %s" % common)
    slant = (seg_new.Shape.isInside(FreeCAD.Vector(1060, -80, height / 2.0),
                                    1e-7, True)
             and seg_rest.Shape.isInside(FreeCAD.Vector(940, 80, height / 2.0),
                                         1e-7, True)
             and not seg_rest.Shape.isInside(
                 FreeCAD.Vector(1060, -80, height / 2.0), 1e-7, True)
             and not seg_new.Shape.isInside(
                 FreeCAD.Vector(940, 80, height / 2.0), 1e-7, True))
    h.check("W19 seam slant gives the wider segment the larger share",
            slant)
    seg_new.Width = 300
    doc.recompute()
    h.check("W19 width restore rebuilds both sides of the seam",
            abs(seg_new.Shape.Volume - 300000.0 * height) < 1.0
            and abs(seg_rest.Shape.Volume - 900000.0 * height) < 1.0)


def _w20_butt_fallbacks(doc):
    sk = _line_sketch(doc, [((0, 0), (1000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    rest = wall.Group[0]
    h.check("W20 open sketch end builds a butt-ended band",
            rest.Shape.isValid()
            and abs(rest.Shape.Volume - 300000.0 * 2800.0) < 1.0)
    sk2 = _line_sketch(doc, [
        ((0, 0), (1000, 0), False),
        ((1000, 0), (1000, 1000), False),
        ((1000, 0), (2000, -500), False),
    ], name="TPlan")
    wall2 = walls_object.makeWall(doc, sketch=sk2)
    doc.recompute()
    rest2 = wall2.Group[0]
    walls_object.splitSegment(rest2, ["Edge2"])
    walls_object.splitSegment(rest2, ["Edge3"])
    doc.recompute()
    segs = walls_object.all_segments(wall2)
    expected = sorted([300.0 * 1000.0 * 2800.0,
                       300.0 * 1000.0 * 2800.0,
                       300.0 * 1118.0339878225 * 2800.0])
    got = sorted(s.Shape.Volume for s in segs)
    ok = (len(segs) == 3
          and all(s.Shape.isValid() for s in segs)
          and all(abs(g - e) < 2.0 for g, e in zip(got, expected)))
    h.check("W20 three segments at one vertex keep exact butt bands", ok,
            detail="volumes %s" % [round(s.Shape.Volume, 1) for s in segs])


def _w21_segment_panel_toggle(doc):
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    from archplus.tools.walls import gui as walls_gui
    from archplus.common import widgets
    panel = walls_gui.WallSegmentTaskPanel(wall.Group[0])
    try:
        h.check("W21 width field starts disabled while inheriting",
                not panel.width.isEnabled())
        panel.overrideW.setChecked(True)
        h.check("W21 checking the override enables the field immediately",
                panel.width.isEnabled())
        h.check("W21 the field pre-fills with the inherited value",
                abs(widgets.mm(panel.width) - 300.0) < 1e-6)
        panel.overrideW.setChecked(False)
        h.check("W21 unchecking disables the field again",
                not panel.width.isEnabled())
    finally:
        panel.reject()


def _pump():
    from PySide import QtWidgets
    for _ in range(20):
        QtWidgets.QApplication.processEvents()


def _w22_tree_select_faces(doc):
    import FreeCADGui
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    FreeCADGui.Selection.clearSelection()
    _pump()
    FreeCADGui.Selection.addSelection(seg)
    _pump()
    sel = [s for s in FreeCADGui.Selection.getSelectionEx()
           if s.Object is seg]
    h.check("W22 a tree click on a segment selects all its faces",
            len(sel) == 1
            and len(sel[0].SubElementNames) == len(seg.Shape.Faces))
    FreeCADGui.Selection.clearSelection()
    _pump()
    sel2 = [s for s in FreeCADGui.Selection.getSelectionEx()
            if s.Object is seg]
    h.check("W22 deselecting clears the face selection", not sel2)


def _w23_pick_redirect(doc):
    import FreeCADGui
    sk = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (2000, 2000), False),
        ((2000, 2000), (0, 2000), False),
        ((0, 2000), (0, 0), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    a = walls_object.makeSegment(wall, name="a")
    a.Edges = [(sk, ("Edge1",))]
    a.Fallback = False
    b = walls_object.makeSegment(wall, name="b")
    b.Edges = [(sk, ("Edge2",))]
    b.Fallback = False
    doc.recompute()
    p_a = _facePoint(a)
    FreeCADGui.Selection.clearSelection()
    _pump()
    FreeCADGui.Selection.addSelection(wall, "Face1",
                                      p_a.x, p_a.y, p_a.z)
    _pump()
    objs = {s.Object: list(s.SubElementNames)
            for s in FreeCADGui.Selection.getSelectionEx()}
    h.check("W23 a 3D pick selects the owning segment, not the wall",
            a in objs and objs[a] and wall not in objs)
    h.check("W23 the redirected pick keeps exactly the picked face",
            a in objs and len(objs[a]) == 1)
    ok = walls_object.addFaceHighlight(
        b.ViewObject, walls_object.PREVIEW_HIGHLIGHT,
        (0.95, 0.55, 0.10), 0.55)
    present = [ch for ch in (b.ViewObject.RootNode.getChildren() or [])
               if ch.getName() == walls_object.PREVIEW_HIGHLIGHT]
    walls_object.removeFaceHighlight(
        b.ViewObject, walls_object.PREVIEW_HIGHLIGHT)
    h.check("W23 the picker preview overlay still works",
            ok and len(present) == 1)
    walls_object.splitSegment(a, ["Edge1"])
    doc.recompute()
    c = [o for o in walls_object.all_segments(wall)
         if o is not a and o is not b and not o.Fallback][0]
    p_c = _facePoint(c)
    FreeCADGui.Selection.clearSelection()
    _pump()
    FreeCADGui.Selection.addSelection(wall, "Face14",
                                      p_c.x, p_c.y, p_c.z)
    _pump()
    objs2 = {s.Object: list(s.SubElementNames)
             for s in FreeCADGui.Selection.getSelectionEx()}
    h.check("W23 an aggregate face index still redirects after a split",
            c in objs2 and wall not in objs2
            and objs2[c] and objs2[c][0].startswith("Face"))
    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W23 the redirect does not resurrect after deselection",
            not FreeCADGui.Selection.getSelectionEx())


def _overlayNodes(seg):
    node = seg.ViewObject.RootNode
    return [ch for ch in (node.getChildren() or [])
            if ch.getName() == walls_object.FACE_HIGHLIGHT]


def _overlayCoords(seg):
    """Vertices drawn by the face highlight overlay (0 if absent)."""
    for node in _overlayNodes(seg):
        for ch in node.getChildren() or []:
            if str(ch.getTypeId().getName()).endswith("Coordinate3"):
                return ch.point.getNum()
    return 0


def _faceCoordCount(obj, subs):
    import Part
    faces = [obj.Shape.getElement(s) for s in subs]
    shape = Part.makeCompound(faces) if len(faces) > 1 else faces[0]
    return len(shape.tessellate(0.5)[0])


def _w24_click_highlight(doc):
    import FreeCADGui
    sk = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (2000, 2000), False),
        ((2000, 2000), (0, 2000), False),
        ((0, 2000), (0, 0), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    a = walls_object.makeSegment(wall, name="a")
    a.Edges = [(sk, ("Edge1",))]
    a.Fallback = False
    b = walls_object.makeSegment(wall, name="b")
    b.Edges = [(sk, ("Edge2",))]
    b.Fallback = False
    doc.recompute()

    # FreeCAD's face tint is unreliable for a selected group child, so
    # every selected face of a segment is drawn by the overlay — exactly
    # the selected faces, nothing more.
    p_a = _facePoint(a)
    FreeCADGui.Selection.clearSelection()
    _pump()
    FreeCADGui.Selection.addSelection(wall, "Face1",
                                      p_a.x, p_a.y, p_a.z)
    _pump()
    objs = {s.Object: list(s.SubElementNames)
            for s in FreeCADGui.Selection.getSelectionEx()}
    picked = objs[a][0] if a in objs and objs[a] else None
    h.check("W24 a face pick keeps the redirect to the owning segment",
            picked is not None and wall not in objs)
    h.check("W24 the picked face is drawn by the highlight overlay",
            _overlayCoords(a) == _faceCoordCount(a, [picked]),
            "overlay=%d expected=%d" % (_overlayCoords(a),
                                        _faceCoordCount(a, [picked])))
    h.check("W24 the unpicked segment stays unlit", not _overlayNodes(b))

    # a second, ctrl-clicked face joins the overlay
    other = "Face2" if picked != "Face2" else "Face1"
    FreeCADGui.Selection.addSelection(a, other)
    _pump()
    h.check("W24 a second face joins the highlight overlay",
            _overlayCoords(a) == _faceCoordCount(a, sorted([picked,
                                                            other])),
            "overlay=%d expected=%d"
            % (_overlayCoords(a),
               _faceCoordCount(a, sorted([picked, other]))))

    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W24 deselecting drops the highlight overlay",
            not _overlayNodes(a))

    # Edge picks land on the owning segment with its local edge name and
    # keep the native edge tint; no face overlay is stacked for them.
    from archplus.tools.walls import gui as walls_gui
    target = FreeCAD.Vector(1000, -150, 2800)
    edges = list(a.Shape.Edges)
    e = min(edges, key=lambda e: e.CenterOfGravity.sub(target).Length)
    p_e = e.CenterOfGravity
    h.check("W24 the test targets the top-front edge midpoint",
            p_e.sub(target).Length < 1e-6 and e.Length > 1500)
    h.check("W24 the nearest-edge resolver finds the picked edge",
            walls_gui._nearestEdgeName(a, p_e)
            == "Edge%d" % (edges.index(e) + 1))
    FreeCADGui.Selection.clearSelection()
    _pump()
    FreeCADGui.Selection.addSelection(wall, "Edge1",
                                      p_e.x, p_e.y, p_e.z)
    _pump()
    objs = {s.Object: list(s.SubElementNames)
            for s in FreeCADGui.Selection.getSelectionEx()}
    h.check("W24 an edge pick lands on the owning segment's edge",
            a in objs and objs[a] and wall not in objs
            and objs[a][0].startswith("Edge"))
    h.check("W24 an edge pick carries no face overlay",
            not _overlayNodes(a))

    # A tree click selects every face; the overlay carries the full set
    # because the native tint cannot be relied on for group children.
    FreeCADGui.Selection.clearSelection()
    _pump()
    FreeCADGui.Selection.addSelection(a)
    _pump()
    sel = [s for s in FreeCADGui.Selection.getSelectionEx()
           if s.Object is a]
    h.check("W24 a tree click still selects every face",
            len(sel) == 1
            and len(sel[0].SubElementNames) == len(a.Shape.Faces))
    h.check("W24 the tree-click overlay covers every face",
            _overlayCoords(a) == _faceCoordCount(
                a, sorted(sel[0].SubElementNames)))
    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W24 clearing drops the tree-click overlay",
            not _overlayNodes(a))



def _w25_selection_dims(doc):
    import FreeCADGui
    from pivy import coin
    from archplus.tools.walls import dims
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    vobj = seg.ViewObject

    def dim_nodes():
        return [ch for ch in (vobj.RootNode.getChildren() or [])
                if ch.getName() == dims.DIM_NODE]

    def label_parts():
        named = dim_nodes()
        if not named:
            return None, None

        def flat(nodes):
            out = []
            for n in (nodes or []):
                out.append(n)
                out.extend(flat(n.getChildren()))
            return out

        # labels live in their own nested SoSeparator (run-aligned frame)
        kids = flat(named[0].getChildren())
        texts = [ch for ch in kids if isinstance(ch, coin.SoText3)]
        trans = [ch for ch in kids if isinstance(ch, coin.SoMatrixTransform)]
        if not texts or not trans:
            return None, None
        return str(texts[0].string[0]), trans[0].matrix.getValue()[3][2]

    expected = FreeCAD.Units.Quantity(4000.0, FreeCAD.Units.Length).UserString
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(seg)
    _pump()
    text, z = label_parts()
    h.check("W25 selecting a segment draws the length dim",
            len(dim_nodes()) == 1 and text == expected,
            detail="text=%r" % text)
    h.check("W25 the label rides above the wall top",
            z is not None and abs(z - 2820.0) < 1e-6, detail="z=%r" % z)
    coords = [ch for ch in (dim_nodes()[0].getChildren() if dim_nodes() else [])
              if isinstance(ch, coin.SoCoordinate3)]
    h.check("W25 the dim line and ticks carry points",
            bool(coords) and coords[0].point.getNum() >= 6)
    seg.Height = 2000
    doc.recompute()
    text, z = label_parts()
    h.check("W25 the dim tracks reflows",
            z is not None and abs(z - 2020.0) < 1e-6, detail="z=%r" % z)
    seg.Height = 2800
    doc.recompute()
    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W25 deselecting removes the dim", len(dim_nodes()) == 0)
    pnt = seg.Shape.getElement("Face1").CenterOfGravity
    FreeCADGui.Selection.addSelection(wall, "Face1",
                                      pnt.x, pnt.y, pnt.z)
    _pump()
    h.check("W25 a picked wall face dims its owning segment",
            len(dim_nodes()) == 1)
    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W25 clearing drops it again", len(dim_nodes()) == 0)


def _w26_square_wall_dims(doc):
    """The reported regression: a closed square wall is one chain, so the
    old dim drew the perimeter. Whole-select must dim each side (one run
    per face); picking one face must dim only that side."""
    import FreeCADGui
    from pivy import coin
    from archplus.tools.walls import dims
    sk = _line_sketch(doc, [
        ((0, 0), (2000, 0), False),
        ((2000, 0), (2000, 2000), False),
        ((2000, 2000), (0, 2000), False),
        ((0, 2000), (0, 0), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    vobj = seg.ViewObject

    def dim_node():
        named = [ch for ch in (vobj.RootNode.getChildren() or [])
                 if ch.getName() == dims.DIM_NODE]
        return named[0] if named else None

    def labels():
        node = dim_node()
        if node is None:
            return []
        out = []
        for label in node.getChildren() or []:
            for ch in label.getChildren() or []:
                if isinstance(ch, coin.SoText3):
                    out.append(str(ch.string[0]))
        return out

    expected = FreeCAD.Units.Quantity(2000.0,
                                      FreeCAD.Units.Length).UserString
    FreeCADGui.Selection.clearSelection()
    FreeCADGui.Selection.addSelection(seg)
    _pump()
    texts = labels()
    h.check("W26 a square wall dims every run when fully selected",
            len(texts) == 4 and all(t == expected for t in texts),
            detail="labels=%r" % texts)
    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W26 deselecting clears the square's dims", dim_node() is None)
    # one side's face pick dims only that side: the face nearest the
    # target point is that side's own outer/inner face
    target = FreeCAD.Vector(1000.0, -150.0, 1400.0)  # on the side's face
    best, best_dist = None, None
    for i in range(1, len(seg.Shape.Faces) + 1):
        cog = seg.Shape.getElement("Face%d" % i).CenterOfGravity
        dist = cog.distanceToPoint(target)
        if best_dist is None or dist < best_dist:
            best, best_dist = i, dist
    FreeCADGui.Selection.addSelection(wall, "Face%d" % best,
                                      target.x, target.y, target.z)
    _pump()
    texts = labels()
    h.check("W26 a picked face dims only its own run",
            len(texts) == 1 and texts == [expected],
            detail="labels=%r" % texts)
    FreeCADGui.Selection.clearSelection()
    _pump()
    h.check("W26 clearing drops the single dim", dim_node() is None)


def _w27_fallback_migration(doc):
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    seg.Fallback = False
    seg.addProperty("App::PropertyBool", "Rest", "Wall",
                    "Claim every sketch edge no other segment claims "
                    "(one per wall)")
    seg.Rest = True
    seg.removeProperty("Fallback")
    doc.recompute()
    import tempfile
    path = os.path.join(tempfile.gettempdir(),
                        "archplus_walls_migration.FCStd")
    if os.path.exists(path):
        os.remove(path)
    doc.saveAs(path)
    FreeCAD.closeDocument(doc.Name)
    doc2 = FreeCAD.openDocument(path)
    doc2.recompute()
    wall2 = doc2.getObject("Wall")
    seg2 = wall2.Group[0] if wall2 is not None and wall2.Group else None
    # Only the flag move is asserted: a synthetic pre-rename document saved by
    # new code carries an empty (never-built) shape, and migration deliberately
    # preserves saved shapes — a real pre-rename document keeps its volume.
    h.check("W27 pre-rename Rest flag migrates to Fallback on restore",
            seg2 is not None
            and seg2.Fallback
            and "Rest" not in seg2.PropertiesList)
    FreeCAD.closeDocument(doc2.Name)


def _w28_mixed_direction_chain(doc):
    """Real sketches store edges in mixed directions; the mitered chain
    build must normalize them into one traversal instead of falling back
    to per-edge butt ends."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
        ((4000, 0), (4000, 3000), False),
        ((0, 3000), (0, 0), False),
    ], name="MixedDirs")
    wall = walls_object.makeWall(doc, sketch=sk)
    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        doc.recompute()
    finally:
        FreeCAD.Console.PrintWarning = orig
    seg = wall.Group[0]
    # Centered ring: the band straddles each centerline, so the mitered
    # corners reach (L+W) x (D+W) outside and (L-W) x (D-W) inside — the
    # same convention W12 asserts (the old expectation multiplied the ring
    # band area by the thickness again, which no geometry can satisfy).
    length, depth, width, height = 4000.0, 3000.0, 300.0, 2800.0
    volume = ((length + width) * (depth + width)
              - (length - width) * (depth - width)) * height
    h.check("W28 mixed-direction chain miters without fallback",
            abs(seg.Shape.Volume - volume) < 1e-6 * volume
            and len(seg.Shape.Solids) == 1
            and not any("travel direction" in m for m in captured),
            "volume %.3f expected %.3f solids %d warnings %r"
            % (seg.Shape.Volume, volume, len(seg.Shape.Solids), captured))
    bb = seg.Shape.BoundBox
    h.check("W28 mitered corners reach half a width past the sketch",
            abs(bb.XMin + width / 2) < 1e-3
            and abs(bb.YMin + width / 2) < 1e-3
            and abs(bb.XMax - (length + width / 2)) < 1e-3
            and abs(bb.YMax - (depth + width / 2)) < 1e-3,
            "bbox %s" % bb)


def _w29_branched_plan(doc):
    """A floor plan branches: partitions join the ring, so the claim set
    is no single path. chain_splits must cut it into simple chains and
    every piece must offset without falling back to butt ends."""
    sk = _line_sketch(doc, [
        ((4000, 0), (0, 0), False),
        ((4000, 0), (8000, 0), False),
        ((8000, 0), (8000, 5000), False),
        ((0, 5000), (8000, 5000), False),
        ((0, 5000), (0, 0), False),
        ((4000, 2500), (4000, 0), False),
    ], name="Branched")
    wall = walls_object.makeWall(doc, sketch=sk)
    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        doc.recompute()
    finally:
        FreeCAD.Console.PrintWarning = orig
    seg = wall.Group[0]
    # Ring band is mitred (perimeter x width); the partition band gets
    # seam-trimmed to the ring centreline, so it overlaps the ring band by
    # a half-width column instead of a full one.
    volume = 300.0 * 2800.0 * (2.0 * (8000.0 + 5000.0) + 2500.0) \
        - 0.5 * 300.0 * 300.0 * 2800.0
    top = [f for f in seg.Shape.Faces
           if abs(f.BoundBox.ZMin - seg.Shape.BoundBox.ZMax) < 1e-6
           and abs(f.BoundBox.ZMax - seg.Shape.BoundBox.ZMax) < 1e-6]
    h.check("W29 branched plan builds mitered without fallback",
            abs(seg.Shape.Volume - volume) < 1e-3
            and len(seg.Shape.Solids) == 1
            and len(top) == 1
            and not any("mitered chain build failed" in m for m in captured))


def _w30_move_onto_fallback(doc):
    """Moving faces onto the fallback hands their runs back to it. The
    fallback builds them again and stores no claim of its own: a stored list
    is discarded by the claim resolver, which then reports it on every
    recompute — the state the Split/move command used to leave behind."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ], name="FallbackMove")
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    fallback = wall.Group[0]
    ext = walls_object.makeSegment(wall, name="exterior")
    ext.Edges = [(sk, ("Edge1",))]
    doc.recompute()
    h.check("W30 the explicit segment starts with the moved run",
            abs(ext.Shape.Volume - _expected_volume(300, 2800, [4000])) < 1e-3)
    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        walls_object.moveSegmentEdges(ext, fallback, ["Edge1"])
        doc.recompute()
    finally:
        FreeCAD.Console.PrintWarning = orig
    h.check("W30 moving faces onto the fallback stores no claim",
            not (fallback.Edges or []))
    h.check("W30 the fallback builds the moved run again",
            abs(fallback.Shape.Volume
                - _expected_volume(300, 2800, [4000, 4000])) < 1e-3
            and abs(ext.Shape.Volume) < 1e-9)
    h.check("W30 no ignored-claim warning follows the move",
            not any("ignores its explicit edges" in m for m in captured))


def _w31_move_off_fallback(doc):
    """Moving faces OFF a fallback forgets them there.

    A fallback's own claim list is dormant while it IS the fallback - the
    resolver ignores it and warns about it - so leaving moved edges behind
    in that list looks harmless. It is a trap: the next time the fallback
    moves to another segment the list wakes up, collides with the segment
    that already took those edges, and the run builds NOWHERE (the state a
    real document was found in: a run missing from the wall, reported as
    "claimed by several segments")."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ], name="FallbackOff")
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    fallback = wall.Group[0]
    # A segment that carries a claim and is then made the fallback: its list
    # is ignored from here on, and it builds everything unclaimed again.
    fallback.Edges = [(sk, ("Edge1",))]
    ext = walls_object.makeSegment(wall, name="exterior")
    doc.recompute()
    h.check("W31 a dormant claim does not stop the fallback building both runs",
            abs(fallback.Shape.Volume
                - _expected_volume(300, 2800, [4000, 4000])) < 1e-3
            and abs(ext.Shape.Volume) < 1e-9)

    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        walls_object.moveSegmentEdges(fallback, ext, ["Edge1"])
        doc.recompute()
    finally:
        FreeCAD.Console.PrintWarning = orig
    h.check("W31 moving a run off the fallback drops it there",
            "Edge1" not in [s for _link, subs in (fallback.Edges or [])
                            for s in subs]
            and abs(ext.Shape.Volume
                    - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(fallback.Shape.Volume
                    - _expected_volume(300, 2800, [4000])) < 1e-3)

    # The fallback moves to a third segment, so both of these build again.
    third = walls_object.makeSegment(wall, name="third")
    third.Fallback = True
    fallback.Fallback = False
    captured = []
    FreeCAD.Console.PrintWarning = captured.append
    try:
        doc.recompute()
    finally:
        FreeCAD.Console.PrintWarning = orig
    h.check("W31 no conflicting-claim warning after the fallback moves",
            not any("claimed by several segments" in m for m in captured))
    h.check("W31 each run builds exactly once",
            abs(ext.Shape.Volume
                - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(third.Shape.Volume
                    - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(fallback.Shape.Volume) < 1e-9,
            "ext=%.0f third=%.0f fallback=%.0f"
            % (ext.Shape.Volume, third.Shape.Volume, fallback.Shape.Volume))


def _w33_fused_root(doc):
    """The root's Fuse flag: off leaves the root shape-less (as before), on
    gives it the segments' geometry as one fused body that follows every
    edit below it — a width, a sibling segment, an opening — and keeps
    answering Part.getShape while the wall is hidden, which is the read
    Part's Union (BIM Fuse) makes. A hidden, shape-less root answers
    nothing there: that is why the flag exists, not a bug in the fuse."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    fallback = wall.Group[0]
    h.check("W33 Fuse is declared on the root only, off by default",
            "Fuse" in wall.PropertiesList and wall.Fuse is False
            and "Fuse" not in fallback.PropertiesList)
    h.check("W33 with Fuse off the root carries no shape",
            wall.Shape.isNull())

    wall.Fuse = True
    doc.recompute()
    h.check("W33 the body is the segments' own geometry, fused",
            not wall.Shape.isNull() and wall.Shape.isValid()
            and abs(wall.Shape.Volume - fallback.Shape.Volume) < 1e-3,
            "root=%.1f segments=%.1f"
            % (wall.Shape.Volume, fallback.Shape.Volume))

    wall.Width = "400 mm"
    doc.recompute()
    h.check("W33 the body follows a change made above it",
            abs(wall.Shape.Volume - fallback.Shape.Volume) < 1e-3
            and abs(wall.Shape.Volume
                    - _expected_volume(400, 2800, [4000, 4000])) < 1e-3,
            "root=%.1f segments=%.1f"
            % (wall.Shape.Volume, fallback.Shape.Volume))

    ext = walls_object.makeSegment(wall, name="exterior")
    ext.Edges = [(sk, ("Edge1",))]
    doc.recompute()
    unhosted = fallback.Shape.Volume + ext.Shape.Volume
    h.check("W33 a new sibling segment joins the body",
            abs(wall.Shape.Volume - unhosted) < 1e-3,
            "root=%.1f parts=%.1f" % (wall.Shape.Volume, unhosted))

    from archplus.tools.windows import gui as wg
    from archplus.tools.windows import object as wo
    spec = dict(shape="Rectangular", operation="Fixed", width=1000,
                height=1000, frameWidth=50, sashThk=45, frameDepth=100,
                swingSide="Left", swingDir="Inward", panelPos="Front")
    wsk, wp = wg._makeWindowGeometry(spec)
    win = wo.makeWindow(wsk, 1000, 1000, wp, name="Win")
    wsk.Placement = FreeCAD.Placement(
        FreeCAD.Vector(1500, 0, 0),
        FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    win.Hosts = [wall]
    wall.Subtractions = [win]
    doc.recompute()
    cut = fallback.Shape.Volume + ext.Shape.Volume
    h.check("W33 a hosted opening cuts the body too",
            cut < unhosted - 1000 * 400 * 1000 * 0.25
            and abs(wall.Shape.Volume - cut) < 1e-3,
            "root=%.1f segments=%.1f unhosted=%.1f"
            % (wall.Shape.Volume, cut, unhosted))

    body = wall.Shape.Volume
    wall.Visibility = False
    read = Part.getShape(wall)
    h.check("W33 a hidden fused root still answers Part.getShape",
            not read.isNull() and abs(read.Volume - body) < 1e-3,
            "read=%.1f body=%.1f" % (read.Volume, body))

    wall.Fuse = False
    doc.recompute()
    h.check("W33 Fuse off drops the body again",
            wall.Shape.isNull() and Part.getShape(wall).isNull())
    wall.Fuse = True
    doc.recompute()
    h.check("W33 the body rebuilds from hidden segments too",
            not wall.Shape.isNull() and abs(wall.Shape.Volume - body) < 1e-3,
            "root=%.1f body=%.1f" % (wall.Shape.Volume, body))
    wall.Visibility = True
    doc.recompute()


def _w34_element_map(doc):
    """Wall sub-elements carry element maps, so a reference stored by mapped
    name resolves back to the same face after a rebuild that keeps the runs'
    structure — what an index-only shape cannot do, and the reason a stored
    dimension or boolean can survive a wall edit. The name comes from the
    runs' own sketch edges (object._runTag), and the fused root body maps
    through the segments' own tags."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    h.check("W34 the segment's shape carries an element map",
            len(seg.Shape.ElementMap) > 0,
            "%d entries" % len(seg.Shape.ElementMap))

    index, face = sorted(((i + 1, f) for i, f in enumerate(seg.Shape.Faces)),
                         key=lambda pair: -pair[1].CenterOfMass.z)[0]
    stored = seg.Shape.getElementMappedName("Face%d" % index)
    h.check("W34 the top face has a mapped name of its own",
            bool(stored) and face.normalAt(0, 0).z > 0.99, repr(stored))

    wall.Width = "400 mm"
    doc.recompute()
    try:
        got = seg.Shape.getElement(stored)
    except Exception as exc:
        got = None
        detail = "raised %r" % (exc,)
    else:
        detail = "area=%.0f centroid=%s" % (got.Area, got.CenterOfMass)
    h.check("W34 the mapped name still means that face after a width change",
            got is not None and got.ShapeType == "Face"
            and got.normalAt(0, 0).z > 0.99
            and abs(got.CenterOfMass.x - face.CenterOfMass.x) < 1e-6
            and abs(got.CenterOfMass.y - face.CenterOfMass.y) < 1e-6
            and abs(got.Area - 400 * 4000) < 1e-3,
            detail)

    wall.Fuse = True
    doc.recompute()
    h.check("W34 the fused root body maps its elements too",
            len(wall.Shape.ElementMap) > 0
            and abs(wall.Shape.Volume - seg.Shape.Volume) < 1e-3,
            "%d entries" % len(wall.Shape.ElementMap))


def _w35_body_hidden_in_view(doc):
    """A fused root's body is the segments' geometry, so drawn normally it
    doubles every face of the wall in the 3D view — and the segments are the
    ones that have to stay visible, because the face highlights and the
    selection dims are drawn on their view objects. The root's view provider
    draws the body as a transparent, edge-free surface instead, leaving what
    the drawings and exports read untouched."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    seg = wall.Group[0]
    wall.ViewObject.Transparency = 0
    wall.Fuse = True
    doc.recompute()
    h.check("W35 the fused body is kept out of the 3D view",
            wall.ViewObject.Transparency == 100
            and wall.ViewObject.DisplayMode == "Shaded"
            and seg.ViewObject.isVisible()
            and not wall.Shape.isNull(),
            "transparency=%s mode=%s seg visible=%s"
            % (wall.ViewObject.Transparency, wall.ViewObject.DisplayMode,
               seg.ViewObject.isVisible()))
    wall.ViewObject.Visibility = False
    wall.ViewObject.Visibility = True
    h.check("W35 showing the wall shows the segments, not the body",
            seg.ViewObject.isVisible()
            and wall.ViewObject.Transparency == 100)
    wall.Fuse = False
    doc.recompute()
    h.check("W35 Fuse off leaves the segments as the wall's geometry",
            wall.Shape.isNull() and seg.ViewObject.isVisible())


def _w36_openings_claimed_once(doc):
    """Every hosted opening is mirrored into each segment's Subtractions so
    the dependency graph re-runs the segment when one of them moves. The tree
    must still show an opening once — under the wall it is hosted on — and not
    again under every segment."""
    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    doc.recompute()
    from archplus.tools.doors import gui as dgui
    from archplus.tools.doors import object as dobj
    spec = dict(operation="Single swing", panelStyle="Solid", width=900.0,
                height=2100.0, frameWidth=70.0, panelThk=45.0,
                frameDepth=100.0, swingSide="Left", swingDir="Inward",
                panelPos="Centered")
    dsketch, parts = dgui._makeDoorGeometry(spec)
    door = dobj.makeWindow(dsketch, 900.0, 2100.0, parts, name="TreeDoor")
    dsketch.Placement = FreeCAD.Placement(
        FreeCAD.Vector(1500, 0, 0),
        FreeCAD.Rotation(FreeCAD.Vector(1, 0, 0), 90))
    door.Hosts = [wall]
    doc.recompute()
    seg = wall.Group[0]
    h.check("W36 the opening is mirrored into the segment's Subtractions",
            door in list(getattr(seg, "Subtractions", None) or []))
    h.check("W36 the tree claims the opening once, by the wall",
            door in (wall.ViewObject.Proxy.claimChildren() or [])
            and door not in (seg.ViewObject.Proxy.claimChildren() or []),
            "wall=%s segment=%s"
            % ([o.Name for o in (wall.ViewObject.Proxy.claimChildren() or [])],
               [o.Name for o in (seg.ViewObject.Proxy.claimChildren() or [])]))


def _w37_stale_claim_repair(doc):
    """A claim the sketch cannot resolve is ignored at build time *and*
    warned about on every recompute, so a restored wall takes them out once —
    without moving the geometry, since a dropped claim was building nothing.

    The noisy segment is a plain sibling, not the fallback: a fallback's own
    claims are dropped by `resolve_claims` (it builds everything unclaimed
    instead), so it could not show what the repair does either way.
    """
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    seg = walls_object.makeSegment(wall, name="noisy")
    seg.Edges = [(sk, ("Edge1", "edge1", "Edge9", "9"))]
    doc.recompute()
    claims = [sub for _link, subs in (seg.Edges or []) for sub in subs]
    h.check("W37 the stale claims sit in the list before the repair",
            claims[0] == "Edge1"
            and sum(1 for sub in claims if sub not in ("Edge1", "Edge2")) == 3,
            repr(claims))
    volume = seg.Shape.Volume
    h.check("W37 the stale claims build nothing",
            abs(volume - _expected_volume(300, 2800, [4000])) < 1e-3,
            "volume %.0f" % volume)

    seg.Proxy.onDocumentRestored(seg)          # what a document open runs
    doc.recompute()
    cleaned = [sub for _link, subs in (seg.Edges or []) for sub in subs]
    h.check("W37 a restored wall keeps only the claims its sketch has",
            cleaned == ["Edge1"], repr(cleaned))
    h.check("W37 the repair leaves the geometry alone",
            abs(seg.Shape.Volume - volume) < 1e-3,
            "volume %.0f (was %.0f)" % (seg.Shape.Volume, volume))


def _w39_conflict_repair(doc):
    """Repair claims settles an edge two unrelated segments claim.

    The edge builds nowhere before the repair, so it has no face to pick and
    Split / move segment cannot reach it. Repair keeps it on the first
    claimant, making the run build again; the other segment keeps its other
    claims and the wall ends with every edge built exactly once."""
    sk = _line_sketch(doc, [
        ((0, 0), (4000, 0), False),
        ((0, 3000), (4000, 3000), False),
    ])
    wall = walls_object.makeWall(doc, sketch=sk)
    first = wall.Group[0]
    first.Fallback = False
    first.Edges = [(sk, ("Edge1",))]
    second = walls_object.makeSegment(wall, name="second")
    second.Edges = [(sk, ("Edge1", "Edge2"))]
    doc.recompute()
    h.check("W39 the conflicted edge builds nowhere",
            abs(first.Shape.Volume) < 1e-9
            and abs(second.Shape.Volume
                    - _expected_volume(300, 2800, [4000])) < 1e-3,
            "first=%.0f second=%.0f"
            % (first.Shape.Volume, second.Shape.Volume))

    summary = walls_object.repairWallClaims(wall)
    doc.recompute()
    h.check("W39 the repair reports the conflict it settled",
            summary["conflicts"] == [("Edge1", first.Label, [second.Label])],
            repr(summary["conflicts"]))
    h.check("W39 the edge builds on the first claimant",
            abs(first.Shape.Volume
                - _expected_volume(300, 2800, [4000])) < 1e-3
            and abs(second.Shape.Volume
                    - _expected_volume(300, 2800, [4000])) < 1e-3,
            "first=%.0f second=%.0f"
            % (first.Shape.Volume, second.Shape.Volume))

    captured = []
    orig = FreeCAD.Console.PrintWarning
    FreeCAD.Console.PrintWarning = captured.append
    try:
        wall.Proxy._reportClaims(wall)
    finally:
        FreeCAD.Console.PrintWarning = orig
    h.check("W39 no claim warning remains after the repair",
            not any("claimed by several segments" in m for m in captured),
            repr(captured))


def _drawing_fingerprint(view):
    """The drawing's own geometry — what a stale view would not have.

    Read from the shape rather than by counting execute() calls: FreeCAD binds
    a feature proxy's callbacks when the proxy is set, so a spy on the view's
    execute never fires (verified — a forced recompute of the view leaves the
    counter empty) and an assertion built on one passes whatever happened."""
    return (len(view.Shape.Edges),
            tuple(sorted((round(e.CenterOfGravity.x, 1),
                          round(e.CenterOfGravity.y, 1))
                         for e in view.Shape.Edges)))


def _w38_live_edit_skips_drawings(doc):
    """A live panel edit rebuilds the wall — fused body included — and leaves
    the drawings to accept().

    Both panels' live path used whole-document recomputes, so every spinner
    step re-ran every dependent of the wall: on a real plan the section views
    that project the floors, and the TechDraw views, dimensions and pages
    downstream of them — measured on atahualpa_1984_alt-2 at 26.5 s of
    recompute plus 20.3 s of repaint, against 1.0 s for the wall itself. The
    contract is the opening panels' one: while the panel is open the wall
    follows, and the drawing catches up in accept()'s document recompute."""
    import Arch
    import Draft
    import FreeCADGui
    from archplus.tools.walls import gui as walls_gui
    from archplus.common import widgets

    sk = _line_sketch(doc, [((0, 0), (4000, 0), False)])
    wall = walls_object.makeWall(doc, sketch=sk)
    wall.Fuse = True
    doc.recompute()
    seg = wall.Group[0]
    # The plane lists the wall, whose fused body is what a plan draws for it:
    # that listing is what makes the drawing a dependent of the edit.
    plane = Arch.makeSectionPlane([wall])
    view = Draft.make_shape2dview(plane)
    doc.recompute()
    h.check("W38 the plan draws the wall the panel is about to edit",
            len(view.Shape.Edges) > 0, "%d edges" % len(view.Shape.Edges))
    body_before = wall.Shape.Volume
    volume_before = seg.Shape.Volume
    drawing_before = _drawing_fingerprint(view)

    panel = walls_gui.WallSegmentTaskPanel(seg)
    FreeCADGui.Control.showDialog(panel)
    h.process_events(300)

    panel.overrideW.setChecked(True)
    widgets.set_mm(panel.width, 400.0)               # a spinner click
    h.process_events(2300)                           # past the 2 s debounce
    seg_after = seg.Shape.Volume
    body_after = wall.Shape.Volume
    drawing_during = _drawing_fingerprint(view)

    panel.accept()
    h.process_events(400)
    drawing_after = _drawing_fingerprint(view)

    want = _expected_volume(400, 2800, [4000])
    h.check("W38 a live panel edit rebuilds the segment",
            abs(seg_after - want) < 1e-3,
            "volume %.0f -> %.0f (want %.0f)" % (volume_before, seg_after, want))
    h.check("W38 the fused body follows the live edit",
            abs(body_after - seg_after) < 1e-3
            and abs(body_after - body_before) > 1.0,
            "root %.0f (was %.0f), segments %.0f"
            % (body_after, body_before, seg_after))
    h.check("W38 a live panel edit leaves the drawing alone",
            drawing_during == drawing_before,
            detail="the drawing moved during the edit")
    h.check("W38 accepting the panel catches the drawing up",
            panel.obj is None and drawing_after != drawing_before,
            detail="panel obj=%r, drawing %s -> %s"
                   % (getattr(panel, "obj", None),
                      drawing_before[0], drawing_after[0]))


def run():
    doc = h.fresh_doc()
    h.run_part("W1", _w1_creation, doc)
    h.run_part("W2", _w2_inheritance, doc)
    h.run_part("W3", _w3_sketch_edits, doc)
    h.run_part("W4", _w4_panel, doc)
    h.run_part("W5", _w5_split, doc)
    h.run_part("W6", _w6_hosting, doc)
    h.run_part("W8", _w8_placed_sketch, doc)
    h.run_part("W9", _w9_align_offset, doc)
    h.run_part("W10", _w10_arc, doc)
    h.run_part("W11", _w11_delete_segment, doc)
    h.run_part("W12", _w12_closed_corner, doc)
    h.run_part("W13", _w13_closed_align, doc)
    h.run_part("W14", _w14_view_provider, doc)
    h.run_part("W15", _w15_split_gate, doc)
    h.run_part("W16", _w16_split_ux, doc)
    h.run_part("W18", _w18_segment_miter, doc)
    h.run_part("W19", _w19_mixed_width_miter, doc)
    h.run_part("W20", _w20_butt_fallbacks, doc)
    h.run_part("W21", _w21_segment_panel_toggle, doc)
    h.run_part("W22", _w22_tree_select_faces, doc)
    h.run_part("W23", _w23_pick_redirect, doc)
    h.run_part("W24", _w24_click_highlight, doc)
    h.run_part("W25", _w25_selection_dims, doc)
    h.run_part("W26", _w26_square_wall_dims, doc)
    doc = h.fresh_doc()
    h.run_part("W7", _w7_reload, doc)
    doc = h.fresh_doc()
    h.run_part("W27", _w27_fallback_migration, doc)
    doc = h.fresh_doc()   # W27 saves and closes the document it was given
    h.run_part("W32", _w32_stateless_proxy_restore, doc)
    doc = h.fresh_doc()   # W32 does too
    h.run_part("W28", _w28_mixed_direction_chain, doc)
    h.run_part("W29", _w29_branched_plan, doc)
    doc = h.fresh_doc()
    h.run_part("W30", _w30_move_onto_fallback, doc)
    doc = h.fresh_doc()
    h.run_part("W31", _w31_move_off_fallback, doc)
    doc = h.fresh_doc()
    h.run_part("W33", _w33_fused_root, doc)
    doc = h.fresh_doc()
    h.run_part("W34", _w34_element_map, doc)
    doc = h.fresh_doc()
    h.run_part("W35", _w35_body_hidden_in_view, doc)
    doc = h.fresh_doc()
    h.run_part("W36", _w36_openings_claimed_once, doc)
    doc = h.fresh_doc()
    h.run_part("W37", _w37_stale_claim_repair, doc)
    doc = h.fresh_doc()
    h.run_part("W38", _w38_live_edit_skips_drawings, doc)
    doc = h.fresh_doc()
    h.run_part("W39", _w39_conflict_repair, doc)
