# SPDX-License-Identifier: LGPL-2.1-or-later
#
# ArchPlus section views: a plan cut that draws library parts as their cached
# plan drawing instead of their solid.
#
# Why our own object rather than Draft's Shape2DView: the drawing has to be
# substituted where the shapes are gathered, and Draft offers no seam there
# (its only per-object call is _get_shapes(shape), which never sees the
# object). Patching Draft was ruled out - this add-on calls FreeCAD's APIs, it
# does not change them. So this view mirrors Draft's Shape2DView.execute for
# the parts it is not substituting: same gathering, same cut, same projection,
# same flags. Where it mirrors, the comment says so.
#
# The projection is the same call Draft makes (TechDraw.projectEx over the
# visible edge groups), which is what makes "the walls draw identically" a
# testable claim rather than a hope.

import os

import FreeCAD

PROP_GROUP = "Section"
ICON = os.path.join(os.path.dirname(__file__), "resources", "icons",
                    "SectionView.svg")


def _cut_depth(plane):
    """The plane's Depth as a number, 0.0 when it has none.

    Draft reads it the same way (`obj.Base.Depth.Value`) and passes it to
    `Arch.getCutVolume`, which turns a non-zero Depth into a *band*: the
    volume above the plane fused with everything below `plane_z - depth`, so
    the cut keeps only what lies between the two. One resolution, both users:
    the rule that decides whether a part may take a drawing, and the cut
    itself. Two readings of the same property could disagree.
    """
    depth = getattr(plane, "Depth", None)
    return (depth.Value if depth is not None else 0.0) or 0.0


class _SectionView:
    def __init__(self, obj):
        obj.Proxy = self
        self.setProperties(obj)

    def setProperties(self, obj):
        """Declare the settings this view reproduces.

        Only the flags whose behaviour is mirrored from Draft are declared -
        a setting that cannot be honoured must not exist, so a converted view
        can never draw something other than what it says.
        """
        pl = obj.PropertiesList
        if "Base" not in pl:
            obj.addProperty("App::PropertyLink", "Base", PROP_GROUP,
                            "The section plane this view cuts through")
        if "ProjectionMode" not in pl:
            obj.addProperty("App::PropertyEnumeration", "ProjectionMode",
                            PROP_GROUP, "How the objects are projected")
            obj.ProjectionMode = ["Solid"]
            obj.ProjectionMode = "Solid"
        if "FuseArch" not in pl:
            obj.addProperty("App::PropertyBool", "FuseArch", PROP_GROUP,
                            "Fuse wall and structure objects of one material")
            # False, as a fresh Draft view's is: this view has to draw what
            # the view it replaces draws, and the convert command copies that
            # view's value across.
            obj.FuseArch = False
        if "OnlySolids" not in pl:
            obj.addProperty("App::PropertyBool", "OnlySolids", PROP_GROUP,
                            "Project solid geometry only")
            obj.OnlySolids = False
        if "VisibleOnly" not in pl:
            obj.addProperty("App::PropertyBool", "VisibleOnly", PROP_GROUP,
                            "Project visible objects only")
            obj.VisibleOnly = False
        if "ExclusionNames" not in pl:
            obj.addProperty("App::PropertyStringList", "ExclusionNames",
                            PROP_GROUP,
                            "Names of objects left out of the projection")
        if "PartOutlines" not in pl:
            obj.addProperty("App::PropertyBool", "PartOutlines", PROP_GROUP,
                            "Draw library parts as their cached plan drawing")
            obj.PartOutlines = True
        if "AutoUpdate" not in pl:
            obj.addProperty("App::PropertyBool", "AutoUpdate", PROP_GROUP,
                            "Recompute this view when its inputs change")
            obj.AutoUpdate = True

    def onDocumentRestored(self, obj):
        """Documents saved by a build that gave the view no view provider come
        back invisible (see _ViewProviderSectionView): put one on, so a view
        converted before this existed draws again."""
        _attachViewProvider(obj)

    def execute(self, obj):
        """Rebuild the view's shape; never raise into the recompute.

        A failure keeps the last good shape and says so, because a stale
        drawing beats a broken document - and a view that raised here would
        take the whole recompute down with it.
        """
        if not getattr(obj, "AutoUpdate", True):
            return
        try:
            shape = self._build(obj)
            obj.Shape = shape
        except Exception as exc:
            FreeCAD.Console.PrintWarning(
                "ArchPlus: section view '%s' could not rebuild (%s); "
                "keeping the last shape\n" % (obj.Label, exc))
            return

    def _build(self, obj):
        import Part

        plane = obj.Base
        if plane is None:
            return Part.makeCompound([])
        direction = plane.Placement.Rotation.multVec(FreeCAD.Vector(0, 0, 1))
        # Resolved once, here, and handed to both the substitution rule and
        # the cut: what a plane's Depth cuts away must not take a drawing
        # either, and two readings of the same property could disagree.
        depth = _cut_depth(plane)
        objs = self._objects(obj, plane)
        drawings = []
        solids = []
        # The substituted objects too: they are not drawn as solids, but the
        # cut volume is sized from every gathered shape, and Draft sizes it
        # from these as well (see _project).
        spare = []
        for o in objs:
            drawing = self._drawing_for(obj, o, plane, direction, depth)
            if drawing is not None:
                drawings.append(drawing)
                spare.append(o)
            else:
                solids.append(o)
        shapes = self._shapes(obj, solids)
        return self._project(obj, shapes, drawings, plane, direction, depth,
                             spare=spare)

    def _drawing_for(self, obj, candidate, plane, direction, depth):
        """The placed cached drawing for a library part, or None to draw its
        solid.

        Every condition here is one the design doc pins: the flag is on, the
        part has a drawing, the view is a plan, the part is not rotated off
        plan, and the part lies wholly below the plane - above the floor the
        plane's Depth cuts at, when it has one. Any of them failing means the
        solid is drawn, which is the same drawing at more cost.
        """
        if not getattr(obj, "PartOutlines", True):
            return None
        from archplus.tools.partslib import object as pobj

        if not pobj.isLibraryPart(candidate):
            return None
        shape = getattr(candidate, "Shape", None)
        if shape is None or shape.isNull():
            return None
        from archplus.tools.sections import model

        placement = candidate.Placement
        box = shape.BoundBox
        if not model.use_drawing(
                (box.ZMin, box.ZMax), plane.Placement.Base.z, direction,
                tuple(placement.Rotation.Axis), placement.Rotation.Angle,
                depth):
            return None
        # A library part from an older add-on build has no planDrawing: draw
        # its solid rather than raising into the recompute.
        plan_drawing = getattr(getattr(candidate, "Proxy", None),
                               "planDrawing", None)
        if plan_drawing is None:
            return None
        # Already in world coordinates: a Part::Feature's Shape carries the
        # object's own placement, so plan_drawing projected the *placed* part
        # and the result must not be placed a second time - that would draw
        # the part at twice its offset. It is also the cache's own object:
        # never mutate it, the next ask hands out the same shape.
        return plan_drawing(candidate)

    def _objects(self, obj, plane):
        """The plane's objects, expanded and filtered the way Draft does."""
        from draftutils import groups, gui_utils

        excluded = set(getattr(obj, "ExclusionNames", None) or [])
        objs = [o for o in (getattr(plane, "Objects", None) or [])
                if o.Name not in excluded]
        # FreeCAD 26.3's Draft hands the names to get_group_contents, which
        # also drops them from inside groups; 1.1's takes no such argument
        # and only filters the plane's own list, as above.
        try:
            objs = groups.get_group_contents(
                objs, walls=True, exclude_names=excluded or None)
        except TypeError:
            objs = groups.get_group_contents(objs, walls=True)
        if getattr(obj, "VisibleOnly", False):
            objs = gui_utils.remove_hidden(objs)
        return objs

    def _shapes(self, obj, objs):
        """The shapes to cut and project - Draft's gather, mirrored."""
        import Draft

        onlysolids = bool(getattr(obj, "OnlySolids", False))
        shapes = []
        if getattr(obj, "FuseArch", False):
            # Draft's Shape2DView.execute: wall and structure shapes fuse per
            # material, everything else is projected as it is.
            per_material = {}
            for o in objs:
                shape = getattr(o, "Shape", None)
                if shape is None:
                    continue
                if Draft.getType(o) in ("Wall", "Structure"):
                    material = (o.Material.Name
                                if (hasattr(o, "Material") and o.Material)
                                else "None")
                    per_material.setdefault(material, []).extend(
                        self._sub_shapes(shape, onlysolids))
                else:
                    shapes.extend(self._sub_shapes(shape, onlysolids))
            for group in per_material.values():
                fused = group.pop()
                if group:
                    try:
                        fused = fused.multiFuse(group)
                    except Exception:
                        for other in group:
                            fused = fused.fuse(other)
                    try:
                        fused = fused.removeSplitter()
                    except Exception:
                        pass
                if fused.Solids:
                    shapes.extend(fused.Solids)
                else:
                    shapes.extend(fused.SubShapes)
        else:
            for o in objs:
                shape = getattr(o, "Shape", None)
                if shape is not None:
                    shapes.extend(self._sub_shapes(shape, onlysolids))
        return shapes

    def _sub_shapes(self, shape, onlysolids):
        """Draft's _get_shapes, mirrored."""
        if onlysolids:
            return shape.Solids
        if shape.isNull():
            return []
        if shape.ShapeType == "Compound":
            return shape.SubShapes
        return [shape.copy()]

    def _project(self, obj, shapes, drawings, plane, direction, depth,
                 spare=()):
        """Cut the solids against the section volume, then project the cut
        solids *and* the cached drawings in one compound - Draft's own two
        steps, in Draft's own order.

        `spare` is the objects that took a drawing instead of a solid: their
        shapes are handed to the cut volume below and read for nothing else.
        The drawings ride in the same compound as the solids, which is what
        gives them their occlusion: hidden-line removal works across the
        compound, in depth, so a wall band hides a part behind it and a floor
        slab hides nothing it should not - exactly as it hides the part's own
        solid. Each drawing carries the part's boundary as a prism over the
        part's own height for that reason (see common.geometry.plan_drawing),
        so what hides the part hides its drawing too, and what the part hides
        stays hidden.
        """
        import Arch
        import Part
        import TechDraw

        cutplane = plane.Shape
        # Draft's resolution, read as its code actually behaves: it declares
        # Clip on the view itself (default False), so its `obj.Base.Clip`
        # branch is dead - Draft's own TODO says as much - and the view's
        # value always wins. This view declares no Clip, and the convert
        # command refuses a view that sets it, so this is False: a clipping
        # plane does not clip here either, exactly as in Draft. Depth *is* the
        # plane's - Draft's Shape2DView has no Depth of its own - and it is
        # resolved by the caller, so this cut and the substitution rule above
        # read the same number.
        clip = bool(getattr(obj, "Clip", False))
        # Draft sizes the cut volume - and so decides at all whether the
        # plane cuts anything (bb.isCutPlane, a straddle test on the gathered
        # shapes' enlarged bound box) - from every gathered shape. A part
        # that took a drawing is not in `shapes`, and the substitution rule
        # only takes parts at or below the plane, so omitting it can only
        # drop the bound box's positive side: with a Depth set, the plane
        # would come out uncut and the view would draw the material Draft's
        # cut removes. These shapes are read for their bound boxes alone -
        # they are still neither cut nor projected.
        cut_inputs = list(shapes)
        for o in spare:
            shape = getattr(o, "Shape", None)
            if shape is not None and not shape.isNull():
                cut_inputs.append(shape)
        _cutp, cutv, _iv = Arch.getCutVolume(cutplane, cut_inputs, clip, depth)

        cuts = []
        for sh in shapes:
            if cutv is not None and not cutv.isNull() and not sh.isNull():
                if sh.Volume < 0:
                    sh.reverse()
                try:
                    cut = sh.cut(cutv)
                except Exception:
                    cuts.extend(self._sub_shapes(sh, obj.OnlySolids))
                else:
                    cuts.extend(self._sub_shapes(cut, obj.OnlySolids))
            else:
                cuts.extend(self._sub_shapes(sh, obj.OnlySolids))
        # The drawings are not cut: a drawing is of the part the cut leaves
        # whole (see _drawing_for). Read-only - it is the part's cached shape,
        # handed out again by every later recompute.
        compound = Part.makeCompound(cuts + list(drawings))

        # Draft's getProjected: the visible edge groups of the projection.
        groups = TechDraw.projectEx(compound, direction)
        edges = [e for g in groups[0:5] if not g.isNull() for e in g.Edges]
        # FreeCAD 26.3's Draft also drops overlapping edges here; 1.1 has no
        # scrubEdges and does not. Mirror whichever Draft is running.
        if edges and hasattr(TechDraw, "scrubEdges"):
            edges = TechDraw.scrubEdges(edges)
        return Part.makeCompound(edges)


class _ViewProviderSectionView:
    """View provider for the section view; defined here (not in gui.py) so a
    converted view carries it, headless imports included.

    Without one the object has no representation at all: a bare
    Part::FeaturePython ViewObject declares no DisplayMode and puts nothing in
    the scene graph, so converting a view removed the only one that drew -
    the fearsomely plain symptom being a plan that vanishes from the 3D view
    while its shape, the drawings reading it and the export are all fine.
    Draft's own provider is what drew the Draft view; this is as much of that
    as this view needs, because its shape is a compound of projected edges and
    Part's representation draws those in Flat Lines exactly as Draft's did."""

    def __init__(self, vobj):
        vobj.Proxy = self
        self.Object = vobj.Object

    def attach(self, vobj):
        self.Object = vobj.Object

    def dumps(self):
        return None

    def loads(self, state):
        return None

    def getIcon(self):
        return ICON


def _attachViewProvider(obj):
    """Put the view provider on `obj` once, in a GUI session."""
    if not FreeCAD.GuiUp:
        return
    vobj = getattr(obj, "ViewObject", None)
    if vobj is None or getattr(vobj, "Proxy", None) is not None:
        return
    _ViewProviderSectionView(vobj)


def makeSectionView(doc=None, base=None, name="SectionView"):
    """Create an ArchPlus section view, optionally on a section plane."""
    import Part

    doc = doc or FreeCAD.ActiveDocument
    obj = doc.addObject("Part::FeaturePython", name)
    _SectionView(obj)
    _attachViewProvider(obj)
    if base is not None:
        obj.Base = base
    obj.Shape = Part.makeCompound([])
    return obj
