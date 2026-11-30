# -*- coding: utf-8 -*-
"""批量生成"建筑效果图"：从现有 3D 模型逐栋渲染，非 AI 生成、非实景照片。

渲染规范：
- 只显示当前建筑（GRP_<id> 的全部子对象）+ 场地（地面/道路/树木/湖）
- 固定东南向 3/4 视角、固定太阳方向、固定分辨率与色调
- 输出 web/realphotos/renders/<id>.png，并在 photos.json 中标记 kind=render

用法：
  python scripts/render_building_cards.py              # 全部 67 栋
  python scripts/render_building_cards.py p07 pDX_A    # 只渲染指定楼（调试用）
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
BLEND = os.path.join(OUT, 'HUEL_Zhengdong_Campus.blend')
DATA = os.path.join(OUT, 'buildings_v21.json')
RENDER_DIR = os.path.join(WEB, 'realphotos', 'renders')

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
buildings = json.load(open(DATA, encoding='utf-8'))['buildings']
want = set(sys.argv[1:]) if len(sys.argv) > 1 else None

os.makedirs(RENDER_DIR, exist_ok=True)

# ---- 室内不参与建筑效果图 ----
for col in bpy.data.collections:
    col.hide_render = col.name == 'INTERIORS'

# ---- 环境光沿用 BLEND 内已保存的世界设置，避免 headless 下重建节点崩溃 ----

# ---- 统一太阳光 ----
sun_data = bpy.data.lights.new('CardSun', 'SUN')
sun = bpy.data.objects.new('CardSun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(40), math.radians(-18), math.radians(-28))
sun_data.energy = 2.3
sun_data.angle = math.radians(7)

# ---- 统一相机 ----
cam_data = bpy.data.cameras.new('CardCam')
cam = bpy.data.objects.new('CardCam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = 'PERSP'
cam_data.lens = 45

# ---- 渲染设置 ----
try:
    engines = scene.render.bl_rna.properties['engine'].enum_items.keys()
except Exception:
    engines = []
scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else scene.render.engine
scene.render.resolution_x = 900
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '8'
scene.render.film_transparent = False
scene.render.use_file_extension = True
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass
try:
    scene.view_settings.look = 'Medium High Contrast'
except Exception:
    pass

# headless Eevee 的首帧渲染会产生横向黑条，先用同分辨率丢弃一张预热图。
scene.render.filepath = os.path.join(OUT, '_render_warmup.png')
bpy.ops.render.render(write_still=True)

all_objs = list(scene.objects)


def belongs(obj, group_name):
    cur = obj
    while cur is not None:
        if cur.name == group_name:
            return True
        cur = cur.parent
    return False


def world_bounds(objs):
    pts = []
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return None
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))


done = 0
for b in buildings:
    bid = b['id']
    if want and bid not in want:
        continue
    group = 'GRP_' + bid
    building_objs = [o for o in all_objs if belongs(o, group)]
    if not building_objs:
        print('SKIP no group', bid)
        continue

    # 只保留当前楼 + 场地对象；其它楼全部隐藏
    for o in all_objs:
        keep = belongs(o, group) or o.name.startswith('SITE_') or o.name == 'GRP_landscape'
        o.hide_render = not keep

    bounds = world_bounds(building_objs)
    if not bounds:
        print('SKIP no mesh', bid)
        continue
    x0, x1, y0, y1, z0, z1 = bounds
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    width, depth, height = x1 - x0, y1 - y0, z1 - z0
    radius = max(width, depth, height * 1.35, 18.0)
    dist = radius * 1.9 + 28.0

    cam.location = (cx + dist * 0.78, cy - dist * 0.86, z0 + height * 0.55 + dist * 0.72)
    target = Vector((cx, cy, z0 + height * 0.46))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()

    path = os.path.join(RENDER_DIR, bid + '.png')
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    done += 1
    print('SAVED', bid, path)

print('DONE', done, 'renders')
