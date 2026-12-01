# ArchPlus tools

User guide for the enhanced **Stairs**, **Doors**, **Windows**, **Walls** and
**Section views** tools. For the Parts Library see [PARTS-LIBRARY.md](PARTS-LIBRARY.md);
for the road ahead see [ROADMAP.md](ROADMAP.md).

Stairs, doors and windows are each a modifiable copy of a native FreeCAD
module — `ArchStairs` and `ArchWindow` respectively — so every native feature
(IFC export, hosting/opening cuts, presets, …) is preserved while new
behaviour is added on top, without affecting the built-in tools. Walls is a
from-scratch engine built around a shared sketch.

**Switching panels.** Double-clicking a stair, door, window, wall, wall
segment or placed library part while another task panel is open, including
FreeCAD's Transform, accepts that panel (as if you pressed OK) and opens the
new one. Opening Transform while any panel is open does the same, for ArchPlus
panels and FreeCAD's own. If the open panel refuses to close (it rejected a
value), nothing new opens and you stay where you were. Walls and wall segments
do not take Transform: a wall moves with its sketch, so transform the sketch.

## Stairs

- **Configuration dialog** (Task panel) with **live preview** — the stair
  renders in the 3D view as you change values, and updates as you edit.
- **Double-click to edit** an existing stairs object, reusing the panel.
- **Comfort note** — live riser/tread readout and Blondel ratio (2R + T) check.
- **Configurable landing position** — `LandingStep` places the landing/turn on
  any step that leaves at least one step on each flight (0 = auto, centered)
  instead of always at the middle.
- **Half- and quarter-turn winders** — a turn is built from winder (wedge)
  steps that sweep 180° (half) or 90° (quarter) while climbing, filling a
  square footprint. Set the turn to a single step for a flat landing instead.

### Layouts

<img src="images/stairs_straight.jpg" alt="Straight stairs" width="150">
<img src="images/stairs_landing.jpg" alt="Stairs with a landing" width="150">
<img src="images/stairs_half_turn.jpg" alt="Half-turn stairs with winders" width="150">
<img src="images/stairs_quarter_turn.jpg" alt="Quarter-turn stairs" width="150">

### Configuration dialog

<img src="images/stairs_dialog_1.jpg" alt="Stairs configuration dialog" width="250">
<img src="images/stairs_dialog_2.jpg" alt="Stairs configuration dialog with comfort note" width="250">

### Usage

BIM workbench → **ArchPlus** toolbar → **Stairs** → configure → **OK**.
Double-click a stairs object to edit it.

## Doors

- **Configuration dialog** (Task panel) with **live preview** — the door
  renders as you edit, and the host wall's opening re-cuts immediately.
- **Double-click** (or right-click → **Edit**) to reopen the panel on an
  existing door.
- **Operations** — Single swing, Double swing, Sliding (single), Sliding
  (double), and Opening only (a bare hole, no leaf).
- **Panel styles** — Solid, Glass (full), or Glass (window): a solid leaf with
  a glazed window in it. The window's width, height and sill height are set in
  the panel's **Window** group, which appears with that style; it is centred
  across the leaf and clamped to leave the leaf's frame around it.
- **Knobs and handles** — a swing leaf gets a round knob, a sliding leaf a
  vertical pull handle; both sit on the free edge (opposite the hinge, or
  opposite the leaf's travel) at the height set in the panel's **Hardware**
  group. The handle grips the leaf from both faces and stays on the solid
  stile of a glazed leaf. Hardware travels with its leaf. A door with no leaf
  (Opening only) has none.
- **Frame, leaf and hardware colours** — the three are shaded apart by
  default: a light grey frame, a mid-grey leaf, and near-black hardware.
  Setting a Material on the door still wins (Arch's material colouring).
- **Swing controls** — hinge side and opening direction for hinged doors.
- **Sliding direction** — a single sliding leaf travels Left or Right; the
  handle goes on the opposite, free edge. Double sliding leaves always part
  outward to their jambs, with both handles at the meeting edges.
- **Opening animation** — a 0–100 % slider: swing leaves rotate about the
  hinge, sliding leaves slide aside.
- **Panel position** — place the leaf Centered (default), flush Front, or flush
  Back within the frame depth.
- **Height above wall base** — lift the door off the floor for a threshold or
  mid-wall placement (0 = sitting on the floor).
- **Opening symbols** — plan (swing arc) and elevation symbols, each
  toggleable (elevation off by default).
- **Mouse placement** — click a wall face and the door drops to the wall base
  (floor) automatically and centres on the cursor, so you only aim *along* the
  wall. A sill/threshold offset is available during placement.
- **Reposition with the mouse** — from the panel button or right-click →
  **Reposition (pick point)**: pick a new spot; the door re-orients to the
  wall face you point at, re-snaps to the floor, and re-cuts the host wall.

### Layouts

<img src="images/door_single_swing.jpg" alt="Single-swing door hosted in a wall" width="150">
<img src="images/doors_double_swing.jpg" alt="Double-swing door hosted in a wall" width="150">

### Configuration dialog

<img src="images/doors_dialog_1.jpg" alt="Doors configuration dialog" width="250">
<img src="images/doors_dialog_2.jpg" alt="Doors configuration dialog with opening options" width="250">

### Usage

BIM workbench → **ArchPlus** toolbar → **Doors** → click a wall face to place →
configure in the panel. Double-click (or right-click → **Edit**) a door to
reopen the panel; right-click → **Reposition (pick point)** to move it with
the mouse.

## Windows

- **Configuration dialog** (Task panel) with **live preview** — the window
  renders as you edit, and the host wall's opening re-cuts immediately.
- **Double-click** (or right-click → **Edit**) to reopen the panel on an
  existing window.
- **Shapes** — Rectangular or **Round** (a circular oculus). A round window is
  fixed glass; its diameter follows the width.
- **Operations** — Fixed (no opening), Single casement, Single sliding, and
  Double casement (rectangular only).
- **Swing controls** — hinge side and opening direction for casement windows.
- **Opening animation** — a 0–100 % slider: casement sashes rotate about the
  hinge, sliding sashes slide aside.
- **Sash position** (casement only) — set the sash flush to the Front/interior
  (default) or Back/exterior face within the frame depth (only matters when
  the sash is shallower than the frame). For sliding windows the fixed half
  is always at the front and the sliding half at the back.
- **Full 4-sided frame** — unlike doors (which sit on the floor and use a
  3-sided frame), windows get a frame on all four sides including the bottom
  sill jamb, since they sit in a wall opening.
- **Single undivided glass pane** per sash.
- **Opening symbols** — plan (swing arc) and elevation symbols, each
  toggleable (elevation off by default).
- **Mouse placement** — click a wall face and the window drops to a sill height
  (default 900 mm) above the wall base automatically and centres on the cursor,
  so you only aim *along* the wall. The sill height is adjustable during
  placement.
- **Reposition with the mouse** — from the panel button or right-click →
  **Reposition (pick point)**: pick a new spot; the window re-orients to the
  wall face you point at, snaps to the wall base (the sill height is not
  preserved — set it again in the panel), and re-cuts the host wall.
- **Flip without reopening** — right-click a casement window → **Invert Opening
  Direction** to mirror the swing in place.

### Layouts

<img src="images/window_single_sliding.jpg" alt="Single sliding window" width="150">
<img src="images/window_double_casement.jpg" alt="Double casement window" width="150">
<img src="images/window_round_fixed.jpg" alt="Round fixed window" width="150">

### Usage

BIM workbench → **ArchPlus** toolbar → **Windows** → click a wall face to place
(drops to a 900 mm sill height by default) → configure in the panel.
Double-click (or right-click → **Edit**) a window to reopen the panel;
right-click → **Reposition (pick point)** to move it with the mouse.

## Walls

- **Sketch-based segments** — a wall references its base sketch (never owns
  it): each straight run of the sketch is claimed by a *segment* child that
  extrudes it separately, so segments can be edited, split and
  overridden independently. Connected runs build as one mitered chain —
  corners join cleanly and closed loops build as a single ring — exactly
  like an Arch Wall. The `Wall` root holds the default dimensions and
  the hosted openings.
- **Nesting with inherited overrides** — segments can be grouped and
  sub-grouped; a parent's settings flow down to its children unless they
  override. Width and height are overridden with a checkbox (unchecked =
  inherit; the panel pre-fills the field with the inherited value), align
  with an **Inherit** option in its combo.
- **Fallback segment** — an optional segment that auto-claims every sketch
  edge no other segment claims (at most one per wall, a direct child of the
  wall, set from the Edit Wall panel). New sketch edges land in the fallback
  segment automatically; with no fallback segment they stay unbuilt and a
  warning is printed to the Report view.
- **Cross-segment corners** — where one segment's run ends and another's
  begins, both segments extend or trim to the same seam line (each using
  its own width, align and offset), so segment boundaries are mitered just
  like corners within one segment: no gap and no overlap. With differing
  widths the seam slants so the wider segment takes the larger share of the
  corner; segment heights simply step at the seam plane. Open sketch ends,
  curved boundary edges, and vertices where three or more segments meet
  keep a straight butt joint.
- **Hosted doors and windows** — ArchPlus doors and windows host on the wall
  by picking any segment face (the tool walks up to the root). Openings are
  found both among the root's `Subtractions` and, Arch-style, through the
  opening's `Hosts`, and an opening that spans two segments is cut from both.
  They are cut in a fixed order (the `Subtractions` list, then any
  `Hosts`-discovered ones by name), because each cut renumbers the built
  shape's sub-elements. Each segment also carries every hosted opening in its
  own `Subtractions`: that is the dependency mirror which re-runs the segment
  when an opening moves, not a second hosting, so the tree shows each opening
  once — under the wall it is hosted on.
- **Build order follows the sketch, not the edge names** — a segment
  extrudes its claimed edges in the sketch's own geometry order (`Edge2`
  before `Edge10`, never the other way round from a plain string sort), and
  fuses the resulting runs in that order. The built shape's faces, edges and
  vertices are numbered in the order the booleans produce them, so anything
  that references those sub-elements — a TechDraw dimension on a section
  view, for one — only keeps pointing at the same feature if the order is a
  property of the sketch. Appending a run to the sketch therefore leaves the
  order of the runs already there alone. (An edit that changes a run's own
  topology, such as adding or removing the opening it carries, still
  renumbers the sub-elements after it: FreeCAD's TechDraw references are
  plain element indices, with no name-based repair.)
- **Section views and *Fuse Arch*** — wall segments report the `Wall` draft
  type (the root/segment distinction lives in an internal flag), so the stock
  fuse paths (`FuseArch` on a Draft Shape2DView / *Section View*, `JoinArch`
  on a TechDraw View) group a wall's segments by material and fuse them into
  one solid, exactly as they do for Arch walls. A wall that must fuse with
  nothing but itself uses the root's `Fuse` flag instead (next bullet):
  *Fuse Arch* fuses walls and structures together, per material, and this
  add-on's walls carry no material to separate them by.
- **A fused body on the root (`Fuse`)** — the segments stay the things that
  build and that a 3D pick resolves to; ticking **Fuse segments** in the wall
  panel's **Body & drawings** box (the root's `Fuse` property) also gives
  the *root* their finished geometry (openings already cut) as one fused
  solid. A section plane listing the **root** instead of its segments then
  draws one body per wall — seam-free at every junction inside that wall —
  with the view's *Fuse Arch* left off, so columns, slabs and every other
  `Structure` are drawn as the separate bodies they are. List the root *or*
  its segments in a plane, never both: both carries the same geometry twice.
  The 3D view keeps the segments: while the flag is on the root is drawn as a
  fully transparent, edge-free surface, so the wall shows once and the faces
  you pick, highlight and dimension stay the ones on the segments (the body is
  still there — set the root's Transparency back to 0 to look at it).
  The body is rebuilt from the segments on every recompute (one boolean per
  wall: 150–230 ms measured on a 36 m³ two-segment wall), and it is what
  FreeCAD's own fuse paths — *Part Fuse*, BIM's **Union**, exports, other
  workbenches — read when they take the wall as one object, hidden or not:
  a shape-less root answers `Part.getShape` with nothing whenever it is
  hidden, because FreeCAD compounds only a group's *visible* children.
- **Sub-element names on walls (`element map`)** — each built run carries a
  `Tag` (its lowest claimed sketch edge index), so FreeCAD's booleans name the
  segment's faces, edges and vertices after the runs they came from
  (`Face6;:M;CUT;:H65:8,F`) and keep that element map on the shape. A
  reference *stored by mapped name* — what a 3D dimension, a boolean or
  another workbench's feature keeps when it points at a wall face — therefore
  resolves to the same face after a rebuild that keeps the runs' structure,
  including a width or height change. Edit the claims themselves (add, split
  or move a run) and the names no longer match: the reference then *fails*
  with an invalid-name error instead of silently measuring whatever face now
  carries that index. The tagging is free (2 ms on a two-segment wall) and
  changes no geometry: same volume, faces, edges and every face area as an
  untagged build.
- **Split / move segment** — the **Split / move segment…** entry lives in the
  **ArchPlus** toolbar, behind the drop arrow of the grouped **Walls**
  button (there is no tree or 3D context-menu entry), greyed out until a
  wall face is selected. Clicking a wall face selects the wall itself —
  FreeCAD attributes picks of claimed children to the top claim parent —
  and the split resolves each clicked face to the segment owning it.
  Select the faces to move, open the **Walls** drop-down and choose it: a
  picker dialog offers **<new segment>**, which splits the picked faces' runs
  into a new sibling segment, or one of the wall's other top-level segments,
  which the runs are moved into (rejoining that segment's chain). Hovering a
  row previews that segment in the 3D view; double-click chooses it.
  Moving runs onto the fallback segment stores no claim on it — the fallback
  already builds every edge no other segment claims, so the runs simply stop
  being claimed by their old segment and land in the fallback on their own.
  Splitting requires picked faces — running the command with no face picked
  prints a Report-view warning and changes nothing. Each clicked face moves
  the run nearest to the click.
- **Repair claims** — the **Edit Wall** and **Edit Segment** panels carry a
  **Repair claims** button. It drops claims the sketch no longer has, folds
  case-variant spellings to the sketch's own (`edge15` → `Edge15`), removes
  duplicates across the segment's links, and settles each edge two unrelated
  segments claim by keeping it on the first claimant in the wall order (the
  deepest claimant when one is nested under another). A conflicted edge
  builds nowhere and has no face to pick, so this is the recovery path: the
  run builds again, then **Split / move segment** can reassign it. Repair
  reports every claim it changed in the Report view.
- **Delete cascades** — deleting the wall (or any segment) in the GUI also
  removes its descendant segments in the same transaction, so **Ctrl+Z**
  brings everything back; the base sketch is shared with other tools and
  never follows. Scripted `doc.removeObject` calls bypass the view provider
  and keep FreeCAD's orphan behaviour.
- **Native selection mapping** — clicking a segment in the tree selects all
  of its faces, and clicking wall geometry in the 3D view selects the
  segment that owns the picked face or edge (not the wall root), so the
  tree always highlights the right item. FreeCAD's face tint is unreliable
  for a selected group child, so every selected face of a segment is drawn
  with a translucent green highlight overlay; edge selections keep the
  native edge tint. Both behave like any other FreeCAD selection:
  clicking something else clears or replaces it.
- **On-select length dimension** — selecting a wall segment, or clicking
  a face in the 3D view, draws dimension lines above the wall's top edge
  with oblique end ticks and the length of each selected face's wall run
  (a straight stretch between corners); selecting the whole segment dims
  every run. Deselecting removes them.

### Edit Wall panel

- **Dimensions** — width, height, align (center/left/right) and offset, each
  with a reference diagram. These are the wall defaults; segments follow them
  unless they override.
- **Sketch & claims** — the base sketch, which segment (if any) is the
  fallback segment, and a live count of claimed vs. unclaimed sketch edges.
- **Metadata** — tag / mark.

### Edit Segment panel

- **Overrides** — width and height with per-field checkboxes (unchecked =
  inherit, the field shows the inherited value); align with an **Inherit**
  option in its combo.
- **Claims** — a read-only summary of the sketch edges the segment claims.

### Usage

BIM workbench → select a sketch → **ArchPlus** toolbar → **Wall** → set the
default dimensions → **OK**. Double-click the wall or a segment to edit it.
With the wall built, click one or more wall faces in the 3D view (the entry
stays greyed out otherwise), open the **Walls** drop-down on the **ArchPlus**
toolbar, choose **Split / move segment…**, then pick **<new segment>** or an
existing segment to move the faces' runs into.

### Known limitations

- Collinear runs that belong to *different* groups butt with coplanar faces
  and can flicker in the 3D view (z-fighting — the same cosmetic artifact as
  any two touching solids in FreeCAD).
- **Split / move segment** maps each clicked face to the claimed run nearest
  to the click point (within one wall width, plus a millimetre for the
  arithmetic: a Left/Right-aligned wall's far face sits exactly one width
  from its baseline, which would otherwise be decided by rounding); a clicked
  face that matches no run is reported in the Report view and nothing is
  split for it.

## Section views

**Convert section view** (BIM workbench, ArchPlus menu) replaces a Draft
`Shape2DView` with an ArchPlus one. The difference is what it draws for
placed library parts: instead of projecting their solids, it draws each
part's cached **plan drawing**, computed once and reused until the part
rebuilds or is moved. The drawing is the part's own visible plan projection,
so the view looks the same as it did when the parts were projected as solids —
a bed draws its mattress and pillows, a wardrobe its door seams, not a
rectangle. What the substitution saves is the part's cut, its place in the
hidden-line pass, and the projection itself.

Measured over the library (36 part types, edges a view has to draw): the
solids contribute 985, the cached drawings 887, and every line the solids draw
the drawings draw too. Some boundary edges come back split into pieces, which
the drawing does not show. So the substitution is drawing-preserving, and the
saving is the parts' booleans and per-view hidden-line work, not a third of
the drawing — that was the previous, footprint-only behaviour, which drew
furniture as boxes.

The drawing is used only where it cannot mean something else: the view must be
a plan cut, the part must not be rotated off plan, and the part must lie
wholly inside the band the cut keeps — below the section plane, and above the
floor a non-zero Depth cuts at (the plane's z minus its Depth). A part the
plane cuts through shows a section, one wholly above it the cut removes
altogether, and one under that floor is cut away too: those draw their solids,
as before. Turning **PartOutlines** off on the view draws every part as its
solid.

Converting a view **renumbers it**, so the TechDraw dimensions measuring that
view need re-picking once — convert one view, compare it, then convert the
rest. The converted view keeps the colour, line width, draw style and
visibility the Draft view had, so it does not change appearance in the 3D
view. A view using `HiddenLines`, `Tessellation`, `Clip`, `ExclusionPoints` or
a projection mode other than `Solid` is refused rather than converted, because
this view does not reproduce those; so is a view sitting on anything other
than a Draft section plane. The section plane's own `Depth` is honoured, as it
is in Draft.

While modelling, two switches keep the drawings from chasing every change:
set **KeepUpdated** to false on the TechDraw page, and hide the section
views in the 3D view. Both are reversible, and the drawings catch up when
you turn them back on.

## Regenerating the images

The layout images above are generated, not hand-captured: `docs/gen_images.py`
builds each layout, hosts it in a real Arch Wall, and renders it offscreen with
the Parts Library's thumbnail renderer. Run it from the repository root:

```
"C:\Program Files\FreeCAD 1.1\bin\freecad.exe" docs/gen_images.py
```

It needs a GUI session (the offscreen renderer wants a GL context),
overwrites the generated layout images in `docs/images/` (the dialog
screenshots are hand-captured and untouched), and the layouts to render live
in the `DOORS`, `WINDOWS` and `STAIRS` lists at the top of the script.

## Walk Through

First-person mode for inspecting a model at eye height — mouse-driven.
Click **Walk Through**, then aim the small figure in the 3D view and
left-click: the camera starts there at the person height (1.65 m by
default) along the picked face's normal (a floor puts you on it, a wall
puts you in front of it). Placement runs on the Draft Snapper's real
mouse pipeline, so the stand point is the actual surface under the
cursor — a click on a 2nd-floor slab starts you there, and clicking bare
ground stands you on the z=0 plane. While walking:

- **Mouse wheel** — step forward/back along the view heading (one notch
  ≈ 30 cm; a fast scroll piles up notches, capped per step)
- **Hold Right-mouse + move** — look around
- **Esc**, **click the tool again**, or the panel's **Exit** — stop and
  restore the camera

The camera follows the ground: floors and stairs raise/lower your eyes
within a 0.6 m rise / 2 m drop tolerance; over gaps or big drops the
height is held. Clicking a storey whose slab doesn't exist under the
click keeps that level until you walk onto real geometry near it (e.g.
stairs). The task panel adjusts person height (meters, or ft/in when
your unit scheme is imperial), look-axis inversion, and the walk camera's
field of view (90°/67° horizontal) while you walk. Movement is
view-only — nothing in the document changes, and the camera/projection
you had before is restored on exit.
