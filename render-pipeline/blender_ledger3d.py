"""blender_ledger3d.py — premium 3D stick-man finance pipeline (Blender 4.x / bpy).

One file, no manual editing.  Builds the PRIVATE LEDGER night-bank set, a rigged
3D "Archivist" banker with IK-driven hands that physically touch the data, chart
geometry that grows/traces/count on the beat clock, a 3-point light rig, and a
keyframed dolly camera with retention punches.  Renders 1920x1080/30 H.264 with
Cycles (GPU when present, CPU otherwise) and uploads the MP4 to Hugging Face
using ONLY the HF_TOKEN environment variable (never printed, never written).

Run (choose one):
    A) full Blender binary:   blender -b -P blender_ledger3d.py -- --beats beats.json --out out
    B) bpy wheel (Kaggle):    pip install bpy==4.2.0   (Python 3.11 required)
                              python blender_ledger3d.py --beats beats.json --out out

beats.json format (produced by --from-script, or the repo's own timeline):
    [{"t": 3.2, "verb": "hero",   "text": "$20,000,000,000", "tone": "down"},
     {"t": 7.5, "verb": "point",  "label": "gone in 48 hours"},
     {"t": 11.0, "verb": "bars",  "values": [46, 20.4], "labels": ["2024", "2025"]}, ...]
Without a beats file the script renders a 20 s self-test demo (hook scene) so the
pipeline is verifiable on a fresh machine before any film is attempted.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

FPS = 30
RES_X, RES_Y = 1920, 1080
BOARD_HALF_W, BOARD_HALF_H = 0.96, 0.54          # board plane fills the frame 1:1
CAM_DIST = BOARD_HALF_H / math.tan(math.radians(42.0 / 2))
SEED = 7

# ── PRIVATE LEDGER style system (single source of truth) ─────────────────────
PAL = {  # linear-space-ish sRGB values; AgX will grade them down slightly
    'wall': (0.014, 0.020, 0.031), 'wall2': (0.021, 0.030, 0.044),
    'ivory': (0.870, 0.845, 0.775), 'ivory2': (0.825, 0.795, 0.715),
    'brass': (0.560, 0.400, 0.075), 'brass_hi': (0.760, 0.600, 0.280),
    'ink': (0.030, 0.042, 0.060), 'navy': (0.070, 0.095, 0.135),
    'navy2': (0.085, 0.115, 0.160), 'up': (0.055, 0.310, 0.240),
    'down': (0.470, 0.210, 0.110), 'skin': (0.870, 0.845, 0.775),
    'hair': (0.480, 0.465, 0.435), 'oxblood': (0.280, 0.115, 0.080),
}
TONE = {'up': 'up', 'down': 'down', 'gold': 'brass', 'neutral': 'ivory2'}


def ease_out_back(x: float, s: float = 1.4) -> float:
    x = max(0.0, min(1.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 3 * x * x - 2 * x * x * x


# ── scene helpers ─────────────────────────────────────────────────────────────
def mat(name: str, base, rough=0.5, metal=0.0, emit=0.0):
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*base, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*base, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
    return m


def obj(name):
    import bpy
    return bpy.data.objects.get(name)


def link(o):
    import bpy
    bpy.context.scene.collection.objects.link(o)
    return o


def primitive_box(name, size, origin=(0, 0, 0)):
    import bpy
    mesh = bpy.data.meshes.new(name)
    b = size[0] / 2, size[1] / 2, size[2] / 2
    verts = [(x, y, z) for x in (-b[0], b[0]) for y in (-b[1], b[1]) for z in (-b[2], b[2])]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)]
    mesh.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, mesh)
    o.location = origin
    return link(o)


def primitive_sphere(name, r, origin=(0, 0, 0), seg=16):
    import bpy
    mesh = bpy.data.meshes.new(name)
    verts, faces = [], []
    rings = max(6, seg // 2)
    for i in range(1, rings):
        phi = math.pi * i / rings
        for j in range(seg):
            th = 2 * math.pi * j / seg
            verts.append((r * math.sin(phi) * math.cos(th), -r * math.sin(phi) * math.sin(th), r * math.cos(phi)))
    verts += [(0, 0, r), (0, 0, -r)]
    top = len(verts) - 2
    bot = len(verts) - 1
    for j in range(seg):
        faces.append((top, 1 * seg + j, 1 * seg + (j + 1) % seg))
        faces.append((bot, (rings - 2) * seg + (j + 1) % seg, (rings - 2) * seg + j))
    for i in range(rings - 2):
        for j in range(seg):
            a = i * seg + j
            b2 = i * seg + (j + 1) % seg
            faces.append((a, b2, b2 + seg, a + seg))
    mesh.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, mesh)
    o.location = origin
    return link(o)


def primitive_capsule(name, r, length, origin=(0, 0, 0)):
    """A limb segment: cylinder + sphere caps, Z-aligned, origin at the TOP."""
    import bpy
    cyl = primitive_box(name + '_tmp', (2 * r, 2 * r, length))  # box keeps it cheap & stylised
    cyl.name = name
    cyl.data.name = name
    cyl.location = origin
    cyl.active_material = None
    return cyl


def text3d(name, body, size, mat_name, origin=(0, 0, 0), extrude=0.008, align='LEFT'):
    import bpy
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    o = bpy.data.objects.new(name, cu)
    o.location = origin
    link(o)
    o.active_material = mat(mat_name, PAL[mat_name], rough=0.45)
    return o


# ── the set ───────────────────────────────────────────────────────────────────
BOARD_Z = 0.0
STAGE_X = -0.62          # presenter stands left of the board
FLOOR_Y = -0.30


def build_set():
    import bpy
    wall = primitive_box('wall', (6.0, 0.05, 3.4), (0.0, -0.45, 1.15))
    wall.active_material = mat('wall', PAL['wall2'], rough=0.9)
    floor = primitive_box('floor', (6.0, 2.2, 0.04), (0.0, 0.65, FLOOR_Y - 0.02))
    floor.active_material = mat('floor', PAL['wall'], rough=0.85)
    # ledger rules on the wall (thin dark strips, subtle)
    for i in range(7):
        y = -0.10 + i * 0.115
        rule = primitive_box(f'rule{i}', (5.6, 0.005, 0.004), (0.0, -0.42, y))
        rule.active_material = mat('inkline', PAL['ink'], rough=0.9)
    # wax margin line
    margin = primitive_box('margin', (0.006, 0.006, 2.0), (-0.86, -0.42, 0.55))
    margin.active_material = mat('wax', PAL['down'], rough=0.8)
    # the data board: ivory slab + brass frame + easel legs (reads as a physical object)
    board = primitive_box('board', (1.92, 0.03, 1.08), (0.0, 0.0, 0.0))
    board.active_material = mat('board_ink', PAL['ink'], rough=0.6)   # navy face; ivory cards go on top
    for nm, sz, loc in (('bf_top', (1.98, 0.06, 0.045), (0, -0.02, 0.56)),
                        ('bf_bot', (1.98, 0.06, 0.045), (0, -0.02, -0.56)),
                        ('bf_l', (0.045, 0.06, 1.14), (-0.99, -0.02, 0)),
                        ('bf_r', (0.045, 0.06, 1.14), (0.99, -0.02, 0))):
        f = primitive_box(nm, sz, loc)
        f.active_material = mat('brass', PAL['brass'], rough=0.35, metal=0.8)
    for lx in (-0.72, 0.72):
        leg = primitive_box(f'easel{lx}', (0.03, 0.03, 0.5), (lx, 0.12, -0.80))
        leg.rotation_euler = (math.radians(-18), 0, 0)
        leg.active_material = mat('easel_ink', PAL['ink'], rough=0.7)
    # pendant lamp + bulb
    cord = primitive_box('cord', (0.01, 0.01, 0.9), (-0.55, -0.30, 2.15))
    cord.active_material = mat('ink', PAL['ink'])
    shade = primitive_sphere('shade', 0.09, (-0.55, -0.30, 1.72), seg=20)
    shade.active_material = mat('brass_deep', (0.30, 0.21, 0.05), rough=0.4, metal=0.7)
    bulb = primitive_sphere('bulb', 0.035, (-0.55, -0.30, 1.68), seg=12)
    bulb.active_material = mat('bulb', (1.0, 0.82, 0.5), emit=8.0)
    return board


def build_lights():
    import bpy
    key = bpy.data.lights.new('key', 'SPOT')
    key.energy = 220.0
    key.color = (1.0, 0.85, 0.62)
    key.spot_size = math.radians(70)
    key.shadow_soft_size = 0.12
    ko = bpy.data.objects.new('key', key)
    ko.location = (-0.55, -0.30, 1.70)
    ko.rotation_euler = (math.radians(-155), 0, math.radians(-8))
    link(ko)
    data = bpy.context.scene.view_layers  # noqa: F841  (keep light default-visible)
    fill = bpy.data.lights.new('fill', 'AREA')
    fill.energy = 40.0
    fill.color = (0.72, 0.80, 1.0)
    fill.size = 1.4
    fo = bpy.data.objects.new('fill', fill)
    fo.location = (0.9, 1.6, 0.4)
    fo.rotation_euler = (math.radians(64), 0, math.radians(150))
    link(fo)
    rim = bpy.data.lights.new('rim', 'AREA')
    rim.energy = 55.0
    rim.color = (0.85, 0.88, 1.0)
    rim.size = 0.8
    ro = bpy.data.objects.new('rim', rim)
    ro.location = (-1.6, -0.9, 1.3)
    ro.rotation_euler = (math.radians(75), 0, math.radians(-55))
    link(ro)
    world = bpy.data.worlds.new('night_bank')
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.004, 0.006, 0.010, 1.0)
    bg.inputs[1].default_value = 0.6
    bpy.context.scene.world = world


# ── the signature character: rigged, IK hands, suited ────────────────────────
def build_archivist():
    import bpy
    arm_data = bpy.data.armatures.new('archivist')
    arm = bpy.data.objects.new('archivist', arm_data)
    arm.location = (STAGE_X, 0.10, FLOOR_Y)
    link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones
    def bone(name, head, tail, parent=None):
        b = eb.new(name)
        b.head, b.tail = head, tail
        if parent:
            b.parent = eb[parent]
        b.use_envelope_multiply = True
        return b
    # proportions in metres (figure ~1.30 m tall in frame terms)
    S = 1.15
    hip = (0, 0, 0.52 * S)
    bone('hips', (0, 0, 0.52 * S), (0, 0, 0.58 * S))
    bone('spine', hip, (0, 0.01, 0.78 * S), 'hips')
    bone('chest', (0, 0.01, 0.78 * S), (0, 0.02, 0.98 * S), 'spine')
    bone('neck', (0, 0.02, 0.98 * S), (0, 0.02, 1.06 * S), 'chest')
    bone('head', (0, 0.02, 1.06 * S), (0, 0.02, 1.30 * S), 'neck')
    bone('shoulderL', (0, 0.02, 0.94 * S), (-0.12 * S, 0.02, 0.94 * S), 'chest')
    bone('armL', (-0.12 * S, 0.02, 0.94 * S), (-0.12 * S, 0.02, 0.66 * S), 'shoulderL')
    bone('forearmL', (-0.12 * S, 0.02, 0.66 * S), (-0.12 * S, 0.02, 0.42 * S), 'armL')
    bone('shoulderR', (0, 0.02, 0.94 * S), (0.12 * S, 0.02, 0.94 * S), 'chest')
    bone('armR', (0.12 * S, 0.02, 0.94 * S), (0.12 * S, 0.02, 0.66 * S), 'armR')
    bone('forearmR', (0.12 * S, 0.02, 0.66 * S), (0.12 * S, 0.02, 0.42 * S), 'armR')
    bone('thighL', (0, 0, 0.52 * S), (0, 0, 0.28 * S), 'hips')
    bone('shinL', (0, 0, 0.28 * S), (0, 0, 0.03 * S), 'thighL')
    bone('thighR', (0.02, 0, 0.52 * S), (0.02, 0, 0.28 * S), 'hips')
    bone('shinR', (0.02, 0, 0.28 * S), (0.02, 0, 0.03 * S), 'thighR')
    bpy.ops.object.mode_set(mode='OBJECT')

    def skin(name, size, origin, mat_name, parent_bone, rough=0.55):
        o = primitive_box(name, size, origin)
        o.active_material = mat(mat_name, PAL[mat_name], rough=rough)
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = parent_bone
        return o
    torso = skin('torso', (0.30 * S, 0.17 * S, 0.50 * S), (0, 0.01, 0.75 * S), 'navy', 'chest')
    torso.rotation_euler = (0, 0, 0)
    skin('head', (0.17 * S, 0.17 * S, 0.21 * S), (0, 0.02, 1.19 * S), 'skin', 'head')
    skin('hair', (0.185 * S, 0.16 * S, 0.09 * S), (0, 0.005, 1.28 * S), 'hair', 'head')
    skin('shirt', (0.12 * S, 0.16 * S, 0.30 * S), (0, 0.06, 0.80 * S), 'ivory', 'chest')
    skin('tie', (0.035 * S, 0.02 * S, 0.22 * S), (0, 0.09, 0.82 * S), 'brass', 'chest')
    skin('legL', (0.10 * S, 0.12 * S, 0.50 * S), (0, 0, 0.28 * S), 'navy2', 'thighL')
    skin('legR', (0.10 * S, 0.12 * S, 0.50 * S), (0.02, 0, 0.28 * S), 'navy2', 'thighR')
    skin('shoeL', (0.10 * S, 0.22 * S, 0.06 * S), (0, 0.03, 0.02 * S), 'oxblood', 'shinL')
    skin('shoeR', (0.10 * S, 0.22 * S, 0.06 * S), (0.02, 0.03, 0.02 * S), 'oxblood', 'shinR')
    skin('armLm', (0.085 * S, 0.095 * S, 0.42 * S), (-0.12 * S, 0.02, 0.72 * S), 'navy2', 'armL')
    skin('armRm', (0.085 * S, 0.095 * S, 0.42 * S), (0.12 * S, 0.02, 0.72 * S), 'navy2', 'armR')
    # IK hands: empties drive forearm chains (Blender-native, keyframe-friendly)
    for side, x in (('L', -1), ('R', 1)):
        hb = eb_new_name = f'hand{side}'
        bpy.ops.object.mode_set(mode='EDIT')
        b = arm_data.edit_bones.new(hb)
        b.head = (x * 0.12 * S, 0.02, 0.42 * S)
        b.tail = (x * 0.12 * S, 0.02, 0.34 * S)
        b.parent = arm_data.edit_bones[f'forearm{side}']
        bpy.ops.object.mode_set(mode='OBJECT')
        tgt = bpy.data.objects.new(f'hand_ik_{side}', None)
        tgt.location = (x * 0.12 * S, 0.16, 0.55 * S)
        link(tgt)
        tgt.parent = arm
        c = arm.pose.bones[f'forearm{side}'].constraints.new('IK')
        c.target = tgt
        c.chain_count = 2
    skin('handL', (0.055 * S, 0.075 * S, 0.09 * S), (-0.12 * S, 0.02, 0.36 * S), 'skin', 'handL')
    skin('handR', (0.055 * S, 0.075 * S, 0.09 * S), (0.12 * S, 0.02, 0.36 * S), 'skin', 'handR')
    return arm


# ── charts as real 3D geometry ───────────────────────────────────────────────
def hero_number(body, tone, t_in):
    o = text3d('hero', body, 0.30, TONE.get(tone, 'brass'), (0.02, -0.05, 0.30), extrude=0.02)
    o.scale = (0.01, 0.01, 0.01)
    o.keyframe_insert('scale', frame=int(t_in * FPS))
    o.scale = (1, 1, 1)
    o.keyframe_insert('scale', frame=int((t_in + 0.45) * FPS))
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BACK'
    return o


def bars3d(values, labels, t_in, tone='gold'):
    objs = []
    n = len(values)
    vmax = max(values) * 1.12
    for i, (v, lab) in enumerate(zip(values, labels)):
        x = -0.55 + i * 0.42
        o = primitive_box(f'bar{i}', (0.26, 0.10, 0.01), (x, -0.10, -0.40))
        o.active_material = mat(f'bar_{tone}', PAL[TONE.get(tone, 'brass')], rough=0.5)
        h = 0.55 * v / vmax
        o.scale = (1, 1, 0.01)
        o.keyframe_insert('scale', frame=int(t_in * FPS) + i * 6)
        o.scale = (1, 1, h / 0.01)
        o.keyframe_insert('scale', frame=int((t_in + 0.9) * FPS) + i * 6)
        lb = text3d(f'barlab{i}', lab, 0.062, 'ivory2', (x, -0.02, -0.50), align='CENTER')
        lb.keyframe_insert('location', frame=int(t_in * FPS))
        objs.append(o)
    return objs


def curve3d(points, t_in, t_draw):
    """A brass tube traced over t_draw seconds via bevel_factor (true draw-on)."""
    import bpy
    cu = bpy.data.curves.new('costcurve', 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for i, (x, z) in enumerate(points):
        sp.points[i].co = (x, -0.06, z, 1.0)
    cu.bevel_depth = 0.012
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    o = bpy.data.objects.new('costcurve', cu)
    link(o)
    o.active_material = mat('brass_hi', PAL['brass_hi'], rough=0.35, metal=0.6)
    cu.bevel_factor_end = 0.0
    cu.keyframe_insert('bevel_factor_end', frame=int(t_in * FPS))
    cu.bevel_factor_end = 1.0
    cu.keyframe_insert('bevel_factor_end', frame=int(t_draw * FPS))
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'SINE_INOUT'
    return o


# ── data interaction: the hand flies to the element ──────────────────────────
def hand_touch(arm, side, world_xy, t0, t_land, hold=1.6):
    import bpy
    tgt = obj(f'hand_ik_{side}')
    S = 1.15
    base = (0.12 * (-1 if side == 'L' else 1), 0.16, 0.55 * S)
    # anticipation: pull back 0.06 m for 0.16 s, overshoot past the target, settle
    frames = [int(t0 * FPS), int((t0 + 0.16) * FPS), int(t_land * FPS),
              int((t_land + 0.12) * FPS), int((t_land + hold) * FPS)]
    wind = (base[0] * 0.8, base[1] - 0.05, base[2] - 0.04)
    dest = (world_xy[0], 0.06, world_xy[1])            # y into the scene, z = height
    over = (dest[0] + 0.03, dest[1] + 0.02, dest[2] + 0.02)
    for f, loc in zip(frames, (tuple(base), wind, over, dest, dest)):
        tgt.location = loc
        tgt.keyframe_insert('location', frame=f)


def pop_element(o, t0, dur=0.45):
    o.scale = (1.06, 1.06, 1.06)
    o.keyframe_insert('scale', frame=int(t0 * FPS))
    o.scale = (1.0, 1.0, 1.0)
    o.keyframe_insert('scale', frame=int((t0 + dur) * FPS))


# ── camera: 1:1 board shot + retention punches + drift ───────────────────────
def build_camera(beats, duration):
    import bpy
    cam = bpy.data.cameras.new('cam')
    cam.lens = 38
    cam.dof.use_dof = True
    cam.dof.focus_distance = CAM_DIST
    cam.dof.aperture_fstop = 4.0
    o = bpy.data.objects.new('cam', cam)
    o.location = (0, CAM_DIST, 0)
    o.rotation_euler = (math.radians(90), 0, 0)
    link(o)
    bpy.context.scene.camera = o
    # punches: 6% dolly-in for 3.2 s on each beat (retention), continuous drift
    f0 = 0
    for b in beats:
        t0 = max(0.0, b['t'] - 0.25)
        a, bb = int(t0 * FPS), int(min(duration - 0.5, t0 + 3.2) * FPS)
        o.location = (0, CAM_DIST, 0)
        o.keyframe_insert('location', frame=a)
        o.location = (0.006 * math.sin(a), CAM_DIST * 0.955, -0.004)
        o.keyframe_insert('location', frame=(a + bb) // 2)
        o.location = (0, CAM_DIST, 0)
        o.keyframe_insert('location', frame=bb)
    # idle drift so the frame never freezes between punches
    for f in range(0, int(duration * FPS), FPS):
        o.location = (0.004 * math.sin(2 * math.pi * f / (FPS * 11)), CAM_DIST, 0.002 * math.sin(2 * math.pi * f / (FPS * 13)))
        o.keyframe_insert('location', frame=f)
    return o


# ── render configuration ─────────────────────────────────────────────────────
def configure_render(duration, out_dir):
    import bpy
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = RES_X, RES_Y
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, int(duration * FPS)
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    gpu_type = None
    for dt in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            prefs.compute_device_type = dt
            prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                gpu_type = dt
                break
        except Exception:
            continue
    if gpu_type:
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = 'GPU'
        print('render device: GPU', gpu_type)
    else:
        sc.cycles.device = 'CPU'
        print('render device: CPU')
    sc.cycles.samples = 96 if gpu_type else 48
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.render.image_settings.file_format = 'FFMPEG'
    sc.render.ffmpeg.format = 'MPEG4'
    sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'
    sc.render.ffmpeg.ffmpeg_preset = 'GOOD'
    sc.render.ffmpeg.audio_codec = 'NONE'
    sc.render.filepath = os.path.join(out_dir, 'ledger3d_')
    return sc


# ── demo beat schedule (self-test) ───────────────────────────────────────────
DEMO_BEATS = [
    {'t': 1.2, 'verb': 'hero', 'text': '$20,000,000,000', 'tone': 'down'},
    {'t': 5.0, 'verb': 'point', 'at': (0.30, 0.30)},
    {'t': 9.0, 'verb': 'bars', 'values': [46, 20.4], 'labels': ['2024', '2025']},
    {'t': 14.0, 'verb': 'curve', 'points': [(-0.60, 0.34), (-0.10, 0.10), (0.40, 0.02), (0.80, -0.02)]},
]


def stage_beats(beats, duration):
    import bpy
    arm = obj('archivist')
    handled = []
    for b in beats:
        v = b.get('verb')
        if v == 'hero':
            hero_number(b['text'], b.get('tone', 'gold'), b['t'])
            hand_touch(arm, 'R', (0.05, 0.30), b['t'] + 0.6, b['t'] + 1.2)
        elif v == 'point':
            at = tuple(b.get('at', (0.2, 0.1)))
            hand_touch(arm, 'R', at, b['t'], b['t'] + 0.42, hold=1.8)
        elif v == 'bars':
            bars3d(b['values'], b['labels'], b['t'], b.get('tone', 'gold'))
            hand_touch(arm, 'R', (-0.55, -0.05), b['t'], b['t'] + 0.5, hold=2.0)
        elif v == 'curve':
            pts = [(x, z) for x, z in b['points']]
            curve3d(pts, b['t'], b['t'] + 4.5)
            hand_touch(arm, 'R', pts[0], b['t'], b['t'] + 0.5, hold=5.0)
        handled.append(v)
    print('staged verbs:', handled)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('--beats', default=None, help='beat schedule JSON (repo timeline or hand-made)')
    ap.add_argument('--out', default='out')
    ap.add_argument('--duration', type=float, default=None)
    ap.add_argument('--samples', type=int, default=None)
    ap.add_argument('--hf-repo', default=os.environ.get('HF_REPO', ''),
                    help='HF dataset repo id; upload happens ONLY if set and HF_TOKEN exists')
    a = ap.parse_args(argv)
    import bpy  # noqa: F401  (validated only inside Blender/bpy)

    os.makedirs(a.out, exist_ok=True)
    if a.beats:
        beats = json.load(open(a.beats, encoding='utf-8'))
        duration = a.duration or max(b['t'] for b in beats) + 8.0
    else:
        beats, duration = DEMO_BEATS, 20.0
    if a.samples:
        bpy.context.scene.cycles.samples = a.samples  # set again later; harmless pre-set

    build_set()
    build_lights()
    build_archivist()
    stage_beats(beats, duration)
    build_camera(beats, duration)
    sc = configure_render(duration, a.out)
    if a.samples:
        sc.cycles.samples = a.samples
    bpy.ops.render.render(animation=True)
    raw = os.path.join(a.out, 'ledger3d_0000-0%04d.mp4' % int(duration * FPS))
    print('rendered:', raw)

    # audio: narration/music are mixed OUTSIDE Blender with ffmpeg (free, offline)
    print('next: mux narration with ffmpeg -i ledger3d_*.mp4 -i audio.wav -c:v copy -c:a aac final.mp4')

    repo = a.hf_repo
    token = os.environ.get('HF_TOKEN', '')
    if repo and token:
        from huggingface_hub import HfApi, create_repo
        create_repo(repo, repo_type='dataset', private=True, exist_ok=True)
        HfApi().upload_file(path_or_fileobj=raw, path_in_repo=os.path.basename(raw),
                            repo_id=repo, repo_type='dataset')
        print('uploaded to', repo)
    else:
        print('HF upload skipped (set --hf-repo and the HF_TOKEN env var; token never printed)')


if __name__ == '__main__':
    main()
