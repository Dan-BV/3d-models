"""Sony a7C cage (after the SmallRig 3212 / 3212B) built natively in Blender.

Run headless:
    blender -b --factory-startup -P cage_blender.py              # model + .blend + STL
    blender -b --factory-startup -P cage_blender.py -- --render  # also renders/*.jpg (--draft: 500 px)

Writes next to this script:
    a7c_cage_blender.blend   frame, grip, camera stand-in, materials, lights, view cameras
    a7c_cage_blender.stl     frame + grip as one printable body

The dimensions are the ones cage.py measured on the product photos (140 x 90.5 x 65.5 mm,
millimetre grid on the four-view photo) and the grip is lofted through the same horizontal
sections as the Fusion grip (grip_sections.json). Everything is mesh modelling plus boolean
modifiers (Manifold solver), so the .blend can be edited further by hand.

Coordinates: the script works in the cage coordinates of cage.py (X across, grip side at -X;
Y up, camera bottom at 0; Z depth, rear face of the body at 0, lens side +Z) and maps them to
Blender's Z-up world as (x, y, z) -> (x, -z, y): the lens looks along Blender -Y, i.e. the
Blender front view shows the cage as on the product photos. The STL is written back in cage
coordinates (Y up) so it lines up with the other files in this folder. 1 Blender unit = 1 mm.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = 500 if '--draft' in ARGS else 1200

# ----------------------------------------------------------------------------- parameters
# (same values as cage.py)
X_L, X_R = -64.0, 76.0          # outer faces: grip side / right side (140 mm)
X_L_IN, X_R_IN = -55.6, 70.0    # inner faces of the two side walls
Y_BOT, Y_TOP = -9.5, 81.0       # base bottom / top of the top bar (90.5 mm)
Y_BAR = 75.0                    # underside of the top members (camera top is at 72.6)
OPT_X, OPT_Y = 17.7, 38.7       # optical axis
PLATE_Z = (0.0, 38.5)           # Arca plate depth, flush with the body front
PLATE_X0 = -20.0
FRAME_Z = (-7.2, 44.5)          # frame round the battery door under the grip
BATT = (-56.0, -21.5, -5.0, 40.0)
SOCKET_Z = 23.5
COL_L_Z = (1.5, 27.0)
UPRIGHT_L_Z = (11.0, 17.5)
COL_R_Z = (27.0, 40.0)
# rear outer corner under the grip: one vertical bevel plane from the side face to the rear
# face (bottom view of the product photo, ~48 deg), running up the side plate's rear edge too
REAR_BEVEL = ((X_L, 4.4), (-53.8, FRAME_Z[0]))
STRAP_Z = (9.5, 21.5)           # strap slot on the grip side, out through the bottom

D_14, D_38, D_PIN, D_M25 = 5.2, 8.1, 3.0, 2.1      # tap drills / pin holes
D_SCREW, D_SCREW_HEAD = 6.7, 12.5

# grip (grip_fusion.py)
# top height across the grip (x, dy): level over most of it, falling away at the lens side the
# way photos 1 and 2 show it (the Fusion grip's scoop rose there into a thin horn)
SCOOP = [(-19.0, -7.5), (-21.0, -5.6), (-23.0, -3.9), (-25.0, -2.5), (-27.0, -1.4), (-29.0, -0.7),
         (-31.0, -0.4), (-34.0, -0.4), (-44.0, -1.0),
         (-54.0, -0.6), (-62.0, 0.3), (-70.0, 0.6)]
TOP_AT = [(20.0, 60.4), (45.0, 62.0), (70.0, 62.0)]
TOP_R, BOTTOM_R = 5.0, 3.0
GRIP_BATTERY = (-56.2, -21.3, -5.2, 40.2)
GRIP_TRIM_Z = 27.0

# render lighting: sun lamps (W/m2), since at 1 unit = 1 mm point/area lights would sit
# hundreds of 'metres' away
LIGHTS = dict(key=4.0, fill=1.2, rim=3.0)
WORLD_AMBIENT = 0.5

TOP_OUTLINE = [
    (X_L, 0.0), (-52.0, 0.0), (-44.0, 10.5), (-28.0, 10.5),
    (-10.0, 32.5), (44.0, 32.5),
    (44.0, 26.0), (66.0, 26.0), (66.0, 0.0), (X_R, 0.0),
    (X_R, 44.5), (-16.0, 44.5),
    (-30.0, 22.5), (-56.0, 22.5), (X_L, 17.5)]


# ----------------------------------------------------------------------------- geometry helpers
def to_bl(x, y, z):
    """cage coordinates -> Blender world."""
    return (x, -z, y)


def p3(axis, u, v, w):
    """2D (u, v) on the plane normal to `axis`, at axis coordinate w (as cage.py's _p3)."""
    return {'y': (u, w, v), 'x': (w, v, u), 'z': (u, v, w)}[axis]


def sbox(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def signed_area(pts):
    a = np.asarray(pts)
    return 0.5 * float(np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]))


def fillet_poly(pts, r, seg=10):
    """round every corner (convex and concave) of a closed polygon with radius r."""
    pts = [np.array(p, float) for p in pts]
    n, out = len(pts), []
    for i in range(n):
        p, a, b = pts[i], pts[i - 1], pts[(i + 1) % n]
        la, lb = np.linalg.norm(a - p), np.linalg.norm(b - p)
        e1, e2 = (a - p) / la, (b - p) / lb
        cos = float(np.clip(e1 @ e2, -1, 1))
        th = math.acos(cos)
        if th > math.pi - 1e-3 or r <= 0:
            out.append(tuple(p))
            continue
        t = min(r / math.tan(th / 2), 0.45 * la, 0.45 * lb)
        re = t * math.tan(th / 2)
        bis = (e1 + e2) / np.linalg.norm(e1 + e2)
        c = p + bis * re / math.sin(th / 2)
        s, e = p + e1 * t - c, p + e2 * t - c
        a0, a1 = math.atan2(s[1], s[0]), math.atan2(e[1], e[0])
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(seg + 1):
            ang = a0 + d * k / seg
            out.append((c[0] + re * math.cos(ang), c[1] + re * math.sin(ang)))
    return out


def stadium(u0, v0, u1, v1, r, seg=16):
    """outline of a slot of radius r between two centres."""
    d = np.array([u1 - u0, v1 - v0], float)
    L = np.linalg.norm(d)
    ang = math.atan2(d[1], d[0]) if L > 1e-9 else 0.0
    pts = []
    for k in range(seg + 1):          # cap round c1
        a = ang - math.pi / 2 + math.pi * k / seg
        pts.append((u1 + r * math.cos(a), v1 + r * math.sin(a)))
    for k in range(seg + 1):          # cap round c0
        a = ang + math.pi / 2 + math.pi * k / seg
        pts.append((u0 + r * math.cos(a), v0 + r * math.sin(a)))
    return pts


def new_object(name, bm, coll):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, pts, axis, a0, a1, coll):
    """closed prism: 2D polygon (cage-coordinate plane of `axis`) extruded from a0 to a1."""
    bm = bmesh.new()
    lo = [bm.verts.new(to_bl(*p3(axis, u, v, a0))) for u, v in pts]
    hi = [bm.verts.new(to_bl(*p3(axis, u, v, a1))) for u, v in pts]
    n = len(pts)
    bm.faces.new(lo)
    bm.faces.new(hi[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return new_object(name, bm, coll)


def rprism(name, pts, axis, a0, a1, r, coll):
    return prism(name, fillet_poly(pts, r), axis, a0, a1, coll)


def box(name, x0, x1, y0, y1, z0, z1, coll):
    return prism(name, sbox(x0, x1, z0, z1), 'y', y0, y1, coll)


def cyl(name, d, axis, c, length, coll, seg=40):
    u, v, w = {'y': (c[0], c[2], c[1]), 'x': (c[2], c[1], c[0]), 'z': (c[0], c[1], c[2])}[axis]
    pts = [(u + d / 2 * math.cos(2 * math.pi * k / seg), v + d / 2 * math.sin(2 * math.pi * k / seg))
           for k in range(seg)]
    return prism(name, pts, axis, w - length / 2, w + length / 2, coll)


def slot(name, d, axis, c0, c1, length, coll):
    sel = {'y': (0, 2, 1), 'x': (2, 1, 0), 'z': (0, 1, 2)}[axis]
    u0, v0, w = (c0[sel[0]], c0[sel[1]], c0[sel[2]])
    u1, v1 = c1[sel[0]], c1[sel[1]]
    return prism(name, stadium(u0, v0, u1, v1, d / 2), axis, w - length / 2, w + length / 2, coll)


def chamfer(name, axis, corner, dirs, size, a0, a1, coll):
    u, v = corner
    du, dv = dirs
    pts = [(u + du * 0.01, v + dv * 0.01), (u - du * size, v + dv * 0.01), (u + du * 0.01, v - dv * size)]
    return prism(name, pts, axis, a0, a1, coll)


# ----------------------------------------------------------------------------- scene helpers
def collection(name, parent=None, hide=False):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    if hide:
        c.hide_render = True
        c.hide_viewport = True
    return c


def apply_boolean(target, operation, operand, label=''):
    """apply a boolean modifier (operand: object or collection), Manifold solver first."""
    for solver in ('MANIFOLD', 'EXACT'):
        mod = target.modifiers.new('bool', 'BOOLEAN')
        mod.operation = operation
        if isinstance(operand, bpy.types.Collection):
            mod.operand_type = 'COLLECTION'
            mod.collection = operand
        else:
            mod.object = operand
        try:
            mod.solver = solver
        except TypeError:
            target.modifiers.remove(mod)
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
        target.modifiers.remove(mod)
        if len(me.polygons) == 0:
            print(f'  boolean {label} {operation} with {solver} gave nothing, retrying')
            bpy.data.meshes.remove(me)
            continue
        old = target.data
        target.data = me
        bpy.data.meshes.remove(old)
        return solver
    raise RuntimeError(f'boolean {label} failed')


def drop_collection(coll):
    for ob in list(coll.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(coll)


# ----------------------------------------------------------------------------- frame
def arca_profile(z0, z1):
    land, u, g = 1.0, 3.2, -5.0
    return [(z0, Y_BOT), (z1, Y_BOT), (z1, Y_BOT + land), (z1 - u, Y_BOT + land + u),
            (z1 - u, g), (z1, g), (z1, 0.0), (z0, 0.0), (z0, g), (z0 + u, g),
            (z0 + u, Y_BOT + land + u), (z0, Y_BOT + land)]


def frame_parts(coll, tmp):
    parts = []
    # Arca plate: dovetail profile along X, right end rounded in plan
    plate = prism('plate', arca_profile(*PLATE_Z), 'x', PLATE_X0 - 2, X_R, coll)
    end = rprism('plate_end', sbox(PLATE_X0 - 2, X_R, *PLATE_Z), 'y', Y_BOT - 1, 1, 3.0, tmp)
    apply_boolean(plate, 'INTERSECT', end, 'plate end')
    parts.append(plate)
    # frame round the battery door under the grip, rear outer corner bevelled
    fr = [REAR_BEVEL[0], (X_L, FRAME_Z[1]), (PLATE_X0 + 1, FRAME_Z[1]), (PLATE_X0 + 1, FRAME_Z[0]),
          REAR_BEVEL[1]]
    parts.append(rprism('grip_frame', fr, 'y', Y_BOT, 0.0, 3.0, coll))
    # grip-side wall: side plate, its top, the upright to the top bar
    parts.append(box('side_plate', X_L, X_L_IN, Y_BOT, 55.0, COL_L_Z[0], COL_L_Z[1] + 1, coll))
    parts.append(box('side_plate_top', X_L, X_L_IN, 50.0, 62.0, 5.0, COL_L_Z[1] + 1, coll))
    parts.append(box('upright', X_L, X_L_IN, 55.0, Y_TOP, *UPRIGHT_L_Z, coll))
    # right-hand column
    parts.append(box('right_column', X_R_IN, X_R, -5.0, Y_TOP, *COL_R_Z, coll))
    # top members: arm over the dials, diagonal, bar in front of the hot shoe, cold-shoe block
    parts.append(prism('top', fillet_poly(TOP_OUTLINE, 2.0, 6), 'y', Y_BAR, Y_TOP, coll))
    return parts


def frame_cuts(c):
    k = [0]

    def nm():
        k[0] += 1
        return f'cut{k[0]:03d}'
    # base, top side
    rprism(nm(), sbox(*BATT), 'y', Y_BOT - 1, 0.01, 3.0, c)                       # battery door
    rprism(nm(), sbox(-11.0, 52.0, 4.5, 33.5), 'y', -1.0, 0.01, 4.0, c)           # rubber pad recess
    slot(nm(), D_SCREW, 'y', (OPT_X, 0, SOCKET_Z - 2.5), (OPT_X, 0, SOCKET_Z + 2.5), 200, c)
    # base, bottom side: counterbored screw slot, 1/4"-20 holes, pockets, flat-key bay
    slot(nm(), D_SCREW_HEAD, 'y', (OPT_X, Y_BOT, SOCKET_Z - 2.5), (OPT_X, Y_BOT, SOCKET_Z + 2.5), 8.0, c)
    for x, z in [(OPT_X, 9.5), (8.0, 32.5), (OPT_X, 32.5), (27.4, 32.5)]:
        cyl(nm(), D_14, 'y', (x, -5, z), 20, c)
    pk = Y_BOT + 1.5
    rprism(nm(), sbox(-12.0, 8.0, 2.5, 30.5), 'y', Y_BOT - 1, pk, 2.0, c)
    rprism(nm(), sbox(28.0, 63.0, 2.5, 19.0), 'y', Y_BOT - 1, pk, 2.0, c)
    rprism(nm(), [(34, 27), (58, 27), (62, 31), (62, 35), (34, 35)], 'y', Y_BOT - 1, pk, 1.5, c)
    rprism(nm(), sbox(36.0, 70.0, 20.3, 23.3), 'y', Y_BOT - 1, Y_BOT + 2.6, 1.4, c)   # key shank
    rprism(nm(), [(63.5, 3), (72, 3), (72, 30), (66, 30)], 'y', Y_BOT - 1, Y_BOT + 2.6, 2.0, c)
    # strap slot: in through the side under the grip, out through the bottom, round a 2.5 mm bar
    slot(nm(), 3.2, 'x', (-66.0, -4.5, STRAP_Z[0] + 1.6), (-66.0, -4.5, STRAP_Z[1] - 1.6), 16, c)
    rprism(nm(), sbox(-61.5, -57.5, *STRAP_Z), 'y', Y_BOT - 1, -2.9, 1.9, c)
    # two shallow reliefs along the rear bottom edge under the grip
    for x0, x1 in ((-47.0, -34.5), (-33.0, -22.0)):
        rprism(nm(), sbox(x0, x1, FRAME_Z[0] - 1, -4.3), 'y', Y_BOT - 1, Y_BOT + 1.0, 0.8, c)
    # the rear bevel carried up the side plate's rear outer edge
    (bx0, bz0), (bx1, bz1) = REAR_BEVEL
    sl = (bz0 - bz1) / (bx1 - bx0)
    prism(nm(), [(bx0 - 2, bz0 + 2 * sl), (bx0 - 2, bz1 - 2), (bx1 + 2 / sl, bz1 - 2)], 'y', Y_BOT - 1, 63.0, c)

    # grip-side plate: side-lock slider, M2.5, 1/4"-20 x3, ARRI 3/8"-16 with pin holes
    zc = 20.5
    box(nm(), X_L - 1, X_L + 0.8, 35.5, 62.0, 4.4, 4.9, c)
    box(nm(), X_L - 1, X_L + 0.8, 35.5, 62.0, 11.1, 11.6, c)
    box(nm(), X_L - 1, X_L + 0.8, 35.5, 36.0, 4.4, 11.6, c)
    for i in range(6):
        box(nm(), X_L - 1, X_L + 0.6, 44.0 + 1.3 * i, 44.6 + 1.3 * i, 5.5, 10.5, c)
    cyl(nm(), D_M25, 'x', (X_L, 40.0, 8.0), 30, c)
    for y, z in ((46.5, 14.8), (32.5, 9.8)):
        cyl(nm(), D_M25, 'x', (X_L, y, z), 30, c)
    for y in (48.0, 38.5, 30.0):
        cyl(nm(), D_14, 'x', (X_L, y, zc), 40, c)
    cyl(nm(), D_M25, 'x', (X_L, 56.0, zc), 40, c)
    cyl(nm(), D_38, 'x', (X_L, 19.5, zc), 40, c)
    for y in (24.6, 9.8):
        cyl(nm(), D_PIN, 'x', (X_L, y, zc), 40, c)
    box(nm(), -62.2, X_L_IN + 0.1, 56.8, 64.4, -10, 14.2, c)                     # strap-lug pocket
    slot(nm(), 3.4, 'x', (X_L, 74.5, 3.5), (X_L, 78.0, 10.5), 40, c)              # hook slot

    # right column: 1/4"-20 x4, ARRI 3/8"-16 + pins, oblique strap slot, bevels
    zc = 33.5
    for y in (57.5, 49.5, 40.5, 11.5):
        cyl(nm(), D_14, 'x', (X_R, y, zc), 40, c)
    cyl(nm(), D_38, 'x', (X_R, 26.5, zc), 40, c)
    for y in (34.0, 19.0):
        cyl(nm(), D_PIN, 'x', (X_R, y, zc), 40, c)
    slot(nm(), 3.4, 'x', (X_R, 66.0, 35.5), (X_R, 71.5, 29.5), 40, c)
    chamfer(nm(), 'y', (X_R, COL_R_Z[1]), (1, 1), 1.6, -6, Y_BAR, c)
    chamfer(nm(), 'y', (X_R_IN, COL_R_Z[1]), (-1, 1), 1.0, -6, Y_BAR, c)

    # top bar: 1/4"-20 x4 and ARRI 3/8"-16 + pins on the optical axis, two 1/4" on the arm
    zc = 38.5
    for dx in (-22.5, -13.5, 13.5, 22.5):
        cyl(nm(), D_14, 'y', (OPT_X + dx, 78, zc), 30, c)
    cyl(nm(), D_38, 'y', (OPT_X, 78, zc), 30, c)
    for dx in (-7.8, 7.8):
        cyl(nm(), D_PIN, 'y', (OPT_X + dx, 78, zc), 30, c)
    for x in (-38.7, -29.9):
        cyl(nm(), D_14, 'y', (x, 78, 16.5), 30, c)
    chamfer(nm(), 'x', (44.5, Y_BAR), (1, -1), 2.2, -20, X_R + 1, c)
    # cold shoe open to the front: 18.8 x 2.2 slot under rails with a 12.6 mm opening
    xc = 55.5
    box(nm(), xc - 9.4, xc + 9.4, 77.3, 79.5, 25.5, 60.0, c)
    box(nm(), xc - 6.3, xc + 6.3, 79.0, Y_TOP + 1, 25.5, 60.0, c)
    cyl(nm(), D_14, 'y', (xc, 77, 33.0), 30, c)


def build_frame(main):
    parts = collection('frame parts')
    tmp = collection('tmp', hide=True)
    obs = frame_parts(parts, tmp)
    frame = obs[0]
    rest = collection('frame rest')
    for ob in obs[1:]:
        parts.objects.unlink(ob)
        rest.objects.link(ob)
    apply_boolean(frame, 'UNION', rest, 'frame union')
    cuts = collection('frame cuts')
    frame_cuts(cuts)
    print(f'  frame: {len(cuts.objects)} cuts')
    apply_boolean(frame, 'DIFFERENCE', cuts, 'frame cuts')
    parts.objects.unlink(frame)
    main.objects.link(frame)
    frame.name = 'cage_frame'
    frame.data.name = 'cage_frame'
    for c in (rest, cuts, tmp, parts):
        drop_collection(c)
    return frame


# ----------------------------------------------------------------------------- grip
def natural_spline(xk, yk):
    """natural cubic spline through knots xk with values yk (nk, ...); returns f(x) where x
    has the shape of yk's second axis (one parameter per column)."""
    xk = np.asarray(xk, float)
    n = len(xk)
    h = np.diff(xk)
    A = np.zeros((n, n))
    rhs = np.zeros_like(yk)
    A[0, 0] = A[-1, -1] = 1
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        rhs[i] = 3 * ((yk[i + 1] - yk[i]) / h[i] - (yk[i] - yk[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, rhs.reshape(n, -1)).reshape(yk.shape)
    hh = h.reshape((-1,) + (1,) * (yk.ndim - 1))
    b = np.diff(yk, axis=0) / hh - hh * (2 * c[:-1] + c[1:]) / 3
    d = np.diff(c, axis=0) / (3 * hh)

    def f(x):
        x = np.clip(np.asarray(x, float), xk[0], xk[-1])
        i = np.clip(np.searchsorted(xk, x) - 1, 0, n - 2)
        col = np.arange(len(x))
        t = (x - xk[i])[:, None]
        return yk[i, col] + b[i, col] * t + c[i, col] * t ** 2 + d[i, col] * t ** 3
    return f


def scoop_top(x, z):
    """grip top height: scooped across (SCOOP), rising from the rear to the front (TOP_AT)."""
    sx, sy = zip(*sorted(SCOOP))
    return np.interp(z, [p[0] for p in TOP_AT], [p[1] for p in TOP_AT]) + np.interp(x, sx, sy)


def grip_mesh(coll):
    data = json.loads((HERE / 'grip_sections.json').read_text())
    secs = data['sections']
    ys = np.array([s['y'] for s in secs])
    rings = np.array([s['pts'] for s in secs], float)          # (n_sec, n_pts, 2) x, z
    if signed_area(rings[0]) < 0:                               # counter-clockwise in (x, z)
        rings = rings[:, ::-1]
    n_pts = rings.shape[1]
    # densify the ring: 4 points between each pair, splined round the loop per section
    sub = 4
    dense = []
    for r in rings:
        rr = np.vstack([r[-1:], r, r[:2]])
        out = []
        for i in range(n_pts):
            p0, p1, p2, p3_ = rr[i], rr[i + 1], rr[i + 2], rr[i + 3]
            for k in range(sub):
                t = k / sub      # Catmull-Rom
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3_) * t * t
                                  + (-p0 + 3 * p1 - 3 * p2 + p3_) * t ** 3))
        dense.append(out)
    rings = np.array(dense)
    n = rings.shape[1]

    ring_at = natural_spline(ys, rings)     # (n,) heights -> (n, 2) outline

    # column top per outline point, from the outline near the top
    near_top = ring_at(np.full(n, 60.0))
    top = scoop_top(near_top[:, 0], near_top[:, 1])
    bot = np.full(n, Y_BOT)
    # levels: rounded bottom (R3), straight middle, rounded top (R5)
    nb, nt, nm = 8, 14, 26
    levels = []
    for k in range(nb + 1):
        a = math.pi / 2 * k / nb                      # 0 at the bottom face, pi/2 on the side
        levels.append(('b', BOTTOM_R * (1 - math.cos(a)), BOTTOM_R * (1 - math.sin(a))))
    for k in range(1, nm):
        levels.append(('m', k / nm, 0.0))
    for k in range(nt + 1):
        a = math.pi / 2 * k / nt                      # 0 on the side, pi/2 on the top face
        levels.append(('t', TOP_R * (1 - math.sin(a)), TOP_R * (1 - math.cos(a))))

    # where the wall round the camera pocket is thinner than TOP_R the rounding would cut into the
    # pocket: there it only goes in to 0.8 mm short of the pocket (an elliptical rounding)
    rim = ring_at(top - TOP_R)
    segs = []
    for pk in data['pockets']:
        if pk['y1'] > float((top - TOP_R).min()) - 1.0:
            p = np.array(pk['pts'], float)
            segs.append(np.stack([p, np.roll(p, -1, 0)], 1))
    segs = np.concatenate(segs)                                   # (m, 2, 2)
    a, ab = segs[:, 0], segs[:, 1] - segs[:, 0]
    ap = rim[:, None, :] - a[None]
    t = np.clip((ap * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-9), 0, 1)
    wall = np.linalg.norm(ap - t[..., None] * ab, axis=-1).min(1)
    top_cap = np.clip(wall - 0.8, 0.0, TOP_R)

    bm = bmesh.new()
    loops = []
    for kind, val, inset in levels:
        if kind == 'b':
            y = bot + val
        elif kind == 't':
            y = top - val
        else:
            y = (bot + BOTTOM_R) + val * ((top - TOP_R) - (bot + BOTTOM_R))
        xy = ring_at(y)
        if kind == 't':
            inset = inset * top_cap / TOP_R
        if np.any(inset > 0):
            tng = np.roll(xy, -1, 0) - np.roll(xy, 1, 0)
            tng /= np.linalg.norm(tng, axis=1)[:, None]
            inward = np.stack([-tng[:, 1], tng[:, 0]], 1)      # left of a CCW loop
            xy = xy + inward * np.reshape(inset, (-1, 1))
        loops.append([bm.verts.new(to_bl(xy[i, 0], y[i], xy[i, 1])) for i in range(n)])
    for a, b in zip(loops[:-1], loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    for loop in (loops[0], loops[-1]):
        f = bm.faces.new(loop)
        bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='BEAUTY')
    ob = new_object('cage_grip', bm, coll)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob, data['pockets']


def build_grip(main):
    grip, pockets = grip_mesh(main)
    cuts = collection('grip cuts')
    for i, pk in enumerate(pockets):          # camera pocket in height bands
        pts = pk['pts']
        if signed_area(pts) < 0:
            pts = pts[::-1]
        prism(f'pocket{i}', pts, 'y', pk['y0'] - 0.05, pk['y1'] + 0.05, cuts)
    x0, x1, z0, z1 = GRIP_BATTERY
    box('grip_battery', x0, x1, Y_BOT - 1, 0.0, z0, z1, cuts)
    apply_boolean(grip, 'DIFFERENCE', cuts, 'grip pocket')
    drop_collection(cuts)
    trim = collection('grip trim', hide=True)
    keep = box('grip_keep', X_L, -10.0, Y_BOT - 1, 90.0, GRIP_TRIM_Z, 70.0, trim)
    apply_boolean(grip, 'INTERSECT', keep, 'grip trim')
    drop_collection(trim)
    for p in grip.data.polygons:
        p.use_smooth = True
    return grip


# ----------------------------------------------------------------------------- camera stand-in
def build_camera(coll):
    """rough a7C body for the renders: outline extruded, top deck, lens mount."""
    outline = json.loads((HERE / 'a7c_outline_y0-62.json').read_text())['outline']
    if signed_area(outline) < 0:
        outline = outline[::-1]
    body = prism('a7c_body', outline, 'y', 0.0, 57.0, coll)
    deck = rprism('a7c_top', sbox(-55.0, 66.0, 1.0, 37.5), 'y', 56.0, 72.6, 4.0, coll)
    mount = cyl('a7c_mount', 54.0, 'z', (OPT_X, OPT_Y, 41.0), 6.0, coll, seg=96)
    cap = cyl('a7c_cap', 50.0, 'z', (OPT_X, OPT_Y, 44.5), 3.0, coll, seg=96)
    dial = cyl('a7c_dial', 14.0, 'y', (-40.0, 74.5, 19.0), 4.0, coll, seg=48)
    evf = box('a7c_evf', 46.0, 68.0, 60.0, 70.0, -4.0, 0.5, coll)
    return [body, deck, mount, cap, dial, evf]


# ----------------------------------------------------------------------------- look
def material(name, color, metallic, rough, bump_scale=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    if bump_scale:
        # pebbled rubber: a dot every ~1.7 mm
        tc = nt.nodes.new('ShaderNodeTexCoord')
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'F1'
        vor.inputs['Scale'].default_value = bump_scale
        vor.inputs['Randomness'].default_value = 0.15
        rmp = nt.nodes.new('ShaderNodeMapRange')
        rmp.inputs['From Min'].default_value = 0.25
        rmp.inputs['From Max'].default_value = 0.45
        rmp.inputs['To Min'].default_value = 1.0
        rmp.inputs['To Max'].default_value = 0.0
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.8
        bump.inputs['Distance'].default_value = 0.4
        nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
        nt.links.new(vor.outputs['Distance'], rmp.inputs['Value'])
        nt.links.new(rmp.outputs['Result'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def setup_scene():
    sc = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = 'MILLIMETERS'
    return sc


def add_camera(name, loc, target, ortho=None, lens=85):
    cd = bpy.data.cameras.new(name)
    cd.clip_start, cd.clip_end = 1, 5000
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_light(name, kind, loc, target, energy, size=200):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    if kind == 'SUN':
        ld.angle = math.radians(12)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def views(center):
    cx, cy, cz = center
    v = {
        'hero': add_camera('cam_hero', (cx - 230, cy - 330, cz + 210), center, lens=70),
        'hero_right': add_camera('cam_hero_right', (cx + 260, cy - 330, cz + 90), center, lens=70),
        'front': add_camera('cam_front', (cx, cy - 400, cz), center, ortho=165),
        'top': add_camera('cam_top', (cx, cy, cz + 400), center, ortho=165),
        'bottom': add_camera('cam_bottom', (cx, cy, cz - 400), center, ortho=165),
        'left': add_camera('cam_left', (cx - 400, cy, cz), center, ortho=120),
        'right': add_camera('cam_right', (cx + 400, cy, cz), center, ortho=120),
    }
    # top / bottom: keep the lens side at the bottom of the image as on the product photo
    v['top'].rotation_euler = (0, 0, 0)
    v['bottom'].rotation_euler = (math.pi, 0, 0)
    return v


def setup_render(sc):
    try:
        sc.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('studio')
    world.use_nodes = True
    # white backdrop for the camera, a dim grey studio for reflections and ambient light
    wn, wl = world.node_tree.nodes, world.node_tree.links
    bg = wn['Background']
    bg.inputs['Color'].default_value = (0.35, 0.36, 0.38, 1)
    bg.inputs['Strength'].default_value = WORLD_AMBIENT
    white = wn.new('ShaderNodeBackground')
    white.inputs['Color'].default_value = (1, 1, 1, 1)
    lp = wn.new('ShaderNodeLightPath')
    mix = wn.new('ShaderNodeMixShader')
    wl.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    wl.new(bg.outputs[0], mix.inputs[1])
    wl.new(white.outputs[0], mix.inputs[2])
    wl.new(mix.outputs[0], wn['World Output'].inputs['Surface'])
    sc.world = world


def render_shots(sc, cams, shots, out, show=None):
    """render (view, suffix) pairs; `show` is a collection made renderable for these shots."""
    out.mkdir(exist_ok=True)
    if show is not None:
        show.hide_render = False
    for name, suffix in shots:
        sc.camera = cams[name]
        sc.render.filepath = str(out / f'{name}{suffix}.jpg')
        bpy.ops.render.render(write_still=True)
        print('  rendered', sc.render.filepath)
    if show is not None:
        show.hide_render = True


# ----------------------------------------------------------------------------- real camera model
CAMERA_FBX = Path('D:/3d/Sony a7c/camera_sony_a7c.FBX')
CAMERA_PARTS_SHOWN = ('body', 'buttons', 'lens')
CAMERA_PARTS_HIDDEN = ('belt', 'lens_hood', 'lid')         # strap, hood, front cap


def import_camera(path):
    """the third-party a7C model (3ds Max FBX). It is already in the cage's coordinates, in
    metres: the cage was fitted to this very mesh (lens axis at x 17.7, height 38.7)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obs = [o for o in bpy.data.objects if o not in before]
    coll = collection('Sony a7C (camera_sony_a7c.FBX)')
    for o in obs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    body = next(o for o in obs if o.name.startswith('body'))
    xs = [(body.matrix_world @ v.co).x for v in body.data.vertices]
    k = 1000.0 if max(xs) - min(xs) < 1.0 else 1.0       # metres -> mm unless the importer did it
    for o in obs:
        if o.parent is None:
            o.scale = [v * k for v in o.scale]
            o.location = o.location * k
        if o.type == 'MESH' and (o.name.startswith(CAMERA_PARTS_HIDDEN)
                                 or not o.name.startswith(CAMERA_PARTS_SHOWN)):
            o.hide_set(True)
            o.hide_render = True
    bpy.context.view_layer.update()
    lens = next(o for o in obs if o.name.split('.')[0] == 'lens')
    # the FBX's Corona maps do not convert and the lens comes in white: the kit lens is black
    satin = material('lens black', (0.025, 0.025, 0.025), 0.0, 0.45)
    for slot in lens.material_slots:
        if slot.material is None or 'red' not in slot.material.name:
            slot.material = satin
    lv = np.array([lens.matrix_world @ v.co for v in lens.data.vertices])
    print(f'  camera: {len(obs)} objects, scale x{k:g}, lens axis x {(lv[:, 0].min() + lv[:, 0].max()) / 2:.2f} '
          f'height {(lv[:, 2].min() + lv[:, 2].max()) / 2:.2f} mm')
    return coll


# ----------------------------------------------------------------------------- export
def export_stl(frame, grip, path):
    """one body: frame united with the grip, written in cage coordinates (Y up)."""
    tmp = collection('export')
    one = frame.copy()
    one.data = frame.data.copy()
    one.name = 'a7c_cage_one_piece'
    tmp.objects.link(one)
    apply_boolean(one, 'UNION', grip, 'one piece')
    bpy.ops.object.select_all(action='DESELECT')
    one.select_set(True)
    bpy.context.view_layer.objects.active = one
    bpy.ops.wm.stl_export(filepath=str(path), export_selected_objects=True, apply_modifiers=True,
                          forward_axis='NEGATIVE_Z', up_axis='Y', global_scale=1.0)
    bm = bmesh.new()
    bm.from_mesh(one.data)
    vol = bm.calc_volume() / 1000
    manifold = all(e.is_manifold for e in bm.edges)
    bm.free()
    drop_collection(tmp)
    return vol, manifold


def main():
    sc = setup_scene()
    main_coll = collection('a7c cage')
    print('frame ...')
    frame = build_frame(main_coll)
    print('grip ...')
    grip = build_grip(main_coll)
    cam_coll = collection('a7c stand-in')
    cam_obs = build_camera(cam_coll)
    cam_coll.hide_render = True
    cam_coll.hide_viewport = False

    metal = material('anodised aluminium', (0.05, 0.05, 0.055), 0.8, 0.38)
    rubber = material('pebbled rubber', (0.02, 0.02, 0.02), 0.0, 0.7, bump_scale=0.6)
    body_m = material('camera body', (0.55, 0.56, 0.57), 0.3, 0.5)
    black = material('camera black', (0.03, 0.03, 0.03), 0.0, 0.6)
    for ob, m in ((frame, metal), (grip, rubber)):
        ob.data.materials.clear()          # booleans leave an empty slot behind
        ob.data.materials.append(m)
        for p in ob.data.polygons:
            p.material_index = 0
    for ob in cam_obs:
        ob.data.materials.append(black if ob.name in ('a7c_mount', 'a7c_evf', 'a7c_dial') else body_m)
    # flat shading for the frame, auto-smooth look comes from the modelled fillets
    for p in frame.data.polygons:
        p.use_smooth = False

    # report
    for ob in (frame, grip):
        xs = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
        lo, hi = xs.min(0), xs.max(0)
        print(f'  {ob.name}: {len(ob.data.polygons)} faces, size x {hi[0]-lo[0]:.1f} '
              f'depth {hi[1]-lo[1]:.1f} height {hi[2]-lo[2]:.1f} mm')

    allv = np.array([ob.matrix_world @ v.co for ob in (frame, grip) for v in ob.data.vertices])
    lo, hi = allv.min(0), allv.max(0)
    print(f'  cage: {hi[0]-lo[0]:.1f} x {hi[2]-lo[2]:.1f} x {hi[1]-lo[1]:.1f} mm (W x H x D)')
    center = tuple((lo + hi) / 2)

    sc.frame_set(1)
    cams = views(center)
    add_light('key', 'SUN', (center[0] - 250, center[1] - 300, center[2] + 350), center, LIGHTS['key'], 300)
    add_light('fill', 'SUN', (center[0] + 350, center[1] - 150, center[2] + 100), center, LIGHTS['fill'], 300)
    add_light('rim', 'SUN', (center[0] + 100, center[1] + 400, center[2] + 300), center, LIGHTS['rim'], 250)
    sc.camera = cams['hero']

    vol, manifold = export_stl(frame, grip, HERE / 'a7c_cage_blender.stl')
    print(f'  STL: one piece, {vol:.1f} cm3, manifold {manifold}')
    setup_render(sc)
    if '--render' in ARGS:
        render_shots(sc, cams, [(v, '') for v in ('hero', 'hero_right', 'front', 'top', 'bottom', 'left', 'right')],
                     HERE / 'renders')
    bpy.context.preferences.filepaths.save_version = 0      # no .blend1 backup
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'a7c_cage_blender.blend'), compress=True)
    print('saved', HERE / 'a7c_cage_blender.blend')

    # the real camera model, when it is on this machine: a second file, not in the repository
    fbx = Path(ARGS[ARGS.index('--camera') + 1]) if '--camera' in ARGS else CAMERA_FBX
    if fbx.exists():
        cam_coll.hide_viewport = True
        real = import_camera(fbx)
        if '--export-camera-body' in ARGS:      # input for camera_grip_sections.py
            path = ARGS[ARGS.index('--export-camera-body') + 1]
            bpy.ops.object.select_all(action='DESELECT')
            for o in real.objects:
                o.select_set(o.name.split('.')[0] in ('body', 'buttons'))
            bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True,
                                  forward_axis='NEGATIVE_Z', up_axis='Y', global_scale=1.0)
            print('camera body written to', path)
        if '--render' in ARGS:
            render_shots(sc, cams, [('hero', '_camera'), ('hero_right', '_camera'), ('front', '_camera')],
                         HERE / 'renders', show=real)
        real.hide_render = False
        sc.camera = cams['hero']
        out = HERE / 'a7c_cage_with_camera.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
        print('saved', out)
    else:
        print('camera model not found:', fbx)


main()
