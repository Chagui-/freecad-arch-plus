# SPDX-License-Identifier: LGPL-2.1-or-later
#
# The library's dummy part: one box, no massing, no material.
#
# It exists so that a scale check, a host offset, a section or a schedule can
# be measured against something whose geometry is the declared size and
# nothing else. Nothing here is furniture, which is the point - a part read as
# a cube is the library's own behaviour showing through.

from archplus.tools.partslib import shapes as sh


def build(params, assets, ctx):
    """A single box, exactly Width x Depth x Height, from the origin up.

    Params: Width, Depth, Height (mm). Built at the advertised size and with
    nothing added, so the measured W x D x H is the declared one."""
    import Part

    width = float(params.get("Width", 1000))
    depth = float(params.get("Depth", 1000))
    height = float(params.get("Height", 1000))

    # `shell`, not `carcass`: a dummy has no material to be, and the grey
    # moulded-body role is the one that reads as "not furniture" in the view.
    return sh.fuse_all({"shell": [Part.makeBox(width, depth, height)]}, ctx)
