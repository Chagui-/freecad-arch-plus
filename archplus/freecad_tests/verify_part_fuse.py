# SPDX-License-Identifier: LGPL-2.1-or-later
#
# Fuse checks: shapes.fuse_all() joins a part's pieces with one multiFuse
# rather than one fuse per piece, because that is 2-4x faster. Run inside a
# FreeCAD GUI session.
#
# What a user sees of a part is its outlines - the pillows on a bed, the
# doors of a fridge - and its face colours, so every library part is built
# both ways at its defaults and the two must draw the same edges, with the
# same faces, volume and face roles. The one-at-a-time reference below is
# fuse_all() as it was before the change.

from archplus.freecad_tests import _harness as h

# Parts whose roles the reference gets wrong and multiFuse gets right, with
# the face that differs. The vanity's countertop surface came out as
# "carcass" (the cabinet body's colour) one piece at a time.
_ROLE_FIXES = {
    "basic/vanity": "top",
}


def _reference_fuse_all(groups, ctx=None):
    """fuse_all() before multiFuse: one fuse per piece."""
    from archplus.tools.partslib import shapes
    from archplus.tools.partslib.palette import colour_for

    pieces = []
    for role, group in groups.items():
        colour_for(role)
        for shape in group:
            pieces.append((role, shape))
    if len(pieces) == 1:
        result = pieces[0][1]
    else:
        result = pieces[0][1]
        for _role, extra in pieces[1:]:
            result = result.fuse(extra)
        try:
            result = result.removeSplitter()
        except Exception:
            pass
    if ctx is not None:
        ctx.roles = shapes._face_roles(result, pieces)
    return result


def _edge_keys(shape):
    keys = set()
    for edge in shape.Edges:
        a, b = edge.Vertexes[0].Point, edge.Vertexes[-1].Point
        mid = edge.valueAt((edge.FirstParameter + edge.LastParameter) / 2.0)
        ends = sorted([(round(a.x, 2), round(a.y, 2), round(a.z, 2)),
                       (round(b.x, 2), round(b.y, 2), round(b.z, 2))])
        keys.add((tuple(ends), (round(mid.x, 2), round(mid.y, 2),
                                round(mid.z, 2)), round(edge.Length, 2)))
    return keys


def _face_keys(shape, roles):
    keys = set()
    for face, role in zip(shape.Faces, roles or []):
        c = face.CenterOfMass
        keys.add(((round(c.x, 1), round(c.y, 1), round(c.z, 1)),
                  round(face.Area, 0), role))
    return keys


def _build(manifest, part_dir, fuse):
    from archplus.tools.partslib import geometry as partslib_geometry
    from archplus.tools.partslib import shapes

    original = shapes.fuse_all
    shapes.fuse_all = fuse
    try:
        partslib_geometry.clear_shape_cache()
        return partslib_geometry.build_shape_and_roles(manifest, part_dir, {})
    finally:
        shapes.fuse_all = original
        partslib_geometry.clear_shape_cache()


def run():
    from archplus.tools.partslib import manifest as partslib_manifest
    from archplus.tools.partslib import object as partslib_object
    from archplus.tools.partslib import shapes

    outlines, roles_ok, fixed = [], [], []
    for entry in partslib_object.libraryIndex()["entries"]:
        part_id = entry["id"]
        manifest = partslib_manifest.load_manifest(entry["path"])
        old, old_roles = _build(manifest, entry["dir"], _reference_fuse_all)
        new, new_roles = _build(manifest, entry["dir"], shapes.fuse_all)

        same_outline = (
            len(old.Faces) == len(new.Faces)
            and abs(old.Volume - new.Volume) <= 1e-6 * max(1.0, old.Volume)
            and _edge_keys(old) == _edge_keys(new))
        if not same_outline:
            outlines.append("%s faces %d/%d edges %d/%d"
                            % (part_id, len(old.Faces), len(new.Faces),
                               len(old.Edges), len(new.Edges)))

        old_keys = _face_keys(old, old_roles)
        new_keys = _face_keys(new, new_roles)
        if part_id in _ROLE_FIXES:
            gained = {role for _c, _a, role in new_keys - old_keys}
            if gained != {_ROLE_FIXES[part_id]}:
                fixed.append("%s gained %r" % (part_id, sorted(gained)))
        elif old_keys != new_keys:
            roles_ok.append("%s (%d faces differ)"
                            % (part_id, len(old_keys ^ new_keys)))

    h.check("F1 multiFuse draws every part's outlines as before",
            not outlines, detail="; ".join(outlines))
    h.check("F2 multiFuse keeps every part's face colours",
            not roles_ok, detail="; ".join(roles_ok))
    h.check("F3 multiFuse colours the vanity's countertop as countertop",
            not fixed, detail="; ".join(fixed))
    return h.failures()
