# Parts Library

The Parts Library is different in kind from the other tools: it is a content
library and browser rather than a modified copy of a native Arch module,
inserting single lightweight objects built from bundled part definitions.

## Browser features

ArchPlus ships a starter catalogue of 36 parametric furniture parts across
Kitchen, Dining Room, Bedroom, Living Room, Bathroom and Office, plus one
dummy part — a plain cube under `basic/dummy-cube` that declares no facet at
all, so it appears under `All` and in the `(unclassified)` room chip instead
of among a real room's parts — alongside the faceted vocabulary
(`archplus/tools/partslib/library/facets.json`) and the browser/placement
machinery. The shipped parts are floor- or wall-hosted (the
placement machinery also supports ceiling and free hosts, currently unused by
the catalogue), so wall cabinets, mirrors and curtains position against a
wall the way a door does.

<img src="images/parts-catalog.jpg" alt="The Parts Library browser" width="400">

- **One-screen browser** — click **Parts Library** to open a full-window
  "ArchPlus Library" tab in FreeCAD's MDI area (alongside any open document
  tabs) that opens directly onto a card grid — no separate categories page
  and no drill-down. A wrapping row of chips above the grid (`All` plus one
  per room that has a part, each showing its count and facet icon) filters
  the grid in place; clicking the already-selected chip does nothing rather
  than rebuilding the grid and losing your selection. The tab stays open
  across placements, so you can insert several parts in a row without
  reopening anything.
- **Multi-valued facets** — a part can belong to several rooms at once (a
  mirror under both Bathroom and Bedroom, for example) and its chip count
  and card both appear under each room it declares.
- **Search** — a debounced search box (250 ms after the last keystroke)
  filters the grid by name, keyword, family and description.
- **Part families** — an optional `collection.json` one level above a group
  of part folders gives them a shared family name, shown as a line under
  the part's name on its card and in the detail sidebar (see "Adding parts
  to the library" below); a part with no governing collection, or one that
  declares no `label`, shows no family line at all.
- **Preview** — selecting a card shows a rendered preview, its parameters
  and its description in the sidebar. On FreeCAD 1.1 this is always a
  static rendered image, not a live/rotatable 3D view — pivy's bundled
  Quarter widget cannot be constructed on this build's Qt6-based `pivy.qt`
  shim, so the panel falls back to a still render automatically (see
  [PARTS-LIBRARY-VERIFICATION.md](PARTS-LIBRARY-VERIFICATION.md) for the full
  cause). An unedited selection serves the part's committed `thumbnail.jpg`
  directly rather than rebuilding it, so most parts show a preview
  immediately rather than after a rebuild.
- **Declared parameters** — parts expose their declared parameters in the
  sidebar as one flat list; editing them rebuilds
  the shape in place. A parameter declared `"auto"` is measured back off the
  built shape, so a derived dimension can never disagree with the geometry.
- **Host-aware click-to-place** — click **Place**, then click a floor or
  wall face: the part drops to the correct height for its declared host
  (e.g. a wall-hung mirror lands at the wall base plus its mounting height) and
  orients to the face.
- **Single-object insertion, no tree pollution** — placing a part adds
  exactly one object with no children, and deleting it leaves the tree
  completely clean.
- **Reload from library** — right-click a placed part and choose **Reload
  from library** to re-read its manifest and rebuild it; opening or
  recomputing a document never silently rebuilds a part from a
  since-edited definition on its own.
- **Part colours** — a placed part is painted in the colours of what it is
  made of. Wood parts come in three shades of brown (its case, the surfaces
  you use, its doors); everything else is grey — upholstery and moulded
  white bodies at 80% white, hardware 80% black, and glazing tinted blue and
  genuinely see-through. At most three colours on a part and usually two, so
  a kitchen unit reads as a case, a worktop and a handle rather than one flat
  block. A `Material` set on the part wins over them.

### Usage

BIM workbench → **ArchPlus** toolbar → **Parts Library** → filter by room chip
and/or search the catalog in the library tab, edit its parameters, then click
**Place** and click a floor or wall face to insert it. Right-click a placed
part → **Reload from library** to refresh it from its manifest.

## Adding parts to the library

A part is a folder under `archplus/tools/partslib/library/<family>/<part>/`
containing a `part.json` manifest — e.g. all 37 shipped parts currently live
under one family, `basic/`. Unlike the old category folders this replaced,
the family level is not cosmetic: a family can hold a `_shared.py` with
massing reused by several of its parts (see 2b), and a part's id is derived
from its full path, e.g. `basic/mirror`. Parts are found by their manifest,
and grouped in the browser by the **facets** they declare — that grouping is
independent of the family folder a part happens to live in.

> **One-time break (2026-08-17).** Part ids are now derived from the folder
> path, so `mirror` became `basic/mirror`. A document saved before this keeps
> its geometry — the object holds its own cached shape and ArchPlus warns
> `part 'mirror' is not in the library` rather than touching it — but its
> `Parameters` group disappears from the property editor (the properties are
> hidden, not merely locked). Delete and re-place the part to get parametric
> editing back.

### Giving a group of parts a family: `collection.json`

The folder-path "family" above (`basic/`, or an `ikea/malm/` you might add)
is an organisational grouping — it drives id derivation and lets sibling
parts share a `_shared.py`. It is a separate thing from the **family line**
shown on a part's card and in its detail sidebar, which comes from an
optional `collection.json` placed **one level above** the part folders it
covers — e.g. `library/ikea/malm/collection.json` governs every part under
`library/ikea/malm/<part>/`. Its fields:

| field | meaning |
|---|---|
| `schema` | Must be `1` if present. |
| `label` | Optional. The family line's text on the card and in the sidebar. |
| `description` | Optional. Shown as the family line's tooltip. |

An absent `label` — `library/basic/`'s actual state — means no family line
at all, not a placeholder: badging all 37 generic parts with an identical
"Basic" would repeat the low-information line the card used to show instead
(a monospaced row of parameter labels). When more than one `collection.json`
could apply to a part, **the nearest ancestor wins** — a
`library/ikea/malm/collection.json` overrides `library/ikea/collection.json`
for parts under `malm/`, letting a pack later split into sub-collections
without editing any part.

There are two ways to give a part its geometry, and only one of them involves
writing code:

| | Geometry from | Write Python? | Parametric |
| --- | --- | :-: | :-: |
| **Model file** | a `.step`/`.brep` you drop in the folder | no | no — fixed geometry |
| **Builder** | a Python function that computes the shape | yes | yes — any size |

Everything in the shipped library is a builder, because a generated cabinet
can be any width. Reach for a model file when the geometry is fixed anyway —
a manufacturer's download, or something too organic to describe in code.

### 1. Write the manifest

`archplus/tools/partslib/library/basic/my-stool/part.json`:

```json
{
  "schema": 1,
  "name": "Bar stool",
  "description": "Round stool with a footrest ring.",
  "keywords": ["stool", "bar", "seating"],
  "facets": {
    "function": "Seating",
    "element": "Chair",
    "room": ["Kitchen", "Dining"]
  },
  "params": {
    "Height": { "type": "Length", "default": 750 },
    "SeatDiameter": { "type": "Length", "default": 340 }
  },
  "placement": { "host": "floor", "offset": 0 },
  "geometry": {}
}
```

- `schema`, `name`, `facets` and `geometry` are required; the rest are
  optional. `id` is *not* one of them — it is derived from the part's folder
  path (`basic/my-stool` here). A manifest may still declare an `id` to pin
  identity across a later folder rename; when present it must be a
  lowercase, `/`-joined slug.
- Every facet value must already exist in
  `archplus/tools/partslib/library/facets.json` — an unknown one is a hard
  error, not a silent pass. `room` is multi-valued (a list); `function` and
  `element` take a single string.
- `params` become editable properties on the placed object. Types:
  `Length`, `Angle`, `Integer`, `Bool`, `String`, `Choice`. Declare only what
  a drawing or a schedule would actually name — a part averages three. Every
  proportion the builder can scale from those (panel thicknesses, leg sizes,
  door and shelf counts) belongs in the builder, not here.
- `placement.host` is one of `floor`, `wall`, `ceiling`, `free`, and
  `offset` is millimetres from that surface — e.g. a wall cabinet uses
  `{"host": "wall", "offset": 1500}` to hang at 1500 mm.
- A part lands with its **contact face** on the face you click: its bottom on
  a floor, its **back** on a wall (only yawing, so it stays upright and hangs
  in the room in front of the wall), its top under a ceiling. The offset then
  runs from the host object's base, so clicking a wall anywhere gives the
  same height.

Placement keys beyond `host` and `offset`:

| key | meaning |
|---|---|
| `placement.offsetParam` | Optional. Name a `Length` param and the offset comes from it instead of the literal `offset`, which stays the fallback. This is how a *continuous* height is expressed — a wall cabinet's `MountingHeight` — where a `Choice` option's `placement` could only offer a few fixed values. Editing the param on a placed part moves it. |
| `placement.offsetTo` | Optional, `bottom` (the default) or `top`: which end of the part the offset measures to. A cabinet's offset is to its underside; a curtain's is to its rail, and the fabric hangs below it. |

| key | meaning |
|---|---|
| `params.<name>.label` | Display name. The key itself stays the builder argument and the property name. |
| `params.<name>.default` | A number, a string, or `"auto"` — meaning the builder derives it. Only `Width`, `Depth` and `Height` may be `"auto"`: those are what a built shape can be measured for, so the derived value can be read back into the property editor. Anything else would show 0 forever, so derive it in the builder without declaring a param. |
| `params.<name>.options` | `Choice` only: ordered value to `{label, placement?}`. A selected option's `placement` merges per key over the part's. |
| `params.<name>.unit` | `Length` only: the unit the browser panel SHOWS this field in, as `{"metric": ..., "imperial": ...}`. Both halves are required. Metric: `mm`, `cm`, `m`. Imperial: `in`, `ft`. Omit it unless the part needs it — see below. |

Values in `part.json` are always **millimetres**, whatever unit the panel
shows. The panel draws every `Length` in centimetres — inches if the user's
FreeCAD unit schema is imperial — because that is the scale a furniture
drawing is dimensioned at: the whole bundled catalogue reads between 5 and
220 cm. A part whose dimensions genuinely live elsewhere (a metres-long
partition, a millimetre-scale detail) says so with `unit`, per field. The
test suite enforces this: a `Length` default that would read in thousands or
below one in its own field fails `test_library_content.py`, which is the
signal that the field wants a `unit` rather than that the part is unusual.
Whichever unit a field shows, the user can still type any other one into it
(`18 mm`, `1 m`, `2 ft`, `5' 6"`).

```json
"params": {
  "ScreenSize": { "type": "Integer", "default": 55 },
  "Width":      { "type": "Length",  "default": "auto" },
  "Mounting":   { "type": "Choice",  "default": "stand",
                  "options": {
                    "stand": { "label": "On stand" },
                    "wall":  { "label": "Wall-mounted",
                               "placement": { "host": "wall", "offset": 1100 } }
                  } }
}
```

### 2a. Geometry from a model file (no code)

Drop the file in the part's own folder and leave the part with no
`builder.py`. No Python, no new module — the missing file is what tells
ArchPlus to fall back to the stock asset builder, which reads
`geometry.assets`:

```
archplus/tools/partslib/library/geberit-icon/
  part.json
  geberit-icon.step        # or .brep — as downloaded
  .cache/                  # generated on first load, gitignored
```

A purchased single model like this has no family of its own, so it sits
directly under `library/` rather than inside one — the standalone case.

```json
"geometry": {
  "assets": { "body": "geberit-icon.step" },
  "transform": { "rotate": [90, 0, 0], "anchor": "back-bottom-center" }
}
```

- `assets` maps a name to a file **inside the part's own folder**. An absolute
  path, or one containing `..`, is rejected — a manifest is data and must not
  be able to reach arbitrary files.
- `asset.single` expects the name `body`. That is its whole contract.
- A `.step` is parsed once and cached beside it as `.cache/<name>.brep`;
  later loads read the cache, which skips STEP translation entirely. The
  cache is gitignored and regenerates itself, so never commit it.

`transform` is what makes a vendor file usable. Downloads arrive at whatever
origin and orientation the vendor chose, and the browser measures `W × D × H`
from the built shape — so an un-normalised part reports nonsense and lands in
the wrong place:

- `unitScale` — multiply if the file is not in millimetres.
- `rotate` — `[x, y, z]` degrees, applied after scaling. Get the part to
  ArchPlus axes: X width, Y depth with the back at +Y, Z up.
- `anchor` — moves a named point of the bounding box to the origin, applied
  last. One of `origin`, `center`, `bottom-center`, `top-center`,
  `back-bottom-center`, `front-bottom-center`, `back-center`, `front-center`.
  A floor-standing part wants `bottom-center`; something that hangs flat on a
  wall wants `back-bottom-center`.

Normalisation happens once, at build time, which is why placement never has
to know anything about a file's internal quirks.

Two honest caveats. Reading a shape this way discards per-solid colours and
product names from a STEP assembly — set one material on the part instead.
And **nothing in the shipped library uses this path yet**: all 37 parts are
builders, so this route is exercised by the test suite but not by real
content. Expect to be the first to shake it out.

### 2b. Write a builder (parametric geometry)

A part's geometry code lives in its own folder, next to its manifest. Create
`builder.py` beside `part.json` and give it a `build` function — nothing in
the manifest names it, and nothing needs registering:

```python
# archplus/tools/partslib/library/basic/bar-stool/builder.py
from archplus.tools.partslib import shapes as sh


def build(params, assets, ctx):
    """One docstring line, then the params it reads."""
    height = float(params.get("Height", 750))
    diameter = float(params.get("SeatDiameter", 340))
    ...
    return sh.fuse_all([seat] + legs)      # -> a Part.Shape
```

The contract is `def build(params, assets, ctx) -> Part.Shape`. Import
`Part`/`FreeCAD` *inside* the function, never at module scope, so the
headless test suite can import the module without FreeCAD present.

A param declared with `"default": "auto"` arrives as `None`. That is the
instruction to derive it — "an 800mm cabinet has two doors" is design
knowledge, and it belongs here rather than enumerated in the manifest.
Because the key is always present, `params.get(name, fallback)` no longer
protects you; test for `None` explicitly:

```python
door_count = params.get("DoorCount")
if door_count is None:
    door_count = 1 if width < 700 else 2
door_count = max(int(door_count), 0)
```

A part with **no** `builder.py` is an asset-only part: it is built by the
stock asset builder from the file named in `geometry.assets`. The absence of
the file is what guarantees no code from that folder runs.

`shapes.py` carries the shared massing primitives — `rounded_box`,
`square_leg`, `roll_top`, `panel_reveal_boxes`, `cut_boxes`, `toe_kick`,
`bar`, `tube_elbow`, `place`, `fuse_all`. Prefer them: every fillet in there
already falls back to a sharp edge rather than aborting the build when OCC
refuses.

Massing shared by several parts in the same family goes in the family's
`_shared.py`, reached as `from .. import _shared`. That relative import means
"my family" at any depth, so a part can later move into a sub-family folder
without editing its builder.

The two routes are not exclusive. `assets` is handed to every builder, so a
builder can generate the parametric part and load a fixed one for the rest —
a carcass computed from `params`, with a purchased handle fused on:

```python
def build(params, assets, ctx):
    carcass = sh.rounded_box(params["Width"], params["Depth"], params["Height"])
    handle = assets.shape("handle")        # from the manifest's assets map
    return sh.fuse_all([carcass, sh.place(handle, x=..., y=..., z=...)])
```

### 3. Conventions that matter

These apply to builders — a model file is whatever the vendor drew. They are
not style preferences; each one came from something looking wrong in a
render:

- **Axes.** X is width, Y is depth with the *back* at +Y, Z is up. Build
  from the origin so the part's minimum corner is (0, 0, 0); placement puts
  that corner on the picked point.
- **Measure what you advertise.** The browser shows `W × D × H` measured
  from the built shape, so a handle or cornice sticking out past the
  declared `Width` makes the catalogue lie. Build overhangs *inward*: make
  the top the advertised size and inset the carcass behind it.
- **Square, not round.** A 36 mm cylinder renders as a single line with no
  shading at thumbnail size. Legs and posts are square section.
- **Solid, not scattered.** Where the real object is one soft mass (a sofa),
  model one mass and *cut* the cushion seams into it. Separate floating
  cushions read worse.
- **A base unit is a box, not a block.** Its top is the worktop, or the sink
  dropped into it, so `_shared.carcass(..., open_top=True)` hollows the
  carcass and leaves it open at 18 mm in from every edge. A sink's body is
  cut back to its bowls for the same reason: the bowl has to hang in the
  cabinet's interior rather than in its material. Wall and tall units have a
  top panel of their own and keep the default solid carcass.
- **Don't round a solid's plan corners and its top edge.** The two fillets
  collide at the corners and leave a picture-frame rim. Use `roll_top` for a
  roll that runs through.
- **Batch your cuts.** `cut_boxes()` subtracts a compound in one boolean.
  Twenty sequential cuts against a growing solid cost real seconds.
- **Say what each piece is.** A builder ends in `sh.fuse_all({role:
  [pieces], ...}, ctx)`, grouping its pieces by role: `carcass`, `top` and
  `front` are the wood, `soft` is upholstery and bedding, `shell` a moulded
  body (a tub, a bowl, a fridge — anything that is not wood and not
  hardware), `glass` glazing, `fitting` hardware. Each face is then painted
  with its own piece's colour, so the roles are what make a part readable —
  three colours is the ceiling, two is the usual answer, and a role that is
  not in `palette.py` fails the build rather than painting the wrong
  colour. `verify_part_colours.py` checks both halves.
- **Give the doors a piece of their own.** `_shared.carcass` builds a solid
  with its fronts *cut* into it, so a cabinet's doors would otherwise be
  part of the carcass and could not take the `front` colour. Where that
  matters — a tall unit, a wardrobe, where the door line is the whole of
  what you see — `_shared.split_front(carcass, width, height)` returns the
  door layer and the rest as two disjoint pieces: the shape is unchanged,
  and the doors get their own colour.
- **Avoid non-uniform scaling.** `oval()` runs a shape through
  `transformGeometry`, turning it into a BSpline surface that is far more
  expensive to tessellate — one such surface once cost 17 s per thumbnail.

### 4. Check it

```bash
uv run --no-project --with pytest python -m pytest -q
```

`archplus/tools/partslib/tests/test_library_content.py` scans the real shipped
library, so a malformed manifest, an unknown facet value, a part folder whose
builder.py fails to load, an unknown placement host or a facet icon missing
from disk all fail here rather than reaching a user as an empty panel.

Then open the Parts Library in FreeCAD and look at it. The test suite runs
without FreeCAD, so it cannot tell you whether a boolean succeeded, a fillet
silently fell back, or the thing simply looks wrong — only your eyes can.
The first open renders a thumbnail per part (with a progress dialog) and
caches it as `thumbnail.jpg` beside the manifest; commit that so a fresh
clone opens to a populated grid. Delete it to force a re-render after
changing geometry.

### IFC metadata

A placed part is an `ArchComponent`, so it carries `Description`, `IfcType`
and `IfcProperties` — and `IfcProperties` round-trips into IFC property sets
on export. This is the difference between a decorative block and something
that survives into the model a consultant receives.

`IfcType` is resolved in this order, first hit wins:

1. an explicit `"ifcType"` on the part,
2. the `ifcType` on the part's `element` facet value,
3. the `ifcType` on its `function` facet value,
4. `"Building Element Proxy"`.

So in practice you set it **once per element** in
`archplus/tools/partslib/library/facets.json` and never think about it again.
Override on the part only when one element covers two IFC types — a browse
category like "Bathtubs & Showers" grouping an `IfcSanitaryTerminal` with
something else.

`ifcProperties` is a flat map whose values encode the property set, the IFC
type and the value, separated by double semicolons:

```json
"ifcProperties": {
  "Manufacturer":   "Pset_ManufacturerTypeInformation;;IfcLabel;;Geberit",
  "ModelReference": "Pset_ManufacturerTypeInformation;;IfcLabel;;204060"
}
```

`"Pset;;IfcType;;Value"`. Parameters describe geometry; metadata is declared
at part level and is shared by the resulting object. Get the encoding wrong
and the property is dropped silently on export rather than raising — so
check a real export before trusting it.

Dimensions do **not** belong here. Width, depth and height are measured from
the built shape, so a hand-typed dimension would be a second source of truth
free to disagree with the geometry.

### Adding a new facet value

To use a room, function or element the vocabulary doesn't have yet, add it
to `archplus/tools/partslib/library/facets.json` *and* drop a matching 24×24
line-art SVG into `archplus/tools/partslib/resources/icons/facets/` using
`stroke="currentColor"` so it works in both themes. A test asserts every
referenced icon exists — a missing one renders as a blank card with nothing
in the console to explain why.

Add further part folders under `archplus/tools/partslib/library/` (each with
its own `part.json` manifest, validated against that vocabulary) to extend
the catalogue; an empty result set shows a plain message instead of a blank
void — `"No parts in the library yet"` when the library is empty, and
`"No parts match this search"` when a search has no matches.
