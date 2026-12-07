"""Six-egg tray (2 x 3) modelled after a scanned eight-egg tray (2 x 4).

Run in Autodesk Fusion (Utilities > Scripts) or through the Fusion MCP server. It adds a new
component "Egg tray 6" to the active design. All parameters are in millimetres and were
measured from the scan of the existing tray, corrected to the real tray's
width 110 mm, egg hole 40.5 mm and 9 mm web between cells along the length (leveled to its table plane). Y is up.
"""
import adsk.core, adsk.fusion, math

P3 = adsk.core.Point3D.create
C = 0.1  # mm -> cm (Fusion API units)

# --- parameters (mm), measured from the 8-egg scan ---
NX, NZ = 3, 2            # holes along length / width
PX, PZ = 49.5, 50.2      # hole pitch: 40.5 hole + 9 mm web along, 50.2 across
END_MARGIN = 30.6        # outer end to the nearest hole centre
L = (NX - 1) * PX + 2 * END_MARGIN   # 160.2
W = 110.0
RC = 8.0                 # outer corner radius
T = 3.8                  # wall thickness
TP = 4.0                 # plate thickness
HS = 14.5                # side wall height
HLOBE = 23.5             # end lobe height
HMID = 10.0              # end wall height at the notch
NR, ND = 15.0, 6.5       # end notch radius / depth
HR = 40.5 / 2             # egg hole radius (measured on the real tray)
BR, BH = HR + 4.0, 6.0     # bead outer radius, bead top height
RIB_U, RIB_T, RIB_L = 38.5, 2.5, 10.0  # inner end ribs: position, thickness, length from outside
OFFSET_X = 0.0           # where to put the tray in the design (mm)


def run(_context: str):
    app = adsk.core.Application.get()
    des = adsk.fusion.Design.cast(app.activeProduct)
    root = des.rootComponent
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    comp = occ.component
    comp.name = 'Egg tray 6'
    ext = comp.features.extrudeFeatures
    cmb = comp.features.combineFeatures
    NB = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUT = adsk.fusion.FeatureOperations.CutFeatureOperation

    def sp(sk, x, y, z):
        return sk.modelToSketchSpace(P3(x * C, y * C, z * C))

    def extrude(profs, start, dist, op, bodies=None, axis='y', symmetric=False):
        if not isinstance(profs, adsk.core.ObjectCollection):
            oc = adsk.core.ObjectCollection.create(); oc.add(profs); profs = oc
        sk = profs.item(0).parentSketch
        n = sk.xDirection.crossProduct(sk.yDirection)
        s = 1 if getattr(n, axis) > 0 else -1
        inp = ext.createInput(profs, op)
        if symmetric:
            inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(dist * C), True)
        else:
            inp.startExtent = adsk.fusion.OffsetStartDefinition.create(
                adsk.core.ValueInput.createByReal(start * C * s))
            d = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(abs(dist) * C))
            pos = (dist * s) > 0
            inp.setOneSideExtent(d, adsk.fusion.ExtentDirections.PositiveExtentDirection if pos
                                 else adsk.fusion.ExtentDirections.NegativeExtentDirection)
        if bodies is not None:
            inp.participantBodies = bodies
        return ext.add(inp)

    def all_profiles(sk):
        oc = adsk.core.ObjectCollection.create()
        for p in sk.profiles:
            oc.add(p)
        return oc

    def rrect(sk, hl, hw, r):
        Ls = sk.sketchCurves.sketchLines
        As = sk.sketchCurves.sketchArcs
        Ls.addByTwoPoints(sp(sk, -hl + r, 0, -hw), sp(sk, hl - r, 0, -hw))
        Ls.addByTwoPoints(sp(sk, hl, 0, -hw + r), sp(sk, hl, 0, hw - r))
        Ls.addByTwoPoints(sp(sk, hl - r, 0, hw), sp(sk, -hl + r, 0, hw))
        Ls.addByTwoPoints(sp(sk, -hl, 0, hw - r), sp(sk, -hl, 0, -hw + r))
        k = r * (1 - math.sqrt(0.5))
        for sx, sz in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
            a = sp(sk, sx * (hl - r), 0, sz * hw)
            m = sp(sk, sx * (hl - k), 0, sz * (hw - k))
            b = sp(sk, sx * hl, 0, sz * (hw - r))
            As.addByThreePoints(a, m, b)

    def combine(target, tools, op):
        tc = adsk.core.ObjectCollection.create()
        for b in tools:
            tc.add(b)
        ci = cmb.createInput(target, tc)
        ci.operation = op
        return cmb.add(ci)

    xz = comp.xZConstructionPlane
    yz = comp.yZConstructionPlane
    xy = comp.xYConstructionPlane

    # ---- outer solid ----
    sk = comp.sketches.add(xz); sk.name = 'outer'
    rrect(sk, L / 2, W / 2, RC)
    body = extrude(sk.profiles.item(0), 0, HLOBE, NB).bodies.item(0)
    body.name = 'Egg tray 6'

    # ---- inner pocket, keeping a wall of thickness T around the end notches ----
    sk = comp.sketches.add(xz); sk.name = 'inner'
    rrect(sk, L / 2 - T, W / 2 - T, RC - T)
    pocket = extrude(sk.profiles.item(0), TP, HLOBE + 5, NB).bodies.item(0)
    ncx = L / 2 + NR - ND
    sk = comp.sketches.add(xz); sk.name = 'notch_wall'
    for s in (-1, 1):
        sk.sketchCurves.sketchCircles.addByCenterRadius(sp(sk, s * ncx, 0, 0), (NR + T) * C)
    tools = extrude(all_profiles(sk), -1, HLOBE + 10, NB).bodies
    combine(pocket, [tools.item(i) for i in range(tools.count)], CUT)
    combine(body, [pocket], CUT)

    # ---- end notches through the tray ----
    sk = comp.sketches.add(xz); sk.name = 'notch'
    for s in (-1, 1):
        sk.sketchCurves.sketchCircles.addByCenterRadius(sp(sk, s * ncx, 0, 0), NR * C)
    extrude(all_profiles(sk), -1, HLOBE + 10, CUT, [body])

    # ---- inner ribs on the end lobes ----
    sk = comp.sketches.add(xz); sk.name = 'ribs'
    for sx in (-1, 1):
        for sz in (-1, 1):
            x0 = sx * (L / 2 - RIB_L); x1 = sx * (L / 2 - T + 0.5)
            sk.sketchCurves.sketchLines.addTwoPointRectangle(
                sp(sk, x0, 0, sz * RIB_U - RIB_T / 2), sp(sk, x1, 0, sz * RIB_U + RIB_T / 2))
    extrude(all_profiles(sk), 0, HLOBE, JOIN, [body])

    # ---- wall top profile: cut everything above h(u), u = Z, through all X ----
    sk = comp.sketches.add(yz); sk.name = 'wall_profile'
    top = HLOBE + 10
    hw = W / 2 + 5
    pts = [(-hw, HS), (-48, HS), (-41, HLOBE), (-21, HLOBE), (-11, HMID),
           (11, HMID), (21, HLOBE), (41, HLOBE), (48, HS), (hw, HS), (hw, top), (-hw, top)]
    Ls = sk.sketchCurves.sketchLines
    sp_pts = [sp(sk, 0, y, z) for z, y in pts]
    lines = []
    for i in range(len(sp_pts)):
        lines.append(Ls.addByTwoPoints(sp_pts[i] if i == 0 else lines[-1].endSketchPoint,
                                       sp_pts[(i + 1) % len(sp_pts)] if i < len(sp_pts) - 1
                                       else lines[0].startSketchPoint))
    # round the bends of the profile
    for i in range(0, 9):
        a, b = lines[i], lines[i + 1]
        r = 4.0 * C
        try:
            sk.sketchCurves.sketchArcs.addFillet(a, a.endSketchPoint.geometry, b, b.startSketchPoint.geometry, r)
        except Exception as e:
            print('profile fillet', i, e)
    extrude(sk.profiles.item(0), 0, L + 20, CUT, [body], axis='x', symmetric=True)

    # ---- hole beads (rings) then through holes ----
    centres = [((i - (NX - 1) / 2) * PX, (j - (NZ - 1) / 2) * PZ) for i in range(NX) for j in range(NZ)]
    sk = comp.sketches.add(xz); sk.name = 'beads'
    for x, z in centres:
        sk.sketchCurves.sketchCircles.addByCenterRadius(sp(sk, x, 0, z), BR * C)
        sk.sketchCurves.sketchCircles.addByCenterRadius(sp(sk, x, 0, z), HR * C)
    rings = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        if p.profileLoops.count == 2:
            rings.add(p)
    rf = extrude(rings, 0, BH, JOIN, [body])
    sk = comp.sketches.add(xz); sk.name = 'holes'
    for x, z in centres:
        sk.sketchCurves.sketchCircles.addByCenterRadius(sp(sk, x, 0, z), HR * C)
    extrude(all_profiles(sk), -1, BH + 5, CUT, [body])

    # ---- round the bead tops (r 1.8) and soften the wall top edges (r 0.8) ----
    edges = adsk.core.ObjectCollection.create()
    for e in body.edges:
        bb = e.boundingBox
        if (abs(bb.minPoint.y - BH * C) < 1e-4 and abs(bb.maxPoint.y - BH * C) < 1e-4
                and e.geometry.curveType == adsk.core.Curve3DTypes.Circle3DCurveType):
            edges.add(e)
    fi = comp.features.filletFeatures.createInput()
    fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, adsk.core.ValueInput.createByReal(1.8 * C), False)
    comp.features.filletFeatures.add(fi)
    edges = adsk.core.ObjectCollection.create()
    for f in body.faces:
        above = f.boundingBox.minPoint.y > 0.9
        if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType:
            ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
            if n.y > 0.99 and above:
                for e in f.edges:
                    edges.add(e)
        elif f.boundingBox.minPoint.y > 0.95:
            for e in f.edges:
                if e.boundingBox.minPoint.y > 0.95:
                    edges.add(e)
    fi = comp.features.filletFeatures.createInput()
    fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, adsk.core.ValueInput.createByReal(0.8 * C), True)
    comp.features.filletFeatures.add(fi)

    bb = body.boundingBox
    print('bbox mm', [round(v * 10, 1) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z,
                                                 bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)])
    print('volume cm3', round(body.volume, 1), 'faces', body.faces.count)

    if OFFSET_X:
        m = adsk.core.Matrix3D.create()
        m.translation = adsk.core.Vector3D.create(OFFSET_X * C, 0, 0)
        occ.transform2 = m
