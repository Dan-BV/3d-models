"""Whole lamp (1200 mm) with the clip-on diffuser (DIFFUSER_LENGTH, centred) split into parts.

Lamp along +Y:
  y = -65 .. 0        closed end housing (casing outline, solid)
  y =   0 .. 1070     the measured casing the diffuser clips on (Sketch1/Extrude1)
  y = 1070 .. 1135    closed end housing
Diffuser: section from diffuser_fusion.py over the whole 1200 mm. Over the end
  housings the air gap is filled and the bottom slopes up (a long wedge "chamfer")
  from full depth at the casing end to END_TIP under the housing at the lamp end.
  Cut into equal printable parts; JOINT picks the joint:
    'dovetail' - three dovetails in the panel, parts slide together vertically
    'scarf'    - 45-degree lap through the panel thickness, walls butt; no
                 see-through slit, the down-facing slope is 45 deg (no supports)
  Both variants are built and exported in turn; the last one stays in the model.

Run in Fusion. Everything after the first three timeline items (the measured
casing: Sketch1, Extrude1, Fillet1) is deleted and rebuilt.
"""
import math, os
import adsk.core, adsk.fusion

HERE = r'V:\dev\3d-models\lamp-diffuser'
exec(open(os.path.join(HERE, 'diffuser_fusion.py'), encoding='utf-8').read())  # section + params

# ---- parameters, mm ---------------------------------------------------------
LAMP_LENGTH = 1200.0
CASING_LENGTH = 1070.0              # where the clip profile is
END_LENGTH = (LAMP_LENGTH - CASING_LENGTH) / 2
END_TIP = 1.2                       # diffuser thickness under the housing at the lamp end
DIFFUSER_LENGTH = 1120.0            # centred on the lamp: 25 mm over each end housing
END_SLOPE = False                   # wedge the ends (off: square ends, full section)
END_CHAMFER = 45.0                  # end cap: outer arc becomes a chamfer this steep near the bed
END_BED_R = 2.0                     # small round where the chamfer meets the bed (0.6 mm overhang)
MAX_PART = 250.0                    # longest printable part (P2S bed 256)
VARIANTS = ('butt',)                # 'butt' (square, glued/taped), 'dovetail', 'scarf'

# scarf (lap) joint
SCARF_ANGLE = 45.0                  # slope of the lap faces from horizontal

# clip tabs: along most of each part the walls end at the step (the ledge stays);
# the upper wall with the hook is kept only for CLIP_TAB at both ends of each part
CLIP_TAB = 10.0
JOINT_TEST_LEN = CLIP_TAB           # each half of the joint test, from the joint line:
                                    # just the clip tab (+ the tails on side A)
CLIP_CUT_Z = SHOULDER_Z

# dovetails across the panel; tails belong to the lower-y part, point +Y
TAIL_X = (-18.0, 0.0, 18.0)         # tail centres
# tails and the pins left between the sockets are mirror images (equal strength):
# neck + head = tail pitch (18)
TAIL_NECK = 7.0                     # width at the joint line
TAIL_HEAD = 11.0                    # width at the tip
TAIL_DEPTH = 8.0
JOINT_CLR = 0.0                     # total gap between mating faces; 0.1 (0.05 a face)
                                    # printed loose with a little play -> line-on-line

KEEP_TIMELINE = 3                   # Sketch1, Extrude1, Fillet1
CM = 0.1


def V(mm):
    return adsk.core.ValueInput.createByReal(mm * CM)


def offset_polyline(pts, d):
    """Offset an open polyline to its left (for +X travel: towards +Y) by d."""
    out = []
    n = len(pts)
    normals = []
    for i in range(n - 1):
        dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
        l = math.hypot(dx, dy)
        normals.append((-dy / l, dx / l))
    for i in range(n):
        if i == 0:
            nx, ny = normals[0]; k = 1.0
        elif i == n - 1:
            nx, ny = normals[-1]; k = 1.0
        else:
            ax, ay = normals[i - 1]; bx, by = normals[i]
            nx, ny = ax + bx, ay + by
            l = math.hypot(nx, ny); nx, ny = nx / l, ny / l
            k = 1.0 / (nx * ax + ny * ay)            # miter
        out.append((pts[i][0] + nx * d * k, pts[i][1] + ny * d * k))
    return out


def joint_line(y):
    pts = [(-60.0, y)]
    for cx in TAIL_X:
        pts += [(cx - TAIL_NECK / 2, y), (cx - TAIL_HEAD / 2, y + TAIL_DEPTH),
                (cx + TAIL_HEAD / 2, y + TAIL_DEPTH), (cx + TAIL_NECK / 2, y)]
    pts.append((60.0, y))
    return pts


def build(joint):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    comp = design.rootComponent
    feats = comp.features
    ext = feats.extrudeFeatures
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation

    # ---- clean up a previous build -----------------------------------------------
    tl = design.timeline
    tl.moveToEnd()
    for i in range(tl.count - 1, KEEP_TIMELINE - 1, -1):
        e = tl.item(i).entity
        if e is not None and e.isValid:
            e.deleteMe()

    # ---- the measured casing, full length ------------------------------------------
    e1 = ext.itemByName('Extrude1')
    adsk.fusion.DistanceExtentDefinition.cast(e1.extentOne).distance.expression = \
        '%g mm' % CASING_LENGTH
    casing = e1.bodies.item(0)
    casing.name = 'Lamp casing'

    def plane_at(y):
        if abs(y) < 1e-9:
            return comp.xZConstructionPlane
        pi = comp.constructionPlanes.createInput()
        pi.setByOffset(comp.xZConstructionPlane, V(y))
        pl = comp.constructionPlanes.add(pi)
        if abs(pl.geometry.origin.y - y * CM) > 1e-6:   # normal points -Y: flip
            pl.deleteMe()
            pi = comp.constructionPlanes.createInput()
            pi.setByOffset(comp.xZConstructionPlane, V(-y))
            pl = comp.constructionPlanes.add(pi)
        pl.name = 'y = %g' % y
        return pl

    def sketch_xz(y, name):
        sk = comp.sketches.add(plane_at(y))
        sk.name = name
        return sk

    def extrude_y(prof, y0, y1, name):
        """Extrude a profile sketched at y0 to y1 (either direction) as a new body."""
        inp = ext.createInput(prof, NB)
        d = adsk.fusion.DistanceExtentDefinition.create(V(abs(y1 - y0)))
        inp.setOneSideExtent(d, adsk.fusion.ExtentDirections.PositiveExtentDirection)
        f = ext.add(inp)
        b = f.bodies.item(0)
        bb = b.boundingBox
        if (y1 > y0) != (bb.maxPoint.y > y0 * CM + 1e-6):  # went the wrong way
            f.deleteMe()
            inp = ext.createInput(prof, NB)
            inp.setOneSideExtent(d, adsk.fusion.ExtentDirections.NegativeExtentDirection)
            f = ext.add(inp)
            b = f.bodies.item(0)
        f.name = name
        b.name = name
        return b

    # ---- closed end housings: the casing outline, solid ---------------------------
    def housing_outline(sk, y0):
        L = sk.sketchCurves.sketchLines
        A = sk.sketchCurves.sketchArcs
        P = lambda x, z: sk.modelToSketchSpace(adsk.core.Point3D.create(x * CM, y0 * CM, z * CM))
        pts = [(-37.5, 0), (37.5, 0), (37.5, -12), (36, -12), (36, -20)]
        for a, b in zip(pts, pts[1:]):
            L.addByTwoPoints(P(*a), P(*b))
        s = math.sqrt(0.5) * 5
        A.addByThreePoints(P(36, -20), P(31 + s, -20 - s), P(31, -25))
        L.addByTwoPoints(P(31, -25), P(-31, -25))
        A.addByThreePoints(P(-31, -25), P(-31 - s, -20 - s), P(-36, -20))
        pts = [(-36, -20), (-36, -12), (-37.5, -12), (-37.5, 0)]
        for a, b in zip(pts, pts[1:]):
            L.addByTwoPoints(P(*a), P(*b))

    for name, y0, y1 in (('Lamp end A', 0.0, -END_LENGTH),
                         ('Lamp end B', CASING_LENGTH, CASING_LENGTH + END_LENGTH)):
        sk = sketch_xz(y0, name)
        housing_outline(sk, y0)
        extrude_y(sk.profiles.item(0), y0, y1, name)

    # ---- full diffuser -------------------------------------------------------------
    Y0 = CASING_LENGTH / 2 - DIFFUSER_LENGTH / 2
    Y1 = CASING_LENGTH / 2 + DIFFUSER_LENGTH / 2
    sk = sketch_xz(Y0, 'Diffuser section')
    draw_section(sk, Y0)
    prof = max(sk.profiles, key=lambda p: p.areaProperties().area)
    full = extrude_y(prof, Y0, Y1, 'Diffuser full')

    def join(target, body):
        tools = adsk.core.ObjectCollection.create()
        tools.add(body)
        ci = feats.combineFeatures.createInput(target, tools)
        ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
        feats.combineFeatures.add(ci)

    def yz_tool(pts, name):
        """Prism over all X from a polygon of (y, z) points."""
        sk = comp.sketches.add(comp.yZConstructionPlane)
        sk.name = name
        L = sk.sketchCurves.sketchLines
        P = lambda y, z: sk.modelToSketchSpace(adsk.core.Point3D.create(0, y * CM, z * CM))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            L.addByTwoPoints(P(*a), P(*b))
        inp = ext.createInput(sk.profiles.item(0), NB)
        inp.setSymmetricExtent(V(120), True)
        f = ext.add(inp)
        f.name = name
        return f.bodies.item(0)

    def xy_tool(pts, name):
        """Prism over all Z from a polygon of (x, y) points."""
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = name
        L = sk.sketchCurves.sketchLines
        P = lambda x, y: sk.modelToSketchSpace(adsk.core.Point3D.create(x * CM, y * CM, 0))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            L.addByTwoPoints(P(*a), P(*b))
        inp = ext.createInput(sk.profiles.item(0), NB)
        inp.setSymmetricExtent(V(100), True)
        f = ext.add(inp)
        f.name = name
        return f.bodies.item(0)

    # over the end housings: a rounded end cap. Seen from the side (YZ) the end is a
    # shell as thick as the panel: outside an arc ER_OUT (casing bottom -> panel face),
    # inside an arc ER_IN (= the air gap) round the same centre. Printed panel-down, the
    # outer arc turns into a 45-degree tangent chamfer near the bed (no supports); the
    # inner arc faces up, so it prints as is.
    ER_OUT = CASING_BOTTOM - Z_OUT
    ER_IN = CASING_BOTTOM - Z_IN
    def arc_pts(c, r, a0, a1, n=24):
        return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    mirror = lambda pts: [(Y0 + Y1 - y, z) for y, z in pts]
    c = (Y0 + ER_OUT, CASING_BOTTOM)                 # common centre, side A
    a45 = 180.0 + END_CHAMFER
    outer = arc_pts(c, ER_OUT, 180.0, a45)
    ty, tz = outer[-1]
    by = ty + (tz - Z_OUT) / math.tan(math.radians(END_CHAMFER))   # chamfer reaches the bed
    tt = END_BED_R * math.tan(math.radians(END_CHAMFER / 2))   # corner -> tangent points
    bed_round = arc_pts((by + tt, Z_OUT + END_BED_R), END_BED_R, a45, 270.0, 12)
    outer_cut = [(Y0 - 5, CASING_BOTTOM), (Y0, CASING_BOTTOM)] + outer[1:] + bed_round +                 [(by + tt, Z_OUT - 5), (Y0 - 5, Z_OUT - 5)]
    cavity = [(c[0] - ER_IN, CASING_BOTTOM + 5)] + arc_pts(c, ER_IN, 180.0, 270.0) +              [(c[0] + 5, Z_IN), (c[0] + 5, CASING_BOTTOM + 5)]

    for name, ya, yb, side in (('Diffuser end fill A', Y0, Y0 + ER_OUT, lambda p: p),
                               ('Diffuser end fill B', Y1 - ER_OUT, Y1, mirror)):
        sk = sketch_xz(ya, name)
        L = sk.sketchCurves.sketchLines
        P = lambda x, z: sk.modelToSketchSpace(adsk.core.Point3D.create(x * CM, ya * CM, z * CM))
        # the gap shape: panel up to the casing bottom, following the inner corner
        # arcs 0.5 mm into the wall material (a rectangle would poke out of the
        # outer corner arcs)
        r = R_IN + 0.5
        a_top = math.asin((CASING_BOTTOM - C_IN[1]) / r)
        arc_r = [(C_IN[0] + r * math.cos(a), C_IN[1] + r * math.sin(a))
                 for a in [-math.pi / 2 + i * (a_top + math.pi / 2) / 12 for i in range(13)]]
        right = [(C_IN[0], Z_IN - 0.5)] + arc_r
        pts = right + [(-x, z) for x, z in reversed(right)]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            L.addByTwoPoints(P(*a), P(*b))
        fill = extrude_y(sk.profiles.item(0), ya, yb, name)
        for tool_pts, target in ((side(cavity), fill),):
            tool = yz_tool(tool_pts, name + ' cavity')
            tools = adsk.core.ObjectCollection.create()
            tools.add(tool)
            ci = feats.combineFeatures.createInput(target, tools)
            ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
            feats.combineFeatures.add(ci)
        join(full, fill)
        tool = yz_tool(side(outer_cut), name + ' round')
        tools = adsk.core.ObjectCollection.create()
        tools.add(tool)
        ci = feats.combineFeatures.createInput(full, tools)
        ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
        feats.combineFeatures.add(ci)

    # ... and slope the bottom up to END_TIP under the housing at the lamp end
    z_tip = CASING_BOTTOM - END_TIP
    def z_slope(y, y_end):  # line from (y_end, z_tip) to (casing end, Z_OUT)
        y_c = 0.0 if y_end < 0 else CASING_LENGTH
        return z_tip + (Z_OUT - z_tip) * (y - y_end) / (y_c - y_end)
    for name, y_end, y_c, y_far in ((('Diffuser end slope A', Y0, 0.0, Y0 - 5),
                                     ('Diffuser end slope B', Y1, CASING_LENGTH, Y1 + 5))
                                    if END_SLOPE else ()):
        pts = [(y_far, z_slope(y_far, y_end)), (y_c, Z_OUT - 0.001), (y_c, -60.0), (y_far, -60.0)]
        tool = yz_tool(pts, name)
        tools = adsk.core.ObjectCollection.create()
        tools.add(tool)
        ci = feats.combineFeatures.createInput(full, tools)
        ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
        feats.combineFeatures.add(ci)

    # ---- split into parts ---------------------------------------------------------------
    overlap = {'dovetail': TAIL_DEPTH, 'butt': 0.0}.get(joint) \
        if joint != 'scarf' else T / math.tan(math.radians(SCARF_ANGLE))
    n_parts = math.ceil((Y1 - Y0) / (MAX_PART - overlap))
    seg = (Y1 - Y0) / n_parts
    joints = [Y0 + j * seg - overlap / 2 for j in range(1, n_parts)]
    h = JOINT_CLR / 2

    def scarf_line(y):  # (y, z) points, z ascending; lower-y part keeps y < line
        return [(y, -60.0), (y, Z_OUT), (y + overlap, Z_IN), (y + overlap, 10.0)]

    parts = []
    for k in range(n_parts):
        name = 'Diffuser part %d' % (k + 1)
        if joint == 'dovetail':
            lo = offset_polyline(joint_line(joints[k - 1]), +h) if k > 0 \
                else [(-60.0, Y0 - 5), (60.0, Y0 - 5)]
            hi = offset_polyline(joint_line(joints[k]), -h) if k < n_parts - 1 \
                else [(-60.0, Y1 + 5), (60.0, Y1 + 5)]
            tool = xy_tool(lo + list(reversed(hi)), name)
        elif joint == 'butt':
            ya = joints[k - 1] if k > 0 else Y0 - 5
            yb = joints[k] if k < n_parts - 1 else Y1 + 5
            tool = yz_tool([(ya, -60.0), (yb, -60.0), (yb, 20.0), (ya, 20.0)], name)
        else:
            lo = [(y + h, z) for y, z in scarf_line(joints[k - 1])] if k > 0 \
                else [(Y0 - 5, -60.0), (Y0 - 5, 10.0)]
            hi = [(y - h, z) for y, z in scarf_line(joints[k])] if k < n_parts - 1 \
                else [(Y1 + 5, -60.0), (Y1 + 5, 10.0)]
            tool = yz_tool(lo + list(reversed(hi)), name)
        tools = adsk.core.ObjectCollection.create()
        tools.add(full)
        ci = feats.combineFeatures.createInput(tool, tools)
        ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation
        ci.isKeepToolBodies = True
        feats.combineFeatures.add(ci)
        tool.name = name
        parts.append(tool)
    full.isLightBulbOn = False

    # cut the upper walls between the clip tabs
    ends = [Y0] + joints + [Y1]
    for k, b in enumerate(parts):
        ya, yb = ends[k] + CLIP_TAB, ends[k + 1] - CLIP_TAB
        tool = yz_tool([(ya, CLIP_CUT_Z), (yb, CLIP_CUT_Z), (yb, 20.0), (ya, 20.0)],
                       'Clip cut %d' % (k + 1))
        tools = adsk.core.ObjectCollection.create()
        tools.add(tool)
        ci = feats.combineFeatures.createInput(b, tools)
        ci.operation = adsk.fusion.FeatureOperations.CutFeatureOperation
        feats.combineFeatures.add(ci)

    # joint test: both sides of the middle joint, JOINT_TEST_LEN each (+ the tails)
    yj = joints[len(joints) // 2]
    k = len(joints) // 2                     # parts k and k+1 meet at yj
    tests = []
    for name, src, ya, yb in ((('Joint test A', parts[k], yj - JOINT_TEST_LEN, yj + overlap + 1),
                               ('Joint test B', parts[k + 1], yj - 1, yj + JOINT_TEST_LEN))
                              if joint != 'butt' else ()):
        box = yz_tool([(ya, -60.0), (yb, -60.0), (yb, 20.0), (ya, 20.0)], name)
        tools = adsk.core.ObjectCollection.create()
        tools.add(src)
        ci = feats.combineFeatures.createInput(box, tools)
        ci.operation = adsk.fusion.FeatureOperations.IntersectFeatureOperation
        ci.isKeepToolBodies = True
        feats.combineFeatures.add(ci)
        box.name = name
        box.isLightBulbOn = False
        tests.append(box)

    print(joint, n_parts, 'parts, overlap %.1f' % overlap)
    for b in parts:
        bb = b.boundingBox
        print(' ', b.name, 'y %.1f..%.1f' % (bb.minPoint.y / CM, bb.maxPoint.y / CM),
              'length %.1f' % ((bb.maxPoint.y - bb.minPoint.y) / CM))

    em = design.exportManager
    for k, b in enumerate(parts):
        path = os.path.join(HERE, 'diffuser_%s_part_%d.stl' % (joint, k + 1))
        o = em.createSTLExportOptions(b, path)
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(o)
    for b, tag in zip(tests, ('a', 'b')):
        bb = b.boundingBox
        print(' ', b.name, 'length %.1f' % ((bb.maxPoint.y - bb.minPoint.y) / CM))
        b.isLightBulbOn = True               # hidden bodies don't export
        o = em.createSTLExportOptions(b, os.path.join(HERE, 'diffuser_%s_joint_test_%s.stl' % (joint, tag)))
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(o)
        b.isLightBulbOn = False


def run(_context: str):
    for j in VARIANTS:
        build(j)
