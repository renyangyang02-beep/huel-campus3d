# -*- coding: utf-8 -*-
"""渲染教学楼区域（文韬/文锦/知行）核对立面纹理是否与实景色调一致。"""
import bpy, math, os
from mathutils import Vector
ROOT=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.abspath(os.path.join(ROOT,'..','output'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,'HUEL_Zhengdong_Campus.blend'))
s=bpy.context.scene
for c in bpy.data.collections: c.hide_render=(c.name=='INTERIORS')
# 只显示三栋重点楼 + 地面参照
keep=('p01','p02','pZX')
for o in s.objects:
    show=any(('_'+k+'_') in o.name for k in keep)
    if not show: o.hide_render=True
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); s.collection.objects.link(cam); s.camera=cam
tgt=Vector((120,-120,18))
cam.location=(120,-330,105)
cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=42
ld=bpy.data.lights.new('sun','SUN'); l=bpy.data.objects.new('sun',ld); s.collection.objects.link(l)
l.location=(-80,-160,220); l.rotation_euler=(math.radians(35),math.radians(-10),math.radians(-25)); ld.energy=2.6
s.world.color=(0.62,0.70,0.82)
s.render.engine='BLENDER_EEVEE'; s.render.resolution_x=900; s.render.resolution_y=620
s.render.filepath=os.path.join(OUT,'teaching_model_check.png')
bpy.ops.render.render(write_still=True)
print('ok')
