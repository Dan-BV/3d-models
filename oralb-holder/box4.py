"""Closed wall box for four Oral-B brushes with their chargers inside (concept "box").

Run:  python box4.py        -> box4_shell.stl, box4_base.stl, box4_shelf.stl + clash report

The charger and brush meshes come from the Blender scene the box was designed around
(scene/*.stl, local frames of the scene objects: charger origin on the peg axis at the
charger top, handle origin on its axis at the foot). Units mm.

Assembly frame: X across (slots at -81, -27, 27, 81), Y towards the wall (back face at
Y_BACK, the brushes' buttons look at -Y), Z up, bottom of the box at z = 0.

Parts
  shell  the visible box: flat top with four brush holes and guide tubes, sides leaning
         out towards the top at the front, open bottom, two keyholes in the back,
         four screw bosses that clamp the shelf.
  base   bottom plate: spacer tubes for the four screws, a drain tube under every slot,
         a closed junction chamber for the Wago connectors, the cable exit with a tie-down.
  shelf  the chargers stand on it: locating pins, a cable notch behind every charger,
         drain holes with sockets for the drain tubes.
Four M3 x 40 self-tapping screws go from below through base, spacer tubes and shelf into
the shell bosses.
"""
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon, LineString, Point

mf.set_circular_segments(96)
CS = mf.CrossSection
M = mf.Manifold

# ----------------------------------------------------------------------------- parameters
XS = [-81.0, -27.0, 27.0, 81.0]   # slot (peg) positions, pitch 54
T = 2.4                           # wall
R = 4.0                           # outer rounding
H = 150.0                         # flat top
X_HALF = 108.4                    # outer half width (216.8)
Y_BACK = 39.0                     # back face, against the wall
Y_FRONT0, Y_FRONT_TOP = -39.9, -47.0   # front face at z = 0 and at the top: leans out
R_BACK, R_FRONT = 5.0, 16.0       # vertical corner radii in plan

BASE_T = 3.0                      # bottom plate
SHELF_Z0, SHELF_T = 25.0, 3.0     # shelf underside / thickness -> chargers stand at 28
SHELF_TOP = SHELF_Z0 + SHELF_T
FIT = 0.3                         # base and shelf inside the shell

CHARGER_DZ = 25.64                # charger origin (top, peg axis) above its foot
HANDLE_DZ = 25.13                 # handle foot above the charger foot (sits on the peg)

HOLE_D = 35.0                     # brush holes
TUBE_Z0, TUBE_T = 112.0, 1.6      # guide tubes under the holes
SCREWS = [(-54.0, 32.6), (54.0, 32.6), (-54.0, -34.0), (54.0, -34.0)]
BOSS_R, BOSS_Z1 = 4.0, 46.0
DRAIN_Y = -32.0
KEYHOLES_X, KEY_Z = (-70.0, 70.0), 118.0
CHAMBER = (64.0, -26.0, 20.0)     # junction chamber: x from 64 to the end, y -26..20


def front_y(z):
    return Y_FRONT0 + (Y_FRONT_TOP - Y_FRONT0) * z / H


def plan(yf, shrink):
    """Outer plan outline with the front at yf, shrunk by `shrink`."""
    xh, yb = X_HALF - shrink, Y_BACK - shrink
    rb, rf = max(R_BACK - shrink, 0.01), R_FRONT - shrink
    yf = yf + shrink
    circles = [CS.circle(rb).translate([sx * (xh - rb), yb - rb]) for sx in (-1, 1)]
    circles += [CS.circle(rf).translate([sx * (xh - rf), yf + rf]) for sx in (-1, 1)]
    return CS.batch_hull(circles).simplify(0.005)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate([0, 0, z0])


def sphere_pts(r, n=180):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** 0.5) * i
    return np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)] * r


def minkowski_ball(convex, r):
    v = convex.to_mesh().vert_properties[:, :3]
    pts = (v[:, None, :] + sphere_pts(r)[None]).reshape(-1, 3)
    return M.hull_points(pts)


# core: the outer solid shrunk by R (convex), from below the bottom to the top - R
Z_LO = -20.0
core = M.batch_hull([slab(plan(front_y(Z_LO), R), Z_LO, Z_LO + 0.01),
                     slab(plan(front_y(H - R), R), H - R - 0.01, H - R)])
outer = minkowski_ball(core, R).trim_by_plane([0, 0, 1], 0.0)
inner = minkowski_ball(core, R - T)            # open at the bottom
BIG = 400


def inner_plan(z, extra):
    """Inner outline of the shell at height z, grown by `extra` (negative = smaller)."""
    return plan(front_y(z), R).offset(R - T + extra, mf.JoinType.Round).simplify(0.005)


def cyl(x, y, r, z0, z1):
    return M.cylinder(z1 - z0, r).translate([x, y, z0])


def box(x0, y0, z0, x1, y1, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


# ----------------------------------------------------------------------------- shell
def build_shell():
    shell = outer - inner
    # guide tubes under the holes
    tubes = M.batch_boolean([cyl(x, 0, HOLE_D / 2 + TUBE_T, TUBE_Z0, H) for x in XS],
                            mf.OpType.Add)
    shell = shell + (tubes ^ outer)
    # screw bosses, each tied to the nearest long wall, with a 45 deg gusset above
    for x, y in SCREWS:
        wy = Y_BACK + 5 if y > 0 else front_y(BOSS_Z1) - 5
        post = M.batch_hull([cyl(x, y, BOSS_R, SHELF_TOP, BOSS_Z1),
                             box(x - BOSS_R, min(y, wy), SHELF_TOP, x + BOSS_R, max(y, wy),
                                 BOSS_Z1)])
        gus = M.batch_hull([box(x - BOSS_R, min(y, wy), BOSS_Z1 - 0.01, x + BOSS_R,
                                max(y, wy), BOSS_Z1),
                            box(x - BOSS_R, wy - 0.5, BOSS_Z1 + abs(wy - y) + BOSS_R, x + BOSS_R,
                                wy + 0.5, BOSS_Z1 + abs(wy - y) + BOSS_R + 0.01)])
        shell = shell + ((post + gus) ^ outer)
        shell = shell - cyl(x, y, 1.25, SHELF_TOP - 1, BOSS_Z1 - 2)      # M3 pilot
    # keyholes in the back wall: a housing behind it holds the screw head
    for kx in KEYHOLES_X:
        yin = Y_BACK - T
        housing = box(kx - 8, yin - 7, KEY_Z - 10, kx + 8, Y_BACK, H) ^ outer
        shell = shell + housing
        shell = shell - box(kx - 5, yin - 3.6, KEY_Z - 7, kx + 5, yin + 0.01, KEY_Z + 15)
        head = M.cylinder(10, 4.75).rotate([-90, 0, 0]).translate([kx, yin - 1, KEY_Z])
        slot = M.batch_hull([M.cylinder(10, 2.25).rotate([-90, 0, 0]).translate([kx, yin - 1, z])
                             for z in (KEY_Z, KEY_Z + 11)])
        shell = shell - head - slot
    # brush holes, with a 1 mm chamfer at the top
    for x in XS:
        shell = shell - cyl(x, 0, HOLE_D / 2, TUBE_Z0 - 1, H + 1)
        shell = shell - M.cylinder(1.6, HOLE_D / 2, HOLE_D / 2 + 1.6).translate([x, 0, H - 1.0])
    return shell


# ----------------------------------------------------------------------------- base
def build_base():
    out = inner_plan(0, -FIT)
    base = slab(out, 0, BASE_T)
    walls = slab(out, BASE_T - 0.01, SHELF_Z0)
    # spacer tubes for the screws
    for x, y in SCREWS:
        base = base + (cyl(x, y, BOSS_R, BASE_T - 0.01, SHELF_Z0) ^ walls)
    # drain tubes, their tops go 1.5 mm into sockets under the shelf
    for x in XS:
        base = base + cyl(x, DRAIN_Y, 3.5, BASE_T - 0.01, SHELF_Z0 + 1.5)
    # junction chamber, closed by the shelf above and the shell end wall
    cx, cy0, cy1 = CHAMBER
    ch = box(cx, cy0, BASE_T - 0.01, 120, cy1, SHELF_Z0) - box(cx + 1.6, cy0 + 1.6, 0, 130,
                                                                cy1 - 1.6, 40)
    base = base + (ch ^ walls)
    for hx in (74.0, 92.0):        # cable entries from the back corridor, high up
        base = base - M.cylinder(10, 4.0).rotate([-90, 0, 0]).translate([hx, cy1 - 5, 17.0])
    # cable tie-down and the mains cable exit
    base = base + box(84, -16, BASE_T - 0.01, 90, -4, 8)
    base = base - box(85.5, -20, BASE_T - 0.5, 88.5, 0, BASE_T + 2.0)
    base = base - cyl(97, -10, 3.6, -1, 10)
    # holes: screws (counterbored from below), drains
    for x, y in SCREWS:
        base = base - cyl(x, y, 1.7, -1, 40) - cyl(x, y, 3.25, -1, 2.0)
    for x in XS:
        base = base - cyl(x, DRAIN_Y, 2.25, -1, 40)
    for x in (-54.0, 0.0):         # floor drains outside the chamber
        base = base - cyl(x, -20, 1.5, -1, 10)
    return base


# ----------------------------------------------------------------------------- shelf
def charger_footprint():
    m = trimesh.load("scene/charger_3757.stl")
    sec = m.section([0, 0, 1], [0, 0, -CHARGER_DZ + 3.0])
    loops = [Polygon(l[:, :2]) for l in sec.discrete]
    return max(loops, key=lambda p: p.area)


def build_shelf():
    shelf = slab(inner_plan(SHELF_Z0, -FIT), SHELF_Z0, SHELF_TOP)
    foot = charger_footprint()
    ring = foot.buffer(0.4 + 1.5).exterior
    pins = []
    for a in (40, 140, 220, 320):
        ray = LineString([(0, 0), (80 * np.cos(np.radians(a)), 80 * np.sin(np.radians(a)))])
        p = ring.intersection(ray)
        p = p if isinstance(p, Point) else list(p.geoms)[0]
        pins.append((p.x, p.y))
    for x in XS:
        for px, py in pins:
            shelf = shelf + cyl(x + px, py, 1.5, SHELF_TOP - 0.01, SHELF_TOP + 4)
        # cable notch from under the charger tab to the back edge
        shelf = shelf - M.batch_hull([cyl(x, 29.0, 4.5, 0, 40), cyl(x, 45.0, 4.5, 0, 40)])
        shelf = shelf - cyl(x, DRAIN_Y, 2.25, 0, 40)
        shelf = shelf - cyl(x, DRAIN_Y, 3.7, SHELF_Z0 - 1, SHELF_Z0 + 1.5)
    for x, y in SCREWS:
        shelf = shelf - cyl(x, y, 1.7, 0, 40)
    return shelf, pins


# ----------------------------------------------------------------------------- checks
def to_tm(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)


def from_tm(t):
    return M(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32),
                     tri_verts=np.asarray(t.faces, np.uint32)))


def hull_of(t, zmax=None):
    v = t.vertices if zmax is None else t.vertices[t.vertices[:, 2] < zmax]
    return M.hull_points(v)


def check(shell, base, shelf):
    ch = trimesh.load("scene/charger_3757.stl")
    hd = trimesh.load("scene/handle.stl")
    charger = hull_of(ch)
    handle_lo = hull_of(hd, 110.0)          # the part of the handle inside the box
    parts = {"shell": shell, "base": base, "shelf": shelf}
    print("clashes (cm3):")
    for x in XS:
        c = charger.translate([x, 0, SHELF_TOP + CHARGER_DZ])
        h = handle_lo.translate([x, 0, SHELF_TOP + HANDLE_DZ])
        for name, p in parts.items():
            vc, vh = (p ^ c).volume() / 1000, (p ^ h).volume() / 1000
            if vc > 1e-4 or vh > 1e-4:
                print(f"  slot {x:+.0f} {name}: charger {vc:.4f} handle {vh:.4f}")
    print("  parts: shell^base %.4f shell^shelf %.4f base^shelf %.4f" % (
        (shell ^ base).volume() / 1000, (shell ^ shelf).volume() / 1000,
        (base ^ shelf).volume() / 1000))
    # radial clearance of the handle in the holes and tubes
    for z in (TUBE_Z0, H):
        s = hd.section([0, 0, 1], [0, 0, z - SHELF_TOP - HANDLE_DZ])
        r = max(np.hypot(l[:, 0], l[:, 1]).max() for l in s.discrete)
        print(f"  handle radius at z {z:.0f}: {r:.2f}, hole {HOLE_D / 2:.2f}")


def save(m, name, flip=False):
    t = to_tm(m)
    if flip:   # print upside down, the top on the bed
        t.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        t.apply_translation([0, 0, -t.bounds[0][2]])
    t.export(name)
    print(name, "size", (t.extents).round(1).tolist(), "vol cm3", round(t.volume / 1000, 1),
          "watertight", t.is_watertight)
    return t


if __name__ == "__main__":
    shell = build_shell()
    base = build_base()
    shelf, pins = build_shelf()
    print("pins", np.round(pins, 2).tolist())
    check(shell, base, shelf)
    save(shell, "box4_shell.stl", flip=True)
    save(base, "box4_base.stl")
    save(shelf.translate([0, 0, -SHELF_Z0]), "box4_shelf.stl")
    # assembled, for Blender
    for m, n in ((shell, "shell"), (base, "base"), (shelf, "shelf")):
        to_tm(m).export(f"scene/box4_{n}_assembled.stl")
