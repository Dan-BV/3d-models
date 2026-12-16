# v4: три рамы с равным шагом, две диагонали на ласточкином хвосте, две треугольные плиты на ласточкином хвосте.
# python3 build_v4.py <out.json>  -> шаги для SolidCraft (mcp batch path)
# Импорт модуля (import build_v4) даёт тот же список шагов в build_v4.C — его использует скрипт для Fusion 360.
import json, sys, math
C = []
def add(c, p): C.append({"command": c, "params": p})
def box(name, corner, l, w, h, op, body=None, targets=None):
    p = {"corner": corner, "length": l, "width": w, "height": h, "operation": op, "name": name}
    if body: p["body_name"] = body
    if targets: p["targets"] = targets
    add("solid.box", p)
def fillet(name, edges, r): add("solid.fillet", {"edges": edges, "radius": r, "name": name})

CW, CH, CD = 595, 409, 300
SD, SH = 250, 200            # глубина и высота рам
Y0 = CD - SD                 # 50: перед рам
m = 18                       # ширина элементов рамы
tE, tM = 8, 16               # толщина крайних и средней рамы
B = 238                      # пролёт в свету
c = 0.2                      # зазор в Т-пазах
xs = [0, tE + B, tE + B + tM + B]          # 0, 248, 500
ts = [tE, tM, tE]
XE = xs[2] + tE                            # 508: правый край конструкции
ZD = SH                      # низ обшивки = верх рам

add("new_design", {})
for k, v in dict(CW=CW, CH=CH, CD=CD, SD=SD, SH=SH, B=B).items():
    add("parameters.add", {"name": k, "expression": f"{v} mm"})

# --- рамы: замкнутая петля 250 x 200, элементы 18, передний нижний угол R20, остальные прямые, окно R12
for i, (x0, t) in enumerate(zip(xs, ts), 1):
    n = f"F{i}"; xm = x0 + t / 2
    box(n + "_Plate", [x0, Y0, 0], t, SD, SH, "new", body=n)
    box(n + "_Win", [x0 - 1, Y0 + m, m], t + 2, SD - 2 * m, SH - 2 * m, "cut", targets=[n])
    fillet(n + "_Out", [[xm, Y0, 0]], 20)   # скруглён только передний нижний угол
    fillet(n + "_WinR", [[xm, Y0 + m, m], [xm, CD - m, m], [xm, Y0 + m, SH - m], [xm, CD - m, SH - m]], 12)

# --- задние связи: по одной диагонали в пролёте (зеркально, домиком к средней раме), сечение 14 x 8.
#     На торцах — шипы «ласточкин хвост» (глубина 3, развал 15° в каждую сторону по высоте).
#     Пазы в задних ножках рам короткие (8 мм), открыты только назад: диагональ вдвигается сзади вперёд
#     сразу в обе рамы до упора в закрытый передний конец паза; назад её не пускает стенка шкафа.
#     Хвост держит и растяжение, и сжатие: работают обе диагонали.
ry0, ry1 = CD - 8, CD           # задняя грань диагонали вровень с задней гранью рам
RZ = SH - 0.5                # 199.5: верх диагонали, на 0.5 ниже плиты
cl = 0.3                     # зазор торец диагонали - рама
dw = 14                      # ширина диагонали поперёк её оси
td = 3                       # глубина хвоста в раму
fl = td * math.tan(math.radians(15))   # развал хвоста на сторону
cd = 0.15                    # зазор в хвосте
def band_h(dx, dz):
    h = dw
    for _ in range(30): h = dw * (1 + ((dz - h) / dx) ** 2) ** 0.5
    return h

def dovetail(rb, tag, x_face, x_in, side, frame, z0, z1):
    # x_face: грань рамы; x_in: торец диагонали; side=-1 хвост влево (в раму слева), +1 вправо
    r0, r1 = z0 + 2.5, z1 - 4.5     # ≥ 1.5 мм стенки до пола; сверху стенка до паза плиты
    xd = x_face + side * td
    ten = [[x_in - side * 0.5, -r0], [x_face, -r0], [xd, -(r0 - fl)], [xd, -(r1 + fl)], [x_face, -r1], [x_in - side * 0.5, -r1]]
    add("sketch.create", {"plane": "XZ", "offset": ry0, "name": rb + tag + "Sk"})
    add("sketch.line", {"points": ten, "closed": True})
    add("sketch.finish", {})
    add("solid.extrude", {"distance": ry1 - ry0, "direction": "positive", "operation": "join", "targets": [rb], "name": rb + tag})
    xdc = x_face + side * (td + cd)
    pk = [[x_face - side * 0.5, -(r0 - cd)], [x_face, -(r0 - cd)], [xdc, -(r0 - fl - cd)], [xdc, -(r1 + fl + cd)], [x_face, -(r1 + cd)], [x_face - side * 0.5, -(r1 + cd)]]
    add("sketch.create", {"plane": "XZ", "offset": ry0 - cd, "name": rb + tag + "PkSk"})
    add("sketch.line", {"points": pk, "closed": True})
    add("sketch.finish", {})
    add("solid.extrude", {"distance": CD + 1 - (ry0 - cd), "direction": "positive", "operation": "cut", "targets": [frame], "name": rb + tag + "Pk"})

for rb, xl, xr, fl_, fr, low_left in [("R1", xs[0] + tE, xs[1], "F1", "F2", True),
                                       ("R2", xs[1] + tM, xs[2], "F2", "F3", False)]:
    a, b = xl + cl, xr - cl
    h0 = band_h(b - a, RZ)
    if low_left:
        pts = [[a, 0], [b, -(RZ - h0)], [b, -RZ], [a, -h0]]
        zl, zr = (0, h0), (RZ - h0, RZ)
    else:
        pts = [[a, -(RZ - h0)], [b, 0], [b, -h0], [a, -RZ]]
        zl, zr = (RZ - h0, RZ), (0, h0)
    add("sketch.create", {"plane": "XZ", "offset": ry0, "name": rb + "_DiagSk"})
    add("sketch.line", {"points": pts, "closed": True})
    add("sketch.finish", {})
    add("solid.extrude", {"distance": ry1 - ry0, "direction": "positive", "operation": "new", "body_name": rb, "name": rb + "_Diag"})
    dovetail(rb, "_DL", xl, a, -1, fl_, zl[0], zl[1])
    dovetail(rb, "_DR", xr, b, +1, fr, zr[0], zr[1])

# --- настил: треугольная плита-сэндвич 12 мм, стоит всей толщиной на верхних поясах рам.
#     Обшивка сверху 0.8, между ней и низом зигзаг из стенок 0.8 под ~45° (призмы вдоль пролёта).
#     Сплошного дна нет: снизу только опорные полосы 8 x 2 мм над рамами и пояса 4 x 0.8
#     под каждой нижней вершиной зигзага вдоль пролёта (нижняя полка балки).
#     Спереди и сзади закрывающие стенки 1.2; с торцов каналы открыты (стенки зигзага сами стоят на нижней обшивке над рамой).
#     Крепление к раме: снизу плиты над каждой рамой рейка «ласточкин хвост» вдоль глубины; в верхнем поясе рамы паз,
#     закрытый спереди (10 мм) и открытый назад. Плита вдвигается сзади вперёд до упора; назад не пускает стенка шкафа.
import math
DH = 12                      # толщина плиты
TT, TB, WT = 0.8, 0.8, 0.8   # обшивка верх, низ (опоры и пояса), стенка зигзага
PAD = 8                      # ширина опорной полосы над рамой
PT = 2.0                     # толщина опорной полосы
STW = 4                      # ширина пояса под вершиной
EW = 1.2                     # торцевые стенки плиты
SW = 1.2                     # передняя и задняя стенки
NP = 12                      # число шагов зигзага
xc = xs[1] + tM / 2          # 254: стык панелей над серединой F2
z0, z1 = ZD + TB, ZD + DH - TT   # низ и верх полости
# (имя, x от, x до, x скруглённого переднего угла, рейки: [(x центра, рама)])
xF1, xF2a, xF2b, xF3 = xs[0] + tE / 2, xs[1] + tM / 4, xs[1] + 3 * tM / 4, xs[2] + tE / 2
panels = [("D1", 0, xc, 0, [(xF1, "F1"), (xF2a, "F2")]),
          ("D2", xc, XE, XE, [(xF2b, "F2"), (xF3, "F3")])]
rw, rd = 3.0, 2.5            # рейка: ширина у корня, высота
rf = rd * math.tan(math.radians(15))   # развал на сторону
yr0 = Y0 + 10                # передний закрытый конец паза
for n, x0, x1, xo, rails in panels:
    box(n + "_Blank", [x0, Y0, ZD], x1 - x0, SD, DH, "new", body=n)
    box(n + "_Cav", [x0 - 1, Y0 + SW, z0], x1 - x0 + 2, SD - 2 * SW, z1 - z0, "cut", targets=[n])
    box(n + "_Bot", [x0 + PAD, Y0 + SW, ZD - 1], x1 - x0 - 2 * PAD, SD - 2 * SW, TB + 1.01, "cut", targets=[n])
    ya, yb = Y0 + SW, CD - SW
    half = (yb - ya) / (2 * NP)
    wh = WT * math.hypot(half, z1 - z0) / (z1 - z0)
    half = (yb - ya - wh) / (2 * NP)
    P = [(ya + k * half, z1 + 0.3 if k % 2 == 0 else z0 - 0.3) for k in range(2 * NP + 1)]
    pts = [[y, z] for y, z in P] + [[y + wh, z] for y, z in reversed(P)]
    add("sketch.create", {"plane": "YZ", "offset": x0, "name": n + "_ZigSk"})
    add("sketch.line", {"points": pts, "closed": True})
    add("sketch.finish", {})
    add("solid.extrude", {"distance": x1 - x0, "direction": "positive", "operation": "join", "targets": [n], "name": n + "_Zig"})
    for k in range(1, 2 * NP, 2):    # пояса под нижними вершинами
        yc = P[k][0] + wh / 2
        box(f"{n}_Chord{k}", [x0 + PAD - 0.5, yc - STW / 2, ZD], x1 - x0 - 2 * PAD + 1, STW, TB + 0.3, "join", targets=[n])
    box(n + "_PadL", [x0, Y0, ZD], PAD, SD, PT, "join", targets=[n])     # опорные полосы 2 мм над рамами
    box(n + "_PadR", [x1 - PAD, Y0, ZD], PAD, SD, PT, "join", targets=[n])
    # торцы закрыты, поэтому каждый закрытый канал получает щель 1 x 0.8 снизу — в левой опорной полосе,
    # между рейкой-хвостом и внутренним краем полосы: в сборе её закрывает верх рамы.
    for k in range(1, 2 * NP, 2):
        yc = P[k][0] + wh / 2
        box(f"{n}_Vent{k}", [x0 + PAD - 1.8, yc - 0.4, ZD - 1], 1.0, 0.8, PT + 4, "cut", targets=[n])
    box(n + "_EndL", [x0, Y0, ZD], EW, SD, DH, "join", targets=[n])
    box(n + "_EndR", [x1 - EW, Y0, ZD], EW, SD, DH, "join", targets=[n])
    for k, (xt, fr) in enumerate(rails):
        h = rw / 2
        rail = [[xt - h, -(ZD + 0.3)], [xt + h, -(ZD + 0.3)], [xt + h, -ZD], [xt + h + rf, -(ZD - rd)], [xt - h - rf, -(ZD - rd)], [xt - h, -ZD]]
        add("sketch.create", {"plane": "XZ", "offset": yr0 + cd, "name": f"{n}_Rail{k}Sk"})
        add("sketch.line", {"points": rail, "closed": True})
        add("sketch.finish", {})
        add("solid.extrude", {"distance": CD - (yr0 + cd), "direction": "positive", "operation": "join", "targets": [n], "name": f"{n}_Rail{k}"})
        g = [[xt - h - cd, -(ZD + 0.5)], [xt + h + cd, -(ZD + 0.5)], [xt + h + cd, -ZD], [xt + h + rf + cd, -(ZD - rd - cd)], [xt - h - rf - cd, -(ZD - rd - cd)], [xt - h - cd, -ZD]]
        add("sketch.create", {"plane": "XZ", "offset": yr0, "name": f"{n}_Groove{k}Sk"})
        add("sketch.line", {"points": g, "closed": True})
        add("sketch.finish", {})
        add("solid.extrude", {"distance": CD + 1 - yr0, "direction": "positive", "operation": "cut", "targets": [fr], "name": f"{n}_Groove{k}"})

# --- контекст
box("Cab_Outer", [-16, 0, -16], CW + 32, CD + 16, CH + 32, "new", body="Cabinet")
box("Cab_Inner", [0, -1, 0], CW, CD + 1, CH, "cut", targets=["Cabinet"])
box("KO_Strut", [0, 0, 120], 25, 45, 50, "new", body="Keepout_Strut")
box("KO_HingeL", [67, 0, CH - 25], 50, 60, 25, "new", body="Keepout_HingeL")
box("KO_HingeR", [493, 0, CH - 25], 50, 60, 25, "new", body="Keepout_HingeR")
box("KO_Hanger", [CW - 30, CD - 30, CH - 35], 30, 30, 35, "new", body="Keepout_Hanger")
add("solid.cylinder", {"diameter": 280, "height": 40, "base": [XE / 2, CD - 142, ZD + DH],
                       "operation": "new", "body_name": "Plate_280", "name": "Plate280"})
for k in range(3):  # доски справа, стоят на дне
    box(f"Board{k}", [XE + 6 + k * 26, Y0 + 20, 0], 18, 200, 330 - 25 * k, "new", body=f"Board{k}")

def A(cmd, p): add(cmd, p)
A("appearance.assign", {"bodies": ["Cabinet"], "color": "#e8dcc4", "opacity": 0.2})
A("appearance.assign", {"bodies": ["Keepout_Strut", "Keepout_HingeL", "Keepout_HingeR", "Keepout_Hanger"], "color": "#e03030", "opacity": 0.5})
A("appearance.assign", {"bodies": ["F1", "F2", "F3"], "color": "#1d9e75"})
A("appearance.assign", {"bodies": ["R1", "R2"], "color": "#5b8fd6"})
A("appearance.assign", {"bodies": ["D1", "D2"], "color": "#f0997b"})
A("appearance.assign", {"bodies": ["Plate_280"], "color": "#ffffff", "opacity": 0.6})
A("appearance.assign", {"bodies": ["Board0", "Board1", "Board2"], "color": "#c8a46e", "opacity": 0.7})
add("measure", {})

if __name__ == "__main__":
    json.dump({"commands": C}, open(sys.argv[1], "w"), indent=1)
    print(len(C), dict(xs=xs, XE=XE, boards=CW - XE, panel_w=[round(p[2] - p[1], 1) for p in panels], pitch=round(2*half,2), wh=round(wh,2), bays=B))
