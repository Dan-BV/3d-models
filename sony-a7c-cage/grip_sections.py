"""Section data for the Fusion-built grip (grip_fusion.py reads grip_sections.json).

Run:  python grip_sections.py

The grip is a loft through horizontal sections. Each section is the plan outline traced on
the product photos, pulled in by the waist depth at that height (the waist runs round the
front and both sides under the flared top, but not along the joint with the side plate), and
never thinner than MIN_WALL over the camera grip. The camera pocket is cut in height bands,
narrower where the camera's own grip has its finger recess.

Camera outline: from the camera mesh (a7c_outline_y0-62.json), with the grip's protrusion in
front of the body face scaled so screen-to-grip-front is the measured 54.0 mm (mesh: 55.7).
"""
import json
from pathlib import Path

import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box as _box
from shapely.geometry.polygon import orient

HERE = Path(__file__).resolve().parent

X_L, X1, Z0 = -64.0, -23.0, 27.0         # side face, lens-side edge, rear edge on the side plate
Y_BOT = -9.5
GAP, MIN_WALL = 0.6, 1.5
BODY_FRONT_Z, MESH_SCREEN_Z, MESH_GRIP_FRONT_Z, MEASURED_DEPTH = 38.0, -0.96, 54.78, 54.0
K = (MESH_SCREEN_Z + MEASURED_DEPTH - BODY_FRONT_Z) / (MESH_GRIP_FRONT_Z - BODY_FRONT_Z)

# plan outline traced on the bottom / top views (x, z)
PLAN = [(X_L, Z0), (X_L, 40.0), (-62.0, 46.0), (-59.1, 51.3), (-54.7, 55.7), (-50.0, 57.8),
        (-45.0, 58.5), (-40.0, 58.2), (-34.0, 56.8), (-28.5, 54.8), (-24.9, 51.0), (-23.0, 46.0),
        (X1, Z0)]
# waist round the grip under the flared top: depth and height (side view), gaussian in y
WAIST_DEPTH, WAIST_Y, WAIST_SIGMA = 3.2, 47.0, 6.5
BOTTOM_R = 0.0          # bottom edge is rounded by a fillet in Fusion instead
N_RING = 60             # points per section (the same for all, so the loft stays smooth)
SECTION_Y = [Y_BOT, 10.0, 30.0, 37.0, 42.0, 47.0, 52.0, 57.0, 63.0, 66.0]
# the camera grip's finger recess: (y0, y1, front z cap) of the narrower pocket band
POCKET_BANDS = [(-0.3, 43.5, None), (43.5, 52.5, 52.2), (52.5, 80.0, None)]


def box(x0, x1, z0, z1):
    return _box(x0, z0, x1, z1)


def smooth(p, r):
    return p.buffer(r, quad_segs=32).buffer(-2 * r, quad_segs=32).buffer(r, quad_segs=32)


def camera_grip():
    cam = Polygon(json.loads((HERE / 'a7c_outline_y0-62.json').read_text())['outline']).buffer(0)
    grip = cam.intersection(box(-80, -20, BODY_FRONT_Z, 80))
    grip = affinity.scale(grip, xfact=1.0, yfact=K, origin=(0, BODY_FRONT_Z))   # (x, z) -> z scaled
    body = cam.intersection(box(-80, 80, -20, BODY_FRONT_Z))
    return grip.union(body).difference(box(-70, -55.2, -10, 20)).union(box(-55.2, -21, -2, BODY_FRONT_Z))


CAM = camera_grip()


def pocket(cap=None, z0=24.0):
    p = CAM.buffer(GAP, quad_segs=32).intersection(box(-70, -18, z0, 80))
    if cap is not None:
        p = p.intersection(box(-70, -18, 0, cap))
    return p


# platform variant: the grip wraps the camera's side towards the rear, growing out of the plate's
# side edge (tangent at z = 6) to the full width at the grip
WRAP = [(X_L, 31.0), (X_L, 27.0), (-63.4, 21.0), (-62.0, 16.0), (-60.4, 11.8), (-58.9, 9.0),
        (-57.4, 7.4), (-55.6, 6.6), (-54.0, 6.6), (-54.0, 31.0)]   # flares out of the plate side from z = 6


def plan_outline(wrap=False):
    """traced outline, grown where the camera grip needs a MIN_WALL cover."""
    cover = pocket().buffer(MIN_WALL, quad_segs=32).intersection(box(-80, -21.0, Z0, 80))
    raw = Polygon(PLAN).union(cover)
    if wrap:
        raw = raw.union(Polygon(WRAP))
        raw = raw.buffer(6.0, quad_segs=32).buffer(-6.0, quad_segs=32)        # fill inside corners
        raw = raw.buffer(-1.5, quad_segs=32).buffer(1.5, quad_segs=32)         # soften outside ones
        return raw.intersection(box(X_L, -21.0, 5.0, 80))
    soft = smooth(raw, 5.0).union(raw.intersection(box(-80, 0, 0, Z0 + 3.0)))   # keep the joint square
    return smooth(soft, 1.0).intersection(box(X_L, -21.0, Z0, 80))


def base_ring(wrap=False):
    """the plan outline as N_RING points, counter-clockwise from the rear-inner corner, and
    the inward unit normal at each point."""
    xy = np.array(ring(plan_outline(wrap), N_RING + (100 if wrap else 0)), float)
    t = np.roll(xy, -1, axis=0) - np.roll(xy, 1, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], axis=1)                 # left of the tangent = inside
    return xy, n


def circ_smooth(v, sigma):
    k = np.arange(-int(3 * sigma) - 1, int(3 * sigma) + 2)
    w = np.exp(-0.5 * (k / sigma) ** 2)
    w /= w.sum()
    return sum(wi * np.roll(v, -ki) for wi, ki in zip(w, k))


def softmin(a, b, k=0.4):
    return -k * np.logaddexp(-a / k, -b / k)


def section(y, wrap=False):
    """base ring pulled in along its normals: waist + rounded bottom, nothing at the joint with
    the side plate, never closer than MIN_WALL to the camera pocket."""
    xy, n = base_ring(wrap)
    free = np.clip((xy[:, 1] - 30.0) / 6.0, 0, 1)
    free = free * free * (3 - 2 * free)                        # 0 along the joint, 1 from z = 36
    waist = WAIST_DEPTH * np.exp(-0.5 * ((y - WAIST_Y) / WAIST_SIGMA) ** 2)
    yc = Y_BOT + BOTTOM_R
    bottom = BOTTOM_R - np.sqrt(max(BOTTOM_R ** 2 - (yc - y) ** 2, 0.0)) if (BOTTOM_R and y < yc) else 0.0
    if y >= 0:
        cap = next((c for y0, y1, c in POCKET_BANDS if y0 <= y < y1), None)
        pk = pocket(cap).exterior
        allowed = np.array([pk.distance(Point(p)) for p in xy]) - MIN_WALL - 0.1
        allowed = np.maximum(allowed, 0.0)
        inside = np.array([pocket(cap).contains(Point(p)) for p in xy])
        allowed[inside] = 0.0
    else:
        allowed = np.full(len(xy), 1e3)
    d = softmin(waist * free, allowed) + bottom * free
    d = np.minimum(circ_smooth(np.maximum(d, 0.0), 1.5), np.maximum(allowed, 0) + bottom)
    pts = xy + n * d[:, None]
    return [[round(float(x), 3), round(float(z), 3)] for x, z in pts]


# variant on the untouched downloaded plate (a7c_original_aligned.stl from platform_hybrid.py):
# from its bottom up, and wide enough at the bottom to cover the plate's own grip lobe
ORIGINAL_Y = [-17.0, -14.0, -11.0, -8.0, -5.0, -2.0, 2.0, 6.0, 10.0, 14.0, 18.5, 30.0, 37.0, 42.0, 47.0, 52.0, 57.0, 63.0, 66.0]
LOBE_COVER = 1.5


def original_lobe(y):
    import trimesh
    from shapely.ops import unary_union
    m = trimesh.load(HERE / 'a7c_original_aligned.stl')
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return None
    p2, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, y], [0, 0, 0, 1]], float))
    u = unary_union([Polygon(g.exterior) for g in p2.polygons_full])
    return u.intersection(box(-80, -21.0, Z0, 80))      # its grip part only


def section_original(y):
    pts = section(min(max(y, -9.5), 80), wrap=True)
    lobe = original_lobe(min(max(y, -16.9), 17.5)) if y < 18.0 else None
    if lobe is None or lobe.is_empty:
        return pts
    n = len(pts)
    poly = Polygon(pts).union(lobe.buffer(LOBE_COVER, quad_segs=16))
    poly = poly.buffer(3.0, quad_segs=16).buffer(-3.0, quad_segs=16)          # blend, no corners
    poly = Polygon(poly.exterior) if poly.geom_type == 'Polygon' else max(poly.geoms, key=lambda g: g.area)
    return ring(poly.intersection(box(X_L - 6, -21.0, -5, 80)), n)


def ring(poly, n=36):
    """n points round the outline, counter-clockwise, starting at the rear-inner corner."""
    poly = orient(poly, 1.0)
    ext = poly.exterior
    pts = [ext.interpolate(i / n, normalized=True) for i in range(n)]
    xy = np.array([[p.x, p.y] for p in pts])
    start = int(np.argmin(np.hypot(xy[:, 0] - X1, xy[:, 1] - Z0)))
    xy = np.roll(xy, -start, axis=0)
    return [[round(float(x), 3), round(float(z), 3)] for x, z in xy]


# ---- cage grip, re-measured on the four-view product photo -----------------------------------
# Plan outline: the grip's silhouette on the bottom view (scaled to the 140 mm width).
PLAN_CAGE = [(X_L, Z0), (X_L, 33.0), (-63.6, 36.0), (-62.7, 39.0), (-61.4, 42.0), (-60.1, 45.0),
             (-58.7, 48.0), (-57.0, 51.0), (-55.2, 54.0), (-52.2, 57.0), (-49.0, 58.2), (-45.0, 58.6),
             (-39.0, 58.6), (-37.0, 58.2), (-35.0, 57.3), (-33.0, 53.3), (-31.0, 49.4), (-29.0, 45.5),
             (-26.0, 40.0), (X1, 33.0), (X1, Z0)]
# Front profile: the grip's front-most z at each height on the grip-side view. The photo's
# plateau (57.9) is the plan's 58.6, so only the drop below the plateau is used.
FRONT_PHOTO = [(-8.6, 53.7), (-6.9, 55.5), (-5.1, 56.2), (-3.4, 56.5), (-1.6, 56.9), (0.1, 57.2),
               (1.9, 57.6), (5.4, 57.6), (7.1, 57.9), (24.6, 57.9), (26.3, 57.6), (28.1, 57.2),
               (29.8, 56.9), (31.6, 56.2), (33.3, 55.5), (35.1, 54.4), (36.8, 53.0), (38.6, 52.0),
               (40.3, 51.6), (42.1, 51.3), (43.8, 51.3), (45.6, 51.6), (47.3, 52.0), (49.1, 52.7),
               (50.8, 53.4), (52.6, 54.4), (54.3, 55.8), (56.1, 56.5), (57.8, 56.5), (59.6, 56.5),
               (61.3, 55.5)]
PHOTO_PLATEAU = 57.9
CAGE_Y = [Y_BOT, -6.0, -3.0, 1.0, 6.0, 12.0, 20.0, 26.0, 30.0, 33.0, 36.0, 39.0, 42.0, 45.0,
          48.0, 51.0, 54.0, 57.0, 60.0, 63.0, 66.0]
CAGE_WALL = 1.2           # minimum wall over the camera grip (pocket gap not included)
CAGE_BLENDER_BOTTOM_R = 3.0   # the Blender loft rounds the bottom edge itself


def camera_sections():
    """per-height camera grip outlines (camera_grip_sections.py), or None without the file."""
    f = HERE / 'a7c_camera_grip_sections.json'
    if not f.exists():
        return None
    from shapely.ops import unary_union
    out = []
    for s in json.loads(f.read_text())['sections']:
        out.append((s['y'], unary_union([Polygon(p).buffer(0) for p in s['polys']])))
    return out


CAMY = camera_sections()


def camera_at(y0, y1):
    """the camera grip over a height band: every section in it plus the nearest ones outside."""
    from shapely.ops import unary_union
    ys = np.array([y for y, _ in CAMY])
    lo = max(int(np.searchsorted(ys, y0)) - 1, 0)
    hi = min(int(np.searchsorted(ys, y1, side='right')), len(ys) - 1)
    return unary_union([CAMY[i][1] for i in range(lo, hi + 1)])


def biggest(p):
    return p if p.geom_type == 'Polygon' else max(p.geoms, key=lambda g: g.area)


def pocket_cage(y0, y1):
    return camera_at(y0, y1).buffer(GAP, quad_segs=16).intersection(box(-70, -18, 24.0, 80))


def front_drop(y):
    ys, zs = zip(*FRONT_PHOTO)
    d = PHOTO_PLATEAU - np.interp(y, ys, zs)
    if y < ys[0]:                                # below the traced profile: carry its slope on
        d += (ys[0] - y) * (zs[1] - zs[0]) / (ys[1] - ys[0])
    if y < Y_BOT + CAGE_BLENDER_BOTTOM_R:       # part of the bottom rounding the loft adds itself
        r = CAGE_BLENDER_BOTTOM_R
        d -= r - np.sqrt(max(r * r - (Y_BOT + r - y) ** 2, 0.0))
    return max(d, 0.0)


def section_cage(y):
    """plan outline with its front compressed in z so the front-most point follows the photo's
    side profile, the waist pulled round the sides, then grown wherever the wall over the camera
    grip at this height would be thinner than CAGE_WALL."""
    plan = Polygon(PLAN_CAGE)
    xy = np.array(ring(smooth(plan, 1.0).intersection(box(X_L, -21.0, Z0, 80)), 4 * N_RING), float)
    z_front = max(z for _, z in PLAN_CAGE)
    zc = 32.0
    k = (z_front - front_drop(y) - zc) / (z_front - zc)
    xy[:, 1] = np.where(xy[:, 1] > zc, zc + (xy[:, 1] - zc) * k, xy[:, 1])
    t = np.roll(xy, -1, axis=0) - np.roll(xy, 1, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], axis=1)                 # inward
    side = np.clip((np.abs(n[:, 0]) - 0.3) / 0.5, 0, 1)        # left face and lens-side face
    free = np.clip((xy[:, 1] - 30.0) / 6.0, 0, 1)
    free = free * free * (3 - 2 * free)
    waist = WAIST_DEPTH * np.exp(-0.5 * ((y - WAIST_Y) / WAIST_SIGMA) ** 2)
    xy = xy + n * (circ_smooth(side * free, 6.0) * waist)[:, None]
    poly = Polygon(xy).buffer(0)
    # below y = 2 the camera's grip bottom is rounded off: cover its full footprint at y = 2..4
    # instead, so the grip carries straight on down to the base
    pk = pocket_cage(y - 1.0, y + 1.0) if y > 3.0 else pocket_cage(2.0, 4.0)
    if not pk.is_empty:
        cover = pk.buffer(CAGE_WALL + 0.1, quad_segs=32).intersection(box(-80, -21.0, Z0, 80))
        poly = poly.union(cover)
        poly = poly.buffer(1.5, quad_segs=16).buffer(-1.5, quad_segs=16)   # blend the bumps in
    poly = biggest(poly.intersection(box(X_L, -21.0, Z0, 80)))
    return ring_star(poly, CAGE_N)


CAGE_N = 96                      # points per cage section
CAGE_CENTRE = (-43.0, 40.0)      # every cage section is star-shaped about this point


def ring_star(poly, n):
    """n points round the outline at fixed angles about CAGE_CENTRE, counter-clockwise from the
    rear-inner corner's direction: the same index is the same place on every section, so the
    loft does not twist."""
    from shapely.geometry import LineString
    cx, cz = CAGE_CENTRE
    a0 = np.arctan2(Z0 - cz, X1 - cx)
    out = []
    for k in range(n):
        a = a0 + 2 * np.pi * k / n
        ray = LineString([(cx, cz), (cx + 200 * np.cos(a), cz + 200 * np.sin(a))])
        hit = ray.intersection(poly.exterior)
        pts = [hit] if hit.geom_type == 'Point' else list(getattr(hit, 'geoms', []))
        p = max(pts, key=lambda q: (q.x - cx) ** 2 + (q.y - cz) ** 2)
        out.append([round(float(p.x), 3), round(float(p.y), 3)])
    return out


def pockets_cage():
    """the camera pocket in 1.5 mm bands, each the camera grip over the band plus GAP."""
    ys = [y for y, _ in CAMY]
    bands = []
    for i, y in enumerate(ys):
        y0 = -0.3 if i == 0 else (ys[i - 1] + y) / 2
        y1 = 80.0 if i == len(ys) - 1 else (y + ys[i + 1]) / 2
        p = biggest(pocket_cage(y0, y1))
        bands.append({'y0': round(y0, 2), 'y1': round(y1, 2), 'pts': ring(p, 80)})
    return bands



def main():
    data = {
        'note': 'generated by grip_sections.py; (x, z) in mm, cage coordinates',
        # the cage grip follows the photo; with the camera sections its pocket follows the camera
        # height by height (without them: the older single-outline grip)
        'sections': ([{'y': y, 'pts': section_cage(y)} for y in CAGE_Y] if CAMY else
                     [{'y': y, 'pts': section(y)} for y in SECTION_Y]),
        'pockets': (pockets_cage() if CAMY else
                    [{'y0': y0, 'y1': y1, 'pts': ring(pocket(c), 60)} for y0, y1, c in POCKET_BANDS]),
        'sections_original': ([{'y': y, 'pts': section_original(y)} for y in ORIGINAL_Y]
                              if (HERE / 'a7c_original_aligned.stl').exists() else []),
        # pocket for the variant on the original plate: from its bottom, the plate fills the rest
        'pockets_original': [{'y0': (-17.5 if k == 0 else y0), 'y1': y1, 'pts': ring(pocket(c, z0=-8.0), 80)}
                             for k, (y0, y1, c) in enumerate(POCKET_BANDS)],
        # the platform variant also wraps the camera's side back to the rear edge
        'sections_platform': [{'y': y, 'pts': section(y, wrap=True)} for y in SECTION_Y],
        'pockets_side': [{'y0': y0, 'y1': y1, 'pts': ring(pocket(c, z0=-8.0), 80)}
                         for y0, y1, c in POCKET_BANDS],
    }
    (HERE / 'grip_sections.json').write_text(json.dumps(data, indent=1))
    for s in data['sections']:
        p = Polygon(s['pts'])
        print(f"y {s['y']:6.1f}  front z {max(z for _, z in s['pts']):5.1f}  area {p.area:7.1f}")


if __name__ == '__main__':
    main()
