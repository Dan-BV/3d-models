"""Snap-on chew guard for a Ø15 wooden bar: a C-section clip 250 mm long (just under the
256 mm height of a Bambu P2S), PETG.

Section (looking along the bar):
  * bore ID 14.6: of the three fit-test rings (14.6 / 15.0 / 15.4) this one sat on the real
    Ø15 bar tight enough not to turn or slide by hand;
  * wall 2.8 mm all round, round outside (the dog gets no edge to bite into);
  * the C wraps ~260°: the narrowest opening is 11.5 mm, so the arms have to spread by
    3.5 mm (1.75 each) to pass the bar and then close behind its equator;
  * no lead-in lips: the arms end in full round tips (R = half the wall), and pressed onto the
    bar those tips already turn the push into spreading the arms (LIP_LEN > 0 adds lips);
  * every edge rounded (the section is a centre line buffered by half the wall), and both
    ends chamfered 0.6 mm in steps of 0.15 (finer than a layer, so it prints as a chamfer).

Bending strain of the ring while it snaps on, rough: eps ~ t*d / (2*k*Rc^2) with t 2.8, d 3.5,
Rc 8.9, k ~2.5 -> ~2.5 %; PETG yields at ~4-5 %, so it snaps without whitening.

Writes stl/:
  guard_250.stl            the clip, standing on its end (axis Z) - print as is
  fit_test_ID14.6.stl      20 mm rings to check the fit on your bar before printing many
  fit_test_ID15.0.stl      (1, 2, 3 grooves on the back = 14.6, 15.0, 15.4)
  fit_test_ID15.4.stl

    uv venv && uv pip install numpy trimesh manifold3d shapely
    python build.py
"""
import math
import pathlib
import numpy as np
import trimesh
from shapely.geometry import LineString, MultiPolygon, box
from shapely.geometry.polygon import orient
from manifold3d import Manifold, CrossSection

OUT = pathlib.Path(__file__).resolve().parent / 'stl'

BAR_D = 14.6        # bore: the 14.6 fit-test ring sat best on the real bar
WALL = 2.8          # wall thickness
OPENING = 11.5      # narrowest gap of the mouth, mm
LIP_LEN = 0.0       # lead-in lip length along its centre line, 0 = no lips
LIP_ANGLE = 40.0    # lip direction, degrees off the opening axis (+Y)
LENGTH = 250.0      # clip length: 25 cm, a little under the P2S build height (256)
CHAMFER = 0.6       # end chamfer
CHAMFER_STEP = 0.15


def section(bore=BAR_D):
    """2D C-section, opening towards +Y, bar centre at the origin.

    The round tips (and lips, if any) pinch the mouth a little, so the tip angle is solved (bisection)
    for the measured narrowest gap to equal OPENING."""
    lo, hi = 0.3, 1.5
    for _ in range(40):
        a = (lo + hi) / 2
        if mouth_gap(_section(bore, a)) < OPENING:
            lo = a
        else:
            hi = a
    return _section(bore, a)


def _section(bore, a):
    """C-section with the tips at +-a (rad) from the opening axis."""
    ri = bore / 2
    rc = ri + WALL / 2
    # centre line: right lip -> arc clockwise round the bottom -> left lip
    t0 = math.pi / 2 - a                    # right tip angle
    t1 = math.pi / 2 + a - 2 * math.pi      # left tip angle (going the long way)
    arc = [(rc * math.cos(t), rc * math.sin(t)) for t in np.linspace(t0, t1, 181)]
    la = math.radians(LIP_ANGLE)
    (xr, yr), (xl, yl) = arc[0], arc[-1]
    lip_r = (xr + LIP_LEN * math.sin(la), yr + LIP_LEN * math.cos(la))
    lip_l = (xl - LIP_LEN * math.sin(la), yl + LIP_LEN * math.cos(la))
    line = LineString(([lip_r] + arc + [lip_l]) if LIP_LEN > 0 else arc)
    return line.buffer(WALL / 2, quad_segs=24)


def mouth_gap(sec):
    """Narrowest distance between the two arms above the bar centre."""
    top = sec.intersection(box(-50, 0, 50, 50))
    parts = sorted(top.geoms, key=lambda g: g.centroid.x)
    return parts[0].distance(parts[-1])


def to_cs(poly):
    polys = poly.geoms if isinstance(poly, MultiPolygon) else [poly]
    contours = []
    for p in polys:
        p = orient(p, 1.0)               # outer CCW, holes CW: manifold fills by Positive winding
        contours.append(np.array(p.exterior.coords[:-1]))
        contours += [np.array(r.coords[:-1]) for r in p.interiors]
    return CrossSection(contours)


def extrude(sec, length):
    """Extrude with both ends chamfered by insetting the section in thin steps."""
    n = round(CHAMFER / CHAMFER_STEP)
    body = Manifold.extrude(to_cs(sec), length - 2 * CHAMFER).translate((0, 0, CHAMFER))
    for i in range(n):
        inset = CHAMFER - i * CHAMFER_STEP
        cs = to_cs(sec.buffer(-inset, quad_segs=24))
        z = i * CHAMFER_STEP
        body += Manifold.extrude(cs, CHAMFER_STEP).translate((0, 0, z))
        body += Manifold.extrude(cs, CHAMFER_STEP).translate((0, 0, length - z - CHAMFER_STEP))
    return body


def grooves(n, bore, length):
    """n shallow grooves along the back of a test ring, to tell the rings apart."""
    r_out = bore / 2 + WALL
    cut = Manifold()
    for i in range(n):
        x = (i - (n - 1) / 2) * 2.0
        cut += Manifold.cube((0.8, 1.2, length + 2)).translate((x - 0.4, -r_out - 0.6, -1))
    return cut


def save(m, name):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts)
    assert tm.is_watertight, name
    tm.export(OUT / name)
    b = tm.bounds
    print(f'{name:22s} {tm.volume / 1000:6.2f} cm3  '
          f'{b[1][0] - b[0][0]:.1f} x {b[1][1] - b[0][1]:.1f} x {b[1][2] - b[0][2]:.1f} mm')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    sec = section()
    print(f'section area {sec.area:.1f} mm2, mouth gap {mouth_gap(sec):.2f} mm, '
          f'bore {BAR_D}, wall {WALL}')
    save(extrude(sec, LENGTH), f'guard_{LENGTH:.0f}.stl')
    for n, bore in enumerate((14.6, 15.0, 15.4), 1):   # bores to try on the bar
        s = section(bore)
        save(extrude(s, 20) - grooves(n, bore, 20), f'fit_test_ID{bore:.1f}.stl')
