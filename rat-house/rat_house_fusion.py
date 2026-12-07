"""Winter house for two rats under the cage ladder: block walls and a fish-scale roof
(Fusion API script).

Run it in Fusion (Utilities → Scripts, or through the Fusion MCP). It adds four bodies, the
parts printed in four colours, to the active design (the root of a part design) and replaces
the ones an earlier run made:

  Walls — upright walls, open at the bottom: the house stands on the cage's mesh floor with a
          cloth under it. Laid in snow blocks; the door is an arch in the angled back wall at
          the narrow end. A lip runs round the rim; the end walls have recesses for the snaps.
  Roof  — one shell over the roof, the 45° slope at the low end and the smooth bend between
          them, overhanging the walls, all its edges rounded so nothing is sharp, shingled with
          fish scales. A groove under it takes the walls' lip; two tongues snap into the walls.
  Vent  — a brick ring at the roof's highest corner, its spigot pressed into the roof.
  Arch  — the door's frame: wedge blocks outside, a jamb lining the opening and a flange sunk
          flush inside; it slides up into the opening from below and stands on the floor.
  Cap, Cap posts — a mushroom cap over the vent on four posts.
  Bolts, Spacer nuts, Wing nuts — fix the house to the cage's bars at two points.

The roof plane rises towards the high end and towards the front just enough to keep its edge
over the angled wall level, so its highest point is the corner with the vent: warm, moist air
that rises off the rats slides along the ceiling to it and out.

Blocks: horizontal courses, equal blocks on every straight wall, staggered by half a block, one
block or two halves round each R30 corner, up to the roof and the slope (a block they cut is
laid if MIN_PART of it shows). Fish scales, a light texture: rows along the level direction of
each slab, staggered by half a scale; each scale is a thin plate thickest at its rounded,
bevelled lower edge and thinning upwards under the row above. The slabs sit under their scales
so the scales' tops stay on the roof plane and the ladder's line.

Millimetres, Z up. The front wall is at y = 0, the low end (45° slope, under the ladder)
at x = -EXTEND, the high end at x = L; the back wall is angled, from y = W_LOW at x = 0 to
y = W_HIGH at x = L. The raw shapes are intersections of half-spaces (TemporaryBRepManager),
rounded with fillet features, then copied back and cut; only the final bodies stay in the
timeline, in one base feature.

Set OUT_DIR to export the print-oriented STLs there; leave it empty to skip.
"""
import math
import os
import adsk.core
import adsk.fusion

# --- sizes, mm -----------------------------------------------------------------------
L = 240.0                   # x of the high end
W_LOW, W_HIGH = 100.0, 222.0  # depth of the angled back wall's line at x = 0 and at x = L
H_LOW = 100.0               # height of the 45° slope's line at x = 0 (the ladder)
EXTEND = 8.0                # the low end wall stands this far past x = 0, under the ladder, with the
                            # slope and the back wall kept on their lines; the roof overhangs it by
                            # LOW_OVERHANG, so the whole is 254 mm long and fits a 256 mm bed
SHELF_Z = 200.0             # underside of the cage's second floor above the house
BACK_EDGE_Z = 148.0         # the roof's top along the angled back wall is level at this height
T = 6.0                     # walls: print with 3 walls and 15 % gyroid, the infill is the insulation
T_LID = 7.0                 # roof slab under the scales

R_CORNER = 30.0             # vertical corners
OVERHANG = 6.0              # the roof and the slope stand out over the walls by this much
ROOF_FOOT = 1.0             # the roof's front edge is cut flat this deep: it stands on it to print
# it prints standing 214 mm tall on that edge, its centre of mass only 4 mm inside the chord of its
# curved foot: thin fins stand on the plate inside its curve and hold it by small tabs, broken off
# after printing (the marks are on the ceiling, inside)
PROP_X = (50.0, 115.0, 180.0)   # where the fins stand along the roof
PROP_T = 1.6                # fin thickness
PROP_H = 110.0              # how high up the roof they hold it
PROP_D = 50.0               # how far their foot reaches in under the ceiling
PROP_GAP = 0.5              # between a fin's edge and the ceiling, bridged by the tabs
PROP_TABS = (12.0, 32.0, 52.0, 72.0, 92.0)   # tabs along that edge (y, up the print)
LOW_OVERHANG = 6.0          # ... and the slope over the low end wall
R_LID = 3.0                 # every edge of the roof
N_ARC = 6                   # the roof bends into the slope in an arc of this many rows of scales:
                            # the scales lie on N_ARC planes tangent to a circle (its radius follows)
ARC_STEP = 1.0              # the shell itself bends in facets of about this many degrees: smooth

# snow blocks on the walls
TEX_D = 1.6                 # groove depth
TEX_W = 2.0                 # groove width
COURSE = 26.0               # course height
BLOCK = 46.0                # block length, about: each wall takes a whole number of blocks
MIN_PART = 6.0              # a block cut by the roof or the slope is laid if this much of it shows

# fish scales
SH_T = 1.2                  # scale thickness at its lower edge: a light texture
LIP_UP = 1.2                # the rounded lip round the roof's edge stands this much above the scales,
                            # so their cut ends stop against it cleanly, as at the vent
SH_TOP = 0.2                # ... where the row above starts to cover it
SH_R = 12.0                 # scale radius: 24 mm wide
SH_ROW = 14.0               # row pitch up the slope
SH_BEVEL = 0.5              # the rounded lower edge leans in by this much: no sharp lip
SH_KEEP = -1.0              # every scale is laid and trimmed at the lip: no gaps or steps at the edge
GRADUAL = False             # True: the slope gets its own lay, rows along its bottom edge, the scales
                            # facing down it, and a smooth strip covers the seam where it meets the bend
SEAM_W = 8.0                # that strip's width
LAYS = [(45.0, 0.0, '', True),            # the scales' lay: rows this many degrees off the bend,
         (45.0, -300.0, '_smooth', False)]  # facing the far corner by the door ('bend': along the
                            # bend; 'diagonal': across the line from the vent to that corner);
                            # several variants build side by side, each (lay, shift along y, suffix
                            # of its bodies and files, blocks on the walls or plain walls). A plain
                            # variant differs only in its walls, so only they are exported for it

# bricks on the vent
V_COURSE = 4.6              # course height
V_BRICKS = 16               # bricks round a course
V_GROOVE_W = 0.8
V_GROOVE_D = 0.6


# door: an arch in the angled back wall, framed by wedge blocks
DOOR_S = 54.0               # centre, as x along the wall, at the narrow end, its frame clear of the corner
DOOR_W = 72.0               # an adult rat needs about 7 cm
DOOR_H = 85.0               # floor to the top of the arch
PORTAL_W = 14.0             # the ring of wedge blocks round it
PORTAL_OUT = 1.5            # how far it stands out of the wall: a light relief that prints clean
PORTAL_BLOCKS = 11

# vent at the roof's highest point
PIPE_ID = 32.0              # bore: sets the airflow (about 0.25–0.35 m³/h at 3–5 K)
VENT_R_BASE = 25.0
VENT_R_TOP = 21.0
SHELF_GAP = 12.0            # sets the roof's height: its top plane is VENT_ABOVE under this level
VENT_REF = SHELF_Z - SHELF_GAP
VENT_ABOVE = 14.0
PIPE_TOP = VENT_REF - 6.0   # the vent's ring top, low enough for its cap under the shelf
PIPE_XY = (214.0, 26.0)     # in the high front corner: its bore takes in the top of the ceiling
VENT_COLLAR = 3.0           # bare roof round the vent
# The roof's top (the scales' lower edges) is the plane z = Z_APEX - K_X (L - x) - K_Y y. It is
# level along the back wall's line (K_Y = K_X / that line's slope), at BACK_EDGE_Z there and
# VENT_ABOVE under the vent top, so it rises towards the high end and the front.
_S = (W_HIGH - W_LOW) / L
K_X = (VENT_REF - VENT_ABOVE - BACK_EDGE_Z) / (PIPE_XY[0] + (W_LOW - PIPE_XY[1]) / _S)
K_Y = K_X / _S
Z_APEX = BACK_EDGE_Z + K_X * L + K_Y * W_LOW

# the vent's cap: keeps what falls through the mesh shelf above out of the vent, and the rats'
# heads; the air leaves sideways through the gap under it
CAP_STYLE = 'dome'          # 'dome' (a mushroom) or 'cone' (a low cone shingled like the roof)
CAP_CONCEPTS = False        # also build both styles side by side in front of the house
CAP_GAP = 8.0               # ring top to the cap's flat middle underneath: 2π·16·8 = 8 cm², as the bore
CAP_TOP = SHELF_Z - 3.0     # 3 mm under the shelf
CAP_R = 24.0                # over the ring's top (R21) by 3 mm
CAP_EDGE = 1.5              # the cone's rim thickness; the mushroom's rim is CAP_EDGE - 0.3
CAP_LIP = 6.5               # the mushroom's solid rim hangs down to this far over the ring
CAP_UNDER_R = 20.5          # inside it, the mushroom is flat underneath, at least 1.8 mm thick
CAP_SH_R = 3.5              # the cone's scales
CAP_SH_ROW = 4.2
CAP_SH_T = 0.6
CAP_POST_D = 3.5            # four posts carry the cap, in holes in the ring's top
CAP_POST_FLOOR = 1.0        # the posts' holes in the ring go down to this far over its seat on the roof
CAP_SLEEVE = 1.2            # wall of the sleeves round the posts under the cap
CAP_CH = 0.6                # chamfers on the posts' ends: 0.6 high, but at the foot they print on
CAP_FOOT_CH = 0.3           # only 0.3 in, so they stand on Ø2.9
CAP_SKIN = 1.2              # the cap over the posts' holes

# locating pins in the middle of the wall rim, holes under the roof
# Clearances on the radius, from the fit test (fit_test_fusion.py) printed on the Bambu P2S in
# PETG, 0.2 mm layers. Ø3.5 pin: 0 does not go in, 0.05 tight press, 0.10 slides in snug,
# 0.15+ falls through. Ø12 pin: 0 pressed in by hand, 0.05 slides in snug, 0.10 falls through.
POST_FIT = 0.05             # the cap's posts: pressed in tight, they hold the cap
ARCH_FIT = 0.05             # the arch's jamb in the door: slides in snug, no play

# the roof on the walls: a lip round the whole rim fits a groove under the roof (it locates the
# roof and closes the joint against draughts), and two tongues snap into the end walls
RIM_LIP_IN = 2.2            # the lip starts this far in from the wall's outer face
RIM_LIP_W = 1.6
RIM_LIP_H = 3.5             # standing above the rim, measured upright
GROOVE_FIT = 0.15           # clearance each side of the lip
GROOVE_EXTRA = 0.4          # the groove is this much deeper than the lip
GROOVE_STRAIGHT = 1.5       # along the front and back, the groove's walls are straight this far up
                            # (where the lip's ribs bear) and widen at 45° above: there they face
                            # down when the roof prints standing on its front edge
SNAP_W = 12.0               # tongue width at its tip (it widens to the root at 45° each side)
SNAP_T = 2.2                # tongue thickness
SNAP_L = 16.0               # tongue length below the ceiling
SNAP_E = 0.6                # how far its hook stands out into the wall's recess (strain at the
                            # root about 1 %: safe for a PLA roof)
SNAP_R = 2.0                # the tongue's root is rounded all round, so the bending load is not
SNAP_R_WALL = 1.2           # on a sharp corner at the roof: SNAP_R on the inner side, less on the
                            # side by the wall (half as much under the 45° slope, where the corner
                            # is sharp), which a relief in the wall's top clears
SNAP_FIT = 0.15             # gap between tongue and wall

# separate parts
SPIGOT_R = PIPE_ID / 2 + 2.5   # the vent's spigot, pressed into a hole in the roof
SPIGOT_FIT = 0.10           # the spigot's hole is this much wider on the radius (it would slip
SPIGOT_RIB = 0.2            # through); six ribs on the spigot stand out this far and crush 0.1
LIP_RIB = 0.2               # crush ribs on the rim's lip, both faces, in the groove's GROOVE_FIT:
                            # 0.05 mm of crush each, so the roof sits without play
SNAP_PRELOAD = 0.1          # the snaps' recesses are this much low, so the hooks pull the roof
                            # down onto the rim instead of leaving it free to lift

# fixing the house to the cage's bars: it stands in a corner of the cage, its front wall and
# its high end against the bars. At two points a printed bolt goes out through a slot in the
# wall, between two bars, and a printed wing nut with a washer under it, wide enough to bear on
# the bars either side, pulls it tight from outside the cage. The bolt's head lies flush in a pocket on the inside, a
# square neck under it keeps it from turning, and the slot lets it slide SLOT_SHIFT either
# way to find a gap between the bars, whose pitch varies.
MOUNTS = [('front', 120.0), ('high', 111.0)]   # wall, position along it: one on each wall
MOUNT_Z = 39.0              # height: in the middle of the second course of blocks
# the thread is our own, not a standard one: a TR12x3 printed upright sags on its 15° lower
# flanks and binds. This one has 45° flanks, so both the bolt (standing) and the nut (lying)
# print them without support, and is drawn with room for the print's sag and layer steps
THREAD_P = 3.0              # pitch
THREAD_H = 1.2              # depth of the ridge
THREAD_CREST = 0.3          # flat on its crest
THREAD_FIT = 0.3            # the nut's thread is the bolt's moved out this far on the radius:
                            # 0.21 mm between the flanks, 0.3 at crest and root. From the thread
                            # test (thread_test_fusion.py): 0.3 turns easily by hand, no play
BOLT_D = 12.0
HEAD = (40.0, 20.0, 2.0, 4.0)   # the bolt's head plate: length, height, thickness, corner radius
NECK = 12.0                 # square neck
SLOT_SHIFT = 9.0            # the slot lets the bolt move this far either way along the wall
BAR_D = 2.5                 # the cage's bars
SPACER_T = OVERHANG + 1.5   # the spacer nut, between the wall and the bars: the roof overhangs the
                            # walls by OVERHANG, so the wall must stand that far off the bars and more
NUT_H = 9.0                 # the nut: a hub round the thread this high (3 turns of thread),
NUT_HUB_D = 20.0
NUT_D = 40.0                # a thin rim this wide,
NUT_RIM = (2.4, 5.5)        # its wall and height,
NUT_WASHER = 2.4            # a solid disc under it all, NUT_D across: it bears on the bars either
                            # side of the bolt (at ~18 mm pitch, two each side) like a washer
NUT_SPOKES = (3, 3.0)       # and spokes between them, their number and width; open between
NUT_GRIPS = 15              # small scallops round the rim for the fingers
NUT_GRIP_R = 1.6
NUT_CH = 0.8                # chamfers on the top edges
MOUNT_FIT = 0.3             # play round the neck in the slot and the head in its pocket
JAMB = 2.4                  # the arch's jamb lines the door opening, pressed into the wall
PORTAL_T = 2.5              # the arch's face ring, standing on the wall
PORTAL_GROOVE = 1.0         # joints between its wedge blocks
PORTAL_IN = 3.0             # the inner flange: a 45° bevel round the jamb's inner end, sunk flush
                            # into a matching bevel on the opening's inner edge
JAMB_GROOVE = 0.8           # the same joints on the jamb's inner face

BED_TURN = 0.0              # walls STL turned this much about z to fit the bed
OUT_DIR = ''                # e.g. r'V:\\dev\\3d-models\\rat-house'

FEATURE_NAMES = ('Rat house', 'Rat house smooth', 'Rat house smooth zones', 'Rat house roof props', 'Door frame rounding', 'Rat house diagonal', 'Rat house diagonal 45', 'Vent cap concepts')
BRICKS = True               # set per variant from LAYS: snow blocks on the walls
PARTS = ('Walls', 'Roof', 'Vent', 'Arch', 'Cap', 'Cap posts', 'Bolts', 'Spacer nuts', 'Wing nuts')

# --- geometry helpers (mm in, cm to the API) ------------------------------------------
BIG = 2000.0


def P(x, y, z):
    return adsk.core.Point3D.create(x / 10, y / 10, z / 10)


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def perp_pair(n):
    a = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = unit(cross(n, a))
    return u, cross(n, u)


def add(p, v, s=1.0):
    return (p[0] + v[0] * s, p[1] + v[1] * s, p[2] + v[2] * s)


# planes as (point, outward unit normal); the solid side is (q - p)·n <= 0
def plane(p, n):
    return (p, unit(n))


def shifted(pl, d):
    """The same plane moved d mm against its normal (into the solid)."""
    p, n = pl
    return (add(p, n, -d), n)


def flipped(pl):
    p, n = pl
    return (p, (-n[0], -n[1], -n[2]))


FRONT = plane((0, 0, 0), (0, -1, 0))
BACK = plane((0, W_LOW, 0), (-(W_HIGH - W_LOW) / L, 1, 0))
LOW_END = plane((-EXTEND, 0, 0), (-1, 0, 0))
HIGH_END = plane((L, 0, 0), (1, 0, 0))
FLOOR = plane((0, 0, 0), (0, 0, -1))
ROOF = plane((L, 0, Z_APEX), (-K_X, K_Y, 1))     # top of the roof's scales
CHAMFER = plane((0, 0, H_LOW), (-1, 0, 1))       # top of the slope's scales: the ladder's line
SIDES = [FRONT, BACK, LOW_END, HIGH_END]
ROOF_BASE = shifted(ROOF, SH_T + LIP_UP)         # the roof slab's top, under the scales (ROOF: the lip's top)
SLOPE_BASE = shifted(CHAMFER, SH_T + LIP_UP)     # the slope slab's top, under its scales (CHAMFER: the lip's top)
INNER_ROOF = shifted(ROOF_BASE, T_LID)           # ceiling, and the split between walls and roof
SLOPE_UNDER = shifted(SLOPE_BASE, T_LID)         # underside of the slope slab


def line_point(pa, pb):
    """A point on the line where two planes meet."""
    (p1, n1), (p2, n2) = pa, pb
    d1, d2 = dot(n1, p1), dot(n2, p2)
    k = dot(n1, n2)
    den = 1 - k * k
    a1, a2 = (d1 - d2 * k) / den, (d2 - d1 * k) / den
    return add(add((0, 0, 0), n1, a1), n2, a2)


def chamfer_plane(pa, pb, c):
    """Plane that cuts the edge of planes pa, pb (solid on their inner sides) c mm along each."""
    (p1, n1), (p2, n2) = pa, pb
    p = line_point(pa, pb)
    m = unit(add(n1, n2))
    e = cross(n1, n2)
    t1 = unit(cross(e, n1))
    if dot(t1, n2) > 0:
        t1 = (-t1[0], -t1[1], -t1[2])                    # along face 1, away from the edge
    return (add(p, m, c * dot(t1, m)), m)


def arc_facets():
    """The bend between the slope and the roof: N_ARC planes tangent to a circle that touches
    both, at even steps of angle, each facet SH_ROW wide. Returns them (slope side first) and R."""
    nc, nr = SLOPE_BASE[1], ROOF_BASE[1]
    phi = math.acos(dot(nc, nr))
    step = phi / (N_ARC + 1)
    r = SH_ROW / (2 * math.tan(step / 2))
    m = unit(add(nc, nr))
    centre = add(line_point(ROOF_BASE, SLOPE_BASE), m, -r / math.cos(phi / 2))
    res = []
    for k in range(1, N_ARC + 1):
        a = k * step
        n = unit(add(add((0, 0, 0), nc, math.sin(phi - a)), nr, math.sin(a)))
        res.append(plane(add(centre, n, r), n))
    return res, r


ARC_BASES, R_ARC = arc_facets()                  # the planes the bend's scales lie on


def arc_fine():
    """The shell's bend: planes tangent to the same circle every ARC_STEP degrees or so."""
    nc, nr = SLOPE_BASE[1], ROOF_BASE[1]
    phi = math.acos(dot(nc, nr))
    n = max(1, int(round(math.degrees(phi) / ARC_STEP)) - 1)
    step = phi / (n + 1)
    m = unit(add(nc, nr))
    centre = add(line_point(ROOF_BASE, SLOPE_BASE), m, -R_ARC / math.cos(phi / 2))
    res = []
    for k in range(1, n + 1):
        a = k * step
        nn = unit(add(add((0, 0, 0), nc, math.sin(phi - a)), nr, math.sin(a)))
        res.append(plane(add(centre, nn, R_ARC), nn))
    return res


ARC_FINE = arc_fine()
TOPS = [ROOF_BASE] + ARC_FINE + [SLOPE_BASE]       # the shell's top under the scales
UNDERS = [INNER_ROOF] + [shifted(pl, T_LID) for pl in ARC_FINE] + [SLOPE_UNDER]
LAY_TOPS = TOPS                                    # the scales fold over the same 1° facets


def roof_z(pl, x, y):
    """z of a plane at (x, y)."""
    (px, py, pz), (nx, ny, nz) = pl
    return pz - (nx * (x - px) + ny * (y - py)) / nz


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    tbm = adsk.fusion.TemporaryBRepManager.get()
    remove_previous(design)
    comp = new_component(design, 'Rat house')
    global BRICKS
    for lay, dy, suffix, BRICKS in LAYS:
        parts, air, z_in = build(design, comp, tbm, lay)
        extras = parts.pop('extras', [])
        prints = parts.pop('print', {})
        zones = parts.pop('smooth', None)
        props = parts.pop('props', None)
        if dy:
            t = adsk.core.Matrix3D.create()
            t.translation = adsk.core.Vector3D.create(0, dy / 10, 0)
            for b in (zones, props):
                if b is not None:
                    tbm.transform(b, t)
        if dy:
            t = adsk.core.Matrix3D.create()
            t.translation = adsk.core.Vector3D.create(0, dy / 10, 0)
            for b in parts.values():
                tbm.transform(b, t)
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        for name in PARTS:
            comp.bRepBodies.add(parts[name], bf)
        bf.finishEdit()
        bf.name = 'Rat house' + suffix.replace('_', ' ')
        if bf.bodies.count != len(PARTS):
            raise RuntimeError('expected %d parts, got %d bodies' % (len(PARTS), bf.bodies.count))
        bodies = {}
        for i, name in enumerate(PARTS):
            b = bf.bodies.item(i)
            b.name = name + suffix.replace('_', ' ')
            bodies[name] = b
        colour(design, bodies)
        if props is not None and BRICKS:
            pf = comp.features.baseFeatures.add()
            pf.startEdit()
            comp.bRepBodies.add(tbm.copy(props), pf)
            pf.finishEdit()
            pf.name = 'Rat house roof props'
            pf.bodies.item(0).name = 'Roof props' + suffix.replace('_', ' ')
        if zones is not None and not BRICKS:
            zf = comp.features.baseFeatures.add()
            zf.startEdit()
            comp.bRepBodies.add(tbm.copy(zones), zf)
            zf.finishEdit()
            zf.name = 'Rat house smooth zones'
            zb = zf.bodies.item(0)
            zb.name = 'Smooth zones' + suffix.replace('_', ' ')
            zb.isLightBulbOn = False
            if OUT_DIR:                               # in the walls' print frame: load both together
                wb = bodies['Walls'].boundingBox
                t = adsk.core.Matrix3D.create()
                t.translation = adsk.core.Vector3D.create(-wb.minPoint.x, -wb.minPoint.y, -wb.minPoint.z)
                z2 = tbm.copy(zones)
                tbm.transform(z2, t)
                tf_ = comp.features.baseFeatures.add()
                tf_.startEdit()
                comp.bRepBodies.add(z2, tf_)
                tf_.finishEdit()
                o = design.exportManager.createSTLExportOptions(tf_.bodies.item(0), os.path.join(OUT_DIR, 'rat_house_walls%s_smooth_zones.stl' % suffix.replace('_smooth', '')))
                design.exportManager.execute(o)
                tf_.deleteMe()
        if extras:
            ef = comp.features.baseFeatures.add()
            ef.startEdit()
            for _, _, b in extras:
                comp.bRepBodies.add(b, ef)
            ef.finishEdit()
            ef.name = 'Vent cap concepts'
            for i, (nm, kind, _) in enumerate(extras):
                ef.bodies.item(i).name = nm
                colour(design, {kind: ef.bodies.item(i)})
        print(lay, ', '.join('%s %.1f cm3' % (k, b.volume) for k, b in bodies.items()),
              '| air inside, litres', round(air / 1000, 2), '| vent inlet z', round(z_in, 1))
        if OUT_DIR:
            ex = {k: tbm.copy(prints[k]) if k in prints else tbm.copy(b) for k, b in bodies.items()}
            ex['Mounts'] = tbm.copy(prints['Mounts'])  # every fixing on one plate
            if props is not None:                     # the roof prints with its props
                tbm.booleanOperation(ex['Roof'], tbm.copy(props), adsk.fusion.BooleanTypes.UnionBooleanType)
            export(design, comp, ex, tbm, suffix,
                   names=PARTS + ('Mounts',) if BRICKS else ('Walls',))


COLOURS = {'Walls': ('Plastic - Matte (White)', 'Paint - Enamel Glossy (White)'),
           'Roof': ('Paint - Enamel Glossy (Red)', 'Plastic - Matte (Red)'),
           'Vent': ('Paint - Enamel Glossy (Yellow)', 'Plastic - Matte (Yellow)'),
           'Arch': ('Paint - Enamel Glossy (Blue)', 'Plastic - Matte (Blue)'),
           'Cap': ('Paint - Enamel Glossy (Green)', 'Plastic - Matte (Green)'),
           'Cap posts': ('Paint - Enamel Glossy (Yellow)', 'Plastic - Matte (Yellow)'),
           'Bolts': ('Paint - Enamel Glossy (Black)', 'Plastic - Matte (Black)'),
           'Spacer nuts': ('Paint - Enamel Glossy (Black)', 'Plastic - Matte (Black)'),
           'Wing nuts': ('Paint - Enamel Glossy (Black)', 'Plastic - Matte (Black)')}


def colour(design, bodies):
    """Each part its own colour in the design, as it will be printed (only for looking at)."""
    lib = adsk.core.Application.get().materialLibraries.itemByName('Fusion Appearance Library')
    if not lib:
        return
    for name, body in bodies.items():
        for cand in COLOURS.get(name, ()):
            try:
                src = lib.appearances.itemByName(cand)
            except Exception:
                src = None
            if src:
                ap = design.appearances.itemByName(src.name) or design.appearances.addByCopy(src, src.name)
                body.appearance = ap
                break


def build(design, comp, tbm, lay):
    """Walls and roof as temporary bodies, the roof's scales laid as `lay` says."""
    INTERSECT = adsk.fusion.BooleanTypes.IntersectionBooleanType
    UNION = adsk.fusion.BooleanTypes.UnionBooleanType
    CUT = adsk.fusion.BooleanTypes.DifferenceBooleanType

    def half(pl):
        p, n = pl
        u, v = perp_pair(n)
        return box(add(p, n, -BIG / 2), u, v, BIG, BIG, BIG)

    def convex(planes):
        body = half(planes[0])
        for pl in planes[1:]:
            tbm.booleanOperation(body, half(pl), INTERSECT)
        return body

    def cyl(a, b, r, r2=None):
        return tbm.createCylinderOrCone(P(*a), r / 10, P(*b), (r if r2 is None else r2) / 10)

    def box(c, ld, wd, l, w, h):
        return tbm.createBox(adsk.core.OrientedBoundingBox3D.create(
            P(*c), adsk.core.Vector3D.create(*ld), adsk.core.Vector3D.create(*wd), l / 10, w / 10, h / 10))

    def inset_prism(d):
        """Upright prism over the footprint with its rounded corners, d mm in from the outline
        (out from it for d < 0)."""
        cs = corners()
        parts = [convex([shifted(pl, R_CORNER) for pl in SIDES])]          # between the corner centres
        for side in SIDES:
            # a strip along this side, ending square to it at its two corner centres
            ends = [c for c, pair in cs if any(side is q for q in pair)]
            (ca, cb) = ends
            m = (ca[0] - cb[0], ca[1] - cb[1], 0.0)
            parts.append(convex([shifted(side, d), flipped(shifted(side, R_CORNER + 1.0)),
                                 plane((ca[0], ca[1], 0.0), m), plane((cb[0], cb[1], 0.0), (-m[0], -m[1], 0.0))]))
        for c, _ in cs:
            parts.append(cyl((c[0], c[1], -10), (c[0], c[1], 400), R_CORNER - d))
        return union_all(tbm, parts)

    s = (W_HIGH - W_LOW) / L
    along = unit((1, s, 0))
    up = (0, 0, 1)

    # --- raw shapes: walls (and a copy TEX_D inside them for the grooves), roof slab, inside --
    tops, unders = TOPS, UNDERS

    def walls_raw(d):
        return convex([shifted(pl, d) for pl in SIDES] + [FLOOR] + unders)

    # the roof: one shell T_LID thick over the roof, the transition facet and the slope, standing
    # out over the walls by OVERHANG (LOW_OVERHANG at the low end)
    out_sides = [shifted(FRONT, -OVERHANG), shifted(BACK, -OVERHANG), shifted(LOW_END, -LOW_OVERHANG),
                 shifted(HIGH_END, -OVERHANG)]
    top_planes = [ROOF] + [shifted(b, -(SH_T + LIP_UP)) for b in ARC_FINE] + [CHAMFER]   # the lip's top
    cap_raw = convex(out_sides + top_planes)
    tbm.booleanOperation(cap_raw, convex([shifted(pl, -50.0) for pl in SIDES] + unders), CUT)
    void_raw = convex([shifted(pl, T) for pl in SIDES] + [shifted(FLOOR, -5.0)] + unders)
    walls_o, walls_i, cap, void = rounded(design, comp, tbm, [walls_raw(0.0), walls_raw(TEX_D), cap_raw, void_raw])
    # the slab is rounded at the full height of slab and scales; inside its R_LID rounding it is
    # cut down to the scales' base, so the scales run up to the rounded lip, which is as high as
    # their thickest part: nothing hangs over the edge
    envelope = tbm.copy(cap)
    recess = convex([shifted(pl, -50.0) for pl in SIDES] + top_planes)
    tbm.booleanOperation(recess, convex([shifted(pl, -50.0) for pl in SIDES] + tops), CUT)
    tbm.booleanOperation(recess, inset_prism(-(OVERHANG - R_LID)), INTERSECT)
    tbm.booleanOperation(recess, half(shifted(LOW_END, -(LOW_OVERHANG - R_LID))), INTERSECT)
    tbm.booleanOperation(cap, recess, CUT)
    air = void.volume

    # --- snow blocks on the walls ------------------------------------------------------------
    # Courses up to the roof and the slope: a block they cut is laid if MIN_PART of it shows.
    ring = inset_prism(-5.0)
    tbm.booleanOperation(ring, inset_prism(20.0), CUT)
    cutters = []
    for k in range(0, 12):
        z0, z1 = k * COURSE, (k + 1) * COURSE
        bricks = [b for b in bricks_of(k % 2) if b[3] >= z0 + MIN_PART]
        if not bricks:
            break
        wedges = []
        for (p1, n1), (p2, n2), _, _ in bricks:
            t1, t2 = (-n1[1], n1[0], 0.0), (-n2[1], n2[0], 0.0)
            na = unit((n1[0] + n2[0], n1[1] + n2[1], 0.0))
            pm = ((p1[0] + p2[0]) / 2 - na[0] * 25, (p1[1] + p2[1]) / 2 - na[1] * 25, 0.0)
            wedges.append(convex([plane((p1[0], p1[1], 0), (-t1[0], -t1[1], 0)), plane((p2[0], p2[1], 0), t2),
                                  plane(pm, (-na[0], -na[1], 0))]))     # and only near its own wall
            for (px, py), (nx, ny) in ((p1, n1), (p2, n2)):
                cutters.append(box((px - nx * 5, py - ny * 5, (z0 + z1) / 2), (nx, ny, 0), (-ny, nx, 0), 40, TEX_W, z1 - z0))
        laid = union_all(tbm, wedges)
        tbm.booleanOperation(laid, tbm.copy(ring), INTERSECT)
        slabs = [box((100, 100, z1), (1, 0, 0), (0, 1, 0), 600, 600, TEX_W)]
        if k:
            slabs.append(box((100, 100, z0), (1, 0, 0), (0, 1, 0), 600, 600, TEX_W))
        sl = union_all(tbm, slabs)
        tbm.booleanOperation(sl, laid, INTERSECT)
        cutters.append(sl)
    grooves = union_all(tbm, cutters)
    skin = tbm.copy(walls_o)
    tbm.booleanOperation(skin, walls_i, CUT)
    tbm.booleanOperation(skin, grooves, INTERSECT)
    if BRICKS:
        tbm.booleanOperation(walls_o, skin, CUT)

    # --- fish scales -----------------------------------------------------------------------
    def scales(base, o, u, v, clip, v0=0.0, inside=None):
        """Rows of fish scales on the plane `base`: rows along u, stacked up the slope along v.
        The rows are counted across the whole roof as if it were unrolled: o lies v0 mm up from the
        roof's lowest line, where the lowest row's rounded edges sit. Clipped to the body `clip`;
        a scale of which less than SH_KEEP shows inside (the test `inside`) is left out."""
        n = base[1]
        k = (SH_T - SH_TOP) / (SH_ROW + SH_R)          # how fast a scale thins upwards
        # the clip region's extent in (u, v)
        bb = clip.boundingBox
        corners3 = [(x, y, roof_z(base, x, y)) for x in (bb.minPoint.x * 10, bb.maxPoint.x * 10)
                    for y in (bb.minPoint.y * 10, bb.maxPoint.y * 10)]
        us = [dot((c[0] - o[0], c[1] - o[1], c[2] - o[2]), u) for c in corners3]
        vs = [dot((c[0] - o[0], c[1] - o[1], c[2] - o[2]), v) for c in corners3]
        rows = []
        i0 = int(math.floor((min(vs) + v0 - SH_ROW - 2 * SH_R) / SH_ROW))
        i1 = int(math.ceil((max(vs) + v0 + SH_R) / SH_ROW)) + 1
        for i in range(max(i0, 0), i1):                  # no rows below the lowest line: a clean scalloped edge
            cv = SH_R + i * SH_ROW - v0
            off = (i % 2) * SH_R
            parts = []
            j0, j1 = int(math.floor(min(us) / (2 * SH_R))) - 1, int(math.ceil(max(us) / (2 * SH_R))) + 1
            for j in range(j0, j1):
                cu = j * 2 * SH_R + off
                c = add(add(o, u, cu), v, cv)
                if inside is not None and shown(c, u, v, inside) < SH_KEEP:
                    continue
                parts.append(box(add(add(c, v, (SH_ROW + SH_R) / 2), n, SH_T / 2), u, v,
                                 2 * SH_R, SH_ROW + SH_R, SH_T + 2))
                taper = SH_BEVEL * (SH_T + 2) / SH_T
                parts.append(cyl(add(c, n, -1.0), add(c, n, SH_T + 1.0), SH_R, SH_R - taper))
            if not parts:
                continue
            row = union_all(tbm, parts)
            # top: SH_T thick at the row's lower edge, thinning upwards
            low = add(add(o, v, cv - SH_R), n, SH_T)
            tbm.booleanOperation(row, half(plane(low, add(n, v, k))), INTERSECT)
            tbm.booleanOperation(row, half(flipped(shifted(base, 0.3))), INTERSECT)   # sits 0.3 into the base
            rows.append(row)
        field = union_all(tbm, rows)
        tbm.booleanOperation(field, clip, INTERSECT)
        return field

    def shown(c, u, v, inside):
        """The part of a scale's visible area (its rounded end and the band up to the next row)
        that lies inside."""
        n_in = n_all = 0
        g = 3.0
        du = -SH_R
        while du <= SH_R + 1e-6:
            dv = -SH_R
            while dv <= SH_ROW + 1e-6:
                if dv >= 0 or du * du + dv * dv <= SH_R * SH_R:
                    n_all += 1
                    if inside(add(add(c, u, du), v, dv)):
                        n_in += 1
                dv += g
            du += g
        return n_in / max(n_all, 1)

    poly = [c for c, _ in corners()]

    def in_outline(q, d):
        """(x, y) of q inside the footprint with its rounded corners, d mm in from the outline."""
        x, y = q[0], q[1]
        inside_poly = True
        best = 1e9
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            ex, ey = b[0] - a[0], b[1] - a[1]
            # the polygon runs counter-clockwise: inside is to the left of each edge
            if ex * (y - a[1]) - ey * (x - a[0]) < 0:
                inside_poly = False
            t = max(0.0, min(1.0, ((x - a[0]) * ex + (y - a[1]) * ey) / (ex * ex + ey * ey)))
            best = min(best, math.hypot(x - a[0] - ex * t, y - a[1] - ey * t))
        return inside_poly or best <= R_CORNER - d

    def in_clip(base, vent=False):
        """Test for a point (its x, y) on the roof inside the scales' edge (inside the trim
        band); with a base, also on that facet."""
        others = [pl for pl in LAY_TOPS if pl is not base]
        low_x = -EXTEND - LOW_OVERHANG + R_LID

        def inside(q):
            if not in_outline(q, -(OVERHANG - R_LID)) or q[0] < low_x:
                return False
            if vent and math.hypot(q[0] - PIPE_XY[0], q[1] - PIPE_XY[1]) < VENT_R_BASE + 1:
                return False
            if base is None:
                return True
            qa = dot(q, base[1]) - dot(base[0], base[1])
            return all(dot(q, b[1]) - dot(b[0], b[1]) <= qa + 1e-6 for b in others)
        return inside

    def facet(base):
        """Where `base` is the top surface: the side of the lines it shares with the other two."""
        planes = []
        for other in LAY_TOPS:
            if other is base:
                continue
            m = (other[1][0] - base[1][0], other[1][1] - base[1][1], other[1][2] - base[1][2])
            rhs = dot(other[0], other[1]) - dot(base[0], base[1])
            mm = dot(m, m)
            planes.append(plane((m[0] * rhs / mm, m[1] * rhs / mm, m[2] * rhs / mm), m))
        return convex(planes)

    clip_all = inset_prism(-(OVERHANG - R_LID))          # up to the rounded lip
    tbm.booleanOperation(clip_all, half(shifted(LOW_END, -(LOW_OVERHANG - R_LID))), INTERSECT)
    tbm.booleanOperation(clip_all, tbm.copy(envelope), INTERSECT)

    def clip_for(base):
        c = tbm.copy(clip_all)
        tbm.booleanOperation(c, half(flipped(shifted(base, 1.0))), INTERSECT)
        tbm.booleanOperation(c, facet(base), INTERSECT)
        return c

    def up_frame(n, u):
        v = unit(cross(n, u))
        if v[2] < 0:
            v = (-v[0], -v[1], -v[2])
        return v

    # The roof unrolled: every facet contains the bend's direction d, so the roof unrolls about
    # it into one flat strip with coordinates (u along d, w across, measured over the facets
    # from the slope up). The scales are laid in straight rows on that strip and folded back onto
    # the facets: each scale is built in every facet it reaches and clipped to it, so rows run on
    # over the bend without a seam and every scale keeps its size.
    facets = [SLOPE_BASE] + ARC_FINE + [ROOF_BASE]
    d = unit(cross(SLOPE_BASE[1], ROOF_BASE[1]))
    if d[1] < 0:
        d = (-d[0], -d[1], -d[2])
    ref = (60.0, 100.0, 150.0)

    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def on_line(p0):
        return add(p0, d, dot(sub(ref, p0), d))

    frames = []                                          # (base, o, v, w0)
    o = on_line((0.0, 50.0, roof_z(SLOPE_BASE, 0.0, 50.0)))
    w0 = 0.0
    for k, base in enumerate(facets):
        v = up_frame(base[1], d)
        if k:
            seam = on_line(line_point(base, facets[k - 1]))
            w0 += dot(sub(seam, o), frames[-1][2])
            o = seam
        frames.append((base, o, v, w0))
    w_starts = [f[3] for f in frames]

    def facet_of_w(w):
        k = 0
        while k + 1 < len(frames) and w >= w_starts[k + 1]:
            k += 1
        return k

    def to3d(k, uu, ww):
        _, o_, v_, w0_ = frames[k]
        return add(add(o_, d, uu), v_, ww - w0_)

    def at(uu, ww):
        return to3d(facet_of_w(ww), uu, ww)

    def to_uw(x, y):
        zs = [roof_z(f, x, y) for f in facets]
        k = zs.index(min(zs))
        q = (x, y, zs[k])
        _, o_, v_, w0_ = frames[k]
        return (dot(sub(q, ref), d), w0_ + dot(sub(q, o_), v_))

    # Each facet gets its own lay ("down" in the unrolled strip): the roof the chosen lay, the
    # slope its own fall line (rows level, the scales facing straight down it), and the bend's
    # facets turning by equal steps from the one to the other.
    def fall_uw(k):
        base, o_, v_, w0_ = frames[k]
        n = base[1]
        g3 = unit((-n[0] * n[2], -n[1] * n[2], 1 - n[2] * n[2]))     # up the steepest slope
        f = (-dot(g3, d), -dot(g3, v_))
        ln = math.hypot(*f)
        return (f[0] / ln, f[1] / ln)

    samples = []
    t = 0.0
    total = sum(_piece_len(pc) for pc in outline())
    while t < total:
        (px_, py_), nn = outline_at(t)
        samples.append(to_uw(max(px_ + nn[0] * OVERHANG, -EXTEND - LOW_OVERHANG), py_ + nn[1] * OVERHANG))
        t += 3.0
    if lay == 'bend':
        roof_down = (0.0, -1.0)
    elif not isinstance(lay, str):                      # turned `lay` degrees off the bend
        a = math.radians(lay)
        roof_down = (math.sin(a), -math.cos(a))
    else:
        vent_uw = to_uw(*PIPE_XY)
        far = max(samples, key=lambda q: math.hypot(q[0] - vent_uw[0], q[1] - vent_uw[1]))
        ln = math.hypot(far[0] - vent_uw[0], far[1] - vent_uw[1])
        roof_down = ((far[0] - vent_uw[0]) / ln, (far[1] - vent_uw[1]) / ln)
    nf = len(frames)
    thin = (SH_T - SH_TOP) / (SH_ROW + SH_R)
    taper = SH_BEVEL * (SH_T + 2) / SH_T
    u_lo, u_hi = min(q[0] for q in samples), max(q[0] for q in samples)

    def lay_zone(ks, down, anchor):
        """Scales laid in straight rows over the unrolled facets `ks` (one lay, no seams between
        them): each scale is built in every one of those facets it reaches, clipped to it."""
        upv = (-down[0], -down[1])                      # rows stack this way, scallops face down
        rv = (-upv[1], upv[0])                          # along a row
        w_lo = w_starts[ks[0]] if ks[0] else min(q[1] for q in samples)
        w_top = w_starts[ks[-1] + 1] if ks[-1] + 1 < nf else max(q[1] for q in samples)
        corners_uw = [(uu, ww) for uu in (u_lo, u_hi) for ww in (w_lo, w_top)]
        ss = [(c[0] - anchor[0]) * upv[0] + (c[1] - anchor[1]) * upv[1] for c in corners_uw]
        ts = [(c[0] - anchor[0]) * rv[0] + (c[1] - anchor[1]) * rv[1] for c in corners_uw]

        def uw(sv, tv):
            return (anchor[0] + upv[0] * sv + rv[0] * tv, anchor[1] + upv[1] * sv + rv[1] * tv)

        tests = {k: in_clip(frames[k][0], vent=frames[k][0] is ROOF_BASE) for k in ks}

        def shown_at(sc, tc):
            n_in = n_all = 0
            du = -SH_R
            while du <= SH_R + 1e-6:
                dv = -SH_R
                while dv <= SH_ROW + 1e-6:
                    if dv >= 0 or du * du + dv * dv <= SH_R * SH_R:
                        n_all += 1
                        q_uw = uw(sc + dv, tc + du)
                        k = facet_of_w(q_uw[1])
                        if k in tests and tests[k](to3d(k, *q_uw)):
                            n_in += 1
                    dv += 3.0
                du += 3.0
            return n_in / max(n_all, 1)

        rows = {}
        i0 = max(int(math.floor((min(ss) - SH_ROW - 2 * SH_R) / SH_ROW)), 0)
        i1 = int(math.ceil((max(ss) + SH_R) / SH_ROW)) + 1
        for i in range(i0, i1):
            sc = SH_R + i * SH_ROW
            off = (i % 2) * SH_R
            for j in range(int(math.floor(min(ts) / (2 * SH_R))) - 1, int(math.ceil(max(ts) / (2 * SH_R))) + 2):
                tc = j * 2 * SH_R + off
                if shown_at(sc, tc) < SH_KEEP:
                    continue
                ws = [uw(sc + b, tc + a)[1] for a in (-SH_R, SH_R) for b in (-SH_R, SH_ROW + SH_R)]
                for k in range(facet_of_w(min(ws)), facet_of_w(max(ws)) + 1):
                    if k not in ks:
                        continue
                    base, o_, v_, w0_ = frames[k]
                    n = base[1]
                    c3 = to3d(k, *uw(sc, tc))
                    r3 = add(add((0, 0, 0), d, rv[0]), v_, rv[1])
                    u3 = add(add((0, 0, 0), d, upv[0]), v_, upv[1])
                    rows.setdefault((k, i), []).extend([
                        box(add(add(c3, u3, (SH_ROW + SH_R) / 2), n, SH_T / 2), r3, u3, 2 * SH_R, SH_ROW + SH_R, SH_T + 2),
                        cyl(add(c3, n, -1.0), add(c3, n, SH_T + 1.0), SH_R, SH_R - taper)])
        per_facet = {}
        for (k, i), bodies in rows.items():
            base, o_, v_, w0_ = frames[k]
            n = base[1]
            row = union_all(tbm, bodies)
            u3 = add(add((0, 0, 0), d, upv[0]), v_, upv[1])
            low = add(to3d(k, *uw(SH_R + i * SH_ROW - SH_R, 0.0)), n, SH_T)   # thickest along the scallops' bottom
            tbm.booleanOperation(row, half(plane(low, add(n, u3, thin))), INTERSECT)
            tbm.booleanOperation(row, half(flipped(shifted(base, 0.3))), INTERSECT)
            per_facet.setdefault(k, []).append(row)
        out = []
        for k, bodies in sorted(per_facet.items()):
            base = frames[k][0]
            field = union_all(tbm, bodies)
            clip = clip_for(base)
            if base is ROOF_BASE:
                tbm.booleanOperation(clip, cyl((PIPE_XY[0], PIPE_XY[1], -10), (PIPE_XY[0], PIPE_XY[1], 400),
                                               VENT_R_BASE + 1), CUT)
            tbm.booleanOperation(field, clip, INTERSECT)
            out.append(field)
        return out

    if GRADUAL:
        # the roof and the bend: one lay; the slope: rows along its bottom, the lowest whole
        anchor = ((u_lo + u_hi) / 2, w_starts[1])
        fields = lay_zone(list(range(1, nf)), roof_down, anchor)
        bottom = max(samples, key=lambda q: -q[1])
        fields += lay_zone([0], (0.0, -1.0), (bottom[0], bottom[1]))
        # the strip over the seam between the slope and the bend
        strip = convex([shifted(pl, -50.0) for pl in SIDES] + top_planes)
        tbm.booleanOperation(strip, convex([shifted(pl, -50.0) for pl in SIDES] + tops), CUT)
        bisect = line_point(SLOPE_BASE, ARC_FINE[0])
        m = unit(add(ARC_FINE[0][1], (-SLOPE_BASE[1][0], -SLOPE_BASE[1][1], -SLOPE_BASE[1][2])))
        tbm.booleanOperation(strip, half(plane(add(bisect, m, SEAM_W / 2), m)), INTERSECT)
        tbm.booleanOperation(strip, half(plane(add(bisect, m, -SEAM_W / 2), (-m[0], -m[1], -m[2]))), INTERSECT)
        tbm.booleanOperation(strip, tbm.copy(envelope), INTERSECT)
        fields.append(strip)
    else:
        lowest = max(samples, key=lambda q: q[0] * roof_down[0] + q[1] * roof_down[1])
        fields = lay_zone(list(range(nf)), roof_down, lowest)
    all_scales, loose = union_tolerant(tbm, fields)

    # --- the parts: walls, roof, vent, arch --------------------------------------------------
    walls = walls_o
    tbm.booleanOperation(walls, void, CUT)
    roof = cap
    tbm.booleanOperation(roof, all_scales, UNION)
    roof, still = union_tolerant(tbm, [roof] + loose)    # facets the scales' union refused
    if still:
        print('WARNING:', len(still), 'scale facets could not be joined')

    # the arch: a face ring of wedge blocks standing on the wall, a jamb lining the opening and a
    # bevelled flange round the jamb's inner end, sunk flush into the wall: a channel round the
    # opening's edge that holds the wall from both sides. It slides up into the opening from
    # below and stands on the floor, so it cannot fall out either way.
    out = BACK[1]                                    # out of the back wall
    base = (DOOR_S, W_LOW + s * DOOR_S, 0.0)         # on the outside face, at the floor

    def arch(w, h, w0, w1):
        """Arch w wide, h high, from w0 to w1 mm along the wall's outward normal."""
        r = w / 2
        zc = h - r
        a = box(add(add(base, out, (w0 + w1) / 2), up, (zc - 5) / 2), along, up, w, zc + 5, w1 - w0)
        tbm.booleanOperation(a, cyl(add(add(base, out, w0), up, zc), add(add(base, out, w1), up, zc), r), UNION)
        return a

    def bevel(r, w_in, depth, extra=0.0):
        """A 45° bevel round the opening (radius r at w_in + depth, r + depth at w_in), from
        w_in - extra to w_in + depth."""
        w_a, w_b = w_in - extra, w_in + depth
        rr = r + depth + extra
        b = box(add(add(base, out, (w_a + w_b) / 2), up, (zc - 5) / 2), along, up, 2 * rr, zc + 5, w_b - w_a)
        for side in (-1, 1):
            nrm = unit(add((side * along[0], side * along[1], 0.0), out))
            tbm.booleanOperation(b, half(plane(add(add(base, out, w_b), along, side * r), nrm)), INTERSECT)
        tbm.booleanOperation(b, cyl(add(add(base, out, w_a), up, zc), add(add(base, out, w_b), up, zc), rr, r), UNION)
        return b

    zc = DOOR_H - DOOR_W / 2
    portal = arch(DOOR_W + 2 * PORTAL_W, DOOR_H + PORTAL_W, 0.0, PORTAL_T)
    tbm.booleanOperation(portal, arch(DOOR_W + 2 * JAMB, DOOR_H + JAMB, -T, 0.5), UNION)
    tbm.booleanOperation(portal, bevel(DOOR_W / 2 + JAMB, -T, PORTAL_IN), UNION)
    tbm.booleanOperation(portal, half(FLOOR), INTERSECT)
    tbm.booleanOperation(portal, arch(DOOR_W, DOOR_H, -T - 5, PORTAL_T + 5), CUT)
    rmid = DOOR_W / 2 + PORTAL_W / 2
    face = add(base, out, PORTAL_T)
    for j in range(1, PORTAL_BLOCKS):
        a = math.radians(-90 + j * 180.0 / PORTAL_BLOCKS)
        dv = (along[0] * math.sin(a), along[1] * math.sin(a), math.cos(a))
        t = (along[0] * math.cos(a), along[1] * math.cos(a), -math.sin(a))
        tbm.booleanOperation(portal, box(add(add(face, up, zc), dv, rmid), dv, t, PORTAL_W + 4, TEX_W, 2 * PORTAL_GROOVE), CUT)
    n_leg = max(1, int(round(zc / (math.pi * rmid / PORTAL_BLOCKS))))   # leg stones as tall as the wedges are long
    for j in range(1, n_leg + 1):                       # the last joint where the arch springs
        zj = zc * j / n_leg
        for side in (-1, 1):
            tbm.booleanOperation(portal, box(add(add(face, along, side * rmid), up, zj), along, out,
                                             PORTAL_W + 4, 2 * PORTAL_GROOVE, TEX_W), CUT)
    # the joints run on round the arch's edges too: over the jamb's inner face and on up the
    # face ring's inner edge to the face, and down its outer edge to the wall, so no ridge is
    # left at the corners; shallow grooves, so the arch stays one piece
    for r_, w0, w1 in ((DOOR_W / 2, -T - 0.2, PORTAL_T + 0.2), (DOOR_W / 2 + PORTAL_W, -0.2, PORTAL_T + 0.2)):
        mid = add(base, out, (w0 + w1) / 2)
        for j in range(1, n_leg + 1):
            zj = zc * j / n_leg
            for side in (-1, 1):
                tbm.booleanOperation(portal, box(add(add(mid, along, side * r_), up, zj), along, out,
                                                 2 * JAMB_GROOVE, w1 - w0, TEX_W), CUT)
        for j in range(1, PORTAL_BLOCKS):
            a = math.radians(-90 + j * 180.0 / PORTAL_BLOCKS)
            dv = (along[0] * math.sin(a), along[1] * math.sin(a), math.cos(a))
            t = (along[0] * math.cos(a), along[1] * math.cos(a), -math.sin(a))
            tbm.booleanOperation(portal, box(add(add(mid, up, zc), dv, r_), dv, t, 2 * JAMB_GROOVE, TEX_W, w1 - w0), CUT)
    tbm.booleanOperation(walls, arch(DOOR_W + 2 * JAMB + 2 * ARCH_FIT, DOOR_H + JAMB + ARCH_FIT, -T - 40, 40), CUT)
    tbm.booleanOperation(walls, bevel(DOOR_W / 2 + JAMB + 1.5 * ARCH_FIT, -T, PORTAL_IN, 1.0), CUT)

    # --- the lip round the rim and the groove under the roof --------------------------------
    def raised(dz):
        """The ceiling raised by dz, measured upright."""
        return [shifted(u, -dz * u[1][2]) for u in unders]

    def ring(d0, d1, dz):
        r = inset_prism(d0)
        tbm.booleanOperation(r, inset_prism(d1), CUT)
        tbm.booleanOperation(r, convex(raised(dz) + [FLOOR]), INTERSECT)
        tbm.booleanOperation(r, convex(raised(-1.0) + [FLOOR]), CUT)     # only round the top: keeps the door open
        return r

    tbm.booleanOperation(walls, ring(RIM_LIP_IN, RIM_LIP_IN + RIM_LIP_W, RIM_LIP_H), UNION)
    # crush ribs on both faces of the lip, on the straight walls, clear of the snaps
    sl_ = (W_HIGH - W_LOW) / L
    a_back = unit((1.0, sl_, 0.0))
    rib_sites = [((x, 0.0), (1.0, 0.0, 0.0), FRONT) for x in (45.0, 125.0, 195.0)] + \
                [((L, y), (0.0, 1.0, 0.0), HIGH_END) for y in (55.0, 170.0)] + \
                [((x, W_LOW + sl_ * x), a_back, BACK) for x in (100.0, 145.0, 190.0)]
    ribs = []
    for i, ((x, y), a_, side) in enumerate(rib_sites):
        ns_ = side[1]
        for d_face, sgn in ((RIM_LIP_IN, 1.0), (RIM_LIP_IN + RIM_LIP_W, -1.0)):
            c = (x - ns_[0] * d_face, y - ns_[1] * d_face, 150.0)        # on the lip's face
            ribs.append(box(c, a_, (ns_[0], ns_[1], 0.0), 1.5, 2 * LIP_RIB, 400.0))
    rib = union_all(tbm, ribs)
    tbm.booleanOperation(rib, convex(raised(RIM_LIP_H - 0.6) + [FLOOR]), INTERSECT)
    tbm.booleanOperation(rib, convex(raised(-1.0) + [FLOOR]), CUT)
    tbm.booleanOperation(walls, rib, UNION)
    tbm.booleanOperation(roof, ring(RIM_LIP_IN - GROOVE_FIT, RIM_LIP_IN + RIM_LIP_W + GROOVE_FIT,
                                    RIM_LIP_H + GROOVE_EXTRA), CUT)
    g_top = RIM_LIP_H + GROOVE_EXTRA
    steps = []
    h0 = GROOVE_STRAIGHT
    while h0 < g_top - 1e-6:                             # 0.3 mm steps: each overhangs 0.3
        h1 = min(h0 + 0.3, g_top)
        w = h1 - GROOVE_STRAIGHT
        band = inset_prism(RIM_LIP_IN - GROOVE_FIT - w)
        tbm.booleanOperation(band, inset_prism(RIM_LIP_IN + RIM_LIP_W + GROOVE_FIT + w), CUT)
        tbm.booleanOperation(band, convex(raised(h1) + [FLOOR]), INTERSECT)
        tbm.booleanOperation(band, convex(raised(h0) + [FLOOR]), CUT)
        steps.append(band)
        h0 = h1
    widen = union_all(tbm, steps)
    sides_ = half(flipped(shifted(FRONT, 25.0)))         # only along the front and the back
    tbm.booleanOperation(sides_, half(flipped(shifted(BACK, 25.0))), UNION)
    tbm.booleanOperation(widen, sides_, INTERSECT)
    tbm.booleanOperation(widen, cyl((PIPE_XY[0], PIPE_XY[1], -10), (PIPE_XY[0], PIPE_XY[1], 400),
                                    SPIGOT_R + SPIGOT_FIT + 2.0), CUT)   # clear of the vent's hole
    tbm.booleanOperation(roof, widen, CUT)

    # --- the snaps: a tongue hangs from the roof down the inside of each end wall, its hook
    # catching a recess in the wall. The hook's lower face is a 30° ramp, so the roof pushes on;
    # its upper face is 45°, so a firm pull lifts it off again, a rat's push does not.
    smooth = []                                      # zones to keep smooth when the walls get fuzzy skin

    def snap(side, yc):
        """A tongue on the roof inside wall `side`, centred at y = yc, and its recess in the wall."""
        ns = side[1]                                     # out of the wall
        face = shifted(side, T + SNAP_FIT)               # the tongue's face towards the wall
        x_face = face[0][0]
        xs = [x_face, x_face - ns[0] * SNAP_T]
        z_root = min(roof_z(u, x, y) for u in unders for x in xs
                     for y in (yc - SNAP_W / 2 - SNAP_L, yc + SNAP_W / 2 + SNAP_L))
        z_tip = z_root - SNAP_L
        # a trapezoid, widening to its root at 45° on both sides: the side that faces down when
        # the roof prints needs it, the other matches; clear of the walls' rounded corners
        tongue = convex([face, flipped(shifted(face, SNAP_T)),
                         plane((0, yc + SNAP_W / 2, z_tip), (0, 1, -1)),
                         plane((0, yc - SNAP_W / 2, z_tip), (0, -1, -1)),
                         plane((0, 0, z_tip), (0, 0, -1))] + raised(3.0))
        tbm.booleanOperation(tongue, inset_prism(T + SNAP_FIT), INTERSECT)
        # where each 45° slant meets the ceiling (it is tilted across the high end): the root's
        # extent on each side; the slants run into the slab, so no face under it points down
        xm = x_face - ns[0] * SNAP_T / 2
        u_c = min(unders, key=lambda u: roof_z(u, xm, yc))  # the ceiling here
        zc0 = roof_z(u_c, xm, yc)
        grad = roof_z(u_c, xm, yc + 1.0) - zc0
        h_plus = (zc0 - z_tip + SNAP_W / 2) / (1.0 - grad)
        h_minus = (zc0 - z_tip + SNAP_W / 2) / (1.0 + grad)
        f0 = (x_face, yc, z_tip)
        up = (0, 0, 1)
        t30 = math.tan(math.radians(30))
        h_top = 0.5 + SNAP_E / t30 + 1.5 + SNAP_E

        def hook(grow, wide, top=None):
            top = grow * 1.414 if top is None else top
            return convex([plane(add(f0, ns, SNAP_E + grow), ns), plane(add(f0, ns, -0.5 - grow), (-ns[0], -ns[1], -ns[2])),
                           plane(add(f0, up, 0.5 - grow / t30), (ns[0], ns[1], -t30)),
                           plane(add(f0, up, h_top + top), (ns[0], ns[1], 1.0)),
                           plane((0, yc + SNAP_W / 2 - 0.5 + wide, 0), (0, 1, 0)),
                           plane((0, yc - SNAP_W / 2 + 0.5 - wide, 0), (0, -1, 0))])

        tbm.booleanOperation(tongue, hook(0.0, 0.0), UNION)

        # round the root: the tongue and a piece of the slab round it go into a scratch feature,
        # the edges where they meet get SNAP_R fillets, and the rounded copy joins the roof
        chunk = convex([shifted(side, T - 1.7), flipped(shifted(side, T + SNAP_T + 12.0)),
                        plane((0, yc + h_plus + 5, 0), (0, 1, 0)), plane((0, yc - h_minus - 5, 0), (0, -1, 0)),
                        flipped(u_c), shifted(u_c, -2.5 * u_c[1][2])])
        tbm.booleanOperation(chunk, inset_prism(RIM_LIP_IN + RIM_LIP_W + GROOVE_FIT + 0.3), INTERSECT)   # clear of the groove
        tbm.booleanOperation(tongue, chunk, UNION)
        n_c, d_c = u_c[1], dot(u_c[0], u_c[1])

        face_d = dot(face[0], ns)

        def root_edge(e, wall_side):
            if not e.startVertex:
                return False
            for q in (e.startVertex.geometry, e.endVertex.geometry):
                q = (q.x * 10, q.y * 10, q.z * 10)
                if abs(dot(q, n_c) - d_c) > 0.01:            # on the ceiling
                    return False
                if abs((q[0] - xm) * ns[0]) > SNAP_T / 2 + 0.05 or not -h_minus - 3.0 <= q[1] - yc <= h_plus + 3.0:   # (the slope tilts the ceiling across the tongue too)
                    return False                             # round the tongue's root
            ev = e.evaluator
            _, t0, t1 = ev.getParameterExtents()
            _, m = ev.getPointAtParameter((t0 + t1) / 2)
            return (abs(m.x * 10 * ns[0] + m.y * 10 * ns[1] - face_d) < 0.3) == wall_side

        r_wall = SNAP_R_WALL if n_c[2] > 0.9 else SNAP_R_WALL / 2
        tongue = fillet_copy(design, comp, tbm, tongue,
                             [(lambda b: [e for e in b.edges if root_edge(e, True)], r_wall),
                              (lambda b: [e for e in b.edges if root_edge(e, False)], SNAP_R)], chain=True)
        tbm.booleanOperation(roof, tongue, UNION)
        tbm.booleanOperation(walls, hook(0.3, 1.0, -SNAP_PRELOAD), CUT)       # its top face low: preload
        smooth.append(box(add(add(f0, ns, T / 2 + SNAP_FIT), (0, 0, 1), 8.0), ns, (0, 1, 0), T + 4.0, 30.0, 22.0))
        # a relief in the wall's top behind the tongue clears its root's rounding
        tbm.booleanOperation(walls, convex([shifted(side, T - 1.7), flipped(shifted(side, T + 0.5)), u_c,
                                            flipped(shifted(u_c, 1.9 * n_c[2])),
                                            plane((0, yc + h_plus + 1, 0), (0, 1, 0)),
                                            plane((0, yc - h_minus - 1, 0), (0, -1, 0))]), CUT)

    sl = (W_HIGH - W_LOW) / L
    snap(LOW_END, (W_LOW - sl * EXTEND) / 2)
    snap(HIGH_END, W_HIGH / 2)

    # --- vent: a brick ring, its spigot pressed into the roof, a cap on four posts over it --
    px, py = PIPE_XY
    z_in = roof_z(INNER_ROOF, px, py)
    vent = cyl((px, py, z_in - 10), (px, py, PIPE_TOP), VENT_R_BASE, VENT_R_TOP)
    tbm.booleanOperation(vent, half(flipped(ROOF_BASE)), INTERSECT)             # sits on the roof's seat
    spigot = cyl((px, py, z_in - 10), (px, py, PIPE_TOP), SPIGOT_R)
    tbm.booleanOperation(spigot, half(flipped(shifted(INNER_ROOF, -0.5))), INTERSECT)   # stops 0.5 short of the ceiling
    for k_ in range(6):                               # crush ribs along the spigot
        a_ = math.radians(30 + 60 * k_)
        dv = (math.cos(a_), math.sin(a_), 0.0)
        rib = box((px + dv[0] * (SPIGOT_R + SPIGOT_RIB / 2 - 0.5), py + dv[1] * (SPIGOT_R + SPIGOT_RIB / 2 - 0.5), z_in),
                  dv, (-dv[1], dv[0], 0.0), 1.0 + SPIGOT_RIB, 1.2, 40.0)
        tbm.booleanOperation(spigot, rib, UNION)
    tbm.booleanOperation(spigot, half(flipped(shifted(INNER_ROOF, -0.5))), INTERSECT)
    tbm.booleanOperation(spigot, half(plane((0, 0, PIPE_TOP), (0, 0, 1))), INTERSECT)
    tbm.booleanOperation(vent, spigot, UNION)
    # small bricks on the ring: courses down from its top, staggered joints
    zb = z_in - 10
    shell = cyl((px, py, zb), (px, py, PIPE_TOP), VENT_R_BASE, VENT_R_TOP)
    tbm.booleanOperation(shell, cyl((px, py, zb), (px, py, PIPE_TOP), VENT_R_BASE - V_GROOVE_D, VENT_R_TOP - V_GROOVE_D), CUT)
    tbm.booleanOperation(shell, half(flipped(shifted(ROOF_BASE, -0.8))), INTERSECT)
    cuts = []
    k = 1
    while PIPE_TOP - k * V_COURSE > zb:
        cuts.append(box((px, py, PIPE_TOP - k * V_COURSE), (1, 0, 0), (0, 1, 0), 80, 80, V_GROOVE_W))
        k += 1
    for k in range(0, k):
        z1 = PIPE_TOP - k * V_COURSE - V_GROOVE_W / 2
        z0 = PIPE_TOP - (k + 1) * V_COURSE + V_GROOVE_W / 2
        for j in range(V_BRICKS):
            a = 2 * math.pi * (j + 0.5 * (k % 2)) / V_BRICKS
            dv = (math.cos(a), math.sin(a), 0.0)
            cuts.append(box((px + dv[0] * 23, py + dv[1] * 23, (z0 + z1) / 2), dv, (-dv[1], dv[0], 0), 10, V_GROOVE_W, z1 - z0))
    vcut = union_all(tbm, cuts)
    tbm.booleanOperation(vcut, shell, INTERSECT)
    tbm.booleanOperation(vent, vcut, CUT)
    tbm.booleanOperation(vent, cyl((px, py, z_in - 20), (px, py, PIPE_TOP + 5), PIPE_ID / 2), CUT)
    r_post = (VENT_R_TOP + PIPE_ID / 2) / 2
    posts_xy = [(px + r_post * math.cos(math.radians(a)), py + r_post * math.sin(math.radians(a)))
                for a in (45, 135, 225, 315)]
    rh_ = CAP_POST_D / 2 + POST_FIT
    post_low = {}                                    # as deep as the ring allows: CAP_POST_FLOOR over its seat
    for x, y in posts_xy:
        post_low[(x, y)] = max(roof_z(ROOF_BASE, x + rh_ * math.cos(a), y + rh_ * math.sin(a))
                               for a in [math.radians(d) for d in range(0, 360, 15)]) + CAP_POST_FLOOR
    z_post = max(post_low.values())                  # all four alike, so any post goes in any hole
    for x, y in posts_xy:
        post_low[(x, y)] = z_post
        tbm.booleanOperation(vent, cyl((x, y, z_post), (x, y, PIPE_TOP + 1), rh_), CUT)
    z_cap = PIPE_TOP + CAP_GAP                       # the cap's underside
    h_dome = CAP_TOP - (PIPE_TOP + CAP_LIP + CAP_EDGE - 0.3)
    DOME_RHO = (CAP_R ** 2 + h_dome ** 2) / (2 * h_dome)  # the mushroom's sphere

    def hole_top(x, y):
        """How high a post's hole may reach at (x, y): CAP_SKIN under the cap's outer surface."""
        r2 = (x - px) ** 2 + (y - py) ** 2
        if CAP_STYLE == 'dome':
            return CAP_TOP - DOME_RHO + math.sqrt((DOME_RHO - CAP_SKIN) ** 2 - r2)
        return z_cap + 0.3

    def cap(style):
        if style == 'cone':
            z_rim = z_cap + CAP_EDGE
            fall = (CAP_TOP - z_rim) / CAP_R            # the cone falls this much per mm out

            def cone_under(z_apex, slope):
                """Solid under a cone surface with its apex at z_apex over the axis."""
                z_low = z_cap - 1.0
                return cyl((px, py, z_low), (px, py, z_apex), (z_apex - z_low) / slope, 0.01)

            body = cone_under(CAP_TOP, fall)
            tbm.booleanOperation(body, cyl((px, py, z_cap), (px, py, CAP_TOP + 1), CAP_R), INTERSECT)
            # fish scales in rings, each ring a thin wedge on the cone, thickest at its scalloped
            # lower edge, staggered by half a scale
            k = 0
            r_k = CAP_R
            while r_k > CAP_SH_R * 2:
                slope = fall - CAP_SH_T / CAP_SH_ROW
                layer = cone_under(CAP_TOP + CAP_SH_T - CAP_SH_T * r_k / CAP_SH_ROW, slope)
                rc = r_k - CAP_SH_R
                n = max(4, int(round(2 * math.pi * rc / (2 * CAP_SH_R))))
                foot = cyl((px, py, z_cap - 2), (px, py, CAP_TOP + 2), rc)
                for j in range(n):
                    a = 2 * math.pi * (j + 0.5 * (k % 2)) / n
                    c = (px + rc * math.cos(a), py + rc * math.sin(a))
                    tbm.booleanOperation(foot, cyl((c[0], c[1], z_cap - 2), (c[0], c[1], CAP_TOP + 2), CAP_SH_R), UNION)
                tbm.booleanOperation(layer, foot, INTERSECT)
                tbm.booleanOperation(layer, cyl((px, py, z_cap), (px, py, CAP_TOP + 2), CAP_R), INTERSECT)
                tbm.booleanOperation(body, layer, UNION)
                k += 1
                r_k -= CAP_SH_ROW
            return body
        # the mushroom: a dome, flat underneath at the level of its rim and the posts' sleeves
        lip_z = PIPE_TOP + CAP_LIP
        body = tbm.createSphere(P(px, py, CAP_TOP - DOME_RHO), DOME_RHO / 10)
        tbm.booleanOperation(body, cyl((px, py, lip_z), (px, py, CAP_TOP + 1), CAP_R), INTERSECT)
        return body                                   # flat underneath, level with its rim: prints flat

    def cap_hole_z(x, y):
        """The flat top of a post's hole in the cap: CAP_SKIN under its surface at the hole's edge."""
        rh = CAP_POST_D / 2 + POST_FIT
        return min(hole_top(x + rh * math.cos(a), y + rh * math.sin(a)) for a in [math.radians(d) for d in range(0, 360, 10)])

    def holed(body, style):
        """Sleeves for the posts under the cap, down to its rim's level (so the cap still stands
        on its rim and the sleeves on the plate with it), and the posts' blind holes in them."""
        z_low = PIPE_TOP + CAP_LIP
        for x, y in posts_xy:
            tbm.booleanOperation(body, cyl((x, y, z_low), (x, y, z_cap + 0.5), CAP_POST_D / 2 + POST_FIT + CAP_SLEEVE), UNION)
        for x, y in posts_xy:                           # flat-topped, the posts' tops sit flat on them
            tbm.booleanOperation(body, cyl((x, y, z_low - 1), (x, y, cap_hole_z(x, y)), CAP_POST_D / 2 + POST_FIT), CUT)
        return body

    def posts():
        """Four separate posts, pressed into the ring's top and the cap, both ends chamfered."""
        r = CAP_POST_D / 2
        res = []
        for x, y in posts_xy:
            # it stands flat on the bottom of its hole in the ring and the cap's flat hole top sits
            # flat on it, so the four alike set the cap's height and keep it level
            z0 = post_low[(x, y)] + 0.02
            z1 = cap_hole_z(x, y) - 0.02
            res += [cyl((x, y, z0 + CAP_CH), (x, y, z1 - CAP_CH), r),
                    cyl((x, y, z0), (x, y, z0 + CAP_CH), r - CAP_FOOT_CH, r),
                    cyl((x, y, z1 - CAP_CH), (x, y, z1), r, r - CAP_CH)]
        return union_all(tbm, res)

    caps = {'Cap': holed(cap(CAP_STYLE), CAP_STYLE), 'Cap posts': posts()}
    extras = []
    if CAP_CONCEPTS:                                  # both styles, standing in front of the house
        for i, style in enumerate(('cone', 'dome')):
            t = adsk.core.Matrix3D.create()
            t.translation = adsk.core.Vector3D.create((70 + 70 * i - px) / 10, (-70 - py) / 10, -(z_in - 10) / 10)
            for nm, b in (('Vent', tbm.copy(vent)), ('Cap', holed(cap(style), style)), ('Cap posts', posts())):
                tbm.transform(b, t)
                extras.append(('%s concept %s' % (nm, style), nm, b))
    # the spigot's hole: round, so the spigot fills it and it looks clean from inside
    hole = cyl((px, py, z_in - 20), (px, py, PIPE_TOP + 5), SPIGOT_R + SPIGOT_FIT)
    tbm.booleanOperation(roof, hole, CUT)

    tbm.booleanOperation(roof, half(plane((0.0, -OVERHANG + ROOF_FOOT, 0.0), (0.0, -1.0, 0.0))), INTERSECT)

    # --- props for printing the roof: fins under the ceiling, standing on the plate (y = foot) --
    y_foot = -OVERHANG + ROOF_FOOT
    fins = []
    for xf in PROP_X:
        zc_ = min(roof_z(u, xf, y_foot + PROP_H) for u in unders)
        fin = box((xf, y_foot + PROP_H / 2, zc_ - PROP_D / 2), (1, 0, 0), (0, 1, 0), PROP_T, PROP_H, PROP_D + 40.0)
        tbm.booleanOperation(fin, convex(raised(-PROP_GAP)), INTERSECT)          # its edge follows the ceiling
        z_low = min(roof_z(u, xf, y_foot) for u in unders) - PROP_D
        z_top = min(roof_z(u, xf, y_foot + PROP_H) for u in unders)
        n_h = unit((0.0, z_top - z_low, -PROP_H))                               # its sloping back
        tbm.booleanOperation(fin, half(plane((xf, y_foot, z_low), n_h)), INTERSECT)
        tbm.booleanOperation(fin, half(plane((xf, y_foot, 0.0), (0.0, -1.0, 0.0))), INTERSECT)
        for yt in PROP_TABS:
            zt = min(roof_z(u, xf, yt) for u in unders)
            tbm.booleanOperation(fin, box((xf, yt, zt - PROP_GAP / 2 + 0.15), (1, 0, 0), (0, 1, 0),
                                          PROP_T, 2.0, PROP_GAP + 0.3 + 0.3), UNION)
        fins.append(fin)
    props = union_all(tbm, fins)
    walls, roof = largest_lump(tbm, walls), largest_lump(tbm, roof)
    parts = {'Walls': walls, 'Roof': roof, 'Vent': vent, 'Arch': portal}
    parts.update(caps)

    # --- fixing to the cage: bolts, spacer nuts and wing nuts, made upright at the origin and
    # placed at each mount; slots and head pockets in the walls ------------------------------
    def rrect(lx, ly, z0, z1, r):
        b = box((0, 0, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), lx - 2 * r, ly, z1 - z0)
        tbm.booleanOperation(b, box((0, 0, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), lx, ly - 2 * r, z1 - z0), UNION)
        for sx in (-1, 1):
            for sy in (-1, 1):
                tbm.booleanOperation(b, cyl((sx * (lx / 2 - r), sy * (ly / 2 - r), z0), (sx * (lx / 2 - r), sy * (ly / 2 - r), z1), r), UNION)
        return b

    hl, hh, ht, hr = HEAD
    z_spacer = T                                      # the spacer nut on the wall's outer face,
    z_nut = T + SPACER_T + BAR_D                      # the bars on it, the nut's washer on the bars
    bolt_len = z_nut + NUT_H + 3.0
    bolt = rrect(hl, hh, 0.0, ht, hr)
    tbm.booleanOperation(bolt, box((0, 0, (ht + T - 0.5) / 2), (1, 0, 0), (0, 1, 0), NECK, NECK, T - 0.5 - ht + 0.01), UNION)
    # the threaded shank: a core at the thread's root and the ridge round it, both pointed at
    # 45° at the tip so it finds its way into the nut, and the ridge run out at 45° at its foot
    r_root = BOLT_D / 2 - THREAD_H
    tbm.booleanOperation(bolt, cyl((0, 0, T - 0.5), (0, 0, bolt_len - 0.8), r_root), UNION)
    tbm.booleanOperation(bolt, cyl((0, 0, bolt_len - 0.8), (0, 0, bolt_len), r_root, r_root - 0.8), UNION)
    turns = math.ceil((bolt_len - T) / THREAD_P) + 2
    ridge = helix_ridge(design, comp, tbm, r_root, THREAD_H, THREAD_CREST, THREAD_P, T - THREAD_P, turns)
    tip = bolt_len - (r_root - 0.2)                    # the 45° cones' apexes
    tbm.booleanOperation(ridge, cyl((0, 0, T), (0, 0, bolt_len), r_root, r_root + bolt_len - T), INTERSECT)   # foot
    tbm.booleanOperation(ridge, cyl((0, 0, tip - 20), (0, 0, bolt_len), r_root - 0.2 + bolt_len - tip + 20, r_root - 0.2), INTERSECT)
    tbm.booleanOperation(bolt, ridge, UNION)
    def knob(height, rim_h):
        """A round nut, NUT_D across, tapped through: a hub round the thread `height` high, a
        thin rim `rim_h` high with scallops for the fingers and spokes between them, open
        between the spokes, on a solid washer underneath, so it prints on that face without
        supports."""
        rk, rh_n = NUT_D / 2, NUT_HUB_D / 2
        rw = NUT_RIM[0]
        k = cyl((0, 0, 0), (0, 0, height - NUT_CH), rh_n)
        tbm.booleanOperation(k, cyl((0, 0, height - NUT_CH), (0, 0, height), rh_n, rh_n - NUT_CH), UNION)
        rim = cyl((0, 0, 0), (0, 0, rim_h - NUT_CH), rk)
        tbm.booleanOperation(rim, cyl((0, 0, rim_h - NUT_CH), (0, 0, rim_h), rk, rk - NUT_CH), UNION)
        tbm.booleanOperation(rim, cyl((0, 0, -1), (0, 0, rim_h + 1), rk - rw), CUT)
        tbm.booleanOperation(rim, cyl((0, 0, 0), (0, 0, NUT_WASHER), rk), UNION)   # the washer
        for k_ in range(NUT_GRIPS):
            a_ = 2 * math.pi * k_ / NUT_GRIPS
            c_ = ((rk + NUT_GRIP_R * 0.45) * math.cos(a_), (rk + NUT_GRIP_R * 0.45) * math.sin(a_))
            tbm.booleanOperation(rim, cyl((c_[0], c_[1], -1), (c_[0], c_[1], rim_h + 1), NUT_GRIP_R), CUT)
        tbm.booleanOperation(k, rim, UNION)
        n_sp, w_sp = NUT_SPOKES
        for k_ in range(n_sp):
            a_ = 2 * math.pi * k_ / n_sp + math.pi / 2
            dv = (math.cos(a_), math.sin(a_), 0.0)
            r_mid = (rh_n + rk - rw) / 2
            # each spoke falls from the hub's height to the rim's: a wedge (flat if they match)
            sp = box((dv[0] * r_mid, dv[1] * r_mid, height / 2), dv, (-dv[1], dv[0], 0.0), rk - rw - rh_n + 2.0, w_sp, height)
            sl = (height - rim_h) / (rk - rw - rh_n)
            top = plane((dv[0] * rh_n, dv[1] * rh_n, height - NUT_CH), (dv[0] * sl, dv[1] * sl, 1.0))
            tbm.booleanOperation(sp, half(top), INTERSECT)
            tbm.booleanOperation(k, sp, UNION)
        return tapped(design, comp, tbm, k, height)

    def clocked(body, z):
        """Turn a nut standing at z on the bolt so their threads mesh (they start anywhere)."""
        best = None
        for k_ in range(24):
            c = tbm.copy(body)
            m = adsk.core.Matrix3D.create()
            m.setToRotation(math.radians(15 * k_), adsk.core.Vector3D.create(0, 0, 1), P(0, 0, 0))
            t = adsk.core.Matrix3D.create()
            t.translation = adsk.core.Vector3D.create(0, 0, z / 10)
            m.transformBy(t)
            tbm.transform(c, m)
            tbm.booleanOperation(c, tbm.copy(bolt), INTERSECT)
            v = c.volume if c.lumps.count else 0.0
            if best is None or v < best[0]:
                best = (v, 15 * k_)
        m = adsk.core.Matrix3D.create()
        m.setToRotation(math.radians(best[1]), adsk.core.Vector3D.create(0, 0, 1), P(0, 0, 0))
        tbm.transform(body, m)
        return body

    def washer_nut(height):
        """A thick washer, NUT_D across, solid and flat on both faces, with the wing nut's finger
        scallops round its edge and tapped through."""
        rk = NUT_D / 2
        w = cyl((0, 0, 0), (0, 0, height - NUT_CH), rk)
        tbm.booleanOperation(w, cyl((0, 0, height - NUT_CH), (0, 0, height), rk, rk - NUT_CH), UNION)
        for k_ in range(NUT_GRIPS):
            a_ = 2 * math.pi * k_ / NUT_GRIPS
            c_ = ((rk + NUT_GRIP_R * 0.45) * math.cos(a_), (rk + NUT_GRIP_R * 0.45) * math.sin(a_))
            tbm.booleanOperation(w, cyl((c_[0], c_[1], -1), (c_[0], c_[1], height + 1), NUT_GRIP_R), CUT)
        return tapped(design, comp, tbm, w, height)

    # the wing nut pulls the house to the bars; the spacer nut, a solid washer SPACER_T thick,
    # is screwed down on the wall's outer face first: it holds the bolt in the wall, so the
    # house goes on and off the bars without a hand inside to hold the bolt, and it holds the
    # wall off the bars by SPACER_T
    nut = clocked(knob(NUT_H, NUT_RIM[1]), z_nut)
    spacer = clocked(washer_nut(SPACER_T), z_spacer)
    pocket = rrect(hl + 2 * SLOT_SHIFT + 2 * MOUNT_FIT, hh + 2 * MOUNT_FIT, -1.0, ht + 0.15, hr + MOUNT_FIT)
    slot = box((0, 0, T / 2), (1, 0, 0), (0, 1, 0), NECK + 2 * SLOT_SHIFT + 2 * MOUNT_FIT, NECK + 2 * MOUNT_FIT, T + 2.0)

    def site(wall, pos):
        """The mount's frame: origin on the wall's inner face, x along it, y up, z out."""
        if wall == 'front':
            o, a_, n_ = (pos, T, MOUNT_Z), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)
        else:
            o, a_, n_ = (L - T, pos, MOUNT_Z), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)
        m = adsk.core.Matrix3D.create()
        m.setWithCoordinateSystem(P(*o), adsk.core.Vector3D.create(*a_), adsk.core.Vector3D.create(0, 0, 1),
                                  adsk.core.Vector3D.create(*n_))
        return m

    def placed(body, m, dz=0.0):
        c = tbm.copy(body)
        if dz:
            t = adsk.core.Matrix3D.create()
            t.translation = adsk.core.Vector3D.create(0, 0, dz / 10)
            tbm.transform(c, t)
        tbm.transform(c, m)
        return c

    hw = {'Bolts': [], 'Spacer nuts': [], 'Wing nuts': []}
    for wall, pos in MOUNTS:
        m = site(wall, pos)
        smooth.append(placed(rrect(hl + 2 * SLOT_SHIFT + 6.0, max(hh, NUT_D) + 6.0, -2.0, T + 2.0, 4.0), m))
        tbm.booleanOperation(walls, placed(pocket, m), CUT)
        tbm.booleanOperation(walls, placed(slot, m), CUT)
        hw['Bolts'].append(placed(bolt, m))
        hw['Spacer nuts'].append(placed(spacer, m, z_spacer))
        hw['Wing nuts'].append(placed(nut, m, z_nut))
    for k, v in hw.items():
        parts[k] = union_all(tbm, v)
    parts['Walls'] = walls

    # print layouts: bolts on their heads, the nuts on their washers, in a row
    prints = {}
    for k, body, step in (('Bolts', bolt, hl + 6), ('Spacer nuts', spacer, NUT_D + 6), ('Wing nuts', nut, NUT_D + 6)):
        row = []
        for i in range(len(MOUNTS)):
            c = tbm.copy(body)
            t = adsk.core.Matrix3D.create()
            t.translation = adsk.core.Vector3D.create(i * step / 10, 0, 0)
            tbm.transform(c, t)
            row.append(c)
        prints[k] = union_all(tbm, row)

    # all the fixings for both mounts on one plate (130 x 85): the bolts on their heads on the
    # left, the spacer nuts and the wing nuts in two rows beside them, on their washers
    def at(body, x, y):
        c = tbm.copy(body)
        cb = c.boundingBox
        t = adsk.core.Matrix3D.create()
        t.translation = adsk.core.Vector3D.create(x / 10 - cb.minPoint.x, y / 10 - cb.minPoint.y, -cb.minPoint.z)
        tbm.transform(c, t)
        return c

    g_ = 5.0
    plate = [at(bolt, 0, 0), at(bolt, 0, hh + g_),
             at(spacer, hl + g_, 0), at(spacer, hl + NUT_D + 2 * g_, 0),
             at(nut, hl + g_, NUT_D + g_), at(nut, hl + NUT_D + 2 * g_, NUT_D + g_)]
    prints['Mounts'] = union_all(tbm, plate)
    parts['print'] = prints

    # where the walls must stay smooth if they are printed with fuzzy skin (a slicer setting):
    # the rim's lip with its ribs, the snaps' recesses, the door where the arch sits, the bolts'
    # pockets and slots and where the spacers bear. Exported as a modifier for the slicer
    top = inset_prism(-3.0)
    tbm.booleanOperation(top, inset_prism(T + 3.0), CUT)
    tbm.booleanOperation(top, convex(raised(10.0) + [FLOOR]), INTERSECT)
    tbm.booleanOperation(top, convex(raised(-1.5) + [FLOOR]), CUT)
    smooth.append(top)
    door = arch(DOOR_W + 2 * PORTAL_W + 6.0, DOOR_H + PORTAL_W + 3.0, -T - 2.0, 2.0)
    tbm.booleanOperation(door, half(plane((0, 0, -1.0), (0, 0, -1))), INTERSECT)
    smooth.append(door)
    parts['smooth'] = union_all(tbm, smooth)
    parts['props'] = props
    parts['extras'] = extras
    return parts, air, z_in


def remove_previous(design):
    tl = design.timeline
    for i in range(tl.count - 1, -1, -1):
        it = tl.item(i)
        if it.name in FEATURE_NAMES and it.entity:
            it.entity.deleteMe()


def collection(items):
    c = adsk.core.ObjectCollection.create()
    for i in items:
        c.add(i)
    return c


def largest_lump(tbm, body):
    """The body's biggest piece alone (drops specks the boolean leaves at the split)."""
    lumps = list(body.lumps)
    if len(lumps) == 1:
        return body
    return tbm.copy(max(lumps, key=lambda l: l.volume))


def union_tolerant(tbm, parts):
    """Union of `parts`, one by one; a part the kernel refuses (faces meeting at 1° confuse it)
    is tried again at the end and returned in the second list if it still fails."""
    b = parts[0]
    left = []
    for q in parts[1:]:
        c = tbm.copy(b)
        try:
            tbm.booleanOperation(c, q, adsk.fusion.BooleanTypes.UnionBooleanType)
            b = c
        except RuntimeError:
            left.append(q)
    still = []
    for q in left:
        c = tbm.copy(b)
        try:
            tbm.booleanOperation(c, tbm.copy(q), adsk.fusion.BooleanTypes.UnionBooleanType)
            b = c
        except RuntimeError:
            still.append(q)
    return b, still


def union_all(tbm, parts):
    b = parts[0]
    for q in parts[1:]:
        tbm.booleanOperation(b, q, adsk.fusion.BooleanTypes.UnionBooleanType)
    return b


def outline():
    """The footprint's outline with its R_CORNER corners, as pieces in order round it:
    ('seg', a, b, n) straight walls and ('arc', centre, a0, a1) corners."""
    sides = [FRONT, HIGH_END, BACK, LOW_END]
    lines = []
    for p, n in sides:
        n2 = unit((n[0], n[1], 0))
        lines.append(((p[0] - n2[0] * R_CORNER, p[1] - n2[1] * R_CORNER), (n2[0], n2[1])))
    centres = []                                         # where neighbouring inset lines cross
    for i in range(4):
        (p1, n1), (p2, n2) = lines[i], lines[(i + 1) % 4]
        d1, d2 = p1[0] * n1[0] + p1[1] * n1[1], p2[0] * n2[0] + p2[1] * n2[1]
        det = n1[0] * n2[1] - n1[1] * n2[0]
        centres.append(((d1 * n2[1] - d2 * n1[1]) / det, (n1[0] * d2 - n2[0] * d1) / det))
    pieces = []                                          # wall i runs from centre i-1 to centre i
    for i in range(4):
        _, n = lines[i]
        a, b = centres[i - 1], centres[i]
        pieces.append(('seg', (a[0] + n[0] * R_CORNER, a[1] + n[1] * R_CORNER),
                       (b[0] + n[0] * R_CORNER, b[1] + n[1] * R_CORNER), n))
        n_next = lines[(i + 1) % 4][1]
        a0, a1 = math.atan2(n[1], n[0]), math.atan2(n_next[1], n_next[0])
        while a1 < a0:
            a1 += 2 * math.pi
        pieces.append(('arc', centres[i], a0, a1))
    return pieces


def corners():
    """Corner centres with the two walls that meet there."""
    order = [FRONT, HIGH_END, BACK, LOW_END]
    res = []
    i = 0
    for pc in outline():
        if pc[0] == 'arc':
            res.append((pc[1], (order[i], order[(i + 1) % 4])))
            i += 1
    return res


def outline_at(t):
    """Point and outward normal at arc length t round the outline (from the start of the front wall)."""
    pieces = outline()
    total = sum(_piece_len(pc) for pc in pieces)
    t %= total
    for pc in pieces:
        ln = _piece_len(pc)
        if t <= ln:
            if pc[0] == 'seg':
                _, a, b, n = pc
                u = t / ln
                return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), n
            _, c, a0, a1 = pc
            ang = a0 + t / R_CORNER
            n = (math.cos(ang), math.sin(ang))
            return (c[0] + n[0] * R_CORNER, c[1] + n[1] * R_CORNER), n
        t -= ln
    raise ValueError(t)


def _piece_len(pc):
    if pc[0] == 'seg':
        return math.hypot(pc[2][0] - pc[1][0], pc[2][1] - pc[1][1])
    return R_CORNER * (pc[3] - pc[2])


def rounding_start(p, n):
    """Top of the wall at outline point p: the underside of the roof shell."""
    return min(roof_z(pl, p[0], p[1]) for pl in UNDERS)


def joint_ts(odd):
    """Arc lengths of a course's joints. Each straight wall holds a whole number of equal blocks;
    even courses have joints at the ends of the straight walls, so each corner is one block; odd
    courses are shifted half a block and get a joint in the middle of each corner."""
    ts = []
    t0 = 0.0
    for pc in outline():
        ln = _piece_len(pc)
        if pc[0] == 'seg':
            m = max(1, round(ln / BLOCK))
            ts += [t0 + (i + 0.5) * ln / m for i in range(m)] if odd else [t0 + i * ln / m for i in range(m + 1)]
        elif odd:
            ts.append(t0 + ln / 2)
        t0 += ln
    ts = sorted(set(round(t, 6) for t in ts))
    return ts, t0


def bricks_of(odd):
    """The blocks of a course: ((p1, n1), (p2, n2), lowest and highest top along the block)."""
    ts, total = joint_ts(odd)
    res = []
    for i, ta in enumerate(ts):
        tb = ts[(i + 1) % len(ts)]
        if tb <= ta:
            tb += total
        hs = [rounding_start(*outline_at(ta + (tb - ta) * j / 8)) for j in range(9)]
        res.append((outline_at(ta), outline_at(tb), min(hs), max(hs)))
    return res


def face_normal(f, p=None):
    ok, q = f.evaluator.getParameterAtPoint(p or f.pointOnFace)
    ok, nv = f.evaluator.getNormalAtParameter(q)
    return nv


def sharp_edges(body, skip):
    """Edges whose two faces meet at an angle (not the tangent ones), minus skip(edge)."""
    res = []
    for e in body.edges:
        if e.faces.count != 2 or skip(e):
            continue
        p = e.pointOnEdge
        a, b = (face_normal(f, p) for f in e.faces)
        if a.dotProduct(b) < 0.995:
            res.append(e)
    return res


def helix_ridge(design, comp, tbm, r_in, h, crest, pitch, z0, turns):
    """A thread's ridge as a temporary body: a trapezoid with 45° flanks (both flanks print
    without support with the axis upright), its foot at radius r_in (sunk 0.05 below it, to
    join), its crest h out and `crest` wide, swept along a helix of `pitch` about the z axis
    from z0, `turns` turns. Swept in a scratch feature."""
    tl = design.timeline
    start = tl.count
    lo = r_in - 0.05
    hw_in = crest / 2 + h + 0.05                 # 45°: half as wide again as it is deep
    pts = [(lo, z0 - hw_in), (r_in + h, z0 - crest / 2), (r_in + h, z0 + crest / 2), (lo, z0 + hw_in)]
    curves = [adsk.core.Line3D.create(P(pts[i][0], 0, pts[i][1]), P(pts[(i + 1) % 4][0], 0, pts[(i + 1) % 4][1]))
              for i in range(4)]
    wire, _ = tbm.createWireFromCurves(curves)
    face = tbm.createFaceFromPlanarWires([wire])
    # swept along a helix at the foot, steered by a second at the crest: a plain sweep lets the
    # profile turn as it goes round
    hx = [tbm.createHelixWire(P(0, 0, z0), adsk.core.Vector3D.create(0, 0, 1), P(r, 0, z0), pitch / 10, turns, 0.0)
          for r in (r_in, r_in + h)]
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    for b in [face] + hx:
        comp.bRepBodies.add(b, bf)
    bf.finishEdit()
    try:
        bs = [bf.bodies.item(i) for i in range(3)]
        fb = [b for b in bs if b.faces.count][0]
        wires = sorted([b for b in bs if not b.faces.count], key=lambda b: b.boundingBox.maxPoint.x)
        path = comp.features.createPath(wires[0].edges.item(0), False)
        rail = comp.features.createPath(wires[1].edges.item(0), False)
        si = comp.features.sweepFeatures.createInput(fb.faces.item(0), path,
                                                     adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        si.guideRail = rail
        si.profileScaling = adsk.fusion.SweepProfileScalingOptions.SweepProfileNoScalingOption
        sw = comp.features.sweepFeatures.add(si)
        return tbm.copy(sw.bodies.item(0))
    finally:
        for i in range(tl.count - 1, start - 1, -1):
            tl.item(i).entity.deleteMe()


def tapped(design, comp, tbm, body, height, fit=None):
    """`body` (standing at the origin, 0..height) with the nut's thread cut through it on the z
    axis: the bolt's thread grown THREAD_FIT on the radius, countersunk 45° at both faces."""
    fit = THREAD_FIT if fit is None else fit
    r_in = BOLT_D / 2 - THREAD_H + fit
    r_out = BOLT_D / 2 + fit
    tap = tbm.createCylinderOrCone(P(0, 0, -1), r_in / 10, P(0, 0, height + 1), r_in / 10)
    ridge = helix_ridge(design, comp, tbm, r_in, THREAD_H, THREAD_CREST, THREAD_P, -2 * THREAD_P,
                        math.ceil(height / THREAD_P) + 4)
    tbm.booleanOperation(tap, ridge, adsk.fusion.BooleanTypes.UnionBooleanType)
    sink = THREAD_H + 0.4                              # countersinks: 45°, from just past the crest
    for z0, z1 in ((-0.01, sink), (height + 0.01, height - sink)):
        tbm.booleanOperation(tap, tbm.createCylinderOrCone(P(0, 0, z0), (r_out + 0.4) / 10, P(0, 0, z1), (r_out + 0.4 - sink - 0.01) / 10),
                             adsk.fusion.BooleanTypes.UnionBooleanType)
    tbm.booleanOperation(body, tap, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    return body


def fillet_copy(design, comp, tbm, body, sets, chain=False):
    """A copy of `body` rounded in a scratch feature: `sets` is a list of (pick, r), each pick
    choosing the edges to round r. A set the kernel cannot round at r is tried at smaller radii,
    one set at a time; what was done is printed."""
    tl = design.timeline
    start = tl.count
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    comp.bRepBodies.add(body, bf).name = '_fillet'
    bf.finishEdit()
    fillets = comp.features.filletFeatures
    try:
        for pick, r in sets:
            done = False
            while not done and r >= 0.3:
                edges = pick(comp.bRepBodies.itemByName('_fillet'))
                if not edges:
                    raise RuntimeError('no edges to round')
                fi = fillets.createInput()
                fi.edgeSetInputs.addConstantRadiusEdgeSet(collection(edges), adsk.core.ValueInput.createByReal(r / 10), chain)
                try:
                    fillets.add(fi)
                    done = True
                    print('  rounded', len(edges), 'edges R%.2f' % r)
                except RuntimeError:
                    r *= 0.75
            if not done:
                print('  WARNING: could not round', len(edges), 'edges')
        return tbm.copy(comp.bRepBodies.itemByName('_fillet'))
    finally:
        for i in range(tl.count - 1, start - 1, -1):    # drop the scratch features
            tl.item(i).entity.deleteMe()


def rounded(design, comp, tbm, bodies):
    """Fillet the raw walls, their inset copy, the roof slab and the inside in a scratch base
    feature and return rounded copies. The inset copy gets the walls' radii less TEX_D, so it
    is the walls offset inwards."""
    tl = design.timeline
    start = tl.count
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    names = ['_walls', '_inset', '_cap', '_void']
    for b, nm in zip(bodies, names):
        comp.bRepBodies.add(b, bf).name = nm
    bf.finishEdit()
    fillets = comp.features.filletFeatures

    def fillet(name, pick, r):
        body = comp.bRepBodies.itemByName(name)
        edges = pick(body)
        if not edges:
            raise RuntimeError('no edges to round on ' + name)
        fi = fillets.createInput()
        fi.edgeSetInputs.addConstantRadiusEdgeSet(collection(edges), adsk.core.ValueInput.createByReal(r / 10), True)
        fillets.add(fi)

    def vertical(e):
        a, b = e.startVertex, e.endVertex
        if not (a and b and isinstance(e.geometry, adsk.core.Line3D)):
            return False
        a, b = a.geometry, b.geometry
        return abs(a.z - b.z) > 0.1 and abs(a.x - b.x) < 1e-4 and abs(a.y - b.y) < 1e-4

    def face_is(f, n):
        return face_normal(f).dotProduct(adsk.core.Vector3D.create(*n)) > 0.999

    def has(e, n):
        return any(face_is(f, n) for f in e.faces)

    roof_n, slope_n = ROOF[1], CHAMFER[1]
    down_roof = (-roof_n[0], -roof_n[1], -roof_n[2])

    for name, d in (('_walls', 0.0), ('_inset', TEX_D)):
        fillet(name, lambda b: [e for e in b.edges if vertical(e)], R_CORNER - d)
    # the roof shell: its corners round the walls' corners (R_CORNER + OVERHANG covers the walls'
    # corners also at the low end, where it does not overhang), then every other edge
    fillet('_cap', lambda b: [e for e in b.edges if vertical(e)], R_CORNER + OVERHANG)
    fillet('_cap', lambda b: sharp_edges(b, lambda e: False), R_LID)
    fillet('_void', lambda b: [e for e in b.edges if vertical(e)], R_CORNER - T)

    res = [tbm.copy(comp.bRepBodies.itemByName(nm)) for nm in names]
    for i in range(tl.count - 1, start - 1, -1):    # drop the scratch features
        tl.item(i).entity.deleteMe()
    return res


def new_component(design, name):
    """A new component in an assembly; a part design has only its root, so use that."""
    root = design.rootComponent
    for occ in root.occurrences:
        if occ.component.name == name:
            return occ.component
    try:
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    except RuntimeError:
        return root
    occ.component.name = name
    return occ.component


def export(design, comp, parts, tbm, suffix='', names=None):
    """The four parts as STLs, each turned for printing:
    walls as they stand; roof standing on its front edge (cut flat there); vent upside down on
    its top; arch on its face; the small parts flat or standing."""
    em = design.exportManager
    pcomp = design.rootComponent
    s = (W_HIGH - W_LOW) / L
    out = BACK[1]
    turns = {'Walls': None,
             'Roof': (0.0, 1.0, 0.0),                        # standing on its front edge
             'Vent': (0.0, 0.0, -1.0),                       # its top down
             'Arch': (-out[0], -out[1], -out[2]),            # its face down
             'Cap': None, 'Cap posts': None, 'Bolts': None, 'Spacer nuts': None, 'Wing nuts': None, 'Mounts': None}
    for name in names or PARTS:
        b = parts[name]
        to = turns[name]
        if to is not None:
            m = adsk.core.Matrix3D.create()
            m.setToRotateTo(adsk.core.Vector3D.create(*to), adsk.core.Vector3D.create(0, 0, 1))
            tbm.transform(b, m)
        if name == 'Roof':                       # turn it on the plate so it fits the bed best
            best = None
            for deg in range(0, 91, 3):
                c = tbm.copy(b)
                r = adsk.core.Matrix3D.create()
                r.setToRotation(math.radians(deg), adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0))
                tbm.transform(c, r)
                cb = c.boundingBox
                size = max(cb.maxPoint.x - cb.minPoint.x, cb.maxPoint.y - cb.minPoint.y)
                if best is None or size < best[0]:
                    best = (size, r)
            tbm.transform(b, best[1])
        bb = b.boundingBox
        t = adsk.core.Matrix3D.create()
        t.translation = adsk.core.Vector3D.create(-bb.minPoint.x, -bb.minPoint.y, -bb.minPoint.z)
        tbm.transform(b, t)
        bb = b.boundingBox
        print(name, 'on the plate %.1f x %.1f, %.1f high' % ((bb.maxPoint.x - bb.minPoint.x) * 10,
              (bb.maxPoint.y - bb.minPoint.y) * 10, (bb.maxPoint.z - bb.minPoint.z) * 10))
    bf = pcomp.features.baseFeatures.add()
    bf.startEdit()
    for name in names or PARTS:
        pcomp.bRepBodies.add(parts[name], bf)
    bf.finishEdit()
    for i, name in enumerate(names or PARTS):
        o = em.createSTLExportOptions(bf.bodies.item(i), os.path.join(OUT_DIR, 'rat_house_%s%s.stl' % (name.lower().replace(' ', '_'), suffix)))
        o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(o)
    bf.deleteMe()                    # the print copies were only for the STLs
    print('exported to', OUT_DIR)
