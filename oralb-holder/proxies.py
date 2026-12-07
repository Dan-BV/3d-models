"""Simplified Oral-B charger and brush, to check the holder variants against.

Charger: the body follows the charger hole of the printed fit test (it fits the real
charger), 24.5 mm tall without the peg, its top 4 mm above the seat (z = 28, the table
is z = 0). The peg is one of the brush pins of the original holder, which copy the
charger peg.

Brush: an Oral-B Vitality Pro, standing on the charger top. The foot and the widest
section are measured, the rest is estimated from a product photo.
"""
import numpy as np
import trimesh
import manifold3d as mf

mf.set_circular_segments(96)

SEAT_TOP = 24.0
CHARGER_H = 24.5
CHARGER_TOP = SEAT_TOP + 4.0                 # 28: sticks 4 mm out of the seat
CHARGER_BOTTOM = CHARGER_TOP - CHARGER_H     # 3.5
CLEAR = 0.3


src = trimesh.load("oralb_single_test.stl")
SRC = mf.Manifold(mf.Mesh(vert_properties=np.asarray(src.vertices, np.float32),
                          tri_verts=np.asarray(src.faces, np.uint32)))


def hole_outline(z):
    """The charger hole of the middle slot at height z, as a CrossSection."""
    cs = SRC.slice(z)
    seat = mf.CrossSection.square([60, 70]).translate([-30, -35])
    voids = (seat - (cs ^ seat)).decompose()

    def centred(c):
        x0, y0, x1, y1 = c.bounds()
        return x0 < 0 < x1 and y0 < 0 < y1

    hole = max((c for c in voids if centred(c)), key=lambda c: c.area())
    return hole.offset(-CLEAR, mf.JoinType.Round)


def charger():
    low = hole_outline(13.0)
    high = hole_outline(23.5)
    top = high.offset(-4.0, mf.JoinType.Round)
    body = mf.Manifold.batch_hull([
        low.extrude(0.01).translate([0, 0, CHARGER_BOTTOM]),
        low.extrude(0.01).translate([0, 0, 13.0]),
        high.extrude(0.01).translate([0, 0, 23.5]),
        high.extrude(0.01).translate([0, 0, CHARGER_TOP - 2.0]),
        top.extrude(0.01).translate([0, 0, CHARGER_TOP - 0.01]),
    ])
    pin = SRC ^ mf.Manifold.cube([8, 10, 16]).translate([31, 15, SEAT_TOP + 0.01])
    bb = pin.bounding_box()
    pin = pin.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, CHARGER_TOP - bb[2] - 0.5])
    return body + pin


# Oral-B Vitality Pro handle, measured: a Ø25 × 3 mm foot on the charger, then the
# handle widens to 29.5 × 28 mm at 92 mm above the foot. Above that, and the brush
# head, are estimated from a product photo.
HANDLE_SECTIONS = [   # (height above the charger top, width X, depth Y)
    (0.0, 25.0, 25.0),
    (3.0, 25.0, 25.0),
    (3.2, 26.0, 26.0),
    (92.0 + 3.0, 29.5, 28.0),
    (135.0, 28.5, 27.0),
    (158.0, 23.0, 22.0),
]
HANDLE_TOP = HANDLE_SECTIONS[-1][0]
HEAD_L = 67.0         # brush head with its neck, estimated


def ellipse(z, w, d):
    c = mf.CrossSection.circle(0.5).scale([w, d])
    return c.extrude(0.01).translate([0, 0, z])


def brush():
    z0 = CHARGER_TOP
    s = HANDLE_SECTIONS
    handle = mf.Manifold.batch_hull([ellipse(z0 + h, w, d) for h, w, d in s[:2]])
    for a, b in zip(s[1:], s[2:]):
        handle = handle + mf.Manifold.batch_hull([ellipse(z0 + a[0], a[1], a[2]),
                                                  ellipse(z0 + b[0], b[1], b[2])])
    zt = z0 + HANDLE_TOP
    neck = mf.Manifold.batch_hull([ellipse(zt, 13, 13), ellipse(zt + HEAD_L - 12, 8, 8)])
    head = mf.Manifold.cylinder(10, 9).rotate([-90, 0, 0]).translate([0, -2, zt + HEAD_L - 9])
    return handle + neck + head


def width_at(h):
    """Handle width X and depth Y at height h above the charger top."""
    s = HANDLE_SECTIONS
    for a, b in zip(s, s[1:]):
        if a[0] <= h <= b[0]:
            f = (h - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
            return a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])
    return None


def save(m, name):
    mm = m.to_mesh()
    t = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)
    t.export(name)
    print(name, t.bounds.round(1).tolist(), "vol cm3", round(t.volume / 1000, 1))


if __name__ == "__main__":
    save(charger(), "proxy_charger.stl")
    save(brush(), "proxy_brush.stl")
