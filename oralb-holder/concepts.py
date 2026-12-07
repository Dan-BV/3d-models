"""Rough concept models of the four-brush holder, for a look before detailed modelling.

A: tall closed box. Charger seats at the bottom, a deck at the original clip height
   with four Ø30 brush holes and 25 mm guide sleeves, walls all round.
B: low closed box over the charger seats with round brush holes, and the original
   back wall with four open clips above it.

Both use the charger seat (base) of the printed fit test, tiled at a 60 mm pitch.
"""
import numpy as np
import trimesh
import manifold3d as mf

mf.set_circular_segments(96)

PITCH = 60.0
CENTERS = [-1.5 * PITCH, -0.5 * PITCH, 0.5 * PITCH, 1.5 * PITCH]
BASE_TOP = 24.0
BACK_Y, FRONT_Y = -35.0, 36.5
WALL = 2.0
GALLERY = 10.0            # cable gallery behind the seats
HOLE_D = 30.0             # brush hole, clip inner Ø29.2 + clearance
SLEEVE_T = 2.4
CLIP_Z0, CLIP_TOP = 75.3, 100.3

src = trimesh.load("oralb_single_test.stl")
SRC = mf.Manifold(mf.Mesh(vert_properties=np.asarray(src.vertices, np.float32),
                          tri_verts=np.asarray(src.faces, np.uint32)))


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rrect(x0, x1, y0, y1, r):
    sq = mf.CrossSection.square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]).translate([x0 + r, y0 + r])
    return sq.offset(r, mf.JoinType.Round)


def seat():
    """One charger seat: the fit-test base cropped to a 60 mm cell, filled down to z=0."""
    s = SRC ^ box(-PITCH / 2, PITCH / 2, BACK_Y, FRONT_Y, 2.2, BASE_TOP)
    foot = SRC.slice(3.0).extrude(3.2)
    foot = foot ^ box(-PITCH / 2, PITCH / 2, BACK_Y, FRONT_Y, 0, 3.2)
    return s + foot


SEAT = seat()
SEATS = mf.Manifold.batch_boolean([SEAT.translate([cx, 0, 0]) for cx in CENTERS], mf.OpType.Add)

X_IN = 2 * PITCH          # inner half width of the box = 120
OUT = rrect(-X_IN - WALL, X_IN + WALL, BACK_Y - GALLERY - WALL, FRONT_Y + WALL, 8)
INN = rrect(-X_IN + 0.2, X_IN - 0.2, BACK_Y - GALLERY, FRONT_Y - 0.2, 6)


def shell(h):
    return OUT.extrude(h) - INN.extrude(h + 2).translate([0, 0, -1])


def holes(z0, z1, d):
    return mf.Manifold.batch_boolean(
        [mf.Manifold.cylinder(z1 - z0, d / 2).translate([cx, 0, z0]) for cx in CENTERS],
        mf.OpType.Add)


def concept_a():
    body = shell(CLIP_TOP - 3) + SEATS
    body = body - box(-12, 12, BACK_Y - GALLERY - WALL - 1, BACK_Y - GALLERY + 1, -1, 8)
    deck = OUT.extrude(3).translate([0, 0, CLIP_TOP - 3])
    deck = deck + holes(CLIP_Z0, CLIP_TOP, HOLE_D + 2 * SLEEVE_T)
    deck = deck - holes(CLIP_Z0 - 1, CLIP_TOP + 1, HOLE_D)
    return body, deck


def concept_b():
    body = shell(BASE_TOP + 3) + SEATS
    deck = OUT.extrude(3).translate([0, 0, BASE_TOP])
    deck = deck - holes(BASE_TOP - 1, BASE_TOP + 4, HOLE_D + 4)
    clip = SRC ^ box(-PITCH / 2, PITCH / 2, -40, 50, BASE_TOP + 0.5, 110)
    clips = mf.Manifold.batch_boolean([clip.translate([cx, 0, 0]) for cx in CENTERS],
                                      mf.OpType.Add)
    panel = box(-X_IN, X_IN, BACK_Y - GALLERY - WALL, BACK_Y, BASE_TOP, CLIP_TOP)
    return body + deck, clips + panel


SLOPE_DEG = 20.0
BACK_H = 100.0            # height of the sloped top at the back outer face
SLEEVE_L = 25.0           # guide length under the deck at the hole centre, as the clip
_T = np.tan(np.radians(SLOPE_DEG))
PLANE_Z0 = BACK_H - (-(BACK_Y - GALLERY - WALL)) * _T   # deck height at the hole centres


def below_plane(m, dz=0.0):
    """Keep the part of m under the sloped top plane, lowered by dz.

    The plane rises toward the wall (−Y) at SLOPE_DEG and is BACK_H high at the back.
    """
    k = np.sqrt(_T * _T + 1)
    # points with z + y·t <= PLANE_Z0 − dz are kept
    return m.trim_by_plane([0, -_T / k, -1 / k], -(PLANE_Z0 - dz) / k)


def concept_c():
    """A with the top sloping down from the wall to the front at SLOPE_DEG."""
    body = below_plane(shell(200), 3) + SEATS
    body = body - box(-12, 12, BACK_Y - GALLERY - WALL - 1, BACK_Y - GALLERY + 1, -1, 8)
    slab = OUT.extrude(200)
    deck = below_plane(slab) - below_plane(slab, 3)
    z0 = PLANE_Z0 - SLEEVE_L
    deck = deck + below_plane(holes(z0, 200, HOLE_D + 2 * SLEEVE_T))
    deck = deck - holes(z0 - 1, 201, HOLE_D)
    return body, deck


def below_line(m, p1, p2, dz=0.0):
    """Keep the part of m under the plane through (y, z) points p1 and p2 (along X),
    lowered by dz."""
    (y1, z1), (y2, z2) = p1, p2
    k = (z2 - z1) / (y2 - y1)                 # dz/dy of the plane
    n = np.array([0.0, -k, 1.0])
    n /= np.linalg.norm(n)
    # plane: z − k·y = z1 − k·y1; keep z − k·y <= that − dz
    c = (z1 - k * y1 - dz) * n[2]
    return m.trim_by_plane((-n).tolist(), -c)


# D: the slope runs from the corner of the clip gusset (y −13.4, z 54) down to the
# front top edge of the low box (y 38.5, z 27).
D_P1 = (-13.4, 54.0)
D_P2 = (FRONT_Y + WALL, BASE_TOP + 3)


def concept_d():
    """B's back wall with clips, the chargers closed under a cover sloping to the front."""
    body = below_line(shell(200), D_P1, D_P2, 3) + SEATS
    body = body - box(-12, 12, BACK_Y - GALLERY - WALL - 1, BACK_Y - GALLERY + 1, -1, 8)
    slab = OUT.extrude(200)
    cover = below_line(slab, D_P1, D_P2) - below_line(slab, D_P1, D_P2, 3)
    cover = (cover - holes(0, 200, HOLE_D + 1)) ^ box(-200, 200, BACK_Y, 100, -1, 200)
    clip = SRC ^ box(-PITCH / 2, PITCH / 2, -40, 50, BASE_TOP + 0.5, 110)
    clips = mf.Manifold.batch_boolean([clip.translate([cx, 0, 0]) for cx in CENTERS],
                                      mf.OpType.Add)
    panel = box(-X_IN, X_IN, BACK_Y - GALLERY - WALL, BACK_Y, BASE_TOP, CLIP_TOP)
    wall = (clips + panel) - below_line(slab, D_P1, D_P2, 0.01)
    return body, cover, wall


def save(m, name):
    mm = m.to_mesh()
    t = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)
    t.export(name)
    print(name, t.bounds.round(1).tolist(), "watertight", t.is_watertight,
          "vol cm3", round(t.volume / 1000, 1))


if __name__ == "__main__":
    a_body, a_deck = concept_a()
    save(a_body, "concept_a_body.stl")
    save(a_deck, "concept_a_deck.stl")
    b_box, b_wall = concept_b()
    save(b_box, "concept_b_box.stl")
    save(b_wall, "concept_b_wall.stl")
    c_body, c_deck = concept_c()
    save(c_body, "concept_c_body.stl")
    save(c_deck, "concept_c_deck.stl")
    d_body, d_cover, d_wall = concept_d()
    save(d_body, "concept_d_body.stl")
    save(d_cover, "concept_d_cover.stl")
    save(d_wall, "concept_d_wall.stl")
