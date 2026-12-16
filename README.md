# ArchPlus

A FreeCAD add-on that extends the built-in **BIM** workbench with enhanced
Arch tools. It adds an **ArchPlus** toolbar and menu inside the BIM workbench.

It currently provides enhanced parametric **Stairs**, **Walls**, **Doors**,
and **Windows** tools, a **Parts Library** for inserting catalog
furnishings, and a first-person **Walk Through** mode.

<img src="docs/images/toolbar.png" alt="The ArchPlus toolbar in the BIM workbench, with the Walls dropdown menu open" width="350">

## What's inside

| | |
|---|---|
| <img src="docs/images/stairs_landing.jpg" alt="Stairs with a landing" width="100"><img src="docs/images/stairs_half_turn.jpg" alt="Half-turn stairs" width="100"><img src="docs/images/stairs_quarter_turn.jpg" alt="Quarter-turn stairs" width="100"> | **Stairs** — live-preview configuration, configurable landings, and half-/quarter-turn winders. [Guide](docs/TOOLS.md#stairs) |
| <img src="docs/images/door_single_swing.jpg" alt="Single-swing door hosted in a wall" width="100"><img src="docs/images/doors_double_swing.jpg" alt="Double-swing door hosted in a wall" width="100"> | **Doors** — swing, sliding and opening-only doors hosted in walls, with a live-preview panel and mouse placement. [Guide](docs/TOOLS.md#doors) |
| <img src="docs/images/window_single_sliding.jpg" alt="Single sliding window" width="100"><img src="docs/images/window_double_casement.jpg" alt="Double casement window" width="100"><img src="docs/images/window_round_fixed.jpg" alt="Round fixed window" width="100"> | **Windows** — rectangular and round windows, casement and sliding, hosted in walls at sill height. [Guide](docs/TOOLS.md#windows) |
| | **Walls** — sketch-based segmented walls: runs build as mitered chains, segments nest with inherited overrides, and they host the doors and windows above. [Guide](docs/TOOLS.md#walls) |
| <img src="docs/images/parts-catalog.jpg" alt="The Parts Library browser" width="600"> | **Parts Library** — a one-screen catalog browser for parametric furniture, extensible with plain JSON manifests (no code) or Python builders. [Guide](docs/PARTS-LIBRARY.md) |
| | **Walk Through** — first-person mode, mouse-only: aim the figure, click to place your eyes, walk floors and stairs with the mouse wheel, look with right-mouse drag. [Guide](docs/TOOLS.md#walk-through) |

## Installation

Clone (or copy) this repository into your FreeCAD user `Mod` folder:

- **Linux:** `~/.local/share/FreeCAD/Mod/ArchPlus` (or, for FreeCAD 1.1,
  `~/.config/FreeCAD/...`)
- **Windows:** `%APPDATA%\FreeCAD\v1-1\Mod\ArchPlus` for FreeCAD 1.1,
  `%APPDATA%\FreeCAD\v26-3\Mod\ArchPlus` for FreeCAD 26.3

The exact path is `FreeCAD.getUserAppDataDir()` + `Mod` (run it in FreeCAD's
Python console). Restart FreeCAD, switch to the **BIM** workbench, and use the
**ArchPlus** toolbar.

## Quick start

BIM workbench → **ArchPlus** toolbar:

- **Stairs** → configure → **OK**. Double-click a stairs object to edit it.
- **Doors** → click a wall face to place → configure in the panel. Double-click
  (or right-click → Edit) a door to reopen the panel; right-click →
  **Reposition (pick point)** to move it with the mouse.
- **Windows** → click a wall face to place (drops to a 900 mm sill height by
  default) → configure in the panel. Double-click (or right-click → Edit) a
  window to reopen the panel; right-click → **Reposition (pick point)** to
  move it with the mouse.
- **Walls** → select a sketch, **Walls → Wall**, set the dimensions →
  **OK**. Click wall faces in the 3D view, then **Walls → Split / move
  segment…** to carve them into their own segments; deleting the wall takes
  its segments with it.
- **Parts Library** → filter by room chip and/or search the catalog in the
  library tab, edit its parameters, then click **Place** and click a floor
  or wall face to insert it. Right-click a placed part → **Reload from
  library** to refresh it from its manifest.
- **Walk Through** → aim the figure in the 3D view and left-click → move
  with the mouse wheel, hold the right mouse button to look, click the
  tool again to exit.

## Documentation

- [Tools guide](docs/TOOLS.md) — stairs, walls, doors, windows and
  walk-through in detail.
- [Parts Library](docs/PARTS-LIBRARY.md) — browser features and the part
  authoring guide (manifests, model files, builders, IFC metadata).
- [Testing](docs/TESTING.md) — how the headless test suite works.
- [Roadmap](docs/ROADMAP.md) — planned work.

## Requirements

- FreeCAD 1.1 or 26.3 (the BIM/Arch modules must be available).

## License

LGPL-2.1-or-later. This add-on includes modified copies of FreeCAD's
`ArchStairs.py` and `ArchWindow.py` (© Yorik van Havre), so as a derivative
work it is licensed under the same terms. `ArchWindow.py` is shared by both the
Doors and Windows tools (each keeps its own copy). See [LICENSE](LICENSE).
