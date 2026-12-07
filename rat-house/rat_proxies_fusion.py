"""Two rat stand-ins for checking how the rats fit in the house (Fusion API script).

Each rat is a pear 130 mm long and 80 mm across at its wide end, lying on the floor:
a Ø80 sphere for the back, a Ø44 sphere for the head and the cone tangent to both. They are
rounder and taller than a real 250–300 g rat (382 cm³ against about 280), so they err on the
tight side. The script replaces the "Rats" base feature of a previous run, checks the pears
against each other and against the bodies "Walls" and "Roof", and paints them red.

POSES are (x, y of the pear's middle, heading in degrees, 0 = nose towards +x), found by a
2D search for the largest gap with the door kept clear; see README.md.
"""
import math
import adsk.core
import adsk.fusion

LENGTH, R_BACK, R_HEAD = 130.0, 40.0, 22.0
POSES = {'Rat A': (88.0, 54.0, 195.0), 'Rat B': (190.0, 96.0, 285.0)}
FEATURE = 'Rats'


def P(x, y, z):
    return adsk.core.Point3D.create(x / 10, y / 10, z / 10)


def run(_context: str):
    d = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
    c = d.rootComponent
    tbm = adsk.fusion.TemporaryBRepManager.get()
    UNION = adsk.fusion.BooleanTypes.UnionBooleanType
    INTERSECT = adsk.fusion.BooleanTypes.IntersectionBooleanType
    tl = d.timeline
    for i in range(tl.count - 1, -1, -1):
        if tl.item(i).name == FEATURE:
            tl.item(i).entity.deleteMe()

    cb, cs = R_BACK, LENGTH - R_HEAD
    al = math.asin((R_BACK - R_HEAD) / (cs - cb))
    z = R_BACK

    def pear():
        b = tbm.createSphere(P(cb, 0, z), R_BACK / 10)
        tbm.booleanOperation(b, tbm.createSphere(P(cs, 0, z), R_HEAD / 10), UNION)
        tbm.booleanOperation(b, tbm.createCylinderOrCone(
            P(cb + R_BACK * math.sin(al), 0, z), R_BACK * math.cos(al) / 10,
            P(cs + R_HEAD * math.sin(al), 0, z), R_HEAD * math.cos(al) / 10), UNION)
        return b

    bodies = {}
    for name, (x, y, a) in POSES.items():
        b = pear()
        m = adsk.core.Matrix3D.create()
        m.setToRotation(math.radians(a), adsk.core.Vector3D.create(0, 0, 1), P(LENGTH / 2, 0, 0))
        tbm.transform(b, m)
        t = adsk.core.Matrix3D.create()
        t.translation = adsk.core.Vector3D.create((x - LENGTH / 2) / 10, y / 10, 0)
        tbm.transform(b, t)
        bodies[name] = b

    def overlap(a, b):
        t = tbm.copy(a)
        tbm.booleanOperation(t, tbm.copy(b), INTERSECT)
        return round(t.volume * 1000, 1)

    for name, b in bodies.items():
        for other in ('Walls', 'Roof'):
            ob = c.bRepBodies.itemByName(other)
            if ob:
                print(name, 'overlap with', other, overlap(b, ob), 'mm³')
    names = list(bodies)
    print('rats overlap', overlap(bodies[names[0]], bodies[names[1]]), 'mm³')

    bf = c.features.baseFeatures.add()
    bf.startEdit()
    for b in bodies.values():
        c.bRepBodies.add(b, bf)
    bf.finishEdit()
    bf.name = FEATURE
    lib = adsk.core.Application.get().materialLibraries.itemByName('Fusion Appearance Library')
    src = lib.appearances.itemByName('Paint - Enamel Glossy (Red)') if lib else None
    ap = (d.appearances.itemByName(src.name) or d.appearances.addByCopy(src, src.name)) if src else None
    for i, name in enumerate(names):
        body = bf.bodies.item(i)
        body.name = name
        if ap:
            body.appearance = ap
