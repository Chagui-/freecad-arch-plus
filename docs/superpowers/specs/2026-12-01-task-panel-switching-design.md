# Task panel switching

## Intent

Moving between FreeCAD's Transform tool and an object's own edit panel takes
two steps today: close one panel, then open the other. The user wants one: opening
either side accepts whatever panel is open (as if OK were pressed) and opens
the new one.

## Goals

- Opening Transform (`Std_TransformManip`, from the menu, toolbar or context
  menu) while any task panel is open accepts that panel, then shows Transform
  on the selected object. Covers ArchPlus panels and FreeCAD's own (sketcher,
  native Arch panels).
- Double-clicking an ArchPlus object (door, window, wall, wall segment,
  stairs, library part) while any panel is open, Transform included, accepts
  that panel, then opens the object's panel. The same holds for the "Edit"
  entry that routes through `setEdit`.
- Double-clicking a native FreeCAD object while Transform is open keeps
  working as it does today: FreeCAD already resets the Transform edit (the
  move is kept) and opens the object's editor. Verified in FreeCAD 1.1.

## Non-goals

- No global tree / 3D-view double-click hook. Native objects already switch
  out of Transform on their own.
- No change to how native FreeCAD objects behave when a non-Transform panel is
  open and they are double-clicked.
- Creation commands (new wall, new door, ...) keep their current behaviour.

## Anti-goals

- Never discard edits: switching always *accepts* the open panel. If that panel
  refuses to close (its accept leaves the dialog open, e.g. an invalid value),
  nothing new opens and the user stays where they were.
- Never leave an object stuck in transform edit mode with no panel to close it,
  which is what FreeCAD does today when Transform is opened over another panel.

## Approaches

1. **Shared "accept then open" rule plus an edit-mode observer** (picked).
   One helper in `archplus/common` accepts the active task dialog and reports
   whether it closed. Every ArchPlus panel opener calls it instead of refusing.
   A Gui document observer (`slotInEdit`, a supported FreeCAD hook) spots
   the stuck case (an object entered Transform edit while a different
   dialog is still active), accepts the old dialog, and re-enters Transform.
2. Global Qt event filter on the tree and 3D views, accepting the open panel on
   any double-click. Rejected: it relies on FreeCAD's widget internals and
   would fire on double-clicks that open nothing. Testing showed FreeCAD
   already handles native objects.
3. Wrapping `Std_TransformManip`'s QAction to accept first. Rejected: it does
   not reach every route into Transform, and slot order on a C++ action
   is not ours to control.

## Design

- `archplus/common/panels.py`: `acceptActivePanel()` returns True when no
  dialog is open, or after accepting the open one and confirming it closed;
  False if it stayed open. Accepting goes through
  `FreeCADGui.Control.activeTaskDialog().accept()`, which works for C++ and
  Python dialogs alike.
- The panel openers in doors, windows, stairs, walls and partslib replace their
  `if activeDialog(): refuse` guard with `if not acceptActivePanel(): refuse`.
- Transform observer: registered once at workbench load. On `slotInEdit` for an
  object whose edit mode is Transform while the active dialog is not
  the Transform dialog: defer to the event loop, reset that edit, accept the
  old dialog, and if it closed, re-run Transform on the same object. Must not
  re-trigger itself.

## Left to the builder

- How to tell the Transform dialog apart from the others (its dialog content,
  or the document's edit mode).
- Whether accept must be deferred with `QTimer.singleShot(0, ...)` when called
  from inside a double-click or edit handler.

## Verification

Headless pytest for the helper and the openers' guards. Offscreen-GUI FreeCAD
check for each switch: Transform → ArchPlus panel, ArchPlus panel → Transform,
sketcher → Transform, Transform → sketch (unchanged), and an accept that
refuses to close.
