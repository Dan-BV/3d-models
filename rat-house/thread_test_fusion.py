"""Thread test for the rat house's bolts and wing nuts (Fusion API script).

A short stud with the bolts' thread (45° flanks, pitch 3, Ø12) on a round foot, and three thin
nuts tapped with the nuts' thread at different clearances on the radius: 0.3, 0.4 (the house's
THREAD_FIT) and 0.5, marked with one, two and three notches. Print the stud standing on its foot
and the nuts flat, in the same PETG and settings as the bolts, and screw each nut on: the
tightest that still turns by hand all the way down is the one to use.

Uses the thread from rat_house_fusion.py. Built at X = OFFSET_X; rerunning replaces it.
Set OUT_DIR to export thread_test_stud.stl and thread_test_nuts.stl.
"""
import math
import os
import adsk.core
import adsk.fusion

FITS = (0.3, 0.4, 0.5)
STUD_LEN = 15.0             # threaded length: five turns
FOOT = (30.0, 3.0)          # the stud's foot: diameter, thickness
NUT_T = 6.0                 # the nuts: two turns of thread
NUT_D = 24.0
OFFSET_X = 520.0
OUT_DIR = ''
NAMES = ('Thread test',)
HOUSE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rat_house_fusion.py')


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    comp = design.rootComponent
    tbm = adsk.fusion.TemporaryBRepManager.get()
    tl = design.timeline
    for i in range(tl.count - 1, -1, -1):
        it = tl.item(i)
        if it.name in NAMES and it.entity:
            it.entity.deleteMe()
    h = {'__name__': 'rh', '__file__': HOUSE}
    exec(compile(open(HOUSE, encoding='utf-8').read(), HOUSE, 'exec'), h)
    P = h['P']
    UNION = adsk.fusion.BooleanTypes.UnionBooleanType
    CUT = adsk.fusion.BooleanTypes.DifferenceBooleanType
    INTERSECT = adsk.fusion.BooleanTypes.IntersectionBooleanType

    def cyl(a, b, r, r2=None):
        return tbm.createCylinderOrCone(P(*a), r / 10, P(*b), (r if r2 is None else r2) / 10)

    def moved(b, x, y):
        t = adsk.core.Matrix3D.create()
        t.translation = adsk.core.Vector3D.create((x + OFFSET_X) / 10, y / 10, 0)
        tbm.transform(b, t)
        return b

    # the stud: made like the house's bolt above its foot
    fd, ft = FOOT
    top = ft + STUD_LEN
    r_root = h['BOLT_D'] / 2 - h['THREAD_H']
    stud = cyl((0, 0, 0), (0, 0, ft), fd / 2)
    tbm.booleanOperation(stud, cyl((0, 0, ft - 0.5), (0, 0, top - 0.8), r_root), UNION)
    tbm.booleanOperation(stud, cyl((0, 0, top - 0.8), (0, 0, top), r_root, r_root - 0.8), UNION)
    ridge = h['helix_ridge'](design, comp, tbm, r_root, h['THREAD_H'], h['THREAD_CREST'], h['THREAD_P'],
                             ft - h['THREAD_P'], math.ceil(STUD_LEN / h['THREAD_P']) + 2)
    tip = top - (r_root - 0.2)
    tbm.booleanOperation(ridge, cyl((0, 0, ft), (0, 0, top), r_root, r_root + top - ft), INTERSECT)
    tbm.booleanOperation(ridge, cyl((0, 0, tip - 20), (0, 0, top), r_root - 0.2 + top - tip + 20, r_root - 0.2), INTERSECT)
    tbm.booleanOperation(stud, ridge, UNION)
    moved(stud, 0, 0)

    nuts = None
    for i, fit in enumerate(FITS):
        n = cyl((0, 0, 0), (0, 0, NUT_T), NUT_D / 2)
        for k in range(i + 1):                         # notches: which clearance it is
            a = math.radians(90 + 25 * (k - i / 2))
            c = (NUT_D / 2 * math.cos(a), NUT_D / 2 * math.sin(a))
            tbm.booleanOperation(n, cyl((c[0], c[1], -1), (c[0], c[1], NUT_T + 1), 1.2), CUT)
        n = h['tapped'](design, comp, tbm, n, NUT_T, fit)
        moved(n, fd / 2 + 4 + NUT_D / 2 + i * (NUT_D + 4), 0)
        if nuts is None:
            nuts = n
        else:
            tbm.booleanOperation(nuts, n, UNION)

    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    comp.bRepBodies.add(stud, bf)
    comp.bRepBodies.add(nuts, bf)
    bf.finishEdit()
    bf.name = 'Thread test'
    sb, nb = bf.bodies.item(0), bf.bodies.item(1)
    sb.name, nb.name = 'Thread test stud', 'Thread test nuts'
    print('stud %.1f cm3, nuts %.1f cm3, clearances %s' % (sb.volume, nb.volume, FITS))
    if OUT_DIR:
        em = design.exportManager
        for body, fn in ((sb, 'thread_test_stud.stl'), (nb, 'thread_test_nuts.stl')):
            o = em.createSTLExportOptions(body, os.path.join(OUT_DIR, fn))
            o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            em.execute(o)
        print('exported to', OUT_DIR)
