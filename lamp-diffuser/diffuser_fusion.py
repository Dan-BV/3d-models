"""Clip-on diffuser for the lamp (Fusion 360 script).

Lamp section (Body1 in the Fusion file, measured from outside):
  0.5 mm metal casing, top edge at z = 0 with small inward lips (x = ±34..37.5),
  sides x = ±37.5 down to z = -12, then x = ±36, R5 corners, bottom at z = -25.
  The light comes out of the bottom.

Diffuser = U-shaped cover: a panel GAP below the bottom of the casing (so it stays
away from the hot LEDs) and two side walls that hug the casing sides, step and all.
A ledge under the casing's step and a small 30-degree ramp on its top corner clamp
the casing between them (with a little preload); the panel touches nothing.
Snaps on from below (walls spread) or slides on from the end.

The panel is modelled solid. The sandwich is made in the slicer (printed panel-down):
  2 bottom layers 0.2 | infill (single-line walls, 5 mm) | 2 top layers 0.2

Model axes: section in XZ, length along +Y (same as the casing fragment).
run() builds a short test piece (LENGTH) and deletes Diffuser* extrudes first, so
don't run it in the file with the full lamp; lamp_full_fusion.py reuses draw_section().
"""
import math
import adsk.core, adsk.fusion

# ---- parameters, mm ---------------------------------------------------------
LENGTH = 100.0          # segment length (P2S bed is 256, so <= ~250 per part)
T = 5.8                 # panel: 0.4 skin + 5.0 infill + 0.4 skin (made by the slicer)
GAP = 8.0              # air gap between the casing bottom (LEDs) and the panel
INNER_R = 12.0          # inner bottom corner radius (checked against the casing's R5)
OUTER_R = 14.0          # outer bottom corner radius

CASING_HALF = 37.5      # widest half-width of the casing (top part)
CASING_BOTTOM = -25.0
CASING_CORNER_C = (31.0, -20.0)   # centre of the casing's R5 bottom corner
CASING_CORNER_R = 5.0

SHOULDER_Z = -12.0      # casing steps in here ...
SHOULDER_IN = 36.0      # ... to this half-width (down to the R5 corner)

SIDE_CLR = 0.1          # wall inner face to casing side (both widths)
WALL = 2.2              # side wall thickness above the step and at the bottom corner;
                        # in between the outer face tapers smoothly (see half())
# The walls follow the casing: wide part, the step at z = -12 (the diffuser's ledge
# sits right under the casing's shoulder, so it can't go up) and the narrow part.
# At the top a small ramp, RAMP_ANGLE from the wall (prints without supports),
# lies on the casing's top outer corner, so it can't fall down.
# PRELOAD pulls the ramp down towards the ledge -> both are pressed on the casing.
RAMP_ANGLE = 55.0       # degrees from vertical (from the wall); 55 = 35 from horizontal,
                        # a short overhang PETG still prints without supports
RAMP_OVER = 1.5         # how far the ramp reaches in over the casing edge
TIP_FLAT = 0.3          # vertical flat at the ramp tip
PRELOAD = 0.3           # vertical interference between ramp and ledge
RAMP_DROP = 0.7         # the whole ramp moved down by this, angle unchanged
TOP_EXTRA = 1.0         # the hook's top face raised by this
# The walls are printed leaning inward, so they spring back onto the casing.
# Above PIVOT_Z (top of the inner corner arcs) the section is sheared towards the
# middle, growing linearly to NARROW / 2 per side at the casing top (z = 0).
NARROW = 5.0            # total, at z = 0

X_IN = CASING_HALF + SIDE_CLR             # wall, upper part
X_IN2 = SHOULDER_IN + SIDE_CLR            # wall, below the step
X_OUT = X_IN + WALL
X_OUT2 = X_IN2 + WALL                     # outer face below the step
Z_IN = CASING_BOTTOM - GAP                # inner face of the panel
Z_OUT = Z_IN - T                          # outer (visible) face
_TAN = math.tan(math.radians(RAMP_ANGLE))
# ramp line passes through the casing corner (CASING_HALF, -PRELOAD)
RAMP_TIP_X = CASING_HALF - RAMP_OVER
RAMP_TIP_Z = RAMP_OVER / _TAN - PRELOAD - RAMP_DROP
RAMP_START_Z = -SIDE_CLR / _TAN - PRELOAD - RAMP_DROP
TOP = RAMP_TIP_Z + RAMP_DROP + TIP_FLAT + TOP_EXTRA   # top face does not drop
# inner corner arc: tangent to the panel and to the wall
R_IN = INNER_R
C_IN = (X_IN2 - R_IN, Z_IN + R_IN)
PIVOT_Z = max(CASING_BOTTOM, C_IN[1])     # lean starts above the corner arcs

NAMES = ('Diffuser section', 'Diffuser core')


def check_corner():
    """The inner corner arc must clear the casing's R5 corner (and its bottom)."""
    cx, cz = CASING_CORNER_C
    for i in range(91):
        a = math.radians(-90 + i)           # casing corner quadrant, bottom -> side
        px, pz = cx + CASING_CORNER_R * math.cos(a), cz + CASING_CORNER_R * math.sin(a)
        if px > C_IN[0] and pz < C_IN[1]:  # inside the diffuser arc's quadrant
            assert math.hypot(px - C_IN[0], pz - C_IN[1]) <= R_IN - 0.05,                 'inner corner hits the casing at (%.2f, %.2f)' % (px, pz)


def draw_section(sk, y0=0.0):
    """Draw the closed diffuser section into sketch sk (a plane parallel to XZ at y = y0)."""
    L = sk.sketchCurves.sketchLines
    A = sk.sketchCurves.sketchArcs

    def P(x, z):  # model (x, z) -> sketch point (XZ sketch flips z)
        return sk.modelToSketchSpace(adsk.core.Point3D.create(x / 10, y0 / 10, z / 10))

    def line(a, b):
        L.addByTwoPoints(P(*a), P(*b))

    def arc(c, a, b):  # counter-clockwise in model XZ seen from -Y ... use 3 points
        r = math.hypot(a[0] - c[0], a[1] - c[1])
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        a1 = math.atan2(b[1] - c[1], b[0] - c[0])
        if a1 < a0:
            a1 += 2 * math.pi
        if a1 - a0 > math.pi:
            a0, a1 = a1, a0 + 2 * math.pi
        m = (a0 + a1) / 2
        mid = (c[0] + r * math.cos(m), c[1] + r * math.sin(m))
        A.addByThreePoints(P(*a), P(*mid), P(*b))

    def half(sx):
        """Points/arcs of one side; sx = +1 right, -1 left. Returns list of segments."""
        x = lambda v: sx * v
        segs = []
        # outer: bottom -> outer corner -> outer wall -> top -> tip -> ramp -> inner wall
        # below the step the outer face is one straight taper from the full upper
        # width down to a tangent of the outer corner arc: the wall thickens
        # smoothly towards the step, so bending spreads over the whole wall
        c = (X_OUT2 - OUTER_R, Z_OUT + OUTER_R)
        p = (X_OUT, SHOULDER_Z)
        dx, dz = p[0] - c[0], p[1] - c[1]
        d = math.hypot(dx, dz)
        a = math.atan2(dz, dx) - math.acos(OUTER_R / d)   # outer-side tangent
        t = (c[0] + OUTER_R * math.cos(a), c[1] + OUTER_R * math.sin(a))
        segs.append(('arc', (x(c[0]), c[1]), (x(c[0]), Z_OUT), (x(t[0]), t[1])))
        segs.append(('line', (x(t[0]), t[1]), (x(X_OUT), SHOULDER_Z)))
        segs.append(('line', (x(X_OUT), SHOULDER_Z), (x(X_OUT), TOP)))
        segs.append(('line', (x(X_OUT), TOP), (x(RAMP_TIP_X), TOP)))
        segs.append(('line', (x(RAMP_TIP_X), TOP), (x(RAMP_TIP_X), RAMP_TIP_Z)))
        segs.append(('line', (x(RAMP_TIP_X), RAMP_TIP_Z), (x(X_IN), RAMP_START_Z)))
        segs.append(('line', (x(X_IN), RAMP_START_Z), (x(X_IN), SHOULDER_Z)))
        segs.append(('line', (x(X_IN), SHOULDER_Z), (x(X_IN2), SHOULDER_Z)))
        segs.append(('line', (x(X_IN2), SHOULDER_Z), (x(X_IN2), C_IN[1])))
        segs.append(('arc', (x(C_IN[0]), C_IN[1]), (x(X_IN2), C_IN[1]), (x(C_IN[0]), Z_IN)))
        return lean(segs, sx)

    def lean(segs, sx):
        """Shear everything above PIVOT_Z towards the middle (pre-bent walls)."""
        if not NARROW:
            return segs
        k = NARROW / 2 / (0.0 - PIVOT_Z)
        S = lambda p: (p[0] - sx * k * (p[1] - PIVOT_Z), p[1]) if p[1] > PIVOT_Z else p
        out = []
        for s in segs:
            if s[0] == 'arc':
                assert max(s[2][1], s[3][1]) <= PIVOT_Z + 1e-9, 'arc above the pivot'
                out.append(s)
                continue
            a, b = s[1], s[2]
            if (a[1] - PIVOT_Z) * (b[1] - PIVOT_Z) < 0:  # crosses the pivot: split
                t = (PIVOT_Z - a[1]) / (b[1] - a[1])
                m = (a[0] + t * (b[0] - a[0]), PIVOT_Z)
                out += [('line', a, m), ('line', m, b)]
            else:
                out.append(s)
        return [('line', S(s[1]), S(s[2])) if s[0] == 'line' else s for s in out]

    for sx in (1, -1):
        for s in half(sx):
            if s[0] == 'line':
                line(s[1], s[2])
            else:
                arc(s[1], s[2], s[3])
    line((-(X_OUT2 - OUTER_R), Z_OUT), (X_OUT2 - OUTER_R, Z_OUT))
    line((-C_IN[0], Z_IN), (C_IN[0], Z_IN))


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    comp = design.rootComponent  # part documents allow only one component

    # the corner material lies below the arc centre; the casing is above its bottom
    check_corner()

    # remove a previous build
    tl = design.timeline
    for i in range(tl.count - 1, -1, -1):
        e = tl.item(i).entity
        if e and e.objectType == adsk.fusion.ExtrudeFeature.classType():
            if e.name.startswith('Diffuser'):
                e.deleteMe()
    for s in list(comp.sketches):
        if s.name in NAMES:
            s.deleteMe()

    ext = comp.features.extrudeFeatures
    dist = adsk.core.ValueInput.createByReal(LENGTH / 10)
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.name = NAMES[0]
    draw_section(sk)


    prof = max(sk.profiles, key=lambda p: p.areaProperties().area)
    feat = ext.addSimple(prof, dist, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    feat.name = 'Diffuser'
    body = feat.bodies.item(0)
    body.name = 'Diffuser'

    bb = body.boundingBox
    print('panel %.1f' % T, 'gap %.1f' % GAP, 'width %.1f' % (2 * X_OUT),
          'height %.2f' % (TOP - Z_OUT), 'inner corner R %.2f' % R_IN,
          'ramp z %.2f..%.2f' % (RAMP_START_Z, RAMP_TIP_Z))
    print('bbox', [round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z,
                                               bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)])
