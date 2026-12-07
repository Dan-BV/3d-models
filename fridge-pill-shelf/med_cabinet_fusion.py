"""Concept: a fridge door medicine cabinet, shaped like a tip-out shoe cabinet.

A 200 x 200 x 100 mm box for the medicines and ointments that have to be kept cold. It hangs
on the door liner like a regular door bin (ears on its sides with slots open at the bottom drop
over bosses on the liner). Two closed tip-out bins swing forward on pins at their bottom front
edge, so tubes and bottles stay inside a closed box instead of on an open shelf.

Run in Autodesk Fusion (Utilities > Scripts) or through the Fusion MCP server. It opens a new
direct-modelling document. Units in the script are mm; the model is built with X across the
door, -Y towards the user, Z up, and the top component is turned to the design's modelling
orientation (Y up or Z up). The back of the body lies on the liner.
"""
import math

import adsk.core
import adsk.fusion

C = 0.1  # mm -> cm (Fusion API units)
P3 = adsk.core.Point3D.create
V3 = adsk.core.Vector3D.create

# --- body (outside 200 x 200 x 100) ---
W = 200.0        # width
D = 100.0        # depth from the door liner
H = 200.0        # height
T = 2.5          # wall thickness
TIERS = 2
HT = (H - (TIERS + 1) * T) / TIERS     # clear height of one tier
EAR_W = 9.0      # side ears with the hanging slots

# --- tip-out bin (own frame: pivot axis on X through the origin, front panel at y < 0) ---
PIVOT_Y, PIVOT_DZ = 4.0, 3.0       # pivot from the body front / above the tier floor
GAP = 1.0
WF = W - 2 * T - 2 * GAP           # front panel width
WB = WF - 8.0                      # bin width (pins and clearance at the sides)
TS = 1.6                           # bin side walls
R = HT - 4.0                       # sides are arcs around the pivot: they swing inside the tier
A_BACK = 52.0                      # top of the back wall, degrees from the vertical
FLOOR_D = 50.0                     # floor depth (outside)
DIV_X = -WB / 2 + 62.0             # half-height divider: a narrow pocket for bottles
OPEN_DEG = 35.0                    # how far the upper bin is shown tipped out

tbm = adsk.fusion.TemporaryBRepManager.get()
UNION = adsk.fusion.BooleanTypes.UnionBooleanType
DIFF = adsk.fusion.BooleanTypes.DifferenceBooleanType
INTER = adsk.fusion.BooleanTypes.IntersectionBooleanType


def tbox(x0, x1, y0, y1, z0, z1):
    c = P3((x0 + x1) / 2 * C, (y0 + y1) / 2 * C, (z0 + z1) / 2 * C)
    obb = adsk.core.OrientedBoundingBox3D.create(
        c, V3(1, 0, 0), V3(0, 1, 0), abs(x1 - x0) * C, abs(y1 - y0) * C, abs(z1 - z0) * C)
    return tbm.createBox(obb)


def tcyl(p0, p1, r):
    return tbm.createCylinderOrCone(P3(*[v * C for v in p0]), r * C,
                                    P3(*[v * C for v in p1]), r * C)


def tsphere(p, r):
    return tbm.createSphere(P3(*[v * C for v in p]), r * C)


def boo(a, b, op):
    tbm.booleanOperation(a, b, op)
    return a


def moved(body, dx=0.0, dy=0.0, dz=0.0):
    b = tbm.copy(body)
    m = adsk.core.Matrix3D.create()
    m.translation = V3(dx * C, dy * C, dz * C)
    tbm.transform(b, m)
    return b


def rrect(xc, y0, w, d, z0, z1, r):
    """Rounded-corner block: w across X centred on xc, d along Y from y0, vertical edges radius r."""
    b = tbox(xc - w / 2 + r, xc + w / 2 - r, y0, y0 + d, z0, z1)
    boo(b, tbox(xc - w / 2, xc + w / 2, y0 + r, y0 + d - r, z0, z1), UNION)
    for sx in (-1, 1):
        for y in (y0 + r, y0 + d - r):
            x = xc + sx * (w / 2 - r)
            boo(b, tcyl((x, y, z0), (x, y, z1), r), UNION)
    return b


def yz_prism(comp, pts, width):
    """A closed (y, z) polygon extruded symmetrically along X, as a temporary body."""
    sk = comp.sketches.add(comp.yZConstructionPlane)
    sp = [sk.modelToSketchSpace(P3(0, y * C, z * C)) for y, z in pts]
    lines = sk.sketchCurves.sketchLines
    for i in range(len(sp)):
        lines.addByTwoPoints(sp[i], sp[(i + 1) % len(sp)])
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(sk.profiles.item(0),
                          adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(width * C), True)
    feat = ext.add(inp)
    body = feat.bodies.item(0)
    tb = tbm.copy(body)
    body.deleteMe()
    sk.deleteMe()
    return tb


def arc_pts(r, a0, a1, n=24):
    return [(r * math.sin(math.radians(a0 + (a1 - a0) * i / n)),
             r * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def appearance(design, name, rgb, glossy=True, opacity=None):
    app = adsk.core.Application.get()
    a = design.appearances.itemByName(name)
    if a:
        return a
    lib = app.materialLibraries.itemByName('Fusion Appearance Library')
    want = 'Plastic - Glossy' if glossy else 'Plastic - Matte'
    src = None
    for i in range(lib.appearances.count):
        if lib.appearances.item(i).name.startswith(want):
            src = lib.appearances.item(i)
            break
    a = design.appearances.addByCopy(src, name)
    for i in range(a.appearanceProperties.count):
        p = adsk.core.ColorProperty.cast(a.appearanceProperties.item(i))
        if p and p.isReadOnly is False:
            p.value = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255)
            break
    return a


def add_body(comp, tb, name, look):
    b = comp.bRepBodies.add(tb)
    b.name = name
    if look:
        b.appearance = look
    return b


def mat(rot_x_deg=0.0, t=(0.0, 0.0, 0.0), pivot=(0.0, 0.0, 0.0)):
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.radians(rot_x_deg), V3(1, 0, 0),
                    P3(pivot[0] * C, pivot[1] * C, pivot[2] * C))
    tr = adsk.core.Matrix3D.create()
    tr.translation = V3(t[0] * C, t[1] * C, t[2] * C)
    m.transformBy(tr)            # rotate, then move
    return m


def chain(*ms):
    """chain(a, b, c): apply a, then b, then c."""
    out = adsk.core.Matrix3D.create()
    for m in ms:
        out.transformBy(m)
    return out


# ---------------------------------------------------------------- geometry
def build_body(comp, look):
    b = tbox(-W / 2, W / 2, 0, D, 0, H)
    for k in range(TIERS):
        z0 = T + k * (HT + T)
        boo(b, tbox(-W / 2 + T, W / 2 - T, -1, D - T, z0, z0 + HT), DIFF)
    for s in (-1, 1):
        x_in, x_out = s * W / 2, s * (W / 2 + EAR_W)
        ear = tbox(min(x_in, x_out), max(x_in, x_out), D - 45, D - 15, H - 70, H - 5)
        xs0, xs1 = s * (W / 2 + 3), s * (W / 2 + EAR_W + 1)
        boo(ear, tbox(min(xs0, xs1), max(xs0, xs1), D - 36, D - 24, H - 71, H - 14), DIFF)
        boo(b, ear, UNION)
    add_body(comp, b, 'Body', look)


def build_bin(comp, look_shell):
    top = (R * math.sin(math.radians(A_BACK)), R * math.cos(math.radians(A_BACK)))
    outer = [(-0.5, -2), (FLOOR_D, -2), top] + arc_pts(R, A_BACK, 0)[1:-1] + [(0, R), (-0.5, R)]
    shell = yz_prism(comp, outer, WB)
    dy, dz = top[0] - FLOOR_D, top[1] + 2
    n = math.hypot(dy, dz)
    off = (-2 * dz / n, 2 * dy / n)
    p0 = (FLOOR_D + off[0] + (2 + off[1]) * dy / dz, 0.0)    # inner face of the back at z = 0
    far = (p0[0] + dy / dz * 140, 140)
    inner = [(-1, 0), p0, far, (-1, 140)]
    boo(shell, yz_prism(comp, inner, WB - 2 * TS), DIFF)
    # one divider, half height
    part = yz_prism(comp, inner, TS)
    boo(part, yz_prism(comp, outer, TS), INTER)
    boo(part, tbox(-TS, TS, -50, 150, -5, 45), INTER)
    boo(shell, moved(part, dx=DIV_X), UNION)
    # pivot pins
    for s in (-1, 1):
        boo(shell, tcyl((s * WB / 2 - s * 0.5, 0, 0), (s * (WB / 2 + 3), 0, 0), 3), UNION)
    # front panel with a finger groove under its top edge and a label recess
    panel = tbox(-WF / 2, WF / 2, -4, -0.5, -1, HT - 4)
    boo(panel, tbox(-45, 45, -4.1, -2, HT - 16, HT - 7), DIFF)
    boo(panel, tbox(-50, 50, -4.1, -3.4, 22, 44), DIFF)  # label: what is inside
    boo(shell, panel, UNION)
    add_body(comp, shell, 'Tip-out bin', look_shell)


def build_contents(comp, look_tube, look_cap, look_pack, look_glass):
    """Stand-ins for scale: an ointment tube, a medicine pack and a dropper bottle."""
    tube = tcyl((-20, 34, 13), (75, 34, 13), 13)
    boo(tube, tbox(-28, -20, 26, 42, 11, 15), UNION)                 # crimped end
    add_body(comp, tube, 'Ointment tube', look_tube)
    add_body(comp, tcyl((75, 34, 13), (88, 34, 13), 7), 'Tube cap', look_cap)
    add_body(comp, tbox(10, 70, 2, 20, 0, 70), 'Medicine pack', look_pack)
    add_body(comp, tcyl((DIV_X - 30, 18, 0), (DIV_X - 30, 18, 55), 13), 'Bottle', look_glass)
    add_body(comp, tcyl((DIV_X - 30, 18, 55), (DIV_X - 30, 18, 68), 8), 'Bottle cap', look_cap)


def build_liner(comp, look, look_boss):
    z0, z1 = -160.0, H + 160.0
    add_body(comp, tbox(-W / 2 - 45, W / 2 + 45, D, D + 4, z0, z1), 'Liner back', look)
    for s in (-1, 1):
        xa, xb = s * (W / 2 + EAR_W + 0.5), s * (W / 2 + EAR_W + 25)
        add_body(comp, tbox(min(xa, xb), max(xa, xb), 40, D, z0, z1), 'Liner flank', look)
        xc = s * (W / 2 + 3.5)
        add_body(comp, tcyl((xa, D - 30, H - 20), (xc, D - 30, H - 20), 5.5), 'Boss', look_boss)


# ---------------------------------------------------------------- assembly
def run(_context: str):
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    des = adsk.fusion.Design.cast(app.activeProduct)
    des.designType = adsk.fusion.DesignTypes.DirectDesignType
    root = des.rootComponent

    white = appearance(des, 'Cabinet white', (245, 245, 242))
    flap_c = appearance(des, 'Bin mint', (190, 228, 220))
    liner = appearance(des, 'Liner', (215, 218, 222), glossy=False)
    boss = appearance(des, 'Boss', (150, 155, 160), glossy=False)
    tube_l = appearance(des, 'Tube', (235, 240, 250))
    cap_l = appearance(des, 'Cap', (40, 90, 170))
    pack_l = appearance(des, 'Pack', (120, 190, 230), glossy=False)
    glass_l = appearance(des, 'Brown glass', (120, 60, 20))

    # every component is built at the identity and moved afterwards, so that sketches and
    # face picks work in component space
    placed = []

    def new_occ(parent, name, m):
        occ = parent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        placed.append((occ, m))
        return occ

    up = adsk.core.DefaultModelingOrientations.YUpModelingOrientation
    y_up = app.preferences.generalPreferences.defaultModelingOrientation == up
    top_occ = new_occ(root, 'Fridge med cabinet', mat(-90.0 if y_up else 0.0))
    top = top_occ.component

    build_body(new_occ(top, 'Body', mat()).component, white)
    build_liner(new_occ(top, 'Door liner', mat()).component, liner, boss)

    bin_comp = None
    for tier, deg in ((0, 0.0), (1, OPEN_DEG)):
        m_bin = mat(deg, (0, PIVOT_Y, T + tier * (HT + T) + PIVOT_DZ))
        if bin_comp is None:
            bin_comp = new_occ(top, 'Tip-out bin', m_bin).component
            build_bin(bin_comp, flap_c)
        else:
            top.occurrences.addExistingComponent(bin_comp, m_bin)
        if tier == 1:
            build_contents(new_occ(top, 'Contents', m_bin).component,
                           tube_l, cap_l, pack_l, glass_l)

    for occ, m in placed:
        occ.transform = m          # native occurrences: relative to the parent

    app.activeViewport.fit()
    print(f'tier {HT:.2f} mm, bin {WB:.1f} mm wide, arc R {R:.2f} mm')
