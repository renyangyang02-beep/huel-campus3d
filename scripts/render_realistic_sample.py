# -*- coding: utf-8 -*-
"""真实照片质感样张：临时替换增艳纹理+干净场地，低角度渲染，供用户确认风格。
   不写回 BLEND/GLB，只在内存里改后出图。确认后再改主脚本。"""
import bpy, math, os
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'HUEL_Zhengdong_Campus.blend'))
scene = bpy.context.scene
for col in bpy.data.collections:
    col.hide_render = col.name == 'INTERIORS'

TEX26 = os.path.join(ROOT, '..', 'output', 'tex_v26')
CLEAN = os.path.abspath(os.path.join(ROOT, '..', 'web', 'ground_clean.jpg'))

# ---- 1) 替换增艳立面纹理 ----
replace = {
    'fac_classroom_v12': 'facade_teach_axis.jpg',
    'fac_office': 'facade_office.jpg',
    'fac_dorm': 'facade_dorm_photo.jpg',
    'fac_library_photo': 'facade_library_photo_v8.jpg',
    'fac_teach_axis': 'facade_teach_axis.jpg',
    'fac_teach_gray': 'facade_teach_gray.jpg',
}
count = 0
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    for node in mat.node_tree.nodes:
        if node.type == 'TEX_IMAGE' and node.image:
            base = os.path.basename(node.image.filepath)
            if base in replace.values():
                p = os.path.join(TEX26, base)
                if os.path.exists(p):
                    node.image = bpy.data.images.load(p, check_existing=True)
                    count += 1
print('replaced tex nodes', count)

# ---- 2) 干净场地 ----
site = bpy.data.objects.get('SITE_full')
if site and site.data.materials:
    m = site.data.materials[0]
    for node in m.node_tree.nodes:
        if node.type == 'TEX_IMAGE':
            node.image = bpy.data.images.load(CLEAN, check_existing=True)
            print('ground -> clean')

# ---- 3) 屋顶上色（纯灰 roof_light -> 暖灰蓝）----
roof = bpy.data.materials.get('roof_light')
if roof and roof.use_nodes:
    bs = roof.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value = (0.55, 0.62, 0.70, 1.0)
        print('roof tinted')

# ---- 4) 真实质感光照：柔和天光 + 暖阳 + 环境 ----
for o in list(bpy.data.objects):
    if o.type == 'LIGHT':
        bpy.data.objects.remove(o, do_unlink=True)
sun_d = bpy.data.lights.new('RSun', 'SUN')
sun = bpy.data.objects.new('RSun', sun_d)
scene.collection.objects.link(sun)
sun.location = (-380, -420, 620)
sun.rotation_euler = (math.radians(40), math.radians(-15), math.radians(-30))
sun_d.energy = 2.2
sun_d.angle = math.radians(3)
world = scene.world
if world:
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.62, 0.72, 0.86, 1.0)
        bg.inputs['Strength'].default_value = 0.7

scene.render.engine = ('BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in scene.render.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE')
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'Medium High Contrast'
except Exception:
    pass


def render(path, cam_loc, target, lens, prefixes=None, res=(900, 650)):
    for o in scene.objects:
        if o.name.startswith(('B_', 'SITE_', 'GRP_')):
            o.hide_render = True
            if prefixes is None or o.name.startswith(prefixes):
                o.hide_render = False
    cd = bpy.data.cameras.new('RCam')
    cam = bpy.data.objects.new('RCam', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cd.type = 'PERSP'
    cd.lens = lens
    cd.clip_end = 9000
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.filepath = path
    scene.render.filepath = path.replace('.png', '_warm.png')
    bpy.ops.render.render(write_still=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('SAVED', path)


# 样张1：图书馆正面低角度（真实质感核心）
render(os.path.join(OUT, 'sample_library_real.png'), (0, -135, 22), (0, 0, 30), 42,
       ('B_library', 'GRP_p07', 'SITE_full'), (1000, 700))
# 样张2：校园中轴斜视（整体观感）
render(os.path.join(OUT, 'sample_campus_real.png'), (-120, 180 - 620, 360), (0, 180, 0), 40,
       None, (1200, 800))
