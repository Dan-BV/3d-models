"""Goofy tree: builds the body and assembles it with the bauble's eyes and cap.

Run: blender --python build_tree.py. Units: 1 = 1 mm.
Front is -Y, the model stands on z = 0.
"""
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# The bauble's parts as separate STLs, exported from ../bauble-goofy/3plate_3color_NO_AMS.3mf
HERE = os.path.dirname(globals().get("__file__") or bpy.data.filepath)
BAUBLE = os.environ.get("BAUBLE_STL") or os.path.join(HERE, "..", "bauble-goofy", "stl")
FLOOR = -27.67  # the bauble's floor level in the scene

# Variants: COL collection, PRE object name prefix, X place in the scene,
# EYE_K eye size (1 = the bauble's own eyes), EYES socket centre, socket axis
# (yaw, pitch up) and gaze (yaw, pitch), FACE body radius by height, MID_R middle tier,
# SINK how far the crown rises around the cap (the bauble has 2.2),
# BRIDGE depth of the hollow between the eyes, LIFT raises the hands (left, right in the front view),
# FLUFF wider, puffier branches (0 plain, 1 full), WRAP pulls the side branches up to the eyes,
# FRINGE lowers the top branches onto the forehead and between the eyes,
# SOFT gentler undersides of the branches, easier to print without supports,
# RIM rounded bead around the eyes, ARMS bauble-like arms and slipper feet (None: plain balls),
# HANDS shape of the hands: branch (three soft fingers), wave (fists), bauble, mitten, belly, hang.
VARIANTS = {
    "tree": dict(  # the bauble's eyes, set closer and deeper
        COL="Tree Goofy", PRE="tree", X=80, EYE_K=1.0, SINK=0, BRIDGE=0, LIFT=(0, 0), FLUFF=0, WRAP=0, FRINGE=0, SOFT=0, RIM=0, ARMS=None,
        EYES={"a": (Vector((-13.5, -12.7, 26.2)), (-33, 12), (-30, 11)),
              "b": (Vector((13.5, -12.7, 26.2)), (33, 12), (44, 3))},
        FACE=[(12, 28.4), (18, 28.2), (27, 27.6), (35, 25.2), (45, 19.5)], MID_R=27.6),
    "small_eyes": dict(  # smaller eyes of its own
        COL="Tree Goofy small eyes", PRE="alt", X=155, EYE_K=0.85, SINK=2.2, BRIDGE=1.5, LIFT=(4.5, 8.5), FLUFF=1, WRAP=1, FRINGE=0, SOFT=1, RIM=1, HANDS="branch",
        # fists of HANDS="wave": azimuth from the front, reach and height of the fist, steepness of the arm, shoulder radius
        # (the fist rests on its wrist, so it prints without supports)
        ARMS=[(-70, 31.5, 23, 36, 4.9), (70, 32.5, 24.5, 45, 5.4)],
        EYES={"a": (Vector((-11.55, -15.2, 27.4)), (-14, 13), (-14, 11)),
              "b": (Vector((11.55, -15.2, 27.4)), (14, 13), (28, 4))},
        FACE=[(12, 28.4), (18, 28), (27, 26.8), (35, 24.2), (45, 19.5)], MID_R=26.8),
    "v1": dict(  # first small version, eyes further apart
        COL="Tree Goofy v1", PRE="v1", X=80, EYE_K=1.0, SINK=0, BRIDGE=0, LIFT=(0, 0), FLUFF=0, WRAP=0, FRINGE=0, SOFT=0, RIM=0, ARMS=None,
        EYES={"a": (Vector((-14, -13.7, 27.0)), (-33, 15), (-40, 12)),
              "b": (Vector((14, -13.7, 27.0)), (33, 15), (50, 4))},
        FACE=[(12, 28.4), (18, 28), (27, 26.8), (35, 24.2), (45, 19.5)], MID_R=26.8),
}
# Copies of the small-eyed tree that differ only in the hands
for i, (hands, title) in enumerate((("wave", "Hands 1 fists"), ("bauble", "Hands 2 bauble"),
                                    ("mitten", "Hands 3 mittens"), ("belly", "Hands 4 belly"),
                                    ("hang", "Hands 5 hanging")), 1):
    VARIANTS[f"hands{i}"] = dict(VARIANTS["small_eyes"], COL=title, PRE=f"h{i}", X=155 + 85 * i, HANDS=hands)
for v in VARIANTS.values():
    v.setdefault("HANDS", "wave")
BUILD = ["small_eyes"]

DEPTH = 0.94        # front-to-back squash of the body
TOP_Z = 50.0        # flat seat of the cap
VOXEL = 0.35

# Eye joint, measured on the bauble
BALL_R = 13.0       # eye ball
SOCK_GAP = 0.25     # socket sphere is this much larger (R13.25)
THROAT_BITE = 0.12  # throat the eye snaps through is this much smaller (R12.88)
LIP_H = 4.9         # top of the lip above the socket centre
EYE_BALL_Z = -1.22  # ball centre in the eye part's own coordinates
PUPIL_Z = 10.02     # pupil centre in the same coordinates
# Where the cap sits on the bauble (from bauble_goofy.sc)
BAUBLE_CAP = Matrix(((-0.5091998892, -0.8059520868, 0.3019216895, 11.589),
                     (0.8586530446, -0.4518600646, 0.2419450994, 6.836),
                     (-0.0585698036, 0.3824443957, 0.9221203079, 31.86),
                     (0, 0, 0, 1)))

# The bauble leans right and back; the tree bends left and back. Feet stay flat.
LEAN = 17.0         # degrees at the top
LEAN_DIR = Vector((-0.93, 0.37, 0)).normalized()
LEAN_FROM, LEAN_TO = 3.0, 38.0


def smax(a, b, k):
    h = max(k - abs(a - b), 0) / k
    return max(a, b) + h * h * k / 4


def smooth(x, a, b):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def tier(z, th, top, bot, hem_z, scallop, phase, hem_h=4, hem_e=3.2, n=8):
    (zt, rt), (zb, rb) = top, bot
    hem_h, hem_e = hem_h * (1 + 0.15 * FLUFF), hem_e * (1 + 0.3 * FLUFF)
    s = (zt - z) / (zt - zb)
    if s < 0:
        r = rt + s * (zt - zb) * 3
    else:
        s = min(s, 1)
        r = rt + (rb - rt) * (0.7 * s + 0.3 * math.sin(s * math.pi / 2))
    u = abs(((th * n / (2 * math.pi) + phase) % 1) * 2 - 1)  # 0 mid-lobe, 1 cusp
    arc = lambda x: 1 - math.sqrt(1 - (0.93 * x) ** 2)
    d = z - (hem_z + scallop * arc(u) / arc(1))
    r -= (1.6 + FLUFF) * u ** (6 - 2 * FLUFF) * math.exp(-max(d, 0) / (3.5 + FLUFF))
    nose = lambda x: 1 - math.sqrt(1 - ((0.93 - 0.18 * SOFT) * x) ** 2)
    if d < 0:
        r -= hem_e - d * (1.05 - 0.2 * SOFT)
    elif d < hem_h:
        r -= hem_e * nose(1 - d / hem_h) / nose(1)
    return r




def face_r(z):
    for (z0, r0), (z1, r1) in zip(FACE, FACE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 0


def radius(z, th):
    r = 25.5 + 1.5 * min(z / 6, 1) - max(z - 6, 0)
    r = smax(r, tier(z, th, (15, 23 - 2 * FLUFF), (6, 30 + 3.4 * FLUFF), 3.0, 2.2, 0, 3, 2.6), 0.8)
    r = smax(r, tier(z, th, (29, 19 - 2 * FLUFF), (13, 28.8 + 3.2 * FLUFF), 9.6, 3.2, 0.5), 0.8)
    r = smax(r, tier(z, th, (43, 14), (27, MID_R + 3 * FLUFF + 1.9 * WRAP), 24.6, 3.4, 0), 0.8)
    w = 1 - smooth(abs(th), math.radians(66 - 22 * WRAP), math.radians(84 - 27 * WRAP))
    w *= smooth(z, 12, 18) * (1 - smooth(z, 38, 43))
    r += (face_r(z) - r) * w  # no middle hem across the face
    r -= BRIDGE * math.exp(-(th / 0.4) ** 2 - ((z - 28) / 10) ** 2)
    g = FRINGE * (1 - smooth(abs(th), math.radians(58), math.radians(88)))
    lock = 2.5 * FRINGE * math.exp(-(th / 0.25) ** 2)  # the middle one hangs between the eyes
    return smax(r, tier(z, th, (TOP_Z + SINK, 13.9 if SINK else 13.2),
                        (42.8 + 1.2 * RIM - 2.6 * g, 22.8 + 2.4 * FLUFF + 0.3 * g), 40.6 + 1.4 * RIM - 3.2 * g - lock, 3,
                        0.5 * FRINGE, 3.4, 2.8), 0.8)


def frame(z):
    """Rigid frame of the bent body at height z (maps the straight body onto it)."""
    side = Vector((0, 0, 1)).cross(LEAN_DIR)
    angle = lambda h: math.radians(LEAN) * smooth(h, LEAN_FROM, LEAN_TO)
    p, n = Vector((0, 0, 0)), 200
    for i in range(n):
        a = angle(z * (i + 0.5) / n)
        p += (LEAN_DIR * math.sin(a) + Vector((0, 0, math.cos(a)))) * (z / n)
    return Matrix.Translation(p) @ Matrix.Rotation(angle(z), 4, side) @ Matrix.Translation((0, 0, -z))


def eye_frames():
    """Socket and gaze matrices of each eye, carried along by the bend."""
    return {k: (frame(c.z) @ axis_matrix(c, ax), frame(c.z) @ axis_matrix(c, gaze))
            for k, (c, ax, gaze) in EYES.items()}


def obj(name, bm, col):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def ellipsoid(name, col, c, rad, rot=(0, 0, 0)):
    bm = bmesh.new()
    m = Matrix.Translation(c) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*rad, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1, matrix=m)
    return obj(name, bm, col)


def limb(name, col, a, ra, b, rb):
    """Two balls joined by a smooth cone."""
    n = (b - a).length
    t = math.acos((ra - rb) / n)  # where the cone touches the balls, from the axis
    k = 24
    prof = [(ra * math.sin(x), ra * math.cos(x)) for x in (math.pi - (math.pi - t) * i / k for i in range(k + 1))]
    prof += [(rb * math.sin(x), n + rb * math.cos(x)) for x in (t - t * i / k for i in range(k + 1))]
    prof[0], prof[-1] = (0, -ra), (0, n + rb)
    m = Matrix.Translation(a) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return revolve(name, col, prof, m, 72)


def make_hands(col):
    """Other ideas for the hands (HANDS); lower parts rest on the branches or rise steeply."""
    def at(az, r, z):
        az = math.radians(az)
        return frame(17) @ Vector((r * math.sin(az), -r * math.cos(az), z))

    def aim(az, rise):
        az, rise = math.radians(az), math.radians(rise)
        return Vector((math.sin(az) * math.cos(rise), -math.cos(az) * math.cos(rise), math.sin(rise)))

    parts = []
    if HANDS == "branch":  # a twig with three soft tips
        for az, r, z, n0, fan in ((-72, 23, 14, 14, (34, 67, 100)), (70, 23, 16, 13.5, (40, 73, 107))):
            root = at(az, r, z)
            palm = root + aim(az, 46) * n0
            parts.append(limb("arm", col, root, 5.2, palm, 3.7))
            for rise, n in zip(fan, (7.5, 9, 7)):
                parts.append(limb("tip", col, palm, 3.5, palm + aim(az, rise) * n, 2.0))
    elif HANDS == "bauble":  # short arms hanging down, big fists resting on the lower branches
        for az, z in ((-60, 14), (60, 10.3)):
            fist = at(az, 32.5, z)
            parts.append(limb("arm", col, at(az * 1.12, 25, z + 6.5), 4.2, fist, 3.6))
            parts.append(ellipsoid("fist", col, fist, (5.7, 5.7, 5.7)))
    elif HANDS == "mitten":
        for s, z, bend in ((-1, 14, 58), (1, 16, 70)):
            az = 70 * s
            root = at(az, 23, z)
            wrist = root + aim(az, 46) * 10.5
            d = aim(az, bend)
            side = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0))
            up = d.cross(side).normalized()
            m = Matrix((side, up, d)).transposed()
            if m.determinant() < 0:
                m = Matrix((-side, up, d)).transposed()
            m = Matrix.Translation(wrist) @ m.to_4x4()
            parts.append(limb("arm", col, root, 5, wrist, 3.6))
            cuff = [(0, -1.6), (3.6, -1.6), (4.6, -0.9), (4.9, 0), (4.9, 1), (4.3, 1.9), (0, 1.9)]
            parts.append(revolve("cuff", col, cuff, m, 72))
            palm = ellipsoid("palm", col, (0, 0, 7), (4.0, 5.0, 6.0))
            palm.data.transform(m)
            parts.append(palm)
            thumb = wrist + d * 4.2
            parts.append(limb("thumb", col, thumb, 2.4, thumb + aim(az, bend + 62) * 6.4, 1.9))
    elif HANDS == "belly":  # folded in front, lying on the branches
        for s in (-1, 1):
            a, b, c = at(66 * s, 27, 19 - (s > 0)), at(54 * s, 30.5, 14 - 1.5 * (s > 0)), at(37 * s, 30.8, 12.5 - 2 * (s > 0))
            parts += [limb("arm", col, a, 3.8, b, 3.7), limb("arm", col, b, 3.7, c, 3.4),
                      ellipsoid("palm", col, c, (5.0, 4.4, 4.4), (0, 0, s * 0.65))]
    elif HANDS == "hang":  # plain round-ended cylinders hanging from under the middle branches
        for s, low in ((-1, 11.5), (1, 8.5)):
            parts.append(limb("arm", col, at(68 * s, 28, 23), 4.2, at(66 * s, 32.5, low), 4.2))
    return parts


def revolve(name, col, profile, matrix, seg=192):
    """Closed solid from an (r, h) profile that starts and ends on the axis."""
    bm = bmesh.new()
    rings = []
    for r, h in profile:
        if r < 1e-6:
            rings.append([bm.verts.new(matrix @ Vector((0, 0, h)))])
        else:
            rings.append([bm.verts.new(matrix @ Vector((r * math.cos(a), r * math.sin(a), h)))
                          for a in (2 * math.pi * i / seg for i in range(seg))])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            bm.faces.new(list(dict.fromkeys(q)))
    return obj(name, bm, col)


def axis_matrix(c, yaw_pitch):
    yaw, pitch = map(math.radians, yaw_pitch)
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    return Matrix.Translation(c) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = me
    bpy.data.meshes.remove(old)


def boolean(o, others, op):
    for t in others:
        m = o.modifiers.new("b", 'BOOLEAN')
        m.operation, m.solver, m.object = op, 'EXACT', t
        apply_mods(o)
        bpy.data.objects.remove(t)


def material(name, color, rough=0.45):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color, m.roughness = color, rough
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    return m


def part(file, name, col, mat, matrix):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=os.path.join(BAUBLE, file))
    o = (set(bpy.data.objects) - before).pop()
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
    o.name = name
    o.matrix_world = matrix
    o.data.materials.append(mat)
    return o


def build(variant):
    globals().update(VARIANTS[variant])
    sock_r, throat_r = BALL_R * EYE_K + SOCK_GAP, (BALL_R - THROAT_BITE) * EYE_K
    old = bpy.data.collections.get(COL)
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(old)
    col = bpy.data.collections.new(COL)
    bpy.context.scene.collection.children.link(col)

    # Tiers and belly
    bm = bmesh.new()
    nz, na = 240, 480
    rows = []
    for i in range(nz + 1):
        z = (TOP_Z + SINK) * i / nz
        bend = frame(z)
        row = []
        for j in range(na):
            th = 2 * math.pi * j / na
            th = th - 2 * math.pi if th > math.pi else th
            r = radius(z, th)
            row.append(bm.verts.new(bend @ Vector((r * math.sin(th), -DEPTH * r * math.cos(th), z))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(na):
            k = (j + 1) % na
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    body = obj(PRE + "_body", bm, col)

    # Hands, feet, raised eye rims (outer shape follows the bauble's)
    add = []
    if ARMS:
        add += make_hands(col)
        for az, reach, z, rise, thick in ARMS if HANDS == "wave" else ():
            az = math.radians(az)
            out = Vector((math.sin(az), -math.cos(az), 0))
            fist = frame(17) @ (out * reach + Vector((0, 0, z)))
            rise = math.radians(rise)
            root = fist - (out * math.cos(rise) + Vector((0, 0, math.sin(rise)))) * 13
            n, R = (fist - root).length, 5.4
            # The fist sits a little above the arm's axis, so its lowest point still rests on the wrist
            lift = max(R * math.cos(rise) - 3.7, 0)
            arm = [(0, -3), (thick, -3), (thick - 0.2, 0), ((thick + 4) / 2 - 0.1, n * 0.3), (4.1, n * 0.55),
                   (4.0, n), (0, n)]
            up = Vector((0, 0, math.cos(rise))) - out * math.sin(rise)
            add.append(ellipsoid("fist", col, fist, (R, R, R), (0, 0, 0)))
            root, fist = root - up * lift, fist - up * lift
            m = Matrix.Translation(root) @ (fist - root).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            add.append(revolve("arm", col, arm, m, 96))
        for s in (-1, 1):  # slippers: widest at the floor, narrowing towards the body
            add.append(ellipsoid("toe", col, (s * 12.8, -25, 1.0), (8.2, 9.4, 7.3), (0, 0, s * 0.45)))
            add.append(ellipsoid("heel", col, (s * 9.5, -18, 1.0), (6.2, 9, 6.6), (0, 0, s * 0.45)))
    else:
        for s in (-1, 1):
            add.append(ellipsoid("hand", col, frame(17) @ Vector((s * (26.3 + 1.5 * FLUFF), -8.5 - FLUFF, 13.4 + LIFT[s > 0])), (5.5, 5.5, 5.8), (0, s * 0.15, 0)))
            add.append(ellipsoid("foot", col, (s * 10.5, -22.6 - 2.8 * FLUFF, 3.2), (7.2, 8.8, 4.9), (0, 0, s * 0.2)))
    lip = [(13.55 * EYE_K + 0.65 * math.cos(a), LIP_H * EYE_K - 0.65 + 0.65 * math.sin(a))
           for a in (math.radians(x) for x in range(90, -1, -15))]
    collar = [(0, LIP_H * EYE_K)] + lip + [(r * EYE_K, h * EYE_K) for r, h in ((14.4, 4.0), (15.6 - 0.5 * WRAP, 2.4), (17.4 - 1.6 * WRAP, -0.6),
        (19.4 - 3 * WRAP, -4.5), (20.5 - 4 * WRAP, -8), (18 - 4 * WRAP, -13), (0, -14))]
    eyes = eye_frames()
    bead, bead_r, bead_h = 1.1, throat_r - 0.1 + 1.1, 3.4  # round bead at the edge of each socket
    if RIM:
        collar = [(0, bead_h + bead)] + [(bead_r + bead * math.sin(a), bead_h + bead * math.cos(a))
                                         for a in (math.pi / 2 * i / 8 for i in range(9))]
        collar += [(bead_r + 1.2, 2.2), (bead_r + 2.2, -0.6), (bead_r + 2, -4.5), (bead_r, -11), (0, -12)]
    for sock_m, _ in eyes.values():
        add.append(revolve("rim", col, collar, sock_m))
    boolean(body, add, 'UNION')
    if RIM:  # open the sockets before the smoothing, so their edges come out rounded
        pre = [((sock_r - 0.4) * math.sin(a), -(sock_r - 0.4) * math.cos(a)) for a in
               (math.pi / 2 * i / 24 for i in range(25))]
        pre[0] = (0, -(sock_r - 0.4))
        pre += [(bead_r - bead, 2.4)] + [(bead_r - bead * math.cos(a), bead_h + bead * math.sin(a))
                                        for a in (math.pi * 0.72 * i / 16 for i in range(17))]
        pre += [(bead_r + 2.6, 6), (bead_r + 2.6, 6.8), (throat_r + 0.4, 6.8), (throat_r + 0.4, 18), (0, 18)]
        boolean(body, [revolve("opening", col, pre, sock_m) for sock_m, _ in eyes.values()], 'DIFFERENCE')

    # Fuse and soften the creases
    m = body.modifiers.new("r", 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', VOXEL
    m = body.modifiers.new("s", 'SMOOTH')
    m.factor, m.iterations = 0.5, 9
    apply_mods(body)
    if RIM:  # extra softening around the eyes only
        g = body.vertex_groups.new(name="rim")
        for sock_m, _ in eyes.values():
            inv = sock_m.inverted()
            for v in body.data.vertices:
                q = inv @ v.co
                d = math.hypot(q.x, q.y)
                if 2.6 < q.z < 8 and d < 20:
                    far = smooth(d, bead_r + 0.4, bead_r + 1.6) * (1 - smooth(d, 17, 20))
                    if far > 0:
                        g.add([v.index], far, 'REPLACE')
        m = body.modifiers.new("s", 'SMOOTH')
        m.factor, m.iterations, m.vertex_group = 0.5, 40, "rim"
        apply_mods(body)
        body.vertex_groups.clear()

    # Flat base and flat cap seat, cut after smoothing so they are exact
    cuts = []
    for z, f in ((-10, Matrix()), (TOP_Z + SINK - 0.15 + 10, frame(TOP_Z))):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1, matrix=f @ Matrix.Translation((0, 0, z)) @ Matrix.Diagonal((200, 200, 20.3, 1)))
        cuts.append(obj("cut", bm, col))
    seat, top = TOP_Z - 0.3, frame(TOP_Z)

    # Eye sockets: sphere, throat, then flared open above the lip
    a0 = math.asin(throat_r / sock_r)
    sock = [(sock_r * math.sin(a), -sock_r * math.cos(a)) for a in
            ((math.pi - a0) * i / 64 for i in range(65))]
    sock[0] = (0, -sock_r)
    sock += [(throat_r, 4.2 * EYE_K)] + [(r * EYE_K, h * EYE_K) for r, h in ((13.1, 4.65), (13.55, LIP_H))]
    sock += [(17 * EYE_K, 21 * EYE_K), (0, 21 * EYE_K)]
    if RIM:  # only the fit itself is cut now, the bead stays as smoothed
        sock = sock[:65] + [(throat_r, 7), (0, 7)]
    cuts += [revolve("socket", col, sock, sock_m) for sock_m, _ in eyes.values()]
    if FRINGE:  # bevel the branches above each eye at 45 degrees, so they need no supports
        for sock_m, _ in eyes.values():
            up = Vector((sock_m.col[2].x, sock_m.col[2].y, 0)).normalized()
            slide = (up + Vector((0, 0, 1.1))) * 22
            bm = bmesh.new()
            ring = [sock_m @ Vector((13.3 * EYE_K * math.cos(a), 13.3 * EYE_K * math.sin(a), LIP_H * EYE_K - 0.1))
                    for a in (2 * math.pi * i / 128 for i in range(128))]
            low, high = [bm.verts.new(p) for p in ring], [bm.verts.new(p + slide) for p in ring]
            bm.faces.new(low)
            bm.faces.new(high)
            for i in range(128):
                j = (i + 1) % 128
                bm.faces.new((low[i], low[j], high[j], high[i]))
            cuts.append(obj("bevel", bm, col))

    # Smile, laid on the face
    cu = bpy.data.curves.new("smile", 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', 0.75, 6, True
    sp = cu.splines.new('POLY')
    N = 32
    sp.points.add(N)
    for i in range(N + 1):
        t = 2 * i / N - 1
        x, z = 4.0 * t, 13.9 + 2.2 * t * t
        f = frame(z)
        d = f.to_3x3() @ Vector((0, 1, 0))
        hit = body.ray_cast(f @ Vector((x, -80, z)), d)
        sp.points[i].co = (*(hit[1] + d * 0.3), 1)
    for i in (0, N):  # rounded ends
        cuts.append(ellipsoid("smile_end", col, sp.points[i].co[:3], (0.749, 0.749, 0.749)))
    co = bpy.data.objects.new("smile", cu)
    col.objects.link(co)
    me = bpy.data.meshes.new_from_object(co.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(co)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    cuts.append(obj("smile_cut", bm, col))
    boolean(body, cuts, 'DIFFERENCE')

    # Snap ball for the cap: cut out of the bauble itself, so the caps interchange.
    # The cap's loop is turned to face front.
    turn = Matrix.Rotation(math.radians(-54), 4, 'Z')
    cap_m = top @ Matrix.Translation((0, 0, seat + 11.31)) @ turn @ Matrix.Translation((-0.5, 2.1, 0))
    white = material("Bauble white", (0.85, 0.85, 0.82, 1))
    knob = part("body.stl", "knob", col, white, BAUBLE_CAP.inverted())
    knob.data.transform(knob.matrix_world)  # now in the cap's coordinates
    knob.matrix_world = Matrix()
    if SINK:
        # Sunk cap: the air around the bauble's knob, down to its seat, cut from a solid crown
        air = [(0, -11.8), (12.9, -11.8), (12.9, 0), (0, 0)]
        hollow = revolve("hollow", col, air, Matrix.Translation((0.5, -2.1, 0)), 96)
        boolean(hollow, [knob], 'DIFFERENCE')
        hollow.data.transform(cap_m)
        plug = [(0, -14), (4.5, -14), (4.5, -3), (0, -3)]
        boolean(body, [revolve("plug", col, plug, cap_m @ Matrix.Translation((-0.4, -2.45, 0)), 96)], 'UNION')
        boolean(body, [hollow], 'DIFFERENCE')
    else:
        keep = [(0, -13.3), (5, -13.3), (5, 0), (0, 0)]
        boolean(knob, [revolve("keep", col, keep, Matrix.Translation((-0.4, -2.45, 0)), 96)], 'INTERSECT')
        knob.data.transform(cap_m)
        knob.data.materials.clear()
        boolean(body, [knob], 'UNION')

    # Drop the slivers the booleans leave, so the STL stays watertight when welded
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(4):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
        bmesh.ops.dissolve_degenerate(bm, dist=0.005, edges=bm.edges)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bmesh.ops.triangulate(bm, faces=bm.faces)
        # Loose flaps: a triangle hanging on an edge that already has its two faces
        flaps = {f for e in bm.edges if len(e.link_faces) > 2 for f in e.link_faces
                 if any(len(x.link_faces) == 1 for x in f.edges)}
        bmesh.ops.delete(bm, geom=list(flaps), context='FACES')
    # Keep the body only: crumbs and tiny bubbles where parts nearly touch are dropped
    todo, shells = set(bm.verts), []
    while todo:
        stack, shell = [todo.pop()], []
        while stack:
            v = stack.pop()
            shell.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.remove(w)
                    stack.append(w)
        shells.append(shell)
    shells.sort(key=len)
    for shell in shells[:-1]:
        size = max(max(v.co[i] for v in shell) - min(v.co[i] for v in shell) for i in range(3))
        print(f"  dropped shell: {len(shell)} vertices, {size:.2f} mm")
        assert size < 2, "a part of the model is not attached"
        bmesh.ops.delete(bm, geom=shell, context='VERTS')
    bm.to_mesh(body.data)
    bm.free()

    green = material("Tree green", (0.035, 0.36, 0.02, 1))
    black = material("Bauble black", (0.01, 0.01, 0.01, 1), 0.35)
    body.data.materials.clear()
    body.data.materials.append(green)
    for p in body.data.polygons:
        p.use_smooth = False
        p.material_index = 0

    parts = [body, part("body_part2.stl", PRE + "_cap", col, white, cap_m)]
    for e, (_, gaze_m) in eyes.items():
        m = gaze_m @ Matrix.Scale(EYE_K, 4) @ Matrix.Translation((0, 0, -EYE_BALL_Z))
        parts.append(part(f"eye_{e}.stl", f"{PRE}_eye_{e}", col, white, m))
        parts.append(part(f"pupil_{e}.stl", f"{PRE}_pupil_{e}", col, black,
                          m @ Matrix.Translation((0, 0, PUPIL_Z))))
    for o in parts:
        o.matrix_world = Matrix.Translation((X, 0, FLOOR)) @ o.matrix_world
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.update()
    bm = bmesh.new()
    bm.from_mesh(body.data)
    print(variant, [round(x, 1) for x in body.dimensions], "faces", len(bm.faces),
          "nonmanifold", sum(not e.is_manifold for e in bm.edges), "volume cm3", round(bm.calc_volume() / 1000, 1))
    bm.free()


for name in BUILD:
    build(name)
