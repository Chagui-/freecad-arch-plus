# SPDX-License-Identifier: LGPL-2.1-or-later
#
# The basic family's design language - the massing decisions shared by more
# than one part in this family, as opposed to the primitives in
# partslib/shapes.py, which every family uses.
#
# Kitchen units are the most repetitive group here: nearly every one is a
# carcass with a toe kick, doors carrying a panel reveal, and a handle.
# carcass() does that once, and each part's builder differs only in what
# sits on top (a worktop, nothing) and what is cut into the front (doors, an
# oven, a drawer bank).
#
# table() and bed() are whole builders rather than helpers, because the two
# tables and the two beds in this family are each one design at two sizes
# today. Their parts delegate here; when a real difference appears it belongs
# in that part's builder.py, not as another branch in this file.

from archplus.tools.partslib import shapes as sh

# The radius of every door pull in this family, and so the clearance a
# carcass needs from the origin for the handles it hangs to stay inside the
# depth its manifest advertises.
PULL_RADIUS = 7.0

# The thickness of a carcass's walls, floor and door fronts. Only the units
# with no top panel need it modelled: it is what a worktop lands on, and what
# a sink's rim rests on when it drops into an open-topped unit.
PANEL = 18.0


def carcass(width, depth, height, kick_height, kick_depth, radius=8.0,
            open_top=False):
    """A cabinet box standing on a recessed plinth.

    `open_top` hollows the box and leaves it without a top panel, which is
    what a base unit is: its top is the worktop, or the sink dropped into it.
    The void is inset by a panel on all four sides and floored at the plinth,
    so a worktop spanning the unit still lands on `PANEL` of material and a
    sink's rim has an edge to sit on. A wall or tall unit keeps its top
    panel, and with it the default solid carcass."""
    box = sh.rounded_box(width, depth, height, radius=radius)
    box = sh.toe_kick(box, width, depth,
                      kick_height=kick_height, kick_depth=kick_depth,
                      margin=min(20.0, width * 0.04))
    if not open_top:
        return box
    return sh.cut_box(box, PANEL, PANEL, kick_height + PANEL,
                      width - 2.0 * PANEL, depth - 2.0 * PANEL,
                      height - kick_height - PANEL + 1.0)


def doors(shape, width, height, door_count, base_z, margin=None,
           groove=6.0, seam=4.0, seam_reach=7.0):
    """Cut door seams and a panel reveal into a carcass front.

    `seam_reach` is how far into the front the seams between doors run. A
    unit drawn with a door line (see door_line()) runs them to just short of
    it, so a plan cut shows each seam meeting the door line rather than a
    notch in the front."""
    if door_count < 1:
        return shape
    door_width = width / door_count
    if margin is None:
        margin = min(40.0, door_width * 0.12)
    # Seams between doors plus the reveal around each, subtracted together:
    # an 800mm two-door unit is nine boxes and one boolean.
    boxes = [
        (i * door_width - seam / 2.0, -1.0, base_z,
         seam, seam_reach + 1.0, height - base_z)
        for i in range(1, door_count)
    ]
    for i in range(door_count):
        boxes.extend(sh.panel_reveal_boxes(
            i * door_width + margin, base_z + margin,
            door_width - 2 * margin, height - base_z - 2 * margin,
            groove=groove, depth=8.0))
    return sh.cut_boxes(shape, boxes)


def pulls(width, height, door_count, base_z, y, vertical=True):
    """One handle per door, centred on the door face so it adds no depth."""
    pulls = []
    if door_count < 1:
        return pulls
    door_width = width / door_count
    length = (height - base_z) * 0.22 if vertical else door_width * 0.35
    for i in range(door_count):
        # Handles sit toward the opening edge: outer doors open outward,
        # so their handles mirror about the middle of the run.
        inset = 40.0
        x = (i * door_width + door_width - inset if i < door_count / 2.0
             else i * door_width + inset)
        if vertical:
            pulls.append(sh.place(sh.bar(length, PULL_RADIUS, along="z"), x, y,
                                  base_z + (height - base_z - length) / 2.0))
        else:
            pulls.append(sh.place(sh.bar(length, PULL_RADIUS, along="x"),
                                  i * door_width + (door_width - length) / 2.0,
                                  y, height - 60.0))
    return pulls


# How thick the doors of a tall unit are drawn: deeper than the panel they
# are made of, because a floor plan cuts through a tall unit and an 18mm
# door is a hairline against its front at plan scale. 45 was picked from
# plan cuts at 18, 30, 45 and 60: it reads as a door, close to the fridge's
# 60mm slabs, without eating into the unit. The front's colour runs this
# deep down the sides in 3D.
TALL_DOOR = 45.0


def door_line_seam_reach(thickness):
    """How far a seam between doors runs into a front `thickness` deep that
    is drawn with a door line: to a millimetre short of the slot, so the
    leaves stay joined to each other."""
    return thickness - sh.DOOR_LINE_GAP / 2.0 - 1.0


def door_line(shape, width, z0, z1, thickness=PANEL):
    """Cut the door line behind a front `thickness` deep, from `z0` to `z1`.

    For the tall units, which a floor plan cuts through: without it the cut
    shows the doors and the case as one region (see shapes.door_line_boxes).
    Call it in the case's own frame, like split_front(), whose split it
    matches."""
    return sh.cut_boxes(shape, sh.door_line_boxes(0.0, width, thickness,
                                                  z0, z1))


def split_front(shape, width, height, thickness=PANEL):
    """(front, rest) - a cabinet's door line split off its carcass.

    A cabinet in this family is one solid with its doors CUT into the front
    as seams and reveals, so there is no door piece for a colour to hang on:
    the whole front belongs to the carcass. This splits the front
    `thickness` of it off as a piece of its own. The two are disjoint and
    their volumes add up to the carcass's exactly, so the part's shape is
    unchanged - only the pieces the roles are read from are new.

    `thickness` defaults to the family's panel, which is the right number:
    the reveals cut 8-10mm in, so a door's own thickness holds them whole.

    Call it on the carcass in its own frame, before it is placed: the box
    spans (0, 0, 0) to (width, depth, height), its front face at y=0.
    """
    import Part

    layer = Part.makeBox(width, thickness, height)
    return shape.common(layer), shape.cut(layer)


def table(params, assets, ctx, top_thickness=30.0, leg_radius=30.0,
          apron_height=70.0, shelf_height=0.0):
    """A rectangular top on 4 square legs, tied by an apron frame.

    Params: Width, Depth, Height (mm). The proportions arrive as keyword
    arguments rather than params, because they are what distinguishes one
    table from another rather than anything a user sets: a coffee table is
    a dining table with a shallower apron and a lower shelf, and that is a
    fact about coffee tables, not a preference.

    Legs are square posts, not turned cylinders: a thin cylinder renders as
    a wire at thumbnail size, while a square post of the same nominal size
    keeps a lit face and a shadowed one. `leg_radius` still drives the
    size - it is the half-width of the post.

    The apron is what separates a table from a slab on sticks. It is built
    as four rails rather than one solid block: a block under the top just
    reads as a thicker top, whereas an open frame leaves the daylight
    between the legs that the eye actually uses to read the shape.

    `shelf_height` adds a lower shelf between the legs when non-zero - the
    detail that most distinguishes a coffee table from a scaled-down dining
    table, which is otherwise the same object."""
    width = float(params.get("Width", 1600))
    depth = float(params.get("Depth", 900))
    height = float(params.get("Height", 750))
    top_thickness = min(top_thickness, height - 10)

    leg_height = max(height - top_thickness, 10.0)
    apron_height = min(apron_height, leg_height * 0.35)
    apron_thickness = 22.0
    apron_inset = 45.0

    top = sh.rounded_box(width, depth, top_thickness, radius=20)
    top = sh.soften_top(top, 5)
    top = sh.soften_top(top, 3, z=0)
    top = sh.place(top, 0, 0, leg_height)

    leg_size = leg_radius * 2.0
    inset = min(apron_inset, width / 2.0 - leg_size, depth / 2.0 - leg_size)
    inset = max(inset, 0.0)
    legs = [
        sh.place(sh.square_leg(leg_height, leg_size), x, y, 0)
        for x, y in ((inset, inset),
                     (width - inset - leg_size, inset),
                     (inset, depth - inset - leg_size),
                     (width - inset - leg_size, depth - inset - leg_size))
    ]

    rails = []
    apron_z = leg_height - apron_height
    rail_length = width - 2 * inset
    rail_depth = depth - 2 * inset
    if apron_height > 0 and rail_length > 0 and rail_depth > 0:
        for y in (inset, depth - inset - apron_thickness):
            rails.append(sh.place(
                sh.rounded_box(rail_length, apron_thickness, apron_height),
                inset, y, apron_z))
        for x in (inset, width - inset - apron_thickness):
            rails.append(sh.place(
                sh.rounded_box(apron_thickness, rail_depth, apron_height),
                x, inset, apron_z))

    shelf = []
    if shelf_height > 0 and rail_length > 0 and rail_depth > 0:
        shelf_thickness = min(22.0, top_thickness * 0.8)
        shelf.append(sh.place(
            sh.rounded_box(rail_length, rail_depth, shelf_thickness,
                           radius=10),
            inset, inset, min(shelf_height, leg_height - shelf_thickness)))

    return sh.fuse_all({
        "top": [top] + shelf,
        "carcass": legs + rails,
    }, ctx)


def bed(params, assets, ctx):
    """A mattress on a divan base, with a panelled headboard and pillows.

    Params: Width, Length, MattressHeight, HeadboardHeight,
    HeadboardThickness, BaseHeight (mm), PillowCount (integer).

    `Width`/`Length` describe the mattress itself; the headboard adds
    `HeadboardThickness` beyond `Length`, the same way a real headboard sits
    behind the mattress rather than eating into it.

    `BaseHeight` puts the mattress on a divan base instead of on the floor,
    so the part's overall height is BaseHeight + MattressHeight."""
    width = float(params.get("Width", 1800))
    length = float(params.get("Length", 2000))
    mattress_height = float(params.get("MattressHeight", 250))
    headboard_height = float(params.get("HeadboardHeight", 900))
    headboard_thickness = float(params.get("HeadboardThickness", 60))
    base_height = float(params.get("BaseHeight", 200))
    # A single bed takes one pillow across, a double or wider takes two.
    # Nobody specifies this; it follows from the width, and getting it
    # wrong is what made a single bed look like a small double.
    pillow_count = 1 if width < 1400 else 2

    # Divan base, inset all round so it reads as a plinth the mattress
    # overhangs rather than as one continuous block with the mattress.
    base_inset = min(30.0, width * 0.02)
    base = sh.rounded_box(width - 2 * base_inset, length - 2 * base_inset,
                          base_height, radius=8)
    base = sh.place(base, base_inset, base_inset, 0)

    mattress = sh.cushion(width, length, mattress_height,
                          radius=min(35, width * 0.03),
                          edge=mattress_height * 0.28)
    mattress = sh.place(mattress, 0, 0, base_height)

    headboard = sh.rounded_box(width, headboard_thickness, headboard_height,
                                radius=10)
    headboard = sh.soften_top(headboard, 10)
    # A recessed outline on the face turns the headboard from a plain board
    # into an upholstered/panelled one at the cost of four thin cuts.
    headboard = sh.panel_reveal(
        headboard, width * 0.08, base_height + mattress_height * 0.5,
        width * 0.84, headboard_height - base_height - mattress_height * 0.5
        - headboard_height * 0.08,
        groove=8.0, depth=headboard_thickness * 0.3)
    headboard = sh.place(headboard, 0, length, 0)

    pillows = []
    if pillow_count > 0:
        margin = width * 0.05
        gap = width * 0.03
        span = width - 2 * margin - gap * (pillow_count - 1)
        pillow_width = span / pillow_count
        pillow_depth = min(length * 0.2, 420.0)
        pillow_height = mattress_height * 0.42
        for i in range(pillow_count):
            pillows.append(sh.place(
                sh.cushion(pillow_width, pillow_depth, pillow_height,
                           radius=min(pillow_width, pillow_depth) * 0.28,
                           edge=pillow_height * 0.45),
                margin + i * (pillow_width + gap),
                length - pillow_depth - length * 0.03,
                base_height + mattress_height))

    return sh.fuse_all({
        "carcass": [base, headboard],
        "soft": [mattress] + pillows,
    }, ctx)
