# -*- coding: utf-8 -*-
"""v24 清晰度核对渲染：用与网页一致的鸟瞰视角渲染整个校园，
展示 2x 高清地面 + 各向异性过滤后的实际观感。仅用于离线核对，不改变网页。"""
import bpy
import math
import os
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'HUEL_Zhengdong_Campus.blend'))
scene = bpy.context.scene
for col in bpy.data.collections:
    col.hide_render = col.name == 'INTERIORS'

# 全部建筑 + 场地都参与渲染
for o in scene.objects:
    if o.name.startswith(('B_', 'SITE_', 'GRP_')):
        o.hide_render = False

# 相机：与网页初始视角一致的斜俯视（高空 3/4 视角）
cam_data = bpy.data.cameras.new('ClarityCam')
cam = bpy.data.objects.new('ClarityCam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
loc = (80, 180 - 1400, 1100)
cam.location = loc
cam.rotation_euler = (Vector((80, 180, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1450
cam_data.clip_start = 1
cam_data.clip_end = 8000

# 主光 + 环境
sun_data = bpy.data.lights.new('ClaritySun', 'SUN')
sun = bpy.data.objects.new('ClaritySun', sun_data)
scene.collection.objects.link(sun)
sun.location = (-380, -420, 620)
sun.rotation_euler = (math.radians(35), math.radians(-12), math.radians(-28))
sun_data.energy = 2.35
world = scene.world
if world:
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.62, 0.71, 0.82, 1.0)
        bg.inputs['Strength'].default_value = 0.5

eng = ('BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in scene.render.bl_rna.properties['engine'].enum_items.keys()
       else 'BLENDER_EEVEE')
scene.render.engine = eng
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(OUT, 'clarity_check_v24.png')
scene.render.film_transparent = False
# 用 Standard 而非 AgX，避免离线渲染把地面颜色冲淡（贴近网页 ACES 的通透感）
try:
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'Medium High Contrast'
except Exception:
    try:
        scene.view_settings.view_transform = 'Standard'
    except Exception:
        pass

# headless Eevee 首帧黑条：同分辨率预热丢弃
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.filepath = os.path.join(OUT, '_clarity_warmup.png')
bpy.ops.render.render(write_still=True)

scene.render.filepath = os.path.join(OUT, 'clarity_check_v24.png')
bpy.ops.render.render(write_still=True)
print('SAVED', scene.render.filepath)
