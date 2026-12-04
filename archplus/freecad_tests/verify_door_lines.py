# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Door line checks: the tall units a floor plan cuts through - the wardrobe,
# the fridge and the tall pantry - draw a line where their doors stand.
# Their doors are fused into the case, so without the slot that
# shapes.door_line_boxes() cuts behind them a plan cut is one region and the
# unit reads as a box. Run inside a FreeCAD GUI session.

from archplus.freecad_tests import _harness as h

# Where each unit's door line lies, in the part's own frame (front at low Y):
# the depth from the front of the part to the back of its doors, and so to
# the slot. Read off the builders: the wardrobe's 15mm cornice overhang and
# the pantry's 7mm pull clearance put the case's front back from the origin,
# and the doors are drawn 45mm thick (_shared.TALL_DOOR); the fridge's slabs
# stand behind their handles (26 + 35) and are 60 thick.
_CASES = (
    ("basic/wardrobe", None, 15.0 + 45.0),
    ("basic/tall-pantry", None, 7.0 + 45.0),
    ("basic/fridge", "single", 26.0 + 35.0 + 60.0),
    ("basic/fridge", "double", 26.0 + 35.0 + 60.0),
)
# The height a floor plan cuts at.
_CUT_Z = 1200.0


def _door_line_length(shape, y):
    """Total length of the cut's straight X-running edges on the line y."""
    import FreeCAD

    total = 0.0
    for wire in shape.slice(FreeCAD.Vector(0, 0, 1), _CUT_Z):
        for edge in wire.Edges:
            a, b = edge.Vertexes[0].Point, edge.Vertexes[-1].Point
            if (abs(a.y - b.y) < 1e-3 and abs(a.y - y) <= 0.6
                    and abs(a.x - b.x) > 1.0):
                total += abs(a.x - b.x)
    return total


def run():
    from archplus.tools.partslib import geometry as partslib_geometry
    from archplus.tools.partslib import manifest as partslib_manifest
    from archplus.tools.partslib import object as partslib_object

    for part_id, configuration, y in _CASES:
        entry = partslib_object.resolveEntry(part_id)[0]
        manifest = partslib_manifest.load_manifest(entry["path"])
        overrides = {"Configuration": configuration} if configuration else {}
        shape, _roles = partslib_geometry.build_shape_and_roles(
            manifest, entry["dir"], overrides)
        label = part_id + (" (%s)" % configuration if configuration else "")
        width = shape.BoundBox.XLength
        drawn = _door_line_length(shape, y)
        # Each door's slot stops 2mm short of its edges and the fridge's
        # gasket shows 12mm round each door, so "most of the width" is the
        # honest bar - a missing line is 0.
        h.check("D1 a plan cut of the %s draws its door line" % label,
                drawn >= 0.8 * width,
                detail="door line %.1f of %.1f wide at y=%.1f"
                % (drawn, width, y))
        h.check("D2 the %s is still one solid" % label,
                len(shape.Solids) == 1 and shape.isValid(),
                detail="solids=%d valid=%r"
                % (len(shape.Solids), shape.isValid()))
    return h.failures()
