"""Trim the single-slot test piece down to what the brush-and-charger fit needs.

Keeps the base around the charger hole (with the cable channel and the front foot) and
a narrow column of the back wall carrying the handle clip. Drops the side pins, the
outer parts of the base and back wall, and every wall-mount hook behind the back wall
plane. Two small feet replace the dropped back foot, so the base stands at its original
2.2 mm over the table and the charger sits at the same depth.
"""
import numpy as np
import trimesh
import manifold3d as mf

SRC = "oralb_single_test.stl"
DST = "oralb_fit_test.stl"

BASE_HALF_X = 29.0    # charger hole is ±23.7 mm wide, leaves a 5.3 mm wall
BASE_TOP_Z = 24.0     # top of the base plate
COL_HALF_X = 18.0     # clip and its gusset reach ±16.75 mm
MIN_Y = -35.0         # back face of the wall; everything behind it is wall-mount hooks
FOOT_Z = 2.2          # original feet height
HOLE_HALF_X = 23.7    # charger hole / cable channel half width

t = trimesh.load(SRC)
M = mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                        tri_verts=np.asarray(t.faces, np.uint32)))

def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

base = box(-BASE_HALF_X, BASE_HALF_X, MIN_Y, 50, -1, BASE_TOP_Z)
column = box(-COL_HALF_X, COL_HALF_X, MIN_Y, 50, BASE_TOP_Z - 0.5, 110)
R = M ^ (base + column)
# back feet on both sides of the cable channel, under the solid part of the base ring
z0 = t.bounds[0][2]
for sx in (-1, 1):
    x0, x1 = sorted((sx * (HOLE_HALF_X + 0.3), sx * BASE_HALF_X))
    R = R + box(x0, x1, -32.8, -27.0, z0, z0 + FOOT_Z + 1.0)

m = R.to_mesh()
out = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts)
out.apply_translation([0, 0, -out.bounds[0][2]])
parts = out.split(only_watertight=False)
print("bounds", out.bounds.round(2).tolist(), "watertight", out.is_watertight,
      "volume cm3", round(out.volume / 1000, 1), "was", round(t.volume / 1000, 1),
      "parts", len(parts))
out.export(DST)
