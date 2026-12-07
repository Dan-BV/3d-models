"""Thread adapter: the roller's snap-in journal on one end, a threaded stud on the other.

The journal (stop collar, 4-petal collet, snap bead) is cut straight from the final roller
(stl/B_roller_x2.stl), so it fits the body's 6202 bearing exactly like the roller does.
The roller disc is cut down to a Ø19 neck, flush with the 1 mm Ø19 stop
collar, as short as the petal root allows: the bore runs BORE_BELOW_SLOTS below the slot
ends (so the petal root is not at the floor corner), the floor corner is chamfered, and a
solid FLOOR separates the bore from the thread, which starts right under the neck. Prints stud-down, petals up, like the roller; the collar and the neck's underside
need supports.

    python thread_adapter.py   ->  stl/thread_adapter.stl (printing orientation: stud down)
"""
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

HERE = Path(__file__).parent

# Thread (external): crest Ø11.8, root Ø9.8, pitch 1, length 6.3
THREAD_D = 11.8
ROOT_D = 9.8
PITCH = 1.0
THREAD_LEN = 6.3
TOOTH_ROOT_W = 0.85  # tooth width at the root (leaves 0.15 flat between turns)
TOOTH_CREST_W = 0.15  # flat on the crest
TIP_CHAMFER = 0.6

# Roller (bottom face at z=0): disc 0..7 with the collet bore Ø10.7 from z=4,
# stop collar Ø19 at 7..8, petals (slots) from z=8 up
COLLAR_R = 9.5  # stop collar Ø19, z 7..8
NECK_R = COLLAR_R  # neck flush with the stop collar (Ø19)
SLOT_END = 8.0  # petal slots end here (= collar top)
BORE_R = 5.35  # collet bore Ø10.7
BORE_BELOW_SLOTS = 2.0  # the roller has 4.0
FLOOR = 1.5  # solid floor between the bore and the top of the thread
FLOOR_CHAMFER = 0.8  # 45° chamfer at the bore floor corner
BORE_FLOOR = SLOT_END - BORE_BELOW_SLOTS  # z 6.0
HUB_BOT = BORE_FLOOR - FLOOR  # z 4.5: neck underside / top of the thread (neck 2.5 mm)


def to_manifold(mesh: trimesh.Trimesh) -> mf.Manifold:
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32),
                               tri_verts=np.asarray(mesh.faces, np.uint32)))


def journal() -> mf.Manifold:
    """The roller trimmed to the Ø15.1 neck from HUB_BOT up, plus everything from the collar up."""
    m = trimesh.load(HERE / "stl" / "B_roller_x2.stl")
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    h = hi[2] - lo[2]
    keep = mf.Manifold.cylinder(h, NECK_R, NECK_R, 192).translate([0, 0, HUB_BOT])
    keep = keep + mf.Manifold.cylinder(h, COLLAR_R, COLLAR_R, 192).translate([0, 0, 7.0])
    # the bead (Ø16.8) and collar (Ø19) are within COLLAR_R, so the collet stays untouched
    body = to_manifold(m) ^ keep
    # the roller's bore goes down to z=4; plug it up to BORE_FLOOR, with a chamfered corner
    plug = mf.Manifold.cylinder(BORE_FLOOR - HUB_BOT + 0.01, BORE_R + 0.05, BORE_R + 0.05, 192)
    plug = plug.translate([0, 0, HUB_BOT - 0.01])
    ring = mf.Manifold.cylinder(FLOOR_CHAMFER, BORE_R + 0.05, BORE_R + 0.05, 192) -         mf.Manifold.cylinder(FLOOR_CHAMFER + 0.001, BORE_R - FLOOR_CHAMFER, BORE_R + 0.001, 192)
    plug = plug + ring.translate([0, 0, BORE_FLOOR])
    return body + plug


def thread_tooth(z0: float, z1: float, steps_per_turn: int = 96) -> mf.Manifold:
    """Helical trapezoid tooth swept from z0 to z1 (right-hand)."""
    r_in = ROOT_D / 2 - 0.05
    r_out = THREAD_D / 2
    prof = [(r_in, -TOOTH_ROOT_W / 2), (r_out, -TOOTH_CREST_W / 2),
            (r_out, TOOTH_CREST_W / 2), (r_in, TOOTH_ROOT_W / 2)]
    turns = (z1 - z0) / PITCH + 2
    n = int(turns * steps_per_turn) + 1
    verts = []
    for i in range(n):
        a = 2 * np.pi * i / steps_per_turn
        zc = z0 - PITCH + PITCH * i / steps_per_turn
        for r, dz in prof:
            verts.append((r * np.cos(a), r * np.sin(a), zc + dz))
    faces = []
    k = len(prof)
    for i in range(n - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            c, d = a + k, b + k
            faces += [(a, c, b), (b, c, d)]
    faces += [(0, 1, 2), (0, 2, 3)]
    e = (n - 1) * k
    faces += [(e, e + 2, e + 1), (e, e + 3, e + 2)]
    tooth = trimesh.Trimesh(verts, faces, process=True)
    if tooth.volume < 0:
        tooth.invert()
    return to_manifold(tooth)


def stud(z_top: float) -> mf.Manifold:
    z_tip = z_top - THREAD_LEN
    core = mf.Manifold.cylinder(THREAD_LEN + 0.5, ROOT_D / 2, ROOT_D / 2, 96).translate([0, 0, z_tip])
    s = core + thread_tooth(z_tip, z_top + 0.5)
    # trim to length and chamfer the tip at 45°
    r_big = THREAD_D / 2 + 1
    h = THREAD_LEN + 0.5
    trim = mf.Manifold.cylinder(h, THREAD_D / 2 - TIP_CHAMFER, THREAD_D / 2 - TIP_CHAMFER + h, 96)
    return s ^ trim.translate([0, 0, z_tip])


def main() -> None:
    part = journal() + stud(HUB_BOT)
    m = part.to_mesh()
    # process=False: merging near-duplicate vertices would break manifold's exact topology
    out = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
    out.apply_translation([0, 0, -out.bounds[0][2]])
    path = HERE / "stl" / "thread_adapter.stl"
    out.export(path)
    print(path, "watertight", out.is_watertight, "bounds", out.bounds.round(2).tolist(),
          "volume", round(out.volume, 1))


if __name__ == "__main__":
    main()
