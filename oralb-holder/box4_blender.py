"""Put the box (box4.py) together with the brushes and chargers of the design scene.

Run headless (after python box4.py):
    blender -b --factory-startup -P box4_blender.py -- <scene.blend> [--render] [--draft]

<scene.blend> is the scene with the Oral-B models the box was designed around (objects
Object001-004 = handles, Cylinder002/006/007 = brush heads, Shape002 = charger). The
script appends them, stands a charger and a brush in every slot and writes
    oralb4_box.blend   box parts, brushes, chargers, wall, cameras
    renders/box4_*.png (with --render)
The scene's unit is the metre with objects at scale 0.001, as in the design scene; the box
parts keep that convention (1 mesh unit = 1 mm).
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SRC = ARGS[0]
RENDER = '--render' in ARGS
RES = 600 if '--draft' in ARGS else 1400

MM = 0.001
XS = [-81.0, -27.0, 27.0, 81.0]
SHELF_TOP = 28.0
CHARGER_DZ, HANDLE_DZ = 25.64, 25.13
HEAD_OFS = Vector((-0.045, -1.687, 171.02))     # head origin from the handle origin
SLOTS = [('Object002', 'Cylinder006'), ('Object001', 'Cylinder002'),
         ('Object003', 'Cylinder007'), ('Object004', None)]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.length_unit = 'MILLIMETERS'

names = {'Shape002'} | {h for h, _ in SLOTS} | {c for _, c in SLOTS if c}
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in names]


def coll(name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


C_BOX, C_BRUSH, C_CUT = coll('Box'), coll('Brushes and chargers'), coll('Cutaway')


def place(ob, x, y, z, c):
    ob.location = (x * MM, y * MM, z * MM)
    ob.rotation_euler = (0, 0, 0)
    ob.scale = (MM, MM, MM)
    c.objects.link(ob)
    return ob


objs = {o.name: o for o in dst.objects}
for i, (x, (hname, cname)) in enumerate(zip(XS, SLOTS)):
    ch = objs['Shape002'] if i == 0 else objs['Shape002'].copy()
    ch.name = f'charger_{i + 1}'
    place(ch, x, 0, SHELF_TOP + CHARGER_DZ, C_BRUSH)
    h = place(objs[hname], x, 0, SHELF_TOP + HANDLE_DZ, C_BRUSH)
    h.name = f'brush_{i + 1}'
    if cname:
        hd = place(objs[cname], x + HEAD_OFS.x, HEAD_OFS.y, SHELF_TOP + HANDLE_DZ + HEAD_OFS.z,
                   C_BRUSH)
        hd.name = f'brush_{i + 1}_head'


def mat(name, rgb, rough=0.35):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    return m


M_BOX = mat('box_white', (0.85, 0.85, 0.83), 0.4)
M_IN = mat('box_inner_parts', (0.55, 0.62, 0.7), 0.5)
M_WALL = mat('wall_tile', (0.16, 0.17, 0.18), 0.6)

# the scene's materials are all white: colour the handles as on the concept
# (grey, blue, red, black); slots 0 and 3 are the coloured shells of the handle
for i, rgb in enumerate([(0.45, 0.45, 0.46), (0.05, 0.3, 0.75), (0.65, 0.04, 0.04),
                         (0.02, 0.02, 0.02)]):
    ob = bpy.data.objects[f'brush_{i + 1}']
    m = mat(f'brush_{i + 1}_body', rgb, 0.3)
    for s in (0, 3):
        ob.material_slots[s].link = 'OBJECT'
        ob.material_slots[s].material = m


def load_stl(path, name, c, m):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    for cc in ob.users_collection:
        cc.objects.unlink(ob)
    c.objects.link(ob)
    ob.scale = (MM, MM, MM)
    ob.data.materials.append(m)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    ob.select_set(False)
    return ob


parts = {}
for n, m in (('shell', M_BOX), ('base', M_IN), ('shelf', M_IN)):
    parts[n] = load_stl(HERE / 'scene' / f'box4_{n}_assembled.stl', f'box4_{n}', C_BOX, m)

# cutaway copies: the front half (y < 0) removed
cutter_mesh = bpy.data.meshes.new('cutter')
cutter = bpy.data.objects.new('cutter', cutter_mesh)
import bmesh
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bm.to_mesh(cutter_mesh)
cutter.scale = (0.4, 0.2, 0.4)
cutter.location = (0, -0.1, 0.1)
cutter.hide_render = True
cutter.display_type = 'WIRE'
C_CUT.objects.link(cutter)
for n, ob in parts.items():
    cp = ob.copy()
    cp.name = f'box4_{n}_cut'
    C_CUT.objects.link(cp)
    mod = cp.modifiers.new('cut', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    mod.solver = 'MANIFOLD' if 'MANIFOLD' in [i.identifier for i in mod.bl_rna.properties['solver'].enum_items] else 'EXACT'

# wall behind the box
bpy.ops.mesh.primitive_plane_add(size=1)
wall = bpy.context.active_object
wall.name = 'wall'
for cc in wall.users_collection:
    cc.objects.unlink(wall)
sc.collection.objects.link(wall)
wall.rotation_euler = (math.radians(90), 0, 0)
wall.scale = (0.8, 0.8, 1)
wall.location = (0, 39.0 * MM, 0.1)
wall.data.materials.append(M_WALL)

# light and world
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), math.radians(-15), math.radians(-30))
sc.collection.objects.link(sun)
world = bpy.data.worlds.new('world')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.77, 0.8, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
sc.world = world


def camera(name, d, target, ortho=None, lens=60):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(cam)
    d = Vector(d).normalized()
    cam.location = Vector(target) + d * 1.2
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cd.clip_start, cd.clip_end = 0.01, 5
    return cam


TGT = (0, 0, 0.13)
cams = {
    'front': camera('cam_front', (0, -1, 0), (0, 0, 0.15), ortho=0.44),
    'iso': camera('cam_iso', (0.75, -1.0, 0.45), TGT, lens=85),
    'side': camera('cam_side', (1, 0, 0), (0, -0.02, 0.13), ortho=0.36),
    'top': camera('cam_top', (0, -0.0001, 1), (0, 0, 0), ortho=0.26),
    'cutaway': camera('cam_cut', (0.6, -1.0, 0.55), (0, 0, 0.09), lens=70),
}
sc.camera = cams['iso']

bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'oralb4_box.blend'))
print('saved', HERE / 'oralb4_box.blend')

if RENDER:
    out = HERE / 'renders'
    out.mkdir(exist_ok=True)
    engines = [i.identifier for i in sc.render.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in engines else engines[0]
    sc.render.resolution_x, sc.render.resolution_y = RES, int(RES * 0.75)
    sc.view_settings.view_transform = 'Standard'
    for name, cam in cams.items():
        cut = name == 'cutaway'
        for ob in C_BOX.objects:
            ob.hide_render = cut
        for ob in C_CUT.objects:
            ob.hide_render = (not cut) or ob is cutter
        wall.hide_render = name in ('side', 'top')
        for ob in C_BRUSH.objects:      # the cutaway shows the chargers without brushes
            ob.hide_render = cut and ob.name.startswith('brush')
        sc.camera = cam
        sc.render.filepath = str(out / f'box4_{name}.png')
        bpy.ops.render.render(write_still=True)
        print('rendered', sc.render.filepath)
    for ob in C_CUT.objects:
        ob.hide_render = True
        ob.hide_viewport = True
