"""Oral-B holder for four brushes, built from the original three-brush holder.

The original model (`oralb3_original.stl`: base with the charger seats, back wall with
the clips, wall-mount rails, all its roundings) is cut into slot cells and put back
together at a tighter pitch, with a fourth slot and without the pins between the slots.
A slope, one piece with the body, fills the space over the base from the clip gussets
down to the front edge. In it, over every seat, a pocket clears the top of the charger
and a bore follows the handle with a small clearance from the pocket roof up, so the
brush lands on the peg.

Output, in millimetres, Z up, as it stands on the table (z = 0): oralb4_body.stl.
"""
import numpy as np
import trimesh
import manifold3d as mf

import proxies

mf.set_circular_segments(128)

SRC_FILE = "oralb3_original.stl"   # 200 × 81.5 × 100.3, slots at x = −70, 0, 70
OLD_PITCH, PITCH = 70.0, 60.0
HALF = PITCH / 2                   # the original cells are identical at ±30 from a slot
CENTERS = [-1.5 * PITCH, -0.5 * PITCH, 0.5 * PITCH, 1.5 * PITCH]
OVERLAP = 0.2                      # cells overlap a little so the union is clean

SEAT_TOP = 24.0
WALL_FACE_Y = -30.0                # front face of the back wall
FRONT_Y = 36.5

# slope: from the corner of the clip gusset down to the front top edge of the base
P1 = (-13.4, 54.0)
P2 = (FRONT_Y, SEAT_TOP + 3.0)
SLOPE_Z0 = 15.0                    # the slope block starts where the base sides are still vertical
END_X, END_BACK_Y = 108.0, -38.0   # at the ends it runs back through the wall's corner rounding
SPHERE_SEGMENTS = 96               # facets of the edge rounding (24 gave visible flats)
EDGE_R = 5.0                       # rounding of the slope's side and front edges, as the wall's vertical edges

# clip pillars under the cups
PILLAR_HALF_W = 10.0               # the pillar is 20 mm wide
PILLAR_FRONT_Y = -13.4
CUP_Z0 = 70.0                      # the cup of the clip flares out from here up
PILLAR_STYLE = "arc"               # "arc", "chamfer", "cove" or None (as the original)
CUP_FLAT_Y, CUP_BOTTOM_Z = 10.8, 85.3  # the arc levels out at the front end of the cup
CUP_TOP_Z = 100.3
CUP_R_IN, CUP_R_OUT = 14.6, 16.75   # the original cup: Ø29.2 inside, Ø33.5 outside
CUP_OPEN_DEG = (42.0, 138.0)       # the cup's front opening, 90° = straight ahead
SILHOUETTE_PASSES = 2             # corrections of the clip underside, ~30 s each
PLAN_FILLET_R = 3.0                # inside corner between the pillar and the cup, in plan
CUP_HALF_W = 17.5                  # the cup is Ø33.8 outside
ARC_FILLET_R = 4.0                 # rounding of the bracket edges under the cups (0: sharp)
FILLET_SEGMENTS = 64

# over each seat
POCKET_TOP = proxies.CHARGER_TOP + 1.5
POCKET_GROW = 0.25                 # pocket a little wider than the seat hole
CLEAR = 0.75                       # radial clearance around the handle in the bore

src = trimesh.load(SRC_FILE)
SRC = mf.Manifold(mf.Mesh(vert_properties=np.asarray(src.vertices, np.float32),
                          tri_verts=np.asarray(src.faces, np.uint32)))


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def tiled(m):
    return mf.Manifold.batch_boolean([m.translate([cx, 0, 0]) for cx in CENTERS], mf.OpType.Add)


def cell(old_center, x0, x1):
    """Original geometry between old_center+x0 and old_center+x1, moved to x = 0."""
    c = SRC ^ box(old_center + x0, old_center + x1, -100, 100, -1, 200)
    return c.translate([-old_center, 0, 0])


def cells():
    o = OVERLAP
    left = cell(-OLD_PITCH, -HALF - 1, HALF + o)     # rounded left end
    mid = cell(0.0, -HALF - o, HALF + o)
    right = cell(OLD_PITCH, -HALF - o, HALF + 1)     # rounded right end
    return mf.Manifold.batch_boolean([
        left.translate([CENTERS[0], 0, 0]),
        mid.translate([CENTERS[1], 0, 0]),
        mid.translate([CENTERS[2], 0, 0]),
        right.translate([CENTERS[3], 0, 0]),
    ], mf.OpType.Add)


K = (P2[1] - P1[1]) / (P2[0] - P1[0])     # dz/dy of the slope
_N = np.array([0.0, -K, 1.0]) / np.sqrt(K * K + 1)   # upward normal of the slope


def above(m, dz=0.0):
    c = (P1[1] - K * P1[0] - dz) * _N[2]
    return m.trim_by_plane(_N.tolist(), c)


def below(m, dz=0.0):
    c = (P1[1] - K * P1[0] - dz) * _N[2]
    return m.trim_by_plane((-_N).tolist(), -c)


def rounded_convex(solid, r):
    pts = solid.to_mesh().vert_properties[:, :3]
    # fine sphere: its facets become the facets of the rounded edges
    sph = mf.Manifold.sphere(r, SPHERE_SEGMENTS).to_mesh().vert_properties[:, :3]
    return mf.Manifold.hull_points((pts[:, None, :] + sph[None, :, :]).reshape(-1, 3))


def base_outline(b, back_y):
    """Plan outline of the base below its top fillet, in front of back_y."""
    pts = np.vstack([np.asarray(p) for p in b.slice(18.0).to_polygons()])
    hull = mf.CrossSection.hull_points(pts)
    cut = mf.CrossSection.square([600, 200]).translate([-300, back_y])
    return (hull ^ cut).simplify(0.02)


def slope_block(b):
    """Solid under the slope, edges rounded, its sides in one plane with the body.

    It starts below the base's top fillet, where the base sides are still vertical, so
    the base and the slope meet in a flat face with no groove. At the two ends it runs
    back through the rounded front corner of the wall end, so below the slope the end of
    the holder is one flat face from the front to the back; in between it stops just
    inside the wall face and leaves the back of the wall (the mounting recesses) as is.
    """
    # rounded past the back and cut flat afterwards: a rounded back edge at the ends
    # would show as a groove in the end face
    outline = base_outline(b, END_BACK_Y - 3 * EDGE_R)
    core = outline.offset(-EDGE_R, mf.JoinType.Round).extrude(300).translate([0, 0, SLOPE_Z0 - 50])
    core = below(core, EDGE_R / _N[2])
    env = rounded_convex(core, EDGE_R) ^ box(-500, 500, END_BACK_Y, 500, SLOPE_Z0, 500)
    keep = (box(-500, 500, WALL_FACE_Y - 2.0, 500, -100, 500)
            + box(-500, -END_X, END_BACK_Y, 500, -100, 500)
            + box(END_X, 500, END_BACK_Y, 500, -100, 500))
    return env ^ keep


def seat_hole():
    """The seat hole at its top: the outline the charger comes through."""
    hole = proxies.hole_outline(SEAT_TOP - 0.5).offset(proxies.CLEAR + POCKET_GROW, mf.JoinType.Round)
    return hole.simplify(0.01)


def bore_profile():
    """(z, diameter) of the bore: handle width + clearance, from the pocket upwards."""
    zs = [POCKET_TOP] + [proxies.CHARGER_TOP + h for h, _, _ in proxies.HANDLE_SECTIONS
                         if proxies.CHARGER_TOP + h > POCKET_TOP]
    return [(z, max(proxies.width_at(z - proxies.CHARGER_TOP)) + 2 * CLEAR) for z in zs]


def seat_cut():
    """Pocket over the charger top, and the bore from its roof up through the slope.

    The bore starts right at the pocket roof so the brush foot is guided all round,
    also at the front where the slope is low. The roof is a flat ring; it is reached
    from below through the open seat, so the slicer can bridge it or support it from
    the plate. The pocket is 1.5 mm taller than the charger top to allow for some sag.
    """
    hole = seat_hole()
    pocket = hole.extrude(POCKET_TOP - SEAT_TOP + 0.8).translate([0, 0, SEAT_TOP - 0.8])
    prof = bore_profile()
    bore = [mf.Manifold.batch_hull([
        mf.Manifold.cylinder(0.01, da / 2).translate([0, 0, za - (0.3 if i == 0 else 0)]),
        mf.Manifold.cylinder(0.01, db / 2).translate([0, 0, zb])])
        for i, ((za, da), (zb, db)) in enumerate(zip(prof, prof[1:]))]
    return mf.Manifold.batch_boolean([pocket] + bore, mf.OpType.Add)


def pillar_cut(style):
    """What to take off the clip pillars between the slope and the cup of the clip.

    Each pillar is a 20 mm wide block from the wall face (y −30) to y −13.4 that runs
    down from the cup (its flare starts at z 70) into the slope.
      "chamfer": cut under the cup at 45°, rising from the wall to the front: a corbel
      "cove":    cut under the cup with a concave radius from the wall to the front
      "arc":     one smooth curve from the flat bottom of the cup down to the corner of
                 the wall and the slope (quarter ellipse), replacing the cup's flare too
      None:      keep the pillars as in the original
    """
    if style is None:
        return None
    x0, x1 = -PILLAR_HALF_W - 0.2, PILLAR_HALF_W + 0.2
    y0, y1 = WALL_FACE_Y + 0.02, PILLAR_FRONT_Y + 1.0
    zb = CUP_Z0
    region = box(x0, x1, y0, y1, 30, zb)
    if style == "chamfer":
        # keep z >= zb − (y1' − y): a 45° plane through the front bottom of the cup
        yf = PILLAR_FRONT_Y
        n = np.array([0.0, 1.0, 1.0]) / np.sqrt(2)          # removed side: below the plane
        c = (yf + zb) / np.sqrt(2)
        cut = region.trim_by_plane((-n).tolist(), -c)
    elif style == "arc":
        # side profile: a quarter ellipse from the flat bottom of the cup (y 0, z 85.3),
        # level there, down to the corner of the wall and the slope, vertical there
        yw, zw = WALL_FACE_Y, P1[1] + K * (WALL_FACE_Y - P1[0])
        a, b = CUP_FLAT_Y - yw, CUP_BOTTOM_Z - zw
        t = np.linspace(np.pi, np.pi / 2, 120)
        arc = [(CUP_FLAT_Y + a * np.cos(u), zw + b * np.sin(u)) for u in t]
        prof = [(yw + 0.02, 30.0)] + [(max(y, yw + 0.02), z) for y, z in arc] + [(CUP_FLAT_Y + 0.5, CUP_BOTTOM_Z - 0.02), (CUP_FLAT_Y + 0.5, 30.0)]
        cs = mf.CrossSection([prof[::-1]])          # counter-clockwise
        m = cs.extrude(2 * CUP_HALF_W).translate([0, 0, -CUP_HALF_W])
        # (u, v, w) of the extrusion -> (x, y, z) = (w, u, v)
        cut = m.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    elif style == "cove":
        r = PILLAR_FRONT_Y - WALL_FACE_Y                     # full depth of the pillar
        cyl = mf.Manifold.cylinder(x1 - x0 + 2, r, r, 256).rotate([0, 90, 0]).translate(
            [x0 - 1, PILLAR_FRONT_Y, zb - r])
        cut = region ^ (cyl + box(x0, x1, y0, y1, 0, zb - r))
    else:
        raise ValueError(style)
    return above(tiled(cut), -0.02)


def arc_points(n=160):
    """The "arc" profile in (y, z): from the wall-slope corner up to the cup bottom."""
    yw, zw = WALL_FACE_Y, P1[1] + K * (WALL_FACE_Y - P1[0])
    a, b = CUP_FLAT_Y - yw, CUP_BOTTOM_Z - zw
    u = np.linspace(np.pi, np.pi / 2, n)
    pts = np.c_[CUP_FLAT_Y + a * np.cos(u), zw + b * np.sin(u)]
    nrm = np.c_[np.cos(u) / a, np.sin(u) / b]               # outward: into the pillar
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    return pts, nrm


def side_silhouette(piece, ys):
    """Lowest z of the piece at each y (what you see looking at it from the side)."""
    t = mesh_of(piece)
    out = []
    for y in ys:
        s = t.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        out.append(s.vertices[:, 2].min() if s is not None else np.nan)
    return np.array(out)


def clip_piece(r):
    """The clip, with its underside corrected so that seen from the side it is the arc.

    Where the bore takes the middle out, only the thin ring is left and the rounding
    lifts its bottom a little (up to ~1 mm); seen from the side that showed as a hump
    where the bore begins. Each pass measures that lift along y and lowers the profile by it,
    so the side silhouette follows the arc everywhere.
    """
    ys = np.arange(WALL_FACE_Y + 1.0, CUP_FLAT_Y + 0.01, 0.5)
    pts, _ = arc_points(400)
    want = np.where(ys <= CUP_FLAT_Y, np.interp(ys, pts[:, 0], pts[:, 1]), CUP_BOTTOM_Z)
    lift = np.zeros_like(ys)
    piece = clip_piece_raw(r)
    for _ in range(SILHOUETTE_PASSES):
        err = np.nan_to_num(side_silhouette(piece, ys) - want)
        err[np.abs(err) < 0.02] = 0.0
        lift = np.clip(lift + err, 0, None)
        piece = clip_piece_raw(r, (ys, lift))
    return piece


def clip_piece_raw(r, lift=None):
    """A clip rebuilt as one smooth piece: the cup and the bracket under it.

    Plan (XY): the cup's outer circle joined to the 20 mm pillar, the inside corner
    between them rounded. Side (YZ): the arc from the wall-slope corner, level at the
    front end of the cup. That solid is rounded by r on every convex edge as a true
    offset (shrunk by r, grown back with a ball of radius r), so the bracket sweeps
    into the cup without a step and the cup's bottom edge is rounded with it. Then the
    brush bore and the front opening of the cup are cut out, exactly as the original's
    (inner Ø29.2, open from 42° to 138°), and the ends of the C get a round nose.
    For the build the solid reaches behind the wall face; it is cut back to just behind
    it so the recesses in the back of the wall stay.
    """
    pts, _ = arc_points(240)
    if lift is not None:
        ly, lz = lift
        pts = pts.copy()
        pts[:, 1] -= np.interp(pts[:, 0], ly, lz, left=0.0, right=lz[-1])
    prof = [(-45.0, 45.0), (WALL_FACE_Y, 45.0)] + [tuple(p) for p in pts]         + [(CUP_FLAT_Y + 10.0, pts[-1][1]), (CUP_FLAT_Y + 10.0, 115.0), (-45.0, 115.0)]
    side = mf.CrossSection([prof])
    if side.area() <= 0:
        side = mf.CrossSection([prof[::-1]])
    rect = mf.CrossSection.square([2 * PILLAR_HALF_W, 45]).translate([-PILLAR_HALF_W, -45])
    plan = (rect + mf.CrossSection.circle(CUP_R_OUT, 256))
    plan = plan.offset(PLAN_FILLET_R, mf.JoinType.Round).offset(-PLAN_FILLET_R, mf.JoinType.Round)
    to_xyz = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)
    side_e = side.offset(-r, mf.JoinType.Round).extrude(50).translate([0, 0, -25]).transform(to_xyz)
    plan_e = plan.offset(-r, mf.JoinType.Round).extrude(90).translate([0, 0, 30])
    core = side_e ^ plan_e
    # simplify merges the near-duplicate vertices the Minkowski sum leaves behind
    env = core.minkowski_sum(mf.Manifold.sphere(r, FILLET_SEGMENTS)).simplify(0.001)
    env = env ^ box(-50, 50, WALL_FACE_Y - 1.0, 50, 0, CUP_TOP_Z)
    # bore and front opening
    bore = mf.Manifold.cylinder(100, CUP_R_IN, CUP_R_IN, 256).translate([0, 0, 20])
    a0, a1 = np.radians(CUP_OPEN_DEG)
    wedge_pts = [(0.0, 0.0)] + [(40 * np.cos(t), 40 * np.sin(t)) for t in np.linspace(a0, a1, 64)]
    wedge = mf.CrossSection([wedge_pts]).extrude(100).translate([0, 0, 20])
    piece = env - bore - wedge
    # round noses on the two ends of the C
    rm, rn = (CUP_R_IN + CUP_R_OUT) / 2, (CUP_R_OUT - CUP_R_IN) / 2
    rn += 0.15                     # a hair proud of the ring faces, like the original lips
    noses = [mf.Manifold.cylinder(100, rn, rn, 64).translate([rm * np.cos(t), rm * np.sin(t), 20])
             for t in (a0, a1)]
    piece = piece + (mf.Manifold.batch_boolean(noses, mf.OpType.Add) ^ env)
    return piece.simplify(0.01)                # merge sliver triangles the Minkowski sum leaves


def body(style=PILLAR_STYLE):
    b = cells()
    block = slope_block(b)
    # where the block dips into the base (over its top fillet) it must not close the
    # seat holes: keep the original seats as they are
    hole_low = proxies.hole_outline(SLOPE_Z0 - 0.5).offset(proxies.CLEAR + 0.5, mf.JoinType.Round).simplify(0.01)
    block = block - tiled(hole_low.extrude(SEAT_TOP - 0.5 - SLOPE_Z0 + 1).translate([0, 0, SLOPE_Z0 - 1]))
    b = b + block
    b = b - tiled(seat_cut())
    cut = pillar_cut(style)
    if cut is not None:
        b = b - cut
    if style == "arc" and ARC_FILLET_R:
        # take the old clip (cup and pillar) out and put the smooth piece in its place
        zone = box(-CUP_R_OUT - 0.6, CUP_R_OUT + 0.6, WALL_FACE_Y, CUP_R_OUT + 0.6, 40, CUP_TOP_Z + 0.5)
        b = b - above(tiled(zone), -0.02)
        b = b + tiled(clip_piece(ARC_FILLET_R))
    return b


def mesh_of(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)


def save(m, name):
    t = mesh_of(m)
    t.export(name)
    print(f"{name:20s} {t.bounds.round(1).tolist()} watertight={t.is_watertight} "
          f"vol={t.volume / 1000:.1f} cm3 parts={len(m.decompose())}")


if __name__ == "__main__":
    B = body()
    save(B, "oralb4_body.stl")
    ch, br = tiled(proxies.charger()), tiled(proxies.brush())
    print(f"clash: charger {(B ^ ch).volume() / 1000:.3f} cm3, brush {(B ^ br).volume() / 1000:.3f} cm3")
    for z, d in bore_profile()[:3]:
        print(f"bore z={z:.1f} Ø{d:.1f}")
