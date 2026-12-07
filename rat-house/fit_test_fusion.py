"""Fit test for the rat house's press fits (Fusion API script).

A plate as thick as the house's walls with two rows of holes, each hole wider than its pin by
a different clearance on the radius, the clearance raised beside it in hundredths of a mm;
and pins to try in them: two Ø3.5 like the vent cap's posts (chamfered the same way) and a
Ø12 tube. Print the plate flat and the pins standing, in the same filament and settings as the
house, then try each pin in each hole and note which go in freely, which go in tight and which
do not go in at all. The house's clearances (FIT, SPIGOT_FIT, GROOVE_FIT…) are set from that.

Millimetres. Built at X = OFFSET_X, beside the house; rerunning replaces the earlier test.
Set OUT_DIR to export fit_test_plate.stl and fit_test_pins.stl.
"""
import os
import adsk.core
import adsk.fusion

CLEARANCES = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]   # on the radius
SMALL_D, BIG_D = 3.5, 12.0
PLATE_T = 5.0               # about as deep as the house's post holes
CH = 0.6                    # chamfer on the pins' ends
TEXT_H = 3.2
TEXT_DEPTH = 0.6            # the labels stand this far proud of the plate
OFFSET_X = 400.0
OUT_DIR = ''
NAMES = ('Fit test', 'Fit test labels sketch', 'Fit test labels', 'Fit test plane')


def P(x, y, z):
    return adsk.core.Point3D.create((x + OFFSET_X) / 10, y / 10, z / 10)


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

    def cyl(a, b, r, r2=None):
        return tbm.createCylinderOrCone(P(*a), r / 10, P(*b), (r if r2 is None else r2) / 10)

    def box(cx, cy, cz, lx, ly, lz):
        return tbm.createBox(adsk.core.OrientedBoundingBox3D.create(
            P(cx, cy, cz), adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0), lx / 10, ly / 10, lz / 10))

    CUT = adsk.fusion.BooleanTypes.DifferenceBooleanType
    UNION = adsk.fusion.BooleanTypes.UnionBooleanType
    n = len(CLEARANCES)
    # one column per clearance: the big hole, the small one under it, the label under that
    pitch = BIG_D + 2 * CLEARANCES[-1] + 1.6
    big_x = [1.6 + pitch / 2 + pitch * i for i in range(n)]
    small_x = big_x
    width = big_x[-1] + pitch / 2 + 1.6
    y_big = 1.6 + BIG_D / 2 + CLEARANCES[-1]
    y_small = y_big + BIG_D / 2 + 4.5
    y_label = y_small + 6.0
    height = y_label + TEXT_H / 2 + 1.6
    plate = box(width / 2, height / 2, PLATE_T / 2, width, height, PLATE_T)
    for i, c in enumerate(CLEARANCES):
        tbm.booleanOperation(plate, cyl((small_x[i], y_small, -1), (small_x[i], y_small, PLATE_T + 1), SMALL_D / 2 + c), CUT)
        tbm.booleanOperation(plate, cyl((big_x[i], y_big, -1), (big_x[i], y_big, PLATE_T + 1), BIG_D / 2 + c), CUT)

    def pin(x, y, d, length):
        r = d / 2
        p = cyl((x, y, CH), (x, y, length - CH), r)
        tbm.booleanOperation(p, cyl((x, y, 0), (x, y, CH), r - CH, r), UNION)
        tbm.booleanOperation(p, cyl((x, y, length - CH), (x, y, length), r, r - CH), UNION)
        return p

    pins = pin(5, -10, SMALL_D, 12.0)
    tbm.booleanOperation(pins, pin(12, -10, SMALL_D, 12.0), UNION)
    big = pin(25, -10, BIG_D, 10.0)                    # a tube: the fit is on its outside
    tbm.booleanOperation(big, cyl((25, -10, -1), (25, -10, 11), BIG_D / 2 - 2.0), CUT)
    tbm.booleanOperation(pins, big, UNION)

    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    comp.bRepBodies.add(plate, bf)
    comp.bRepBodies.add(pins, bf)
    bf.finishEdit()
    bf.name = 'Fit test'
    plate_b, pins_b = bf.bodies.item(0), bf.bodies.item(1)
    plate_b.name, pins_b.name = 'Fit test plate', 'Fit test pins'

    # the clearances raised in hundredths of a mm, under each column
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(PLATE_T / 10))
    pl = comp.constructionPlanes.add(pi)
    pl.name = 'Fit test plane'
    sk = comp.sketches.add(pl)
    sk.name = 'Fit test labels sketch'
    texts = adsk.core.ObjectCollection.create()
    for i, c in enumerate(CLEARANCES):
        for x, y in ((big_x[i], y_label),):
            ti = sk.sketchTexts.createInput2('%d' % round(c * 100), TEXT_H / 10)
            a = sk.modelToSketchSpace(P(x - pitch / 2, y - TEXT_H / 2 - 0.5, PLATE_T))
            b = sk.modelToSketchSpace(P(x + pitch / 2, y + TEXT_H / 2 + 0.5, PLATE_T))
            ti.setAsMultiLine(a, b, adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
                              adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0)
            texts.add(sk.sketchTexts.add(ti))
    ext = comp.features.extrudeFeatures
    ei = ext.createInput(texts, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(TEXT_DEPTH / 10))   # raised
    ei.participantBodies = [plate_b]
    ef = ext.add(ei)
    ef.name = 'Fit test labels'
    print('plate %.0f x %.0f x %.0f mm, holes: Ø%.1f and Ø%.0f + clearance on the radius %s'
          % (width, height, PLATE_T, SMALL_D, BIG_D, CLEARANCES))

    if OUT_DIR:
        em = design.exportManager
        for body, fn in ((comp.bRepBodies.itemByName('Fit test plate'), 'fit_test_plate.stl'),
                         (comp.bRepBodies.itemByName('Fit test pins'), 'fit_test_pins.stl')):
            o = em.createSTLExportOptions(body, os.path.join(OUT_DIR, fn))
            o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            em.execute(o)
        print('exported to', OUT_DIR)
