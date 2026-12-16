# Fusion 360 script: builds the v4 kitchen shelf with full history (timeline) in the active design.
#
# Geometry comes from ../../build_v4.py (the same generator SolidCraft uses): change sizes there
# (CW, SD, SH, B, tE, tM, DH, TT, WT, NP, ...) and run this script again in a new design.
#
# Install: Fusion 360 -> Utilities -> Scripts and Add-Ins -> Scripts -> "+" -> pick this folder.
# Run it in an empty design (File -> New Design). Units: the design may be in any unit, the script works in mm.
import adsk.core, adsk.fusion, traceback, os, sys, math, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
GEN_DIR = os.path.normpath(os.path.join(HERE, "..", ".."))

SKIP_CONTEXT = False   # True: build only the printed parts (no cabinet ghost, keep-out zones, plate, boards)
CONTEXT = ("Cabinet", "Keepout_", "Plate_280", "Board")

def cm(v):            # mm -> Fusion internal cm
    return float(v) / 10.0


class Builder:
    def __init__(self, design):
        self.design = design
        self.root = design.rootComponent
        self.planes = self.root.constructionPlanes
        self.sketch = None
        self.sketch_plane_axis = None

    # --- helpers ---------------------------------------------------------------------------
    def body(self, name):
        b = self.root.bRepBodies.itemByName(name)
        if b is None:
            raise RuntimeError("body not found: " + name)
        return b

    def plane_at(self, axis, value):
        base = {"X": self.root.yZConstructionPlane, "Y": self.root.xZConstructionPlane,
                "Z": self.root.xYConstructionPlane}[axis]
        n = base.geometry.normal
        sign = {"X": n.x, "Y": n.y, "Z": n.z}[axis]
        sign = 1.0 if sign >= 0 else -1.0
        if abs(value) < 1e-9:
            return base
        inp = self.planes.createInput()
        inp.setByOffset(base, adsk.core.ValueInput.createByReal(cm(value) * sign))
        pl = self.planes.add(inp)
        pl.isLightBulbOn = False
        return pl

    def to_sketch(self, sk, x, y, z):
        return sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), cm(z)))

    def extrude(self, sk, distance, along, op, targets=None, new_name=None, name=None):
        profs = adsk.core.ObjectCollection.create()
        for i in range(sk.profiles.count):
            profs.add(sk.profiles.item(i))
        ops = {"new": adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
               "join": adsk.fusion.FeatureOperations.JoinFeatureOperation,
               "cut": adsk.fusion.FeatureOperations.CutFeatureOperation}
        ext = self.root.features.extrudeFeatures
        inp = ext.createInput(profs, ops[op])
        nrm = sk.xDirection.crossProduct(sk.yDirection)
        dot = nrm.x * along[0] + nrm.y * along[1] + nrm.z * along[2]
        direction = (adsk.fusion.ExtentDirections.PositiveExtentDirection if dot > 0
                     else adsk.fusion.ExtentDirections.NegativeExtentDirection)
        inp.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(
            adsk.core.ValueInput.createByReal(cm(distance))), direction)
        if targets and op in ("join", "cut"):
            inp.participantBodies = [self.body(t) for t in targets]
        f = ext.add(inp)
        if name:
            f.name = name
        if new_name and op == "new" and f.bodies.count:
            f.bodies.item(0).name = new_name
        sk.isVisible = False
        return f

    # --- commands --------------------------------------------------------------------------
    def box(self, p):
        x, y, z = p["corner"]
        l, w, h = p["length"], p["width"], p["height"]
        sk = self.root.sketches.add(self.plane_at("Z", z))
        sk.name = p.get("name", "box") + "_Sk"
        sk.sketchCurves.sketchLines.addTwoPointRectangle(self.to_sketch(sk, x, y, z),
                                                          self.to_sketch(sk, x + l, y + w, z))
        self.extrude(sk, h, (0, 0, 1), p["operation"], p.get("targets"), p.get("body_name"), p.get("name"))

    def cylinder(self, p):
        x, y, z = p["base"]
        sk = self.root.sketches.add(self.plane_at("Z", z))
        sk.sketchCurves.sketchCircles.addByCenterRadius(self.to_sketch(sk, x, y, z), cm(p["diameter"]) / 2)
        self.extrude(sk, p["height"], (0, 0, 1), "new", None, p.get("body_name"), p.get("name"))

    def sketch_create(self, p):
        axis = {"XZ": "Y", "YZ": "X", "XY": "Z"}[p["plane"]]
        self.sketch_plane_axis = axis
        self.sketch_offset = float(p.get("offset", 0))
        self.sketch = self.root.sketches.add(self.plane_at(axis, self.sketch_offset))
        self.sketch.name = p.get("name", "Sketch")

    def sketch_world(self, u, v):
        # SolidCraft sketch coordinates -> world: XZ sketch = (x, -z), YZ sketch = (y, z), XY sketch = (x, y)
        o = self.sketch_offset
        if self.sketch_plane_axis == "Y":
            return (u, o, -v)
        if self.sketch_plane_axis == "X":
            return (o, u, v)
        return (u, v, o)

    def sketch_line(self, p):
        sk = self.sketch
        lines = sk.sketchCurves.sketchLines
        pts = [self.to_sketch(sk, *self.sketch_world(u, v)) for u, v in p["points"]]
        first = prev = None
        for i in range(len(pts) - 1):
            a = prev.endSketchPoint if prev else pts[0]
            ln = lines.addByTwoPoints(a, pts[i + 1])
            if first is None:
                first = ln
            prev = ln
        if p.get("closed", False):
            lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)

    def extrude_cmd(self, p):
        along = {"Y": (0, 1, 0), "X": (1, 0, 0), "Z": (0, 0, 1)}[self.sketch_plane_axis]
        if p.get("direction", "positive") == "negative":
            along = tuple(-a for a in along)
        self.extrude(self.sketch, p["distance"], along, p["operation"], p.get("targets"),
                     p.get("body_name"), p.get("name"))

    def fillet(self, p):
        coll = adsk.core.ObjectCollection.create()
        for pt in p["edges"]:
            coll.add(self.nearest_edge(pt))
        fl = self.root.features.filletFeatures
        inp = fl.createInput()
        r = adsk.core.ValueInput.createByReal(cm(p["radius"]))
        try:
            inp.edgeSetInputs.addConstantRadiusEdgeSet(coll, r, True)
        except AttributeError:
            inp.addConstantRadiusEdgeSet(coll, r, True)
        f = fl.add(inp)
        f.name = p.get("name", "Fillet")

    def nearest_edge(self, pt):
        q = [cm(c) for c in pt]
        best, bd = None, 1e9
        for bi in range(self.root.bRepBodies.count):
            b = self.root.bRepBodies.item(bi)
            for ei in range(b.edges.count):
                e = b.edges.item(ei)
                a, c = e.startVertex.geometry, e.endVertex.geometry
                d = seg_dist(q, (a.x, a.y, a.z), (c.x, c.y, c.z))
                if d < bd:
                    best, bd = e, d
        return best

    def parameter(self, p):
        try:
            self.design.userParameters.add(p["name"], adsk.core.ValueInput.createByString(p["expression"]), "mm",
                                           "from build_v4.py")
        except Exception:
            pass

    def appearance(self, p):
        op = p.get("opacity")
        if op is None:
            return
        for n in p.get("bodies", []):
            b = self.root.bRepBodies.itemByName(n)
            if b:
                b.opacity = op


def seg_dist(p, a, b):
    ab = [b[i] - a[i] for i in range(3)]
    ap = [p[i] - a[i] for i in range(3)]
    L = sum(v * v for v in ab)
    t = 0 if L == 0 else max(0.0, min(1.0, sum(ap[i] * ab[i] for i in range(3)) / L))
    return math.sqrt(sum((a[i] + t * ab[i] - p[i]) ** 2 for i in range(3)))


def is_context(p):
    names = [p.get("body_name", "")] + list(p.get("targets", []) or []) + list(p.get("bodies", []) or [])
    return any(n and n.startswith(CONTEXT) for n in names)


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("Open a design first (File -> New Design).")
            return
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        if GEN_DIR not in sys.path:
            sys.path.insert(0, GEN_DIR)
        import build_v4
        importlib.reload(build_v4)

        bld = Builder(design)
        handlers = {"solid.box": bld.box, "solid.cylinder": bld.cylinder, "solid.fillet": bld.fillet,
                    "sketch.create": bld.sketch_create, "sketch.line": bld.sketch_line,
                    "solid.extrude": bld.extrude_cmd, "parameters.add": bld.parameter,
                    "appearance.assign": bld.appearance}
        skip_sketch = False
        for i, c in enumerate(build_v4.C):
            cmd, p = c["command"], c.get("params", {})
            if SKIP_CONTEXT and is_context(p):
                continue
            h = handlers.get(cmd)
            if h is None:            # new_design, sketch.finish, measure
                continue
            try:
                h(p)
            except Exception as e:
                raise RuntimeError("step %d %s %s: %s" % (i, cmd, p.get("name", ""), e))
            adsk.doEvents()
        ui.messageBox("Kitchen shelf v4 built: %d steps." % len(build_v4.C))
    except Exception:
        if ui:
            ui.messageBox("Failed:\n{}".format(traceback.format_exc()))
