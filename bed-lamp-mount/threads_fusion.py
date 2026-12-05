"""Printable threads for the bed lamp mount's clamp (Fusion API script).

Replaces the clamp's bolt, pad and both thread pairs in the "Bed Lamp Mount" design with the
rat house's printable thread (rat-house/rat_house_fusion.py): pitch 3, 1.2 deep, 45° flanks,
a 0.3 flat crest, and the nut's thread is the bolt's moved out THREAD_FIT on the radius, which
the rat house's thread test found turns easily by hand without play. A TR12x3 printed upright
bound there; ISO metric threads have too little clearance to print.

  Bolt   Ø16, knurled knob Ø34, tip with a snap head for the pad; taps the 14 mm jaw.
  Pad    Ø30 x 6, snaps over the bolt's head and turns freely on it.
  Socket the ball socket's housing gets the same thread at Ø33, its nut is tapped to match.

Everything is built in the clamp's own coordinates, before 'Place clamp on ball' (which this
script deletes and adds again, moving the new bodies with the rest of the clamp).
Millimetres; P() takes mm.
"""
import math
import adsk.core
import adsk.fusion

THREAD_P = 3.0      # pitch
THREAD_H = 1.2      # depth of the ridge
THREAD_CREST = 0.3  # flat on its crest
THREAD_FIT = 0.3    # nut thread = bolt thread moved out this far on the radius

BOLT_D = 16.0
JAW_T = 14.0        # the bolt's jaw, y 0..14 in clamp coordinates
SOCKET_D = 33.0     # the socket housing's thread, s 0..11 along the socket axis
SOCKET_LEN = 11.0
S2 = math.sqrt(0.5)
SC = 8.0            # ball centre along the socket axis from the frame's outer corner
LIP_R = 10.8        # snap lip at the fingers' tips (ball is R11, cavity R11.2)
RIB_H = 0.2         # grip ribs inside the fingers: tops at R11.0, touching the ball
RIB_W = 1.0
RIB_OFF = 9.0       # degrees each side of a finger's middle
CONE_DEG = 20.0     # fingers' squeeze cone and the nut's, to the socket axis


def P(x, y, z):
    return adsk.core.Point3D.create(x / 10, y / 10, z / 10)


def V(x, y, z):
    return adsk.core.Vector3D.create(x, y, z)


def helix_ridge(design, comp, tbm, r_in, h, crest, pitch, z0, turns):
    """A thread's ridge as a temporary body along +z (copied from rat_house_fusion.py): a
    trapezoid with 45° flanks, its foot at r_in (sunk 0.05 to join), crest h out and `crest`
    wide, swept along a helix of `pitch` from z0, `turns` turns, in a scratch feature."""
    tl = design.timeline
    start = tl.count
    lo = r_in - 0.05
    hw_in = crest / 2 + h + 0.05
    pts = [(lo, z0 - hw_in), (r_in + h, z0 - crest / 2), (r_in + h, z0 + crest / 2), (lo, z0 + hw_in)]
    curves = [adsk.core.Line3D.create(P(pts[i][0], 0, pts[i][1]), P(pts[(i + 1) % 4][0], 0, pts[(i + 1) % 4][1]))
              for i in range(4)]
    wire, _ = tbm.createWireFromCurves(curves)
    face = tbm.createFaceFromPlanarWires([wire])
    hx = [tbm.createHelixWire(P(0, 0, z0), V(0, 0, 1), P(r, 0, z0), pitch / 10, turns, 0.0)
          for r in (r_in, r_in + h)]
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    for b in [face] + hx:
        comp.bRepBodies.add(b, bf)
    bf.finishEdit()
    try:
        bs = [bf.bodies.item(i) for i in range(3)]
        fb = [b for b in bs if b.faces.count][0]
        wires = sorted([b for b in bs if not b.faces.count], key=lambda b: b.boundingBox.maxPoint.x)
        path = comp.features.createPath(wires[0].edges.item(0), False)
        rail = comp.features.createPath(wires[1].edges.item(0), False)
        si = comp.features.sweepFeatures.createInput(fb.faces.item(0), path,
                                                     adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        si.guideRail = rail
        si.profileScaling = adsk.fusion.SweepProfileScalingOptions.SweepProfileNoScalingOption
        sw = comp.features.sweepFeatures.add(si)
        return tbm.copy(sw.bodies.item(0))
    finally:
        for i in range(tl.count - 1, start - 1, -1):
            tl.item(i).entity.deleteMe()


def run(_context: str):
    design = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
    comp = design.rootComponent
    F = comp.features
    tbm = adsk.fusion.TemporaryBRepManager.get()
    U = adsk.fusion.BooleanTypes.UnionBooleanType
    CUT = adsk.fusion.BooleanTypes.DifferenceBooleanType
    X = adsk.fusion.BooleanTypes.IntersectionBooleanType

    def cyl(z0, z1, r0, r1=None):
        return tbm.createCylinderOrCone(P(0, 0, z0), r0 / 10, P(0, 0, z1), (r0 if r1 is None else r1) / 10)

    def u(a, *bs):
        for b in bs:
            tbm.booleanOperation(a, b, U)
        return a

    def placed(b, o, z, x):
        y = z.crossProduct(x)
        m = adsk.core.Matrix3D.create()
        m.setWithCoordinateSystem(o, x, y, z)
        tbm.transform(b, m)
        return b

    # --- clear the old bolt, pad, tapped hole, ISO threads and the clamp's placement -------------
    old = {'Place clamp on ball', 'Bolt knob grip', 'Bolt knob scallops', 'Bolt thread M12', 'Clamp bolt',
           'Clamp bolt profile', 'Clamp pad', 'Clamp pad profile', 'Clamp thread M12', 'Clamp screw hole',
           'Clamp screw hole (1)', 'Socket thread M33x2', 'Nut thread M33x2', 'Clamp printable threads',
           'Jaw thread cut', 'Socket thread cut', 'Nut thread cut', 'Socket nut', 'Socket nut profile',
           'Nut flute circles', 'Nut grip cut', 'Nut rounded edges', 'Socket cavity liner', 'Socket grip ribs',
           'Socket lip opened', 'Socket 8 finger slots'}
    tl = design.timeline
    for i in range(tl.count - 1, -1, -1):
        it = tl.item(i)
        if it.name in old and it.entity:
            it.entity.deleteMe()
    frame = comp.bRepBodies.itemByName('Clamp frame')

    # --- bolt axis: along +y through (32, 0, 17), z = 0 at the jaw's outer face -------------------
    bo, bz, bx = P(32, 0, 17), V(0, 1, 0), V(1, 0, 0)
    br = BOLT_D / 2 - THREAD_H
    bolt = u(cyl(-20, -19, 16, 17), cyl(-19, -9, 17), cyl(-9, -8, 17, 16))       # knob, chamfered
    for i in range(10):                                                           # finger scallops
        a = 2 * math.pi * i / 10
        g = tbm.createCylinderOrCone(P(18.5 * math.cos(a), 18.5 * math.sin(a), -21), 0.3,
                                     P(18.5 * math.cos(a), 18.5 * math.sin(a), -7), 0.3)
        tbm.booleanOperation(bolt, g, CUT)
    u(bolt, cyl(-8.5, 16, br))                                                    # core
    ridge = helix_ridge(design, comp, tbm, br, THREAD_H, THREAD_CREST, THREAD_P, -11, 10)
    tbm.booleanOperation(ridge, cyl(-8.5, 16, br + 5), X)
    tbm.booleanOperation(ridge, cyl(16 - 20, 16, br + 20, br), X)                # 45° run-out at the tip
    u(bolt, ridge, cyl(15.9, 18.1, 4.5), cyl(18.1, 19.9, 6), cyl(19.9, 20.5, 6, 5.4))  # neck, snap head
    placed(bolt, bo, bz, bx)

    # pad: Ø30 x 6, lip Ø11.2 over the Ø12 head, pocket Ø12.6; clamping face at y = 22 (32 mm board)
    pad = u(cyl(16, 17, 14, 15), cyl(17, 21.5, 15), cyl(21.5, 22, 15, 14.5))
    for g in (cyl(15.9, 18, 5.6), cyl(15.99, 16.4, 6.0, 5.6), cyl(18, 20.6, 6.3)):
        tbm.booleanOperation(pad, g, CUT)
    placed(pad, bo, bz, bx)

    # tap in the jaw: the bolt's thread grown THREAD_FIT, countersunk 45° on both faces
    ti, to = br + THREAD_FIT, BOLT_D / 2 + THREAD_FIT
    tap = cyl(-1, JAW_T + 1, ti)
    tr = helix_ridge(design, comp, tbm, ti, THREAD_H, THREAD_CREST, THREAD_P, -11, 10)
    tbm.booleanOperation(tr, cyl(-1, JAW_T + 1, ti + 5), X)
    sink = THREAD_H + 0.4
    u(tap, tr, cyl(-0.01, sink, to + 0.4, to + 0.4 - sink - 0.01),
      cyl(JAW_T + 0.01, JAW_T - sink, to + 0.4, to + 0.4 - sink - 0.01))
    placed(tap, bo, bz, bx)

    # --- socket axis: from the frame's outer corner (0, 70, 17) along (-1, 1, 0)/√2, z = s -------
    # The nut comes on from outside, over the fingers' tips, so above the thread the housing must
    # stay inside the thread's root: the fingers' squeeze cone starts at the root radius and closes
    # at 30° to the tip, and the nut's cone matches it. The nut stops NUT_TRAVEL short of the boss,
    # the room it has to squeeze the fingers onto the ball.
    so, sz, sx = P(0, 70, 17), V(-S2, S2, 0), V(S2, S2, 0)
    sr = SOCKET_D / 2 - THREAD_H
    s_thr, s_cone, s_top = 10.5, 10.8, SC + 5.5          # thread ends, cone starts, fingers' tip
    k = math.tan(math.radians(CONE_DEG))
    shell = cyl(0, s_top + 0.1, SOCKET_D / 2 + 0.8)
    tbm.booleanOperation(shell, u(cyl(-1, s_cone, sr), cyl(s_cone, s_top + 0.2, sr, sr - (s_top + 0.2 - s_cone) * k)), CUT)
    sridge = helix_ridge(design, comp, tbm, sr, THREAD_H, THREAD_CREST, THREAD_P, -3, 6)
    tbm.booleanOperation(sridge, cyl(-1, s_thr, sr + 5), X)
    tbm.booleanOperation(sridge, cyl(s_thr - 20, s_thr, sr + 20, sr), X)       # 45° run-out
    tbm.booleanOperation(shell, sridge, CUT)
    placed(shell, so, sz, sx)

    # The fingers must close on the ball under a hand-tight nut (~250 N of radial squeeze). Four
    # fingers rooted at s 2.5 around a 0.2 mm gap took ~1000 N just to touch the ball, and the
    # Ø21.2 snap lip overstressed their roots. So: 8 fingers (slots every 45°, 2 wide, round
    # bottom at s 0), the lip opened to Ø21.6, and the ball held on ribs: 2 per finger, 1 wide,
    # RIB_H proud of the Ø22.4 cavity so that their tops just touch the ball, over s 3..10.6 on
    # both sides of its equator. The nut presses the ribs into the ball, which grips better
    # than a smooth cup.
    band = tbm.createSphere(P(0, 0, SC), 11.2 / 10)
    tbm.booleanOperation(band, tbm.createSphere(P(0, 0, SC), (11.2 - RIB_H) / 10), CUT)
    tbm.booleanOperation(band, cyl(3, 10.6, 12), X)
    plates = None
    for i in range(8):
        for off in (-RIB_OFF, RIB_OFF):
            a = math.radians(22.5 + 45 * i + off)
            uu, vv = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
            pl = tbm.createBox(adsk.core.OrientedBoundingBox3D.create(P(7 * uu.x, 7 * uu.y, 7), uu, vv,
                                                                       1.4, RIB_W / 10, 1.0))
            plates = pl if plates is None else u(plates, pl)
    tbm.booleanOperation(band, plates, X)
    liner = band
    placed(liner, so, sz, sx)
    lip = cyl(10.6, s_top + 1, LIP_R)
    placed(lip, so, sz, sx)
    slots = None
    for i in range(4):
        a = math.pi * i / 4
        uu, vv = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        sl = tbm.createBox(adsk.core.OrientedBoundingBox3D.create(P(0, 0, (1 + s_top + 3) / 2), uu, vv,
                                                                   3.5, 0.2, (s_top + 2) / 10))
        u(sl, tbm.createCylinderOrCone(P(-17.5 * uu.x, -17.5 * uu.y, 1), 0.1, P(17.5 * uu.x, 17.5 * uu.y, 1), 0.1))
        slots = sl if slots is None else u(slots, sl)
    placed(slots, so, sz, sx)

    # the nut: Ø43, NUT_TRAVEL off the boss, tapped to match, cone on top, 12 finger flutes
    NUT_TRAVEL, NUT_D = 3.0, 43.0
    ni, no = sr + THREAD_FIT, SOCKET_D / 2 + THREAD_FIT
    nut_new = cyl(NUT_TRAVEL, s_top, NUT_D / 2)
    for i in range(12):
        a = 2 * math.pi * i / 12
        g = tbm.createCylinderOrCone(P(22.5 * math.cos(a), 22.5 * math.sin(a), 0), 0.3,
                                     P(22.5 * math.cos(a), 22.5 * math.sin(a), s_top + 1), 0.3)
        tbm.booleanOperation(nut_new, g, CUT)
    ntap = cyl(NUT_TRAVEL - 1, s_cone, ni)
    nr = helix_ridge(design, comp, tbm, ni, THREAD_H, THREAD_CREST, THREAD_P, -3, 6)
    tbm.booleanOperation(nr, cyl(NUT_TRAVEL - 1, s_thr, ni + 5), X)
    u(ntap, nr, cyl(NUT_TRAVEL - 0.01, NUT_TRAVEL + sink, no + 0.4, no + 0.4 - sink - 0.01),
      cyl(s_cone, s_top + 1, sr, sr - (s_top + 1 - s_cone) * k))
    tbm.booleanOperation(nut_new, ntap, CUT)
    placed(nut_new, so, sz, sx)

    # --- into the design: new bolt, pad and nut, tools cut from the frame -------------------------
    bf = F.baseFeatures.add()
    bf.startEdit()
    names = ('Clamp bolt', 'Clamp pad', '_tap', '_shell', 'Socket nut', '_liner', '_lip', '_slots')
    for b in (bolt, pad, tap, shell, nut_new, liner, lip, slots):
        comp.bRepBodies.add(b, bf)
    bf.finishEdit()
    bf.name = 'Clamp printable threads'
    made = {}
    for i, n in enumerate(names):
        made[n] = bf.bodies.item(i)
        made[n].name = n
    JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
    CUTF = adsk.fusion.FeatureOperations.CutFeatureOperation
    for target, tool, name, op in ((frame, '_tap', 'Jaw thread cut', CUTF),
                                   (frame, '_shell', 'Socket thread cut', CUTF),
                                   (frame, '_liner', 'Socket grip ribs', JOIN),
                                   (frame, '_lip', 'Socket lip opened', CUTF),
                                   (frame, '_slots', 'Socket 8 finger slots', CUTF)):
        tools = adsk.core.ObjectCollection.create()
        tools.add(made[tool])
        ci = F.combineFeatures.createInput(target, tools)
        ci.operation = op
        ci.isKeepToolBodies = False
        F.combineFeatures.add(ci).name = name
    # round the nut's outer edges (rim and flutes)
    nut = comp.bRepBodies.itemByName('Socket nut')
    edges = adsk.core.ObjectCollection.create()
    for ed in nut.edges:
        fs = list(ed.faces)
        if any(f.geometry.surfaceType == 1 and f.geometry.radius > 2.0 for f in fs) and \
                any(f.geometry.surfaceType == 0 for f in fs):
            edges.add(ed)
    for r in ('1.5 mm', '1.2 mm', '1 mm'):
        fi = F.filletFeatures.createInput()
        fi.edgeSetInputs.addConstantRadiusEdgeSet(edges, adsk.core.ValueInput.createByString(r), True)
        try:
            F.filletFeatures.add(fi).name = 'Nut rounded edges'
            print('nut edges rounded', r, edges.count)
            break
        except RuntimeError:
            pass

    # --- place the clamp on the ball again --------------------------------------------------------
    cx, cy = -SC * S2, 70 + SC * S2
    rx, ry = (cx + cy) * S2, (cy - cx) * S2
    col = adsk.core.ObjectCollection.create()
    for n in ('Clamp frame', 'Socket nut', 'Clamp bolt', 'Clamp pad'):
        col.add(comp.bRepBodies.itemByName(n))
    m = adsk.core.Matrix3D.create()
    m.setToRotation(-math.pi / 4, V(0, 0, 1), P(0, 0, 0))
    m.translation = V((7.5 - rx) / 10, (-116 - ry) / 10, (9 - 17) / 10)
    mi = F.moveFeatures.createInput2(col)
    mi.defineAsFreeMove(m)
    F.moveFeatures.add(mi).name = 'Place clamp on ball'
    for b in comp.bRepBodies:
        print(b.name, round(b.volume, 3))
