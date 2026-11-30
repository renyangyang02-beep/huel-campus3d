# -*- coding: utf-8 -*-
"""从南侧低角度渲染图书馆，用于和 web/realphotos/lib_front2.jpg 对照检查。

用法: python scripts/render_library_check.py
输出: output/library_model_check.png
"""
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

# 只保留图书馆相关对象 + 地面，避免其它建筑进入画面（用隐藏而非删除）
for o in scene.objects:
    if o.name.startswith(('B_', 'SITE_', 'GRP_')):
        o.hide_render = not (o.name.startswith('B_library') or o.name.startswith('GRP_p07'))

center = Vector((0, 0, 25))
cam_data = bpy.data.cameras.new('LibCheckCam')
cam = bpy.data.objects.new('LibCheckCam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = (0, -125, 17)
cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_data.type = 'PERSP'
cam_data.lens = 38

world = scene.world or bpy.data.worlds.new('W')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.78, 0.86, 0.95, 1)
bg.inputs['Strength'].default_value = 0.9

sun_data = bpy.data.lights.new('Sun', 'SUN')
sun = bpy.data.objects.new('Sun', sun_data)
scene.collection.objects.link(sun)
sun.location = (-80, -160, 220)
sun.rotation_euler = (math.radians(35), math.radians(-10), math.radians(-25))
sun_data.energy = 2.6
sun_data.angle = math.radians(8)

eng = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in scene.render.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE'
scene.render.engine = eng
scene.render.resolution_x = 900
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(OUT, 'library_model_check.png')
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = 'AgX'
except Exception:
    pass
bpy.ops.render.render(write_still=True)
print('SAVED', scene.render.filepath)
