"""Proof sheet for the faceted-poly-style skill: three themes built with the SAME poly rules (polystyle.STYLE), plus a
smooth high-poly test set restyled in place.  Renders PNGs and writes demo_report.json.

  blender-launcher -b --factory-startup --python polystyle_demo.py -- --out <dir>
"""
import json, math, os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh
import polystyle as PS

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = dict(zip(argv[0::2], argv[1::2]))['--out']
os.makedirs(OUT, exist_ok=True)
rep = {'ok': False, 'themes': {}, 'restyle': []}


def mat(name, rgb, rough=0.7, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*rgb, 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


def place(ob, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    ob.location, ob.rotation_euler, ob.scale = loc, [math.radians(a) for a in rot], scale
    return ob


def shoot(name, target, dist, height, lens=35):
    cam = bpy.data.objects.get('CAM') or bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM'))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    from mathutils import Vector
    cam.location = Vector(target) + Vector((dist * 0.55, -dist, height))
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    bpy.context.scene.camera = cam
    p = os.path.join(OUT, name + '.png')
    bpy.context.scene.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return p


def theme_col(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def count(col):
    return sum(PS.tris(o.data) for o in col.objects if o.type == 'MESH')


try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.45, 0.55, 0.75, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    sc.world = w
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 4.0
    sun.rotation_euler = (math.radians(48), 0, math.radians(35))
    sc.collection.objects.link(sun)

    # ---------------------------------------------------------- theme 1: Mars outpost
    c = theme_col('Mars')
    rust, white, steel, dark = mat('m_rust', (0.45, 0.16, 0.07), 0.95), mat('m_white', (0.8, 0.8, 0.78), 0.45), mat('m_steel', (0.6, 0.6, 0.62), 0.35, 1.0), mat('m_dark', (0.06, 0.06, 0.07), 0.6)
    PS.faceted_terrain(lambda x, y: 0.35 * math.sin(x * 0.7) * math.cos(y * 0.5) + 0.15 * math.sin(x * 2.1 + y), -6, -4, 6, 6,
                       res=1.0, name='mars_ground', collection=c, materials=[rust])
    b = bmesh.new(); PS.cylinder(b, 0.3, 0.9, loc=(0, 0, 0.45)); PS.cylinder(b, 0.32, 0.05, loc=(0, 0, 0.3)); PS.cylinder(b, 0.32, 0.05, loc=(0, 0, 0.62))
    place(PS.finish(b, 'barrel', [white], c), (-2.0, 0.4, 0.3))
    b = bmesh.new(); PS.lathe(b, [(0, 0), (0.9, 0.05), (1.0, 0.3), (1.0, 1.9), (0.8, 2.3), (0.3, 2.45), (0, 2.5)]); PS.cylinder(b, 0.12, 0.6, loc=(0, 0, 2.7))
    place(PS.finish(b, 'tank', [white], c), (1.4, 2.0, 0.2))
    b = bmesh.new(); PS.sweep(b, [(-1.0, 1.0, 0.2), (-0.4, 1.4, 1.0), (0.4, 1.9, 1.2), (0.8, 2.0, 1.4)], 0.07)
    place(PS.finish(b, 'pipe', [steel], c), (0, 0, 0.3))
    b = bmesh.new(); PS.box(b, (0.9, 0.7, 0.6), loc=(0, 0, 0.3), edge=0.03); PS.box(b, (0.92, 0.72, 0.06), loc=(0, 0, 0.45), edge=0.01)
    place(PS.finish(b, 'crate', [dark], c), (-0.6, -0.8, 0.3))
    place(PS.finish(PS.rock_boulder(3), 'boulder', [rust], c), (3.2, -0.5, 0.35), scale=(0.9, 0.8, 0.7))
    place(PS.finish(PS.rock_columns(7), 'basalt', [mat('m_basalt', (0.12, 0.08, 0.07), 0.9)], c), (-3.4, 2.4, 0.4), scale=(1.4, 1.4, 1.8))
    rep['themes']['mars'] = count(c)

    # ---------------------------------------------------------- theme 2: future tech
    c2 = theme_col('FutureTech')
    for o in c.objects:
        o.hide_render = True
    floor, hull, glow, glass = mat('f_floor', (0.08, 0.09, 0.11), 0.4, 0.5), mat('f_hull', (0.75, 0.78, 0.82), 0.3, 0.6), mat('f_glow', (0.1, 0.8, 1.0), 0.3, 0, 6.0), mat('f_dark', (0.03, 0.035, 0.05), 0.2, 0.8)
    PS.faceted_terrain(lambda x, y: 0.0, -6, -4, 6, 6, res=2.0, name='ft_deck', collection=c2, materials=[floor])
    b = bmesh.new(); PS.prism(b, [(math.cos(a) * 0.6, math.sin(a) * 0.6) for a in [k * math.pi / 3 for k in range(6)]], 3.0, edge=0.04)
    PS.cylinder(b, 0.08, 0.9, loc=(0, 0, 3.45)); PS.sphere(b, 0.18, loc=(0, 0, 3.95))
    place(PS.finish(b, 'pylon', [hull], c2), (-2.2, 1.6, 0.0))
    b = bmesh.new(); PS.sphere(b, 1.4, scale=(1, 1, 0.6)); place(PS.finish(b, 'dome', [glass], c2), (1.6, 2.2, 0.0))
    b = bmesh.new()
    for i in range(4):
        PS.box(b, (1.2, 0.5, 0.12), loc=(0, 0, 0.1 + i * 0.32), edge=0.02)
    place(PS.finish(b, 'server_stack', [hull], c2), (-0.2, -0.4, 0.0))
    b = bmesh.new()
    for i in range(4):
        PS.box(b, (1.1, 0.04, 0.03), loc=(0, -0.27, 0.22 + i * 0.32), edge=0.0)
    place(PS.finish(b, 'glow_strips', [glow], c2), (-0.2, -0.4, 0.0))
    b = bmesh.new(); PS.sweep(b, [(0, 0, 0), (0.3, 0.2, 0.9), (0.2, 0.6, 1.6), (-0.2, 0.9, 2.0)], 0.03)
    place(PS.finish(b, 'antenna', [hull], c2), (2.8, -0.6, 0.0))
    place(PS.finish(PS.rock_columns(21, sides=(5, 6)), 'crystals', [mat('f_crystal', (0.35, 0.2, 0.9), 0.15, 0, 1.5)], c2), (-3.4, -0.6, 0.4), scale=(0.9, 0.9, 1.6))
    rep['themes']['future_tech'] = count(c2)

    # ---------------------------------------------------------- theme 3: old-school Nordic
    c3 = theme_col('Nordic')
    for o in c2.objects:
        o.hide_render = True
    grass, wood, wood_dk, stone, thatch, paint = (mat('n_grass', (0.16, 0.3, 0.08), 0.9), mat('n_wood', (0.36, 0.2, 0.09), 0.8),
        mat('n_wood_dk', (0.18, 0.1, 0.05), 0.85), mat('n_stone', (0.35, 0.36, 0.38), 0.9), mat('n_thatch', (0.55, 0.42, 0.2), 0.95), mat('n_red', (0.5, 0.06, 0.04), 0.7))
    PS.faceted_terrain(lambda x, y: 0.25 * math.sin(x * 0.5 + 1) * math.cos(y * 0.6) + 0.1 * math.cos(x * 1.7 - y * 1.1), -6, -4, 6, 6,
                       res=1.0, name='n_ground', collection=c3, materials=[grass])
    b = bmesh.new()
    for i in range(6):                                                      # log wall: horizontal logs, 24-sided by radius
        PS.cylinder(b, 0.16, 3.2, loc=(0, 0, 0.16 + i * 0.3), rot=(0, 90, 0), edge=0.01)
    place(PS.finish(b, 'log_wall', [wood], c3), (0.2, 2.0, 0.0))
    b = bmesh.new(); PS.prism(b, [(-1.9, 0), (1.9, 0), (0, 1.3)], 1.4, edge=0.03)
    place(PS.finish(b, 'thatch_roof', [thatch], c3), (0.2, 2.7, 1.75), rot=(90, 0, 0))
    b = bmesh.new(); PS.lathe(b, [(0, 0), (0.16, 0.0), (0.16, 1.4), (0.2, 1.5), (0.13, 1.6), (0.18, 1.75), (0.1, 1.95), (0, 2.05)])
    place(PS.finish(b, 'carved_post', [wood_dk], c3), (-2.0, 0.6, 0.0))
    b = bmesh.new(); PS.cylinder(b, 0.45, 0.05, rot=(90, 0, 0), edge=0.012); PS.sphere(b, 0.09, loc=(0, -0.04, 0), scale=(1, 0.6, 1))
    place(PS.finish(b, 'round_shield', [paint], c3), (-0.6, 1.4, 0.9))
    place(PS.finish(PS.rock_columns(11, n=(1, 1), sides=(5, 5)), 'runestone', [stone], c3), (2.6, -0.2, 0.35), scale=(1.3, 0.8, 2.4))
    place(PS.finish(PS.rock_boulder(5), 'boulder', [stone], c3), (1.6, -1.6, 0.25), scale=(0.7, 0.6, 0.5))
    for k, (x, y, s) in enumerate(((-3.6, 3.2, 1.0), (-4.6, 1.2, 0.8), (3.8, 3.6, 1.15))):
        place(PS.finish(PS.stacked_cone_tree(seed=k + 1), 'pine_%d' % k, [wood_dk, mat('n_pine_%d' % k, (0.12, 0.32, 0.1), 0.8)], c3), (x, y, 0.0), scale=(s, s, s))
    for o in c3.objects:          # pines: trunk = slot 0, tiers = slot 1 (faces after the trunk)
        if o.name.startswith('pine_'):
            nt = 0
            for p in o.data.polygons:
                p.material_index = 0 if p.center.z < 6.0 * 0.22 - 0.3 and abs(p.center.x) < 0.3 and abs(p.center.y) < 0.3 else 1
    rep['themes']['nordic'] = count(c3)

    # ---------------------------------------------------------- restyle an existing smooth high-poly set (path B)
    c4 = theme_col('Restyle')
    for o in c3.objects:
        o.hide_render = True
    src = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.6, location=(-2.4, 0, 0.6)); src.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.35, depth=1.2, location=(-0.8, 0, 0.6)); src.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_monkey_add(size=1.1, location=(0.8, 0, 0.6)); m = bpy.context.active_object
    m.modifiers.new('s', 'SUBSURF').levels = 3; src.append(m)
    bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=48, major_radius=0.45, minor_radius=0.15, location=(2.4, 0, 0.6), rotation=(math.radians(70), 0, 0)); src.append(bpy.context.active_object)
    for o in src:
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        if o.modifiers:
            bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
        bpy.ops.object.shade_smooth()
        for c_ in o.users_collection:
            c_.objects.unlink(o)
        c4.objects.link(o)
        o.data.materials.append(white)
    shoot('restyle_before', (0, 0, 0.6), 7.0, 2.2, lens=40)
    for o in src:
        dup = o.copy(); dup.data = o.data.copy(); c4.objects.link(dup); o.hide_render = True
        dup.location.y += 0.0
        rep['restyle'].append(PS.stylize_object(dup))
    shoot('restyle_after', (0, 0, 0.6), 7.0, 2.2, lens=40)
    for o in c4.objects:
        o.hide_render = True
    # theme renders
    for col, nm in ((c, 'theme_mars'), (c2, 'theme_future_tech'), (c3, 'theme_nordic')):
        for o in col.objects:
            o.hide_render = False
        shoot(nm, (0, 1.0, 0.6), 9.0, 4.0, lens=32)
        for o in col.objects:
            o.hide_render = True
    rep['style'] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in PS.STYLE.items()}
    rep['ok'] = True
except Exception:
    rep['error'] = traceback.format_exc()
with open(os.path.join(OUT, 'demo_report.json'), 'w', encoding='utf-8') as f:
    json.dump(rep, f, indent=1, default=str)
