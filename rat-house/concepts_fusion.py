"""Design concepts for the rat house: outside shapes only, to choose a direction (Fusion API).

Both keep the house's footprint and the 45° slope under the ladder from rat_house_fusion.py and
stay under the cage's second floor. They are solid bodies with their surface texture, placed
beside the house (shifted along y) in their own base features:

  Igloo   — a dome of snow blocks: steep top faces rising to a vent at the crown, everything
            rounded with large radii, 1.5 mm grooves between staggered blocks, an arched door
            framed by wedge blocks.
  Cottage — a gable roof with eaves, its ridge rising towards the high end, shingle rows on the
            roof, log grooves on the walls, a brick chimney on the ridge, a blind window.
"""
import math
import adsk.core
import adsk.fusion

SHIFT = {'Igloo': 300.0, 'Cottage': 600.0}
FEATURES = ('Concept igloo', 'Concept cottage')


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    comp = design.rootComponent
    tbm = adsk.fusion.TemporaryBRepManager.get()
    path = r'V:\dev\3d-models\rat-house\rat_house_fusion.py'
    h = {'__name__': 'rat_house'}
    exec(compile(open(path, encoding='utf-8').read(), path, 'exec'), h)
    P, unit, add, cross, plane, shifted, flipped = (h[k] for k in ('P', 'unit', 'add', 'cross', 'plane', 'shifted', 'flipped'))
    FRONT, BACK, LOW_END, HIGH_END, FLOOR, CHAMFER = (h[k] for k in ('FRONT', 'BACK', 'LOW_END', 'HIGH_END', 'FLOOR', 'CHAMFER'))
    L, W_LOW, W_HIGH, EXTEND = h['L'], h['W_LOW'], h['W_HIGH'], h['EXTEND']
    s = (W_HIGH - W_LOW) / L
    INTERSECT = adsk.fusion.BooleanTypes.IntersectionBooleanType
    UNION = adsk.fusion.BooleanTypes.UnionBooleanType
    CUT = adsk.fusion.BooleanTypes.DifferenceBooleanType
    BIG = 2000.0

    def box(c, ld, wd, l, w, hh):
        return tbm.createBox(adsk.core.OrientedBoundingBox3D.create(
            P(*c), adsk.core.Vector3D.create(*ld), adsk.core.Vector3D.create(*wd), l / 10, w / 10, hh / 10))

    def half(pl):
        p, n = pl
        u, v = h['perp_pair'](n)
        return box(add(p, n, -BIG / 2), u, v, BIG, BIG, BIG)

    def convex(planes):
        b = half(planes[0])
        for pl in planes[1:]:
            tbm.booleanOperation(b, half(pl), INTERSECT)
        return b

    def cyl(a, b, r, r2=None):
        return tbm.createCylinderOrCone(P(*a), r / 10, P(*b), (r if r2 is None else r2) / 10)

    def union_all(parts):
        b = parts[0]
        for q in parts[1:]:
            tbm.booleanOperation(b, q, UNION)
        return b

    for i in range(design.timeline.count - 1, -1, -1):
        it = design.timeline.item(i)
        if it.name in FEATURES or it.name.startswith('_concept'):
            it.entity.deleteMe()

    # ---- fillets on a scratch copy -------------------------------------------------
    def rounded(body, steps):
        """steps: [(picker(body) -> edges, radius)], applied in order; returns a rounded copy."""
        tl = design.timeline
        start = tl.count
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        comp.bRepBodies.add(body, bf).name = '_concept'
        bf.finishEdit()
        for pick, r in steps:
            b = comp.bRepBodies.itemByName('_concept')
            edges = pick(b)
            if edges:
                fi = comp.features.filletFeatures.createInput()
                fi.edgeSetInputs.addConstantRadiusEdgeSet(h['collection'](edges), adsk.core.ValueInput.createByReal(r / 10), True)
                comp.features.filletFeatures.add(fi)
        out = tbm.copy(comp.bRepBodies.itemByName('_concept'))
        for i in range(tl.count - 1, start - 1, -1):
            tl.item(i).entity.deleteMe()
        return out

    def vertical(e):
        a, b = e.startVertex, e.endVertex
        if not (a and b and isinstance(e.geometry, adsk.core.Line3D)):
            return False
        a, b = a.geometry, b.geometry
        return abs(a.z - b.z) > 0.1 and abs(a.x - b.x) < 1e-4 and abs(a.y - b.y) < 1e-4

    def on_floor(e):
        return any(h['face_normal'](f).z < -0.999 for f in e.faces)

    def not_floor(b):
        return h['sharp_edges'](b, on_floor)

    def skin(planes_fn, steps_fn, depth):
        """Outer shell `depth` thick: the shape minus the same shape offset inwards."""
        o = rounded(convex(planes_fn(0.0)), steps_fn(0.0))
        i = rounded(convex(planes_fn(depth)), steps_fn(depth))
        sk = tbm.copy(o)
        tbm.booleanOperation(sk, i, CUT)
        return o, sk

    def place(body, name, feature):
        t = adsk.core.Matrix3D.create()
        t.translation = adsk.core.Vector3D.create(0, SHIFT[name] / 10, 0)
        tbm.transform(body, t)
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        comp.bRepBodies.add(body, bf)
        bf.finishEdit()
        bf.name = feature
        bf.bodies.item(0).name = 'Concept ' + name.lower()

    back_out = BACK[1]
    along = unit((1, s, 0))

    def door_arch(w, hh, w0, w1, xs=48.0):
        base = (xs, W_LOW + s * xs, 0.0)
        r = w / 2
        zc = hh - r
        a = box(add(add(base, back_out, (w0 + w1) / 2), (0, 0, 1), (zc - 5) / 2), along, (0, 0, 1), w, zc + 5, w1 - w0)
        tbm.booleanOperation(a, cyl(add(add(base, back_out, w0), (0, 0, 1), zc), add(add(base, back_out, w1), (0, 0, 1), zc), r), UNION)
        return a, base, zc

    # =================================================================================
    # Igloo
    # =================================================================================
    V = (150.0, 92.0, 180.0)          # crown, where the vent is
    TILT = 22.0                        # top faces, from horizontal
    R_HIP, R_CROWN, R_EAVE = 90.0, 60.0, 45.0

    def igloo_planes(d):
        pl = [shifted(FRONT, d), shifted(BACK, d), shifted(LOW_END, d), shifted(HIGH_END, d),
              FLOOR, shifted(CHAMFER, d)]
        for side in (FRONT, BACK, HIGH_END):
            u = side[1]
            n = (u[0] * math.sin(math.radians(TILT)), u[1] * math.sin(math.radians(TILT)), math.cos(math.radians(TILT)))
            pl.append(shifted(plane(V, n), d))
        return pl

    def nz(f):
        return h['face_normal'](f).z

    def between(e, lo1, hi1, lo2, hi2):
        if e.faces.count != 2:
            return False
        a, b = (nz(f) for f in e.faces)
        return (lo1 <= a <= hi1 and lo2 <= b <= hi2) or (lo1 <= b <= hi1 and lo2 <= a <= hi2)

    TOPZ = (math.cos(math.radians(TILT)) - 0.01, math.cos(math.radians(TILT)) + 0.01)
    SLOPEZ = (0.70, 0.72)

    def igloo_steps(d):
        return [(lambda b: [e for e in b.edges if vertical(e)], 45.0 - d),
                (lambda b: [e for e in b.edges if between(e, *TOPZ, *TOPZ)], R_HIP - d),
                (lambda b: [e for e in b.edges if between(e, *TOPZ, *SLOPEZ)], R_CROWN - d),
                (not_floor, R_EAVE - d)]

    outer, sk = skin(igloo_planes, igloo_steps, 1.6)
    # block joints: horizontal courses, staggered radial joints round the crown's axis
    COURSE = 27.0
    cut = []
    for k in range(1, 8):
        z = k * COURSE
        cut.append(box((V[0], V[1], z), (1, 0, 0), (0, 1, 0), 600, 600, 2.0))
    for k in range(0, 7):
        z0, z1 = k * COURSE + 1, (k + 1) * COURSE - 1
        n = [20, 20, 20, 18, 16, 12, 8][k]
        for j in range(n):
            a = math.radians((j + 0.5 * (k % 2)) * 360.0 / n)
            d = (math.cos(a), math.sin(a), 0)
            cut.append(box((V[0] + d[0] * 150, V[1] + d[1] * 150, (z0 + z1) / 2), d, (-d[1], d[0], 0), 300, 2.0, z1 - z0))
    joints = union_all(cut)
    tbm.booleanOperation(sk, joints, INTERSECT)
    igloo = outer
    tbm.booleanOperation(igloo, sk, CUT)
    # door: arch with a ring of wedge blocks standing 5 mm proud
    hole, base, zc = door_arch(70.0, 84.0, -40, 20)
    ring, _, _ = door_arch(70.0 + 28, 84.0 + 14, -12, 5)
    tbm.booleanOperation(ring, half(FLOOR), INTERSECT)
    for j in range(0, 13):
        a = math.radians(-90 + j * 180.0 / 12)
        c = add(add(base, (0, 0, 1), zc), along, 0)
        dv = (along[0] * math.sin(a), along[1] * math.sin(a), math.cos(a))
        if j in (0, 12):
            continue
        t = (along[0] * math.cos(a), along[1] * math.cos(a), -math.sin(a))
        g = box(add(c, dv, 45), dv, t, 30, 1.6, 40)
        tbm.booleanOperation(ring, g, CUT)
    for zz in (14.0, 30.0):            # the ring's legs get joints too
        for side in (-1, 1):
            g = box(add(add(base, along, side * 42), (0, 0, 1), zz), along, back_out, 16, 40, 1.6)
            tbm.booleanOperation(ring, g, CUT)
    tbm.booleanOperation(igloo, ring, UNION)
    tbm.booleanOperation(igloo, hole, CUT)
    # vent at the crown: a low ring of snow with a cross
    vent = cyl((V[0], V[1], V[2] - 20), (V[0], V[1], 186), 22, 19)
    tbm.booleanOperation(igloo, vent, UNION)
    tbm.booleanOperation(igloo, cyl((V[0], V[1], V[2] - 40), (V[0], V[1], 190), 16), CUT)
    for dv in ((1, 0, 0), (0, 1, 0)):
        tbm.booleanOperation(igloo, box((V[0], V[1], 184.8), dv, (-dv[1], dv[0], 0), 33, 2, 2.4), UNION)
    place(igloo, 'Igloo', FEATURES[0])

    # =================================================================================
    # Cottage
    # =================================================================================
    x0 = -EXTEND
    def mid(x):                        # ridge over the middle of the footprint
        return 0.5 * (W_LOW + s * x)
    R0 = (x0, mid(x0), 158.0)
    R1 = (L, mid(L), 172.0)            # ridge rises towards the high end: air runs to the chimney
    rd = unit((R1[0] - R0[0], R1[1] - R0[1], R1[2] - R0[2]))
    PITCH = 38.0
    def roof_plane(side):              # side -1 front, +1 back
        hz = unit((-rd[1], rd[0], 0))                        # level, square to the ridge
        if hz[1] * side < 0:
            hz = (-hz[0], -hz[1], 0)
        c, sn = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))
        w = unit((hz[0] * c, hz[1] * c, -sn))                # down the roof, away from the ridge
        n = unit(cross(rd, w))
        if n[2] < 0:
            n = (-n[0], -n[1], -n[2])
        w = unit(cross(n, rd))                               # square to the ridge, in the roof
        if w[2] > 0:
            w = (-w[0], -w[1], -w[2])
        return plane(R0, n), w
    (RF, wF), (RB, wB) = roof_plane(-1), roof_plane(1)
    EAVE, ROOF_T = 9.0, 7.0

    def walls_planes(d):
        return [shifted(FRONT, d), shifted(BACK, d), shifted(LOW_END, d), shifted(HIGH_END, d),
                FLOOR, shifted(CHAMFER, d), shifted(RF, d + ROOF_T), shifted(RB, d + ROOF_T)]

    def walls_steps(d):
        return [(lambda b: [e for e in b.edges if vertical(e)], 14.0 - d)]

    walls, wsk = skin(walls_planes, walls_steps, 1.4)
    logs = union_all([box((100, 100, z), (1, 0, 0), (0, 1, 0), 600, 600, 1.8) for z in range(16, 200, 16)])
    tbm.booleanOperation(wsk, logs, INTERSECT)
    tbm.booleanOperation(walls, wsk, CUT)

    roof = convex([shifted(FRONT, -EAVE), shifted(BACK, -EAVE), shifted(LOW_END, -EAVE),
                   shifted(HIGH_END, -EAVE), RF, RB, CHAMFER])
    under = convex([shifted(FRONT, -EAVE - 1), shifted(BACK, -EAVE - 1), shifted(LOW_END, -EAVE - 1),
                    shifted(HIGH_END, -EAVE - 1), shifted(RF, ROOF_T), shifted(RB, ROOF_T), CHAMFER])
    tbm.booleanOperation(roof, under, CUT)
    # shingles: rows along the ridge, staggered joints across
    rows = []
    for side, (RP, w) in ((-1, (RF, wF)), (1, (RB, wB))):
        n = RP[1]
        for k in range(1, 12):
            c = add(add(R0, w, k * 13.0), rd, 130)
            rows.append(box(add(c, n, 0), rd, w, 600, 1.6, 6.0))
            for j in range(-12, 13):
                cc = add(add(R0, w, k * 13.0 - 6.5), rd, 130 + j * 22.0 + (k % 2) * 11.0)
                rows.append(box(add(cc, n, 0), w, rd, 11.0, 1.6, 6.0))
    sh = union_all(rows)
    rsk = tbm.copy(roof)
    inner = convex([shifted(FRONT, -EAVE - 5), shifted(BACK, -EAVE - 5), shifted(LOW_END, -EAVE - 5),
                    shifted(HIGH_END, -EAVE - 5), shifted(RF, 1.4), shifted(RB, 1.4), CHAMFER])
    tbm.booleanOperation(rsk, inner, CUT)
    tbm.booleanOperation(rsk, sh, INTERSECT)
    tbm.booleanOperation(roof, rsk, CUT)
    cottage = walls
    tbm.booleanOperation(cottage, roof, UNION)
    # door with a plank frame, a blind window with a cross on the front wall
    hole, base, zc = door_arch(70.0, 84.0, -40, 20)
    frame, _, _ = door_arch(70.0 + 16, 84.0 + 8, -3, 3)
    tbm.booleanOperation(frame, half(FLOOR), INTERSECT)
    tbm.booleanOperation(cottage, frame, UNION)
    tbm.booleanOperation(cottage, hole, CUT)
    wx, wz = 150.0, 70.0
    tbm.booleanOperation(cottage, box((wx, -1.0, wz), (1, 0, 0), (0, 1, 0), 52, 6, 52), UNION)     # trim
    tbm.booleanOperation(cottage, box((wx, 0.5, wz), (1, 0, 0), (0, 1, 0), 40, 5, 40), CUT)        # pane, 4.5 deep
    tbm.booleanOperation(cottage, box((wx, 1.5, wz), (1, 0, 0), (0, 1, 0), 3, 7, 40), UNION)       # cross
    tbm.booleanOperation(cottage, box((wx, 1.5, wz), (1, 0, 0), (0, 1, 0), 40, 7, 3), UNION)
    # brick chimney on the ridge near the high end
    cx = 205.0
    cy = mid(cx)
    ch = box((cx, cy, 160), (1, 0, 0), (0, 1, 0), 38, 38, 60)
    tbm.booleanOperation(ch, half(plane((0, 0, 186), (0, 0, 1))), INTERSECT)
    tbm.booleanOperation(ch, box((cx, cy, 183), (1, 0, 0), (0, 1, 0), 44, 44, 6), UNION)
    for z in range(150, 182, 7):
        tbm.booleanOperation(ch, box((cx, cy, z), (1, 0, 0), (0, 1, 0), 60, 60, 1.4), CUT)
        tbm.booleanOperation(ch, box((cx, cy, z), (1, 0, 0), (0, 1, 0), 36.4, 36.4, 3), UNION)
    tbm.booleanOperation(cottage, ch, UNION)
    tbm.booleanOperation(cottage, cyl((cx, cy, 100), (cx, cy, 190), 14), CUT)
    tbm.booleanOperation(cottage, half(CHAMFER), INTERSECT)
    place(cottage, 'Cottage', FEATURES[1])
