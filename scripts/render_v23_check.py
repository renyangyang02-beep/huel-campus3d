# -*- coding: utf-8 -*-
"""v23 核对渲染：图书馆大台阶/背面报告厅，鼎新楼A/B官方效果图体量。"""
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


def render(path, cam_loc, target, lens, keep_prefixes, res=(620, 440)):
    for o in scene.objects:
        if o.name.startswith(('B_', 'SITE_', 'GRP_')):
            o.hide_render = not o.name.startswith(keep_prefixes)
    cam_data = bpy.data.cameras.new('CheckCam')
    cam = bpy.data.objects.new('CheckCam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_data.type = 'PERSP'
    cam_data.lens = lens
    sun_data = bpy.data.lights.new('CheckSun', 'SUN')
    sun = bpy.data.objects.new('CheckSun', sun_data)
    scene.collection.objects.link(sun)
    sun.location = (cam_loc[0] + 80, cam_loc[1] - 180, 400)
    sun.rotation_euler = (math.radians(35), math.radians(-12), math.radians(-28))
    sun_data.energy = 2.5
    eng = ('BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in scene.render.bl_rna.properties['engine'].enum_items.keys()
           else 'BLENDER_EEVEE')
    scene.render.engine = eng
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = path
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    bpy.ops.render.render(write_still=True)
    print('SAVED', path)


render(os.path.join(OUT, 'library_v23_check.png'),
       (78, -132, 86), (0, 0, 23), 36,
       ('B_library', 'GRP_p07'))
render(os.path.join(OUT, 'dingxin_v23_check.png'),
       (318, 98, 96), (222, 175, 14), 36,
       ('B_pDX_A', 'B_pDX_B', 'B_DX_', 'GRP_pDX'))
