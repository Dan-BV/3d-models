"""Ball socket v2 for the bed lamp mount: long thin fingers that a hand-tight nut can close.

The v1 socket (threads_fusion.py: Ø33 thread, fingers rooted at the frame corner around a
spherical cavity) had fingers 4.7-7.9 mm thick and ~11 mm long: ~600-900 N/mm each, so a
2 N*m nut moved them only ~0.07 mm. v2:

  * thread Ø30 instead of Ø33 (same printable profile: pitch 3, 1.2 deep, 45° flanks,
    0.3 flat crest, nut moved out 0.3 on the radius);
  * the socket is 6 mm longer: the ball centre is 14 mm from the frame corner instead of 8,
    the finger slots run down to the corner face, so the fingers are 19.5 mm long;
  * a relief bore Ø21 behind the ball, so the finger roots are 3.3 mm thick;
  * no grip ribs: a smooth cavity Ø22.0, the ball's own size, so the soft fingers lie on the
    ball over their whole band (s 8.2..16, down to Ø18.6 below the equator) instead of
    touching it with the lip's edge;
    the snap lip Ø21.6 as before;
  * a seat on the floor: a rigid post Ø17 with a spherical cup R11 the ball rests on; the
    fingers press the ball above its equator, so the nut also pushes it into the cup;
  * a wing nut: Ø43 x 13.5 with two ears, 74 mm across, edges rounded R1.5, for more torque
    by hand than the fluted round nut gave.

Works on the printable STLs (mesh booleans with manifold3d): cuts the old socket off the v1
2_clamp_frame.stl at the corner face and adds the new one, builds the nut, and cuts
test_socket.stl out of the new frame. The v1 frame STL is read from git (commit V1_COMMIT), so
the build always starts from the same part.

    uv venv && uv pip install numpy trimesh manifold3d shapely scipy
    python socket_v2.py            # writes stl/2_clamp_frame.stl, 3_socket_nut.stl, test_socket.stl
"""
import math
import pathlib
import subprocess
import tempfile
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, Mesh

STL = pathlib.Path(__file__).resolve().parent / 'stl'
V1_COMMIT = '8ba5d9f'       # the last commit with the v1 socket's STLs

# socket axis in the frame STL's coordinates (frame flat, z up): along +Y
AX_X, AX_Z = 7.071, 20.0
Y0 = 34.592                 # the frame corner face, s = 0 (ball centre was at s 8 in v1)

P, H, CREST, FIT = 3.0, 1.2, 0.3, 0.3          # thread
D = 30.0                    # socket thread major diameter (v1: 33)
SR = D / 2 - H              # 13.8: thread root = finger outer surface
SC = 14.0                   # ball centre along the axis (v1: 8)
BALL_R = 11.0
CAV_R, LIP_R = 11.0, 10.8   # cavity Ø22 (no gap: the fingers are soft), snap lip Ø21.6
BORE_R = 10.5               # relief bore behind the ball
FINGER_R0 = 9.3             # the fingers lie on the ball down to where it is this wide (s ~8.1),
                            # then step out to the relief bore at 45°, keeping the roots thin
SEAT_R = 8.5                # the post under the ball; its cup is the ball's sphere
SLOT_R0 = SEAT_R + 0.5      # the finger slots start this far out, clear of the post
S_THR0, S_THR1 = 4.0, 14.0  # thread crest from .. to (fading over FADE at both ends)
S_CONE, S_TIP = 16.8, 19.5  # squeeze cone 20° to the axis from .. to the fingers' tips
CONE = math.tan(math.radians(20))
TIP_IN = 11.6               # entry chamfer at the tips: from the lip at s 18 out to r 11.6
# The nut's bottom face is at s NUT_S0 when its cone first touches the fingers'. From there it
# may go NUT_TRAVEL further down (0.47 mm of squeeze at the tips: the ball sits in the fingers
# with no gap, so the nut stops within a few tenths), and its groove reaches far enough up that
# the thread's end never meets its plain bore on the way: in v1 the two threads ended level, so
# the nut jammed ~0.3 mm past contact whatever the fingers did.
# The nut reaches 3 mm below the thread's top and its countersink is short, so ~1.8 turns of
# flank carry the load where the nut works (a 10.5 mm nut with a 35° countersink had ~0.25).
NUT_S0, NUT_LEN, NUT_TRAVEL = 6.0, 13.5, 1.3
CS_ANGLE = 60.0             # the nut's entry countersink, to the axis: 0.9 mm deep
NUT_R = 21.5                # the nut's round body, Ø43
EAR_C, EAR_R = 29.0, 8.0    # its two ears: tips rounded R8 at 29 mm from the axis (74 across)
EDGE_R = 1.5                # all outer edges of the nut rounded
SEG = 180                   # segments round a circle


def to_manifold(tm):
    return Manifold(Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                         tri_verts=np.asarray(tm.faces, np.uint32)))


def to_trimesh(mf):
    m = mf.to_mesh()
    # process=False: merging near vertices would pinch the 2 mm slots into non-manifold edges
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def revolve(pts):
    """Solid of revolution about the local z axis from a closed (r, z) outline."""
    pts = np.asarray(pts, float)
    x, y = pts[:, 0], pts[:, 1]
    if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() < 0:
        pts = pts[::-1]
    # turned half a segment: the thread's vertices sit on even degrees, these then on odd ones
    return Manifold.revolve(CrossSection([pts]), SEG).rotate([0, 0, 180 / SEG])


def arc(c, r, a0, a1, n=24):
    return [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


FADE = 1.5                  # a thread's ends fade out over this much of the axis (half a turn)


def helix_ridge(r_in, z0, z1, fade_start=True, fade_end=True):
    """Right-hand thread ridge swept along a helix: trapezoid with 45° flanks, foot at r_in
    (sunk 0.05), crest H out and CREST wide; its crest's middle runs z0..z1 along
    z = P*theta/2pi + k*P. A fading end sinks the crest into the foot over FADE, flanks kept at
    45° (no boolean with a run-out cone: that leaves slivers the STL cannot hold). The angular
    step is 360/167, so its vertices never line up with the revolved parts' (SEG) meridians."""
    lo, hw = r_in - 0.05, CREST / 2 + H + 0.05
    ts = np.arange(2 * math.pi * z0 / P, 2 * math.pi * z1 / P, 2 * math.pi / 167)
    ts = np.append(ts, 2 * math.pi * z1 / P)
    V = []
    for t in ts:
        c, s, zc = math.cos(t), math.sin(t), P * t / (2 * math.pi)
        f = 1.0
        if fade_start:
            f = min(f, (zc - z0) / FADE)
        if fade_end:
            f = min(f, (z1 - zc) / FADE)
        f = min(1.0, max(f, 0.04))
        prof = [(lo, -hw), (r_in + H * f, -(CREST / 2 + H * (1 - f))),
                (r_in + H * f, CREST / 2 + H * (1 - f)), (lo, hw)]
        V += [(r * c, r * s, zc + dz) for r, dz in prof]
    V = np.array(V)
    n, F = len(ts), []
    for i in range(n - 1):
        a, b = 4 * i, 4 * (i + 1)
        for j in range(4):
            k = (j + 1) % 4
            F += [(a + j, b + j, b + k), (a + j, b + k, a + k)]
    F += [(0, 2, 1), (0, 3, 2)]
    e = 4 * (n - 1)
    F += [(e, e + 1, e + 2), (e, e + 2, e + 3)]
    tm = trimesh.Trimesh(V, F, process=True)
    trimesh.repair.fix_winding(tm)
    if tm.volume < 0:
        tm.invert()
    assert tm.is_watertight and tm.is_winding_consistent
    return to_manifold(tm)


def socket_local():
    """The new socket in its own coordinates: axis +z, z = s from the frame corner face."""
    sph_top = SC + math.sqrt(CAV_R ** 2 - LIP_R ** 2)       # where the cavity narrows to the lip
    sph_bot = SC - math.sqrt(CAV_R ** 2 - FINGER_R0 ** 2)   # lowest point the fingers touch
    a_top = math.atan2(sph_top - SC, LIP_R)
    a_bot = math.atan2(sph_bot - SC, FINGER_R0)
    ring = [(BORE_R - 1, -0.5), (SR, -0.5), (SR, S_CONE), (SR - (S_TIP - S_CONE) * CONE, S_TIP),
            (TIP_IN, S_TIP), (LIP_R, 18.0), (LIP_R, sph_top)]
    ring += arc((0, SC), CAV_R, a_top, a_bot, 50)[1:-1]
    ring += [(FINGER_R0, sph_bot), (BORE_R, sph_bot - (BORE_R - FINGER_R0)), (BORE_R, 1.0)]
    ring += arc((BORE_R - 1, 1.0), 1.0, 0, -math.pi / 2, 10)[1:]
    body = revolve(ring)
    body += Manifold.cylinder(3.5, BORE_R - 0.9, BORE_R - 0.9, SEG).translate([0, 0, -3.5])  # fills v1's cavity floor
    body += helix_ridge(SR, S_THR0, S_THR1)
    # the seat: a post on the floor, its top the ball's own sphere, rim chamfered 0.4 x 45°
    rim_r = SEAT_R - 0.4
    rim_s = SC - math.sqrt(BALL_R ** 2 - rim_r ** 2)
    post = [(0, -0.5), (SEAT_R, -0.5), (SEAT_R, rim_s - 0.4)]
    post += arc((0, SC), BALL_R, math.atan2(rim_s - SC, rim_r), -math.pi / 2, 30)
    body += revolve(post)
    slots = None
    for k in range(8):                                       # 8 fingers: slots 2 wide every 45°
        ln = 16.5 - SLOT_R0                                  # from SLOT_R0 out, so the post stays whole
        sl = Manifold.cube([ln, 2, 25]).translate([SLOT_R0, -1, 1.05])
        # turned half a segment so no vertex of the round bottom lies on the box's edges
        sl += Manifold.cylinder(ln, 1, 1, 48).rotate([0, 0, 3.75]).rotate([0, 90, 0]).translate([SLOT_R0, 0, 1.05])
        sl = sl.rotate([0, 0, 45 * k])
        slots = sl if slots is None else slots + sl
    return body - slots


def nut_body():
    """The wing nut's outside, in its coordinates (axis +z, z 0..NUT_LEN, ears along x): the
    convex hull of the Ø43 body and the two ear tips, every edge rounded EDGE_R. It is convex,
    so the rounding is the hull of the outline's inset rings at the heights of a quarter circle."""
    from shapely.geometry import Point, MultiPoint
    from shapely.ops import unary_union
    outline = unary_union([Point(0, 0).buffer(NUT_R, 64), Point(EAR_C, 0).buffer(EAR_R, 32),
                           Point(-EAR_C, 0).buffer(EAR_R, 32)]).convex_hull
    pts = []
    for phi in np.linspace(0, math.pi / 2, 7):
        inset, dz = EDGE_R * (1 - math.cos(phi)), EDGE_R * (1 - math.sin(phi))
        ring = np.asarray(outline.buffer(-inset, 32).exterior.coords)[:-1] if inset > 1e-9 else \
            np.asarray(outline.exterior.coords)[:-1]
        for z in (dz, NUT_LEN - dz):
            pts += [(x, y, z) for x, y in ring]
    return Manifold.hull_points(np.array(pts))


def nut_internal():
    """What is cut out of the nut, in the nut's coordinates (z = s - NUT_S0)."""
    ni, no = SR + FIT, D / 2 + FIT
    zc = S_CONE - NUT_S0
    # entry countersink Ø31.4 at the face, CS_ANGLE to the axis (45° would lie along the flanks)
    cs = 1 / math.tan(math.radians(CS_ANGLE))
    bore = revolve([(0, -1), (no + 0.4 + 1 / cs, -1), (ni, (no + 0.4 - ni) * cs), (ni, zc), (SR, zc),
                    (SR - (NUT_LEN + 1 - zc) * CONE, NUT_LEN + 1), (0, NUT_LEN + 1)])
    # the groove runs out of the bottom face and fades out where the thread's end is with the nut
    # NUT_TRAVEL past contact; the same 45° flanks, so it clears the fading ridge everywhere
    assert NUT_S0 % P == 0, 'the groove is phased for a nut face on a whole pitch'
    z_end = S_THR1 - (NUT_S0 - NUT_TRAVEL)
    assert z_end + CREST / 2 + H + 0.05 < zc, 'the groove would run into the nut cone'
    groove = helix_ridge(ni, -2 * P, z_end, fade_start=False)
    return bore + groove


def place_on_frame(m, s_shift=0.0):
    """Local (x, y, s) -> frame STL coordinates: x -> X, s -> +Y, y -> -Z."""
    return m.rotate([-90, 0, 0]).translate([AX_X, Y0 + s_shift, AX_Z])


def v1_stls():
    """The v1 frame STL, from git, in a temporary folder."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='socket_v1_'))
    for name in ('2_clamp_frame',):
        data = subprocess.run(['git', '-C', str(STL), 'show', f'{V1_COMMIT}:./{name}.stl'],
                              check=True, capture_output=True).stdout
        (tmp / f'{name}.stl').write_bytes(data)
    return tmp


def main(src=None, dst=STL):
    src, dst = pathlib.Path(src) if src else v1_stls(), pathlib.Path(dst)
    frame = trimesh.load(src / '2_clamp_frame.stl', process=True)
    # cut just below the corner face (on it the cut is degenerate once v2 is there); the new
    # fingers reach 0.5 mm into the frame, so the 0.01 mm taken off is filled again
    lower = trimesh.intersections.slice_mesh_plane(frame, [0, -1, 0], [0, Y0 - 0.01, 0], cap=True)
    assert lower.is_watertight, 'frame below the corner face is not closed'
    new_frame = to_manifold(lower) + place_on_frame(socket_local())

    nut = nut_body() - nut_internal()

    probe = new_frame ^ Manifold.cube([60, 30, 50]).translate([AX_X - 30, Y0 - 8, -5])
    probe = probe.translate([-AX_X, -(Y0 - 8 + (S_TIP + 8) / 2), 0])

    out = {'2_clamp_frame': new_frame, '3_socket_nut': nut, 'test_socket': probe}
    printed = {'2_clamp_frame': new_frame, '3_socket_nut': nut_print_pose(nut),
               'test_socket': probe_print_pose(probe)}
    meshes = {}
    for name, mf in printed.items():
        tm = to_trimesh(mf)
        assert tm.is_watertight, name
        tm.export(dst / f'{name}.stl')
        meshes[name] = tm
        print(f'{name}: {mf.volume():.0f} mm3, bbox {np.round(tm.bounds, 2).tolist()}')
    # the joint probe on one plate, as it prints (Bambu Studio / OrcaSlicer: open, Arrange, slice)
    stub = trimesh.load(STL / 'test_ball_stub.stl', process=True)
    plate = trimesh.Scene()
    for name, tm, xy in (('test_socket', meshes['test_socket'], (-45, -35)),
                         ('socket_nut', meshes['3_socket_nut'], (0, 40)),
                         ('test_ball_stub', stub, (40, -35))):
        tm = tm.copy()
        tm.apply_translation([xy[0] - tm.bounds[:, 0].mean(), xy[1] - tm.bounds[:, 1].mean(), -tm.bounds[0, 2]])
        plate.add_geometry(tm, node_name=name, geom_name=name)
    plate.export(dst / 'joint_probe_P2S.3mf')
    return out


def nut_print_pose(m):
    """The nut as it prints: turned over, its cone end on the bed (no overhang inside it: the
    cone and the countersink both widen upwards). The same move turns it back."""
    return m.rotate([180, 0, 0]).translate([0, 0, NUT_LEN])


def probe_print_pose(m):
    """test_socket as it prints: standing on its flat back cut, the socket's axis up. Its other
    sides are the frame corner's rounded edges, too little to stand on."""
    return m.rotate([90, 0, 0]).translate([0, 20, (S_TIP + 8) / 2])


def probe_model_pose(m):
    """The inverse of probe_print_pose: axis along +y, s = y + 5.75, as cut from the frame."""
    return m.translate([0, -20, -(S_TIP + 8) / 2]).rotate([-90, 0, 0])


if __name__ == '__main__':
    import sys
    main(*sys.argv[1:3])        # optional: a folder with v1 STLs, an output folder
