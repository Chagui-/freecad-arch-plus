# Task Panel Switching Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Opening Transform or an ArchPlus edit panel accepts whatever task panel is open first, instead of refusing or getting stuck.

**Architecture:** A shared helper `acceptActivePanel()` in `archplus/common/panels.py`, called by every ArchPlus panel opener in place of its "a panel is already open" refusal. A Gui document observer in `archplus/common/transform_switch.py` catches FreeCAD entering Transform edit while another dialog is still showing, then accepts that dialog, resets the edit and re-runs Transform.

**Tech Stack:** Python, FreeCAD 1.1 `FreeCADGui.Control` / Gui document observer API, PySide `QTimer`, pytest with the repo's conftest fakes.

**Spec:** `docs/superpowers/specs/2026-12-01-task-panel-switching-design.md`

## Global Constraints

- Switching always *accepts* the open panel (`activeTaskDialog().accept()`), never rejects or force-closes it.
- If the open panel is still open after `accept()`, nothing new opens.
- No global Qt event filter on the tree or 3D views; native FreeCAD double-click behaviour is untouched.
- Creation commands (new wall/door/window/stairs) keep their current behaviour.

## Facts established in FreeCAD 1.1 (offscreen GUI probes, 2026-11-30/12-01)

- `FreeCADGui.Control.activeDialog()` returns `False` (not `None`) when nothing is open.
- `FreeCADGui.Control.activeTaskDialog()` returns a `TaskDialog` with `accept()`, `reject()`, `getDialogContent()`; `accept()` runs a Python panel's own `accept()` and works on C++ dialogs too. Returns `None` when nothing is open.
- The Transform dialog's content is one widget whose `metaObject().className()` is `"Gui::TaskTransform"`.
- Gui document `EditMode == 1` while in Transform edit.
- Opening Transform over another panel: FreeCAD prints "Can't show Gui::TaskTransformDialog since there is already an active task dialog", yet the object is put in edit mode (`slotInEdit` fires, `EditMode == 1`) while the old dialog stays active.
- Recovery order that works: `activeTaskDialog().accept()` → `Gui.ActiveDocument.resetEdit()` → reselect object → `Gui.runCommand("Std_TransformManip", 0)`. Calling `resetEdit()` *first* closes the old dialog without calling its `accept()` (edits lost), so it must come second.
- Native objects (sketch) double-clicked while Transform is open already switch correctly and keep the move.

## Review Focus

1. Old panel refuses to close on accept (e.g. validation): no new panel opens, no exception, and in the Transform case the object is not left in edit mode. Tested in Task 1 (helper) and Task 3 (observer: falls back to `resetEdit()` after a refused accept so the object is not stuck, leaving the old panel up).
2. The observer re-entering itself: re-running Transform fires `slotInEdit` again; it must be a no-op when the active dialog is already Transform. Tested in Task 3.
3. Double-clicking the same ArchPlus object whose panel is already open: accept closes it and the panel reopens fresh, with no duplicate panels. Tested in Task 4 (FreeCAD check).
4. `slotInEdit` arriving with no Gui ActiveDocument or a deleted object by the time the deferred call runs: the deferred recovery must re-check and quietly do nothing. Tested in Task 3.
5. Walls' `setEdit` returns True (FreeCAD edit mode) unlike doors/windows: when the old panel refuses, `setEdit` must return False so FreeCAD does not sit in edit mode without a panel. Tested in Task 2.

---

### Task 1: `acceptActivePanel()` helper

**Files:**
- Create: `archplus/common/panels.py`
- Test: `archplus/common/tests/test_panels.py`

**Interfaces:**
- Produces: `acceptActivePanel() -> bool` — True if no dialog is open afterwards (none was open, or the open one accepted and closed); False if a dialog is still open.

- [ ] **Step 1: Write the failing tests** using a fake `Control` installed with `monkeypatch.setattr(FreeCADGui, "Control", fake, raising=False)`. The fake tracks one dialog object with an `accept()` that either closes it or not.

```python
def test_nothing_open_is_ready(fake_control):            # activeDialog() False
    assert acceptActivePanel() is True
    assert fake_control.accepts == 0

def test_open_panel_is_accepted_and_closed(fake_control):
    fake_control.open(closes_on_accept=True)
    assert acceptActivePanel() is True
    assert fake_control.accepts == 1 and fake_control.rejects == 0

def test_panel_that_stays_open_blocks(fake_control):
    fake_control.open(closes_on_accept=False)
    assert acceptActivePanel() is False
    assert fake_control.accepts == 1

def test_accept_raising_blocks_without_propagating(fake_control):
    fake_control.open(accept_raises=True)
    assert acceptActivePanel() is False
```

- [ ] **Step 2: Run** `python3 -m pytest archplus/common/tests/test_panels.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement `acceptActivePanel()`**: check `activeDialog()` truthiness (it returns False, not None); call `activeTaskDialog().accept()` inside try/except that prints via `FreeCAD.Console.PrintError("ArchPlus: ...")`; return `not activeDialog()`. Import FreeCADGui inside the function, like the other common modules.
- [ ] **Step 4: Run** the same command. Expected: 4 passed.
- [ ] **Step 5: Commit** `git commit -m "Add a helper that accepts the open task panel"`

### Task 2: Openers accept instead of refusing

**Files:**
- Modify: `archplus/tools/doors/object.py` (`_openDoorsPlusPanel`, ~L1259)
- Modify: `archplus/tools/windows/object.py` (`_openWindowsPlusPanel`, ~L1098)
- Modify: `archplus/tools/stairs/object.py` (`doubleClicked`, ~L2845)
- Modify: `archplus/tools/partslib/gui.py` (`editLibraryPart` guard, ~L1561-1567)
- Modify: `archplus/tools/walls/gui.py` (`showWallPanel`, `showSegmentPanel`, ~L340-345) and `archplus/tools/walls/object.py` (`setEdit`, ~L1520)
- Test: `archplus/common/tests/test_panel_openers.py`

**Interfaces:**
- Consumes: `archplus.common.panels.acceptActivePanel() -> bool`
- Produces: `showWallPanel(obj) -> bool`, `showSegmentPanel(obj) -> bool` (were `None`); walls `setEdit` returns their result.

Each guard `if FreeCADGui.Control.activeDialog(): return False` (partslib: also its PrintError) becomes `if not panels.acceptActivePanel(): return False`. Walls openers gain the same guard before `showDialog` and return True after it. Update the "Don't stack panels" comments to say the open panel is accepted first.

- [ ] **Step 1: Write the failing tests**: one per opener, using the Task 1 fake control (move the fixture to `archplus/common/tests/conftest.py` so both files share it), and monkeypatching each tool's panel class to a stub so no Qt is built:

```python
def test_door_double_click_accepts_open_panel_then_opens(fake_control, stub_door_panel):
    fake_control.open(closes_on_accept=True)
    assert DoorsPlusViewProvider._openDoorsPlusPanel(vp, obj) is True
    assert fake_control.accepts == 1 and fake_control.shown == [stub_door_panel.instance]

def test_door_double_click_stays_put_when_open_panel_refuses(fake_control, stub_door_panel):
    fake_control.open(closes_on_accept=False)
    assert DoorsPlusViewProvider._openDoorsPlusPanel(vp, obj) is False
    assert fake_control.shown == []
```

  Same pair for windows, stairs `doubleClicked`, partslib `editLibraryPart` (stub `resolveEntry`/`load_manifest`), and walls `setEdit` (refusing → `setEdit` returns False). Use the real class names found in each module.
- [ ] **Step 2: Run** `python3 -m pytest archplus/common/tests/test_panel_openers.py -q`. Expected: the "accepts then opens" tests FAIL.
- [ ] **Step 3: Change the guards** as described above.
- [ ] **Step 4: Run** the new tests, then the full suite `python3 -m pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `git commit -m "Accept the open task panel before opening an ArchPlus edit panel"`

### Task 3: Transform switch observer

**Files:**
- Create: `archplus/common/transform_switch.py`
- Modify: `InitGui.py` (`add_ui`, after the tool imports: `transform_switch.install()`)
- Test: `archplus/common/tests/test_transform_switch.py`

**Interfaces:**
- Consumes: `acceptActivePanel() -> bool`
- Produces:
  - `isStuckTransform(edit_mode: int, content_classes: list[str]) -> bool`: True when `edit_mode == 1` and `"Gui::TaskTransform"` is not in `content_classes`.
  - `recover(doc_name: str, obj_name: str) -> None`: the deferred recovery.
  - `install() -> None`: registers one observer (idempotent via a module global; safe on add-on reload).

Observer `slotInEdit(vp)`: read `Gui.ActiveDocument.EditMode` and the active dialog's content class names; if `isStuckTransform(...)`, schedule `recover(doc, name)` with `QtCore.QTimer.singleShot(0, ...)`. Never acts inside the signal.

`recover`: re-check the document/object still exist and the state is still stuck, else return. Then `ok = acceptActivePanel()`; `Gui.getDocument(doc).resetEdit()` either way (never leave the object in edit mode); if `ok`, select only that object and `Gui.runCommand("Std_TransformManip", 0)`. Re-running fires `slotInEdit` again, which `isStuckTransform` rejects because the content is now `Gui::TaskTransform`.

- [ ] **Step 1: Write the failing tests**

```python
def test_transform_with_its_own_panel_is_not_stuck():
    assert isStuckTransform(1, ["Gui::TaskTransform"]) is False

def test_transform_under_another_panel_is_stuck():
    assert isStuckTransform(1, ["Gui::TaskView::TaskBox"]) is True

def test_other_edit_modes_are_ignored():
    assert isStuckTransform(0, ["Gui::TaskView::TaskBox"]) is False

def test_recover_accepts_then_resets_then_reruns(fake_gui):        # fake doc/Selection/runCommand
    recover("Doc", "Box")
    assert fake_gui.calls == ["accept", "resetEdit", "select Box", "Std_TransformManip"]

def test_recover_when_old_panel_refuses_resets_only(fake_gui):
    fake_gui.dialog_closes_on_accept = False
    recover("Doc", "Box")
    assert fake_gui.calls == ["accept", "resetEdit"]

def test_recover_after_object_deleted_does_nothing(fake_gui):
    fake_gui.delete("Box")
    recover("Doc", "Box")
    assert fake_gui.calls == []

def test_install_twice_registers_one_observer(fake_gui):
    install(); install()
    assert fake_gui.observers == 1
```

- [ ] **Step 2: Run** `python3 -m pytest archplus/common/tests/test_transform_switch.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** the three functions and the observer class; wire `install()` into `InitGui.add_ui` inside the existing try.
- [ ] **Step 4: Run** the new tests and the full suite. Expected: all pass.
- [ ] **Step 5: Commit** `git commit -m "Switch to Transform when it is opened over another task panel"`

### Task 4: FreeCAD verification and docs

**Files:**
- Create: `archplus/freecad_tests/verify_panel_switching.py` (`run()`, using `_harness.check`)
- Modify: `archplus/freecad_tests/run_all.py` (import + `_run_one("verify_panel_switching", ...)`)
- Modify: `docs/TOOLS.md` (one short paragraph: opening Transform or an ArchPlus panel accepts the open panel)

**Interfaces:**
- Consumes: Tasks 1-3, `transform_switch.install()` called at the top of `run()` (the harness does not run `InitGui`).

Checks (one `h.check` each, `h.process_events` after each action):
- S1 Transform → door: Transform open on a box, move it, door `doubleClicked` → door panel active, box keeps the move, box not in edit.
- S2 door panel → Transform: door panel open, run `Std_TransformManip` on a box → active content is `Gui::TaskTransform`, door panel's accept ran (its transaction committed: the change made in the panel is still on the door after closing).
- S3 sketch edit → Transform: sketch in edit, run Transform on a box → Transform active, sketch no longer in edit.
- S4 Transform → sketch (native, unchanged): sketch editor active, box keeps the move.
- S5 refusing panel: a stub Python panel whose `accept()` does not close; double-click a door → stub still active, no door panel; run Transform on a box → stub still active, box not left in edit (`getInEdit()` is None).
- S6 same door twice: door panel open, double-click same door → exactly one door panel active.

- [ ] **Step 1: Write `verify_panel_switching.py`** with S1-S6 and register it in `run_all.py`.
- [ ] **Step 2: Run** from PowerShell: `"C:\Program Files\FreeCAD 1.1\bin\freecad.exe" archplus/freecad_tests/run_all.py`, then read `%TEMP%\archplus_verify.log`. Expected: all S1-S6 PASS, no new FAIL elsewhere.
- [ ] **Step 3: Update `docs/TOOLS.md`.**
- [ ] **Step 4: Commit** `git commit -m "Verify task panel switching in FreeCAD and document it"`
