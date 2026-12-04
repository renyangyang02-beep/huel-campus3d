# -*- coding: utf-8 -*-
"""v9: 全校高清卫星图(2816x1792)重建，约60栋建筑，修正图书馆位置与楼间距。
原v8: 按高德最新卫星影像逐栋数字化全部建筑轮廓（约38栋），修正宿舍区/核心教学区
的真实排布，图书馆立面提亮。基于多渠道实景照片（官网/微信公众号）校准配色。
（原v7说明：）
- 卫星底图替换为高德最新无注记影像（与模型坐标系配准一致）。
- v8: 建筑由24栋扩到38栋，宿舍区按卫星图5-6排逐栋重建，核心区改斜向围合+田字楼群，图书馆纹理提亮。
- 依据学校官方平面图补充行政办公楼、第二教学楼、训练馆。
- 知行楼/综合实验楼采用实景照片中的橙红格栅+灰砖配色。"""
import bpy, json, math, os, random

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(ROOT, '..', 'output'))
WEB = os.path.abspath(os.path.join(ROOT, '..', 'web'))
os.makedirs(WEB, exist_ok=True)

# 图书馆几何参数：优先使用 v23 现场核实版（28 级台阶 / 二层入口 / 背面报告厅 / 60m 高度），
# 若不存在则回退到照片分析脚本输出的旧参数。
LIB_METRICS_PATH = os.path.join(OUT, 'library_metrics_v23.json')
if not os.path.exists(LIB_METRICS_PATH):
    LIB_METRICS_PATH = os.path.join(OUT, 'library_metrics.json')
if os.path.exists(LIB_METRICS_PATH):
    LIB_METRICS = json.load(open(LIB_METRICS_PATH, encoding='utf-8'))
else:
    LIB_METRICS = {
        'front': {'visible_floor_bands': 12, 'vertical_fin_count': 13,
                  'entrance_width_ratio': 0.375, 'stair_steps': 7},
        'aerial': {'overhang_ratio': 1.196},
        'derived': {'facade_tile_floors': 3, 'canopy_style': 'open_coffer_grid'},
    }

LAT0, LON0 = 34.7837, 113.8206
MX = 111320.0 * math.cos(math.radians(LAT0))
MY = 110570.0
RES17 = 156543.03392 * math.cos(math.radians(LAT0)) / (2 ** 17)
RES16 = 156543.03392 * math.cos(math.radians(LAT0)) / (2 ** 16)
CX, CY = 2816 / 2, 1792 / 2

def px_to_xy(px, py):
    return ((px - CX) * RES17, (CY - py) * RES17)

def xy_to_ll(x, y):
    return (LAT0 + y / MY, LON0 + x / MX)

# ---------- reset ----------
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != 'Collection': bpy.data.collections.remove(c)
site_col = bpy.data.collections.get('Collection'); site_col.name = 'SITE'
build_col = bpy.data.collections.new('BUILDINGS')
interior_col = bpy.data.collections.new('INTERIORS')
bpy.context.scene.collection.children.link(build_col)
bpy.context.scene.collection.children.link(interior_col)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ---------- materials ----------
def mat(name, color, rough=.85, metal=0, emissive=None):
    m = bpy.data.materials.new(name); m.diffuse_color=(*color,1)
    m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value=(*color,1)
        b.inputs['Roughness'].default_value=rough
        b.inputs['Metallic'].default_value=metal
        if emissive:
            b.inputs['Emission Color'].default_value=(*emissive,1)
            b.inputs['Emission Strength'].default_value=.8
    return m

def texmat(name, img, rough=.85):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; bs=nt.nodes.get('Principled BSDF')
    tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(img, check_existing=True)
    nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=rough
    return m

M = {
 'wall':mat('wall_light_gray',(0.73,0.75,0.77)),
 'band':mat('band_dusty_pink',(0.67,0.51,0.51)),
 'glass':mat('glass_blue',(0.17,0.29,0.44),rough=.2,metal=.3),
 'roof':mat('roof_light',(0.46,0.52,0.58),rough=.82),  # v26: 深蓝灰屋面，替代发白的纯浅灰
 'roof_blue':mat('roof_blue',(0.22,0.40,0.62)),
 'stone':mat('stone',(0.72,0.71,0.67)),
 'wood':mat('wood',(0.55,0.38,0.24)),
 'floor':mat('floor',(0.88,0.86,0.80)),
 'partition':mat('partition',(0.92,0.91,0.86)),
 'desk':mat('desk',(0.62,0.45,0.30)),
 'chair':mat('chair',(0.25,0.30,0.38)),
 'shelf':mat('shelf',(0.42,0.30,0.20)),
 'book':mat('book',(0.65,0.25,0.22)),
 'light':mat('light',(1,.94,.72),emissive=(1,.9,.6)),
 'bed':mat('bed',(.82,.82,.86)),
 'counter':mat('counter',(.55,.58,.60)),
 'court':mat('court',(.30,.46,.34)),
 'tree':mat('tree',(.20,.43,.24)),
 'trunk':mat('trunk',(.36,.26,.18)),
 'water':mat('water_blue',(.13,.36,.48),rough=.25,metal=.15),
 'plaza':mat('plaza_stone',(.78,.77,.73)),
 'glass2':mat('glass_blue_light',(.30,.52,.72),rough=.18,metal=.35),
 'trim':mat('trim_white',(.90,.90,.88)),
 'green':mat('roof_green',(.42,.52,.38)),
 # v5 interior detail materials
 'ceiling':mat('ceiling',(.95,.95,.93)),
 'wallin':mat('wallin',(.86,.87,.84)),
 'door':mat('door',(.45,.30,.20)),
 'doorframe':mat('doorframe',(.75,.72,.68)),
 'glasswall':mat('glasswall',(.55,.72,.82),rough=.15,metal=.2),
 'teacherdesk':mat('teacherdesk',(.50,.36,.24)),
 'blackboard':mat('blackboard',(.15,.22,.19)),
 'computer':mat('computer',(.20,.24,.30)),
 'labbench':mat('labbench',(.78,.80,.78)),
 'wardrobe':mat('wardrobe',(.62,.52,.40)),
 'toilet':mat('toilet',(.92,.92,.94)),
 'plant':mat('plant',(.28,.48,.26)),
 'stair':mat('stair',(.70,.68,.62)),
 'rail':mat('rail',(.60,.62,.65),metal=.5,rough=.4),
 'courtline':mat('courtline',(.92,.92,.90)),
 'track':mat('track',(.62,.28,.24)),
 'seat':mat('seat',(.32,.40,.58)),
 'flag':mat('flag',(.78,.15,.16)),
 'lamp':mat('lamp',(.30,.32,.34)),
 'car':mat('car',(.35,.40,.48),rough=.4,metal=.3),
 'road':mat('road',(.30,.31,.32)),
}
TEXDIR=os.path.join(OUT,'tex')
# v7: 图书馆用真实正面照片裁切的纹理；其余沿用程序纹理
T = {
 'classroom':texmat('fac_classroom_v12',os.path.join(TEXDIR,'facade_teach_axis.jpg')),
 'office':texmat('fac_office',os.path.join(TEXDIR,'facade_office.jpg')),
 'dorm':texmat('fac_dorm',os.path.join(TEXDIR,'facade_dorm_photo.jpg')),
 'library':texmat('fac_library_photo',os.path.join(TEXDIR,'facade_library_photo_v8.jpg')),
 'canteen':texmat('fac_canteen',os.path.join(TEXDIR,'facade_canteen.jpg')),
 'gym':texmat('fac_office_gym',os.path.join(TEXDIR,'facade_office.jpg')),
}
# 知行楼/综合实验楼：实景照片中的橙红格栅 + 灰砖（若照片纹理存在则用）
# 知行楼(综合实验楼)实景为橙红格栅+灰砖塔楼，用照片实测色校准的立面纹理
_lab_tex=os.path.join(TEXDIR,'facade_lab_red.jpg')
if not os.path.exists(_lab_tex):
    _lab_tex=os.path.join(TEXDIR,'facade_teach_gray.jpg')
T['lab']=texmat('fac_lab_red',_lab_tex)
T['teach_axis']=texmat('fac_teach_axis',os.path.join(TEXDIR,'facade_teach_axis.jpg'))
T['teach_gray']=texmat('fac_teach_gray',os.path.join(TEXDIR,'facade_teach_gray.jpg'))
M['roof_red']=texmat('roof_red_tiles',os.path.join(TEXDIR,'roof_red.jpg'))
# v18: 新建建筑材质
M['glass_tower']=mat('glass_tower',(0.30,0.45,0.58),rough=.18,metal=.45)
M['glass_stripe']=mat('glass_stripe',(0.16,0.26,0.38),rough=.22,metal=.35)
# v23 鼎新楼官方效果图配色：A座橙红报告厅 / B座灰框橙色竖带
# v36: 压深橙红——ACES 曝光把浅橙洗成粉白，深一点渲染后才是效果图的砖橙红
M['dx_orange']=mat('dx_orange',(0.72,0.16,0.05),rough=.72)
M['dx_orange_dark']=mat('dx_orange_dark',(0.54,0.10,0.03),rough=.75)
M['dx_gray']=mat('dx_gray',(0.43,0.47,0.50),rough=.82)
M['dx_white']=mat('dx_white',(0.90,0.90,0.87),rough=.78)
M['shop_warm']=mat('shop_warm',(0.86,0.72,0.52),rough=.8)
M['gate_stone']=mat('gate_stone',(0.82,0.80,0.74),rough=.85)
# v34 南门实景石材：深灰粗砌门柱 + 浅灰连接墙 + 校名石墙
M['gate_dark']=mat('gate_dark_stone',(0.16,0.18,0.18),rough=.95)
M['gate_light']=mat('gate_light_stone',(0.76,0.74,0.68),rough=.88)
M['gate_sign']=mat('gate_sign_stone',(0.68,0.66,0.60),rough=.9)
T['innovation']=M['glass_tower']
T['commercial']=M['shop_warm']
T['activity']=texmat('fac_activity',os.path.join(TEXDIR,'facade_office.jpg'))
T['gate']=M['gate_stone']
T['gym']=texmat('fac_gym',os.path.join(TEXDIR,'facade_office.jpg'))

# ---------- textured ground ----------
def textured_plane(name, img_path, w, h, z, col):
    img = bpy.data.images.load(img_path, check_existing=True)
    m = bpy.data.materials.new(name+'_mat'); m.use_nodes=True
    nt=m.node_tree; bs=nt.nodes.get('Principled BSDF')
    tex=nt.nodes.new('ShaderNodeTexImage'); tex.image=img
    nt.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
    mesh=bpy.data.meshes.new(name+'_mesh')
    mesh.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)])
    mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for i,co in enumerate([(0,0),(1,0),(1,1),(0,1)]): uv.data[i].uv=co
    o=bpy.data.objects.new(name,mesh); col.objects.link(o)
    o.data.materials.append(m); o.location.z=z
    return o

# Ground = 明亮航拍风卫星影像（v22）
# 历史：v14 用真实卫星图但灰暗被用户否；v17 换回彩色平面图但像沙盘示意。
# 本版由 scripts/make_ground_aerial.py 从同一张卫星图提亮生成，保留真实道路/湖泊/
# 树冠/草坪，色调接近官网航拍 library_aerial.jpg，配准参数与 sat_ground.jpg 完全一致。
PLAN_S=1.09; PLAN_CROP_L, PLAN_CROP_T = 85, 440; LIB_PX, LIB_PY = 562, 1214
# v26: 真实航拍色调地面——保留卫星图全部真实纹理细节（道路/树荫/建筑/操场），
# 但把绿地调成浓郁深绿、水面深青绿，色调对标官网航拍 library_aerial.jpg。
# 既不是灰蒙卫星图，也不是丢失细节的卡通色块。配准参数不变。
# v33: 语义化官方平面图底图——用户反馈航拍派生地面"颜色参差、没有标识，
# 不如官方平面图（绿=草地树木、红=跑道、蓝=湖、白/黄=建筑）"。换回学校官方
# 平面图配准版 plan_ground.jpg：配色语义明确且自带建筑名称标注。配准参数
# (1100x1220, PLAN_S=1.09) 本就是为该图设计，与航拍图同比例，可直接替换。
_GROUND = os.path.join(WEB,'plan_ground.jpg')
if not os.path.exists(_GROUND):
    _GROUND = os.path.join(WEB,'plan_ground_clean.jpg')
if not os.path.exists(_GROUND):
    _GROUND = os.path.join(WEB,'ground_garden.jpg')  # 回退到 v32 园林底图
if not os.path.exists(_GROUND):
    _GROUND = os.path.join(WEB,'ground_aerial_true.jpg')
_gnd=textured_plane('SITE_full', _GROUND,
               1100*PLAN_S, 1220*PLAN_S, -0.15, site_col)
# align ground center with world coords (plan crop center relative to library origin)
_gnd.location.x=(PLAN_CROP_L+550-LIB_PX)*PLAN_S
_gnd.location.y=(LIB_PY-(PLAN_CROP_T+610))*PLAN_S

# ---------- helpers ----------
def empty(name,col):
    e=bpy.data.objects.new(name,None); col.objects.link(e); return e

def add_box(name,loc,dims,material,col,parent=None,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=(0,0,rot))
    o=bpy.context.object; o.name=name; o.scale=dims; o.data.materials.append(material)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    if parent: o.parent=parent
    return o

def add_cyl(name,loc,r,d,material,col,vertices=12,parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d,location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    if parent: o.parent=parent
    return o

def add_cone(name,loc,r,d,material,col,vertices=6,parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r,radius2=0,depth=d,location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    if parent: o.parent=parent
    return o

def add_ring(name,cx,cy,r_in,r_out,z,material,col,parent=None,segments=48):
    verts=[]
    for i in range(segments):
        a=2*math.pi*i/segments
        verts.append((cx+r_in*math.cos(a),cy+r_in*math.sin(a),z))
        verts.append((cx+r_out*math.cos(a),cy+r_out*math.sin(a),z))
    faces=[]
    for i in range(segments):
        j=(i+1)%segments
        faces.append((2*i,2*i+1,2*j+1,2*j))
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
    o=bpy.data.objects.new(name,mesh); col.objects.link(o); o.data.materials.append(material)
    if parent: o.parent=parent
    return o

def add_circ(name,cx,cy,r,z,material,col,parent=None,segments=48):
    verts=[(cx+r*math.cos(2*math.pi*i/segments),cy+r*math.sin(2*math.pi*i/segments),z) for i in range(segments)]
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts,[],[tuple(range(segments))]); mesh.update()
    o=bpy.data.objects.new(name,mesh); col.objects.link(o); o.data.materials.append(material)
    if parent: o.parent=parent
    return o

def add_polygon(name,pts,z,material,col,parent=None):
    n=len(pts)
    verts=[(x,y,z) for x,y in pts]
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts,[],[(tuple(range(n)))]); mesh.update()
    o=bpy.data.objects.new(name,mesh); col.objects.link(o); o.data.materials.append(material)
    if parent: o.parent=parent
    return o

def add_prism(name, pts, height, material, col, z0=0, uv_scale=24.0, v_repeat=None):
    """Prism with per-face UVs so facade textures tile correctly on each wall.
    Each facade texture image holds 2 floors, so v_repeat should be floors/2."""
    n=len(pts)
    if v_repeat is None: v_repeat=max(1,height/12)
    verts=[(x,y,z0) for x,y in pts]+[(x,y,z0+height) for x,y in pts]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,j+n,i+n))
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
    # UV: two caps (0..1) + side faces tiled by real-world size
    uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        if poly.index<2:
            for li in poly.loop_indices:
                v=mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv=((v.x/uv_scale)%1,(v.y/uv_scale)%1)
        else:
            i=poly.index-2
            x1,y1=pts[i]; x2,y2=pts[(i+1)%n]
            edge=math.hypot(x2-x1,y2-y1)
            u0=0; u1=edge/uv_scale
            for li in poly.loop_indices:
                v=mesh.vertices[mesh.loops[li].vertex_index].co
                along=math.hypot(v.x-x1,v.y-y1)
                vv=(v.z-z0)/height*v_repeat
                uv.data[li].uv=(u0 if along<1e-4 else u1, vv)
    o=bpy.data.objects.new(name,mesh); col.objects.link(o); o.data.materials.append(material)
    return o

def add_prism_ring(name, outer, inner, height, material, col, z0=0, v_repeat=3):
    n=len(outer)
    verts=[(x,y,z0) for x,y in outer]+[(x,y,z0+height) for x,y in outer]+\
          [(x,y,z0) for x,y in inner]+[(x,y,z0+height) for x,y in inner]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.append((n+i,n+j,3*n+j,3*n+i))       # top ring
        faces.append((i,2*n+i,2*n+j,j))           # bottom ring
        faces.append((i,j,n+j,n+i))               # outer wall
        faces.append((2*n+j,2*n+i,3*n+i,3*n+j))   # inner wall
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for poly in mesh.polygons:
        i=poly.index//4; j=(i+1)%n; typ=poly.index%4
        ring=outer if typ==2 else inner
        x1,y1=ring[i]; x2,y2=ring[j]
        edge=math.hypot(x2-x1,y2-y1)
        for li in poly.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            if typ in (0,1):
                uv.data[li].uv=((v.x/24)%1,(v.y/24)%1)
            else:
                along=math.hypot(v.x-x1,v.y-y1)
                uv.data[li].uv=((along/24), (v.z-z0)/height*v_repeat)
    o=bpy.data.objects.new(name,mesh); col.objects.link(o); o.data.materials.append(material)
    return o

def add_arc_band(name, cx, cy, r_in, r_out, a0, a1, height, material, col, z0=0, seg=28):
    """同心圆弧带（扇形环），用于下沉广场弧形台阶。角度为平面 x/y 弧度。"""
    outer=[(cx+r_out*math.cos(a0+(a1-a0)*k/seg), cy+r_out*math.sin(a0+(a1-a0)*k/seg)) for k in range(seg+1)]
    inner=[(cx+r_in*math.cos(a1-(a1-a0)*k/seg), cy+r_in*math.sin(a1-(a1-a0)*k/seg)) for k in range(seg+1)]
    return add_prism_ring(name, outer, inner, height, material, col, z0=z0, v_repeat=2)

def add_frustum(name,cx,cy,bx,by,tx,ty,z0,z1,material,col):
    verts=[(cx-bx,cy-by,z0),(cx+bx,cy-by,z0),(cx+bx,cy+by,z0),(cx-bx,cy+by,z0),
           (cx-tx,cy-ty,z1),(cx+tx,cy-ty,z1),(cx+tx,cy+ty,z1),(cx-tx,cy+ty,z1)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name+'_mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
    o=bpy.data.objects.new(name,mesh); col.objects.link(o); o.data.materials.append(material)
    return o

def add_roof_details(name, pts, b, col, parent):
    """女儿墙 + 屋顶机房/设备，让平顶建筑不再像光滑盒子。"""
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    cx,cy=sum(xs)/len(xs),sum(ys)/len(ys)
    bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
    hz=b['height']
    # 女儿墙（沿屋顶边缘一圈矮墙）
    for i in range(len(pts)):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%len(pts)]
        mx,my=(x1+x2)/2,(y1+y2)/2
        L=math.hypot(x2-x1,y2-y1); ang=math.atan2(y2-y1,x2-x1)
        add_box('B_%s_parapet_%d'%(name,i),(mx,my,hz+1.2),(L,0.7,2.4),M['trim'],col,parent,ang)
    # 屋顶机房 / 楼梯间（random but deterministic by id）
    h=sum(ord(c) for c in name)*17
    if b['kind']!='dorm':
        mx=cx+(h%7-3)*bx*0.18; my=cy+((h//7)%5-2)*by*0.18
        add_box('B_%s_mpf'%name,(mx,my,hz+3.2),(min(bx*0.5,14),min(by*0.4,12),6.4),M['wall'],col,parent)
        add_prism('B_%s_mpf_roof'%name,
                  [(mx-8,my-7),(mx+8,my-7),(mx+8,my+7),(mx-8,my+7)],
                  0.8,M['roof'],col,z0=hz+6.4).parent=parent
        # 空调外机 / 设备块
        for k in range(3):
            ax=cx-bx*0.6+k*bx*0.5; ay=cy+by*0.55
            add_box('B_%s_hvac_%d'%(name,k),(ax,ay,hz+1.6),(3.4,2.6,2.2),M['counter'],col,parent)

def add_facade_edges(name, pts, height, col, parent, floors=6):
    """仅保留细的水平层间线脚（窗户由立面纹理提供）。"""
    step=height/max(1,floors)
    for i in range(len(pts)):
        x1,y1=pts[i]; x2,y2=pts[(i+1)%len(pts)]
        cx,cy=(x1+x2)/2,(y1+y2)/2
        L=math.hypot(x2-x1,y2-y1); ang=math.atan2(y2-y1,x2-x1)
        for f in range(1,floors):
            add_box('B_%s_slab_%d_%d'%(name,i,f),(cx,cy,f*step),(L,0.35,0.28),M['trim'],col,parent,ang)

# ---------- building definitions (pixel coords on FULL satellite image) ----------
import importlib.util as _ilu
_spec=_ilu.spec_from_file_location('b9data', os.path.join(os.path.dirname(__file__),'buildings_v9_data.py'))
_b9=_ilu.module_from_spec(_spec); _spec.loader.exec_module(_b9)
BUILDINGS=[]
_v11=json.load(open(os.path.join(OUT,'buildings_v21.json'),encoding='utf-8'))
for _d in _v11['buildings']:
    _b=dict(_d)
    # x,y = centroid of real footprint polygon
    _b['x']=round(sum(p[0] for p in _b['pts'])/len(_b['pts']),2)
    _b['y']=round(sum(p[1] for p in _b['pts'])/len(_b['pts']),2)
    BUILDINGS.append(_b)

INTERIOR_IDS=set(b['id'] for b in BUILDINGS if b['kind'] not in ('dorm','gate')) | \
             set(b['id'] for b in BUILDINGS if b['kind']=='dorm' and b['id'] in ('p00','p11'))

# ---------- build exteriors ----------
for b in BUILDINGS:
    name=b['id']; pts=b['pts']
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    cx,cy=sum(xs)/len(xs),sum(ys)/len(ys)
    b['x'],b['y']=cx,cy
    parent=empty('GRP_'+name,build_col)
    fmat=T.get(b['kind'],T['classroom'])
    if b['id']=='pDX_A': fmat=M['dx_orange']   # 鼎新楼A座：官方效果图橙红体量
    elif b['id']=='pDX_B': fmat=M['dx_gray']   # 鼎新楼B座：官方效果图灰框+橙色竖带
    elif b['id']=='pZX': fmat=T['lab']  # 知行楼：实景橙红格栅，优先按建筑身份取纹理
    elif b.get('facade')=='axis': fmat=T['teach_axis']
    elif b.get('facade')=='gray': fmat=T['teach_gray']
    elif b.get('facade')=='glass': fmat=T['innovation']
    elif b.get('facade')=='shop': fmat=T['commercial']
    if 'inner' in b:
        inner=b['inner']
        body=add_prism_ring('B_%s_body'%name,pts,inner,b['height'],fmat,build_col)
        roof=add_prism_ring('B_%s_roof'%name,pts,inner,1.6,M['roof'],build_col,z0=b['height'])
        body.parent=parent; roof.parent=parent
        add_facade_edges(name,pts,b['height'],build_col,parent,b['floors'])
        add_facade_edges(name,inner,b['height'],build_col,parent,b['floors'])
        add_roof_details(name,pts,b,build_col,parent)
    elif b['kind']=='library':
        # ===== 图书馆：几何参数由 scripts/analyze_library_photos.py 从真实照片反推 =====
        # 正面照检出 12 道层间带（与 b.floors 一致）、13 根竖向石肋、入口宽约 0.375×楼宽；
        # 航拍图量得屋盖半宽/楼体半宽 = 1.196，故挑檐外扩取 1.20。
        lm_front = LIB_METRICS['front']
        lm_aerial = LIB_METRICS['aerial']
        lm_derived = LIB_METRICS['derived']
        overhang = lm_aerial['overhang_ratio']
        fin_count = max(6, int(lm_front['vertical_fin_count']))
        entrance_ratio = lm_front['entrance_width_ratio']
        stair_steps = max(5, int(lm_front['stair_steps']))
        rise = float(lm_front.get('stair_rise_m', 0.16))
        tread = float(lm_front.get('stair_tread_m', 0.45))
        base_h = float(lm_front.get('entry_level_height_m', 4.5))
        tile_floors = max(1, int(lm_derived['facade_tile_floors']))
        bx, by = (max(xs)-min(xs))/2, (max(ys)-min(ys))/2
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

        # 一层为报告厅/门厅基座，二层起为阅览层：先做实体基座，主体从二层标高起。
        add_prism('B_library_podium',pts,base_h,M['gate_stone'],build_col).parent=parent
        body=add_prism('B_library_body',pts,b['height']-base_h,T['library'],build_col,
                       z0=base_h, v_repeat=max(1, round(b['floors']/float(tile_floors))))
        body.parent=parent

        # 1) 竖向石材肋：正面照片可见密集白肋，四面都做，角度变化时才不会像方盒子
        fin_h = b['height'] - base_h - 3.2
        fin_z = base_h + fin_h/2
        for k in range(fin_count):
            fx = x0 + (k+0.5)/fin_count*(x1-x0)
            add_box('B_library_fin_s_%d'%k,(fx,y0-0.45,fin_z),
                    (0.85,0.9,fin_h),M['trim'],build_col,parent)
            add_box('B_library_fin_n_%d'%k,(fx,y1+0.45,fin_z),
                    (0.85,0.9,fin_h),M['trim'],build_col,parent)
        n_side = max(6, int(fin_count*by/bx))
        for k in range(n_side):
            fy = y0 + (k+0.5)/n_side*(y1-y0)
            add_box('B_library_fin_w_%d'%k,(x0-0.45,fy,fin_z),
                    (0.9,0.85,fin_h),M['trim'],build_col,parent)
            add_box('B_library_fin_e_%d'%k,(x1+0.45,fy,fin_z),
                    (0.9,0.85,fin_h),M['trim'],build_col,parent)

        # 2) 层间深色横带：正面照检出 12 道，实体线脚让"很多层"在远景也读得出来
        for f in range(1, b['floors']):
            z = base_h + f*(b['height']-base_h)/float(b['floors'])
            add_box('B_library_band_s_%d'%f,(cx,y0-0.5,z),
                    ((x1-x0)*0.99,0.55,0.7),M['glass'],build_col,parent)
            add_box('B_library_band_n_%d'%f,(cx,y1+0.5,z),
                    ((x1-x0)*0.99,0.55,0.7),M['glass'],build_col,parent)
            add_box('B_library_band_w_%d'%f,(x0-0.5,cy,z),
                    (0.55,(y1-y0)*0.99,0.7),M['glass'],build_col,parent)
            add_box('B_library_band_e_%d'%f,(x1+0.5,cy,z),
                    (0.55,(y1-y0)*0.99,0.7),M['glass'],build_col,parent)

        # 3) 顶部巨大开放式格栅挑檐：深色凹层 + 白色密肋 + 薄屋盖板
        eave=[(cx+(x-cx)*overhang, cy+(y-cy)*overhang) for x,y in pts]
        eave_x0,eave_x1=min(p[0] for p in eave),max(p[0] for p in eave)
        eave_y0,eave_y1=min(p[1] for p in eave),max(p[1] for p in eave)
        glassband=[(cx+(x-cx)*(overhang-0.03), cy+(y-cy)*(overhang-0.03)) for x,y in pts]
        add_prism('B_library_eaveglass',glassband,2.8,M['glass2'],build_col,
                  z0=b['height']-3.8).parent=parent
        add_prism('B_library_canopy',eave,0.9,M['trim'],build_col,
                  z0=b['height']-0.4).parent=parent
        for k in range(1,10):
            gx=eave_x0+(eave_x1-eave_x0)*k/10.0
            add_box('B_library_coffer_x_%d'%k,(gx,(eave_y0+eave_y1)/2,b['height']-1.9),
                    (0.5,eave_y1-eave_y0,2.6),M['trim'],build_col,parent)
        for k in range(1,10):
            gy=eave_y0+(eave_y1-eave_y0)*k/10.0
            add_box('B_library_coffer_y_%d'%k,((eave_x0+eave_x1)/2,gy,b['height']-1.9),
                    (eave_x1-eave_x0,0.5,2.6),M['trim'],build_col,parent)
        add_prism('B_library_roof',eave,0.6,M['roof'],build_col,z0=b['height']+0.5).parent=parent

        # 4) 主入口：二层标高门廊 + 现场核实的 28 级大台阶（一层报告厅基座之上）
        pw=(x1-x0)*entrance_ratio
        add_box('B_library_portico',(cx,y0-3,base_h+5.5),(pw,6,11),M['trim'],build_col,parent)
        for k in (-1,0,1):
            add_cyl('B_library_col_%d'%k,(cx+k*pw*0.32,y0-5.5,base_h+5.5),0.6,11,M['trim'],build_col,parent=parent)
        # 门廊后玻璃门（位于二层）
        add_box('B_library_entry_glass',(cx,y0+0.2,base_h+3.0),(pw*0.72,0.8,6.0),M['glass2'],build_col,parent)
        sw=pw*1.45
        add_box('B_library_upper_landing',(cx,y0-7.6,base_h/2),
                (sw+4,3.2,base_h),M['stair'],build_col,parent)
        run=stair_steps*tread
        for s in range(stair_steps):
            h=(s+1)*rise
            sy=y0-9.2-(stair_steps-1-s)*tread
            add_box('B_library_grand_stair_%02d'%s,(cx,sy,h/2),
                    (sw+tread*(stair_steps-1-s)*0.05,tread*1.05,h),M['stair'],build_col,parent)
        add_box('B_library_stairwall_l',(cx-sw/2-0.8,y0-9.2-run/2,(base_h+2)/2),
                (1.0,run+1.5,base_h+2),M['trim'],build_col,parent)
        add_box('B_library_stairwall_r',(cx+sw/2+0.8,y0-9.2-run/2,(base_h+2)/2),
                (1.0,run+1.5,base_h+2),M['trim'],build_col,parent)
        # 两侧无障碍坡道（示意）
        for side in (-1,1):
            add_box('B_library_ramp_%s'%('l' if side<0 else 'r'),
                    (cx+side*(sw/2+3.5),y0-9.2-run/2,base_h/2),
                    (3.0,run+1.0,base_h),M['stair'],build_col,parent)

        # 5) 背面大报告厅：一层附属体量，北侧突出；二层以上才是主阅览楼
        if lm_derived.get('rear_auditorium'):
            aw=(x1-x0)*float(lm_derived.get('rear_auditorium_width_ratio',0.72))
            ad=float(lm_derived.get('rear_auditorium_depth_m',16))
            ah=float(lm_derived.get('rear_auditorium_height_m',14))
            ax0,ax1=cx-aw/2,cx+aw/2
            ay0,ay1=y1-1.0,y1+ad
            aud=[(ax0,ay0),(ax1,ay0),(ax1,ay1-4),(ax1-4,ay1),(ax0+4,ay1),(ax0,ay1-4)]
            add_prism('B_library_auditorium',aud,ah,T['library'],build_col).parent=parent
            aud_eave=[(cx+(x-cx)*1.05, y1+(y-y1)*1.05) for x,y in aud]
            add_prism('B_library_auditorium_roof',aud_eave,1.0,M['roof'],build_col,z0=ah).parent=parent
            add_box('B_library_auditorium_glass',(cx,ay0-0.4,ah*0.54),
                    (aw*0.7,0.8,ah*0.42),M['glass2'],build_col,parent)
            for k in range(5):
                gx=ax0+(k+0.5)*aw/5
                add_box('B_library_auditorium_fin_%d'%k,(gx,ay0-0.6,ah/2),
                        (0.7,0.9,ah-1.5),M['trim'],build_col,parent)
    else:
        # v34: 校门(gate)不生成通用实心 body 方盒（否则门被堵成一堵白墙），
        # 门楼结构在下方 kind=='gate' 分支单独生成。
        if b['kind']!='gate':
            body=add_prism('B_%s_body'%name,pts,b['height'],fmat,build_col,
                           v_repeat=b['floors']/2)
            body.parent=parent
        if b['kind']!='gate':   # v34: 校门屋顶由门楼分支单独生成
            # v40: A座屋顶按官方效果图为橙红体量，不用通用灰白屋顶
            dx_roof = M['dx_orange'] if name=='pDX_A' else M['roof']
            if b['roof']=='blue':
                add_prism('B_%s_roof'%name,pts,2.2,M['roof_blue'],build_col,z0=b['height']).parent=parent
            elif b['kind']=='dorm':
                # 宿舍坡屋顶（红瓦）——卫星影像中宿舍区明显红顶
                bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
                add_frustum('B_%s_roof'%name,cx,cy,bx,by,bx*0.82,by*0.8,
                            b['height'],b['height']+3.5,M['roof_red'],build_col).parent=parent
            else:
                add_prism('B_%s_roof'%name,pts,1.6,dx_roof,build_col,z0=b['height']).parent=parent
        # v12: 教学楼真实特征——大挑檐 + 檐下玻璃带 + 南向入口雨棚 + 立面竖鳍
        if b['kind'] in ('classroom','lab') or b.get('facade') in ('axis','gray'):
            bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
            # 宽大挑檐（略外扩），如教学楼顶部出挑屋盖
            e=1.06
            eave=[(cx+(x-cx)*e, cy+(y-cy)*e) for x,y in pts]
            add_prism('B_%s_teave'%name,eave,2.2,M['trim'],build_col,z0=b['height']-0.6).parent=parent
            add_prism('B_%s_tglass'%name,pts,1.4,M['glass2'],build_col,z0=b['height']-2.4).parent=parent
            # 入口雨棚（朝南，位于轮廓最南边）
            ey=min(ys)
            add_box('B_%s_canopy'%name,(cx,ey-3.4,6.0),(bx*0.34,6.5,0.9),M['trim'],build_col,parent)
            for k in (-1,1):
                add_cyl('B_%s_col_%d'%(name,k),(cx+k*bx*0.14,ey-5.6,3.0),0.5,6,M['trim'],build_col,parent=parent)
        # v22: 第一/第二教学楼外侧玻璃塔楼（实景照片可见，文韬楼在西侧、文锦楼在东侧）
        if name in ('p01','p02'):
            sx = 1 if name=='p01' else -1
            tx = sx * 148.0
            th = b['height'] + 5.5
            tower=[(tx-8.0,-158.0),(tx+8.0,-158.0),(tx+8.0,-127.0),(tx-8.0,-127.0)]
            add_prism('B_%s_glass_tower'%name,tower,th,M['glass_tower'],build_col).parent=parent
            add_prism('B_%s_glass_tower_cap'%name,tower,1.0,M['trim'],build_col,z0=th).parent=parent
            for k in range(7):
                fx=tx-7.0+k*2.3
                add_box('B_%s_tower_fin_s_%d'%(name,k),(fx,-158.45,th/2),
                        (0.55,0.85,th-1.5),M['glass_stripe'],build_col,parent)
                add_box('B_%s_tower_fin_n_%d'%(name,k),(fx,-126.55,th/2),
                        (0.55,0.85,th-1.5),M['glass_stripe'],build_col,parent)
        # ===== v40: 鼎新楼按学校官网开工仪式官方效果图细化（A/B、钟塔、弧形广场） =====
        # 依据：web/realphotos/dingxin_official.jpg（学校官网开工仪式背景中的官方效果图）。
        # 说明：效果图只约束体量关系、层数、配色和标志构件；绝对尺寸/朝向仍为非测绘示意。
        if name in ('pDX_A','pDX_B'):
            bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
            ey,ny=min(ys),max(ys)
            # v31 修复：x0/x1/y0/y1 此前是图书馆分支残留的全局变量，
            # 导致侧肋/橙块/钟塔被放到图书馆旁（x≈-37~38），楼看着"没建好"。
            x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
            if name=='pDX_A':
                # A座（效果图左侧）：橙红报告厅主体 + 西侧白色密肋翼 + 南侧玻璃大厅
                wing_x0, wing_x1 = x0-18.0, x0+0.6
                wing_pts=[(wing_x0,ey+2.5),(wing_x1,ey+2.5),(wing_x1,ny-2.5),(wing_x0,ny-2.5)]
                wing_h=b['height']-3.0
                add_prism('B_pDX_A_whitewing',wing_pts,wing_h,M['dx_white'],build_col).parent=parent
                add_prism('B_pDX_A_whitewing_cap',wing_pts,0.8,M['dx_white'],build_col,z0=wing_h).parent=parent
                for k in range(16):
                    fx=wing_x0+1.2+k*(wing_x1-wing_x0-2.4)/15
                    add_box('B_pDX_A_whitefin_%d'%k,(fx,ey+1.9,wing_h/2),
                            (0.7,0.9,wing_h-1.2),M['dx_white'],build_col,parent)
                # 南立面橙红竖肋（中央留给玻璃大厅）
                # v40.2: 层高按报告厅/音乐厅大空间放大，竖肋与玻璃厅同步加高
                for k in range(18):
                    fx=x0+3+k*(bx*2-6)/17
                    if abs(fx-cx)<13: continue
                    fm=M['dx_orange_dark'] if k%3==0 else M['dx_orange']
                    add_box('B_pDX_A_redfin_%d'%k,(fx,ey-0.65,13.0),
                            (2.4,1.1,22.0),fm,build_col,parent)
                # 中央玻璃大厅 + 白色竖/横分格
                add_box('B_pDX_A_glasshall',(cx,ey-1.0,11.0),(24,1.2,21.0),M['glass_stripe'],build_col,parent)
                for k in range(5):
                    add_box('B_pDX_A_glass_mullion_%d'%k,(cx-10+k*5,ey-1.7,11.0),
                            (0.45,0.7,21.0),M['dx_white'],build_col,parent)
                add_box('B_pDX_A_glass_transom',(cx,ey-1.75,17.0),(24,0.7,0.5),M['dx_white'],build_col,parent)
                add_box('B_pDX_A_entry_canopy',(cx,ey-4.8,9.0),(30,7,1.0),M['dx_white'],build_col,parent)
                for s in range(6):
                    h=(6-s)*0.25
                    add_box('B_pDX_A_entry_step_%d'%s,(cx,ey-2.0-s*1.4,h/2),
                            (30+s*0.7,1.4,h),M['stair'],build_col,parent)
                # 屋顶橙红体块（官方效果图最显著的屋顶轮廓）
                for k,(ox,oy,w,d,h) in enumerate([(-18,-8,12,9,5),(-7,-12,10,8,6),
                                                  (6,-10,12,9,4),(17,-3,8,7,6),(-2,9,14,8,3)]):
                    add_box('B_pDX_A_roofbox_%d'%k,(cx+ox,cy+oy,b['height']+1.6+h/2),
                            (w,d,h),M['dx_orange'],build_col,parent)
                # 钟塔：两座之间、白塔身+橙红竖刃+南向钟面（官方效果图标志构件）
                tx,ty=235.0,190.0
                tower=[(tx-4.5,ty-4.5),(tx+4.5,ty-4.5),(tx+4.5,ty+4.5),(tx-4.5,ty+4.5)]
                add_prism('B_pDX_A_clocktower',tower,52,M['dx_white'],build_col).parent=parent
                add_prism('B_pDX_A_clocktower_cap',tower,0.8,M['dx_white'],build_col,z0=52).parent=parent
                add_box('B_pDX_A_clock_blade',(tx+4.2,ty,29),(3.0,3.6,58),M['dx_orange'],build_col,parent)
                add_box('B_pDX_A_clockface_frame',(tx,ty-4.8,44),(5.0,0.5,5.0),M['dx_orange_dark'],build_col,parent)
                add_box('B_pDX_A_clockface',(tx,ty-5.15,44),(4.2,0.4,4.2),M['dx_white'],build_col,parent)
                add_box('B_pDX_A_clockhand_v',(tx,ty-5.45,44),(0.35,0.3,2.8),M['glass_stripe'],build_col,parent)
                add_box('B_pDX_A_clockhand_h',(tx+0.9,ty-5.45,44),(1.8,0.3,0.35),M['glass_stripe'],build_col,parent)
                # 弧形台阶广场：放大到与双楼同宽，朝南展开，台阶由街道向建筑逐层抬高
                # v40.1: 先铺一层同色扇形基座，避免台阶环带之间露出底图像黑条纹
                pcx,pcy=235.0,60.0
                a0,a1=math.radians(42),math.radians(138)
                base=[]
                for k in range(33):
                    a=a0+(a1-a0)*k/32
                    base.append((pcx+130*math.cos(a),pcy+130*math.sin(a)))
                for k in range(32,-1,-1):
                    a=a0+(a1-a0)*k/32
                    base.append((pcx+70*math.cos(a),pcy+70*math.sin(a)))
                add_polygon('B_pDX_A_plaza_base',base,0.02,M['stair'],build_col)
                for i in range(10):
                    r=72+i*5.8
                    add_arc_band('B_pDX_A_plaza_step_%d'%i,pcx,pcy,r,r+6.8,
                                 a0,a1,0.25+i*0.24,M['stair'],build_col,z0=0.03)
                # 顶部平台：紧贴两楼前缘的一圈浅色铺装
                top=[]
                for k in range(25):
                    a=a0+(a1-a0)*k/24
                    top.append((pcx+130*math.cos(a),pcy+130*math.sin(a)))
                for k in range(24,-1,-1):
                    a=a0+(a1-a0)*k/24
                    top.append((pcx+124*math.cos(a),pcy+124*math.sin(a)))
                add_polygon('B_pDX_A_plaza_top',top,2.45,M['stair'],build_col)
                # 广场两侧花坛（效果图有绿化，避免空旷水泥台）
                for k,(px,py) in enumerate([(172,126),(298,126)]):
                    add_cyl('B_pDX_A_plaza_bed_%d'%k,(px,py,0.45),6.0,0.9,M['dx_white'],build_col,vertices=24)
                    add_cyl('B_pDX_A_plaza_plant_%d'%k,(px,py,1.0),5.2,0.5,M['green'],build_col,vertices=24)
            else:
                # B座（效果图右侧）：五层灰框 + 橙红竖带 + 玻璃窗格 + 首层玻璃大堂 + 屋顶天窗
                add_prism('B_pDX_B_roofcap',pts,0.5,M['dx_gray'],build_col,z0=b['height']+1.6).parent=parent
                for f in range(1,5):
                    z=f*b['height']/5
                    add_box('B_pDX_B_slab_s_%d'%f,(cx,ey-0.45,z),(bx*2,0.9,0.6),M['dx_white'],build_col,parent)
                    add_box('B_pDX_B_slab_n_%d'%f,(cx,ny+0.45,z),(bx*2,0.9,0.6),M['dx_white'],build_col,parent)
                step=(bx*2-6)/8
                for k in range(9):
                    fx=x0+3+k*step
                    add_box('B_pDX_B_redfin_s_%d'%k,(fx,ey-0.65,13.0),(1.1,0.8,22.0),M['dx_orange'],build_col,parent)
                    add_box('B_pDX_B_redfin_n_%d'%k,(fx,ny+0.65,13.0),(1.1,0.8,22.0),M['dx_orange'],build_col,parent)
                    if k<8:
                        wx=fx+step/2
                        for f in range(4):
                            z=4+f*5.0
                            add_box('B_pDX_B_win_s_%d_%d'%(k,f),(wx,ey-0.8,z),
                                    (step-1.6,0.8,3.0),M['glass_stripe'],build_col,parent)
                            add_box('B_pDX_B_win_n_%d_%d'%(k,f),(wx,ny+0.8,z),
                                    (step-1.6,0.8,3.0),M['glass_stripe'],build_col,parent)
                stepy=(by*2-6)/8
                for k in range(9):
                    fy=ey+3+k*stepy
                    add_box('B_pDX_B_redfin_e_%d'%k,(x1+0.65,fy,13.0),(0.8,1.1,22.0),M['dx_orange'],build_col,parent)
                    add_box('B_pDX_B_redfin_w_%d'%k,(x0-0.65,fy,13.0),(0.8,1.1,22.0),M['dx_orange'],build_col,parent)
                    if k<8:
                        wy=fy+stepy/2
                        for f in range(4):
                            z=4+f*5.0
                            add_box('B_pDX_B_win_e_%d_%d'%(k,f),(x1+0.8,wy,z),
                                    (0.8,stepy-1.6,3.0),M['glass_stripe'],build_col,parent)
                            add_box('B_pDX_B_win_w_%d_%d'%(k,f),(x0-0.8,wy,z),
                                    (0.8,stepy-1.6,3.0),M['glass_stripe'],build_col,parent)
                add_box('B_pDX_B_lobby',(cx,ey-3.5,4.0),(bx*1.75,7,8.0),M['glass2'],build_col,parent)
                add_box('B_pDX_B_canopy',(cx,ey-7.0,5.5),(30,7,1.1),M['dx_orange'],build_col,parent)
                add_box('B_pDX_B_corner',(x0+4.5,ey-1.0,6.0),(12,1.2,12),M['dx_orange'],build_col,parent)
                for k,(ox,oy) in enumerate([(-19,-8),(-6,-10),(7,-10),(19,-6),(-2,8)]):
                    add_box('B_pDX_B_skylight_%d'%k,(cx+ox,cy+oy,b['height']+2.3),
                            (9,7,1.4),M['glass2'],build_col,parent)
            # v40.2: 两座整体抬到约 2.4m 高台——不再像直接落在平地上；
            # 台阶广场顶面已做到 2.45m，正好接到高台。高台不父级化，保持在地面标高。
            add_prism('B_%s_podium'%name,pts,2.4,M['gate_stone'],build_col)
            parent.location.z = 2.4
        elif b['kind']=='innovation':
            bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
            crown=[(cx+(x-cx)*0.74, cy+(y-cy)*0.74) for x,y in pts]
            add_prism('B_%s_crown'%name,crown,7.5,M['glass_stripe'],build_col,z0=b['height']).parent=parent
            add_box('B_%s_lobby'%name,(cx,min(ys)-4,8),(bx*0.6,7,13),M['glass2'],build_col,parent)
        elif b['kind']=='gate':
            if name=='pGateS':
                # v35 南门：严格按 south_gate.jpg 实景布局复原
                # 实景：两侧深灰粗石梯形门柱(顶有圆孔)夹着完全敞开的行车道(可直视图书馆)；
                # 刻校名的浅色矮石碑是【独立石碑】，立在大门外【侧】椭圆形草坪花坛中央，
                # 车流从石碑两侧绕行——绝不横跨门口堵住车道。
                bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2   # bx=23
                # --- 两侧梯形门柱（保留）：底 8m 宽, 顶 13m 宽, 高 13m ---
                for s in (-1,1):
                    col_x = cx + s*(bx-7.0)   # 门柱中心靠外 ±16
                    base=[(col_x-4.0,cy-3.5),(col_x+4.0,cy-3.5),
                          (col_x+4.0,cy+3.5),(col_x-4.0,cy+3.5)]
                    top =[(col_x-6.5,cy-4.5),(col_x+6.5,cy-4.5),
                          (col_x+6.5,cy+4.5),(col_x-6.5,cy+4.5)]
                    add_prism('B_pGateS_tower_low_%d'%s, base, 7.0, M['gate_dark'], build_col, z0=0)
                    add_prism('B_pGateS_tower_top_%d'%s, top, 6.0, M['gate_dark'], build_col, z0=7.0)
                    # 顶部圆形镂空：实景是深灰石柱正面开一个圆孔(如铜钱)，非平放圆盘。
                    # 朝南(朝相机)的竖直面上贴浅色石框 + 深色圆孔。
                    frame=add_box('B_pGateS_topframe_%d'%s,(col_x,cy-4.6,12.6),(7.0,0.5,4.2),M['gate_light'],build_col,parent)
                    hole=add_cyl('B_pGateS_roundhole_%d'%s,(col_x,cy-4.9,12.6),1.6,0.5,M['gate_dark'],build_col,parent=parent)
                    hole.rotation_euler[0]=math.pi/2   # 圆柱轴由 z 转到 y，圆面朝南(相机)
                    add_box('B_pGateS_window_%d'%s,(col_x-s*3.0,cy,5.0),(0.4,3.0,6.0),M['glass_stripe'],build_col,parent)
                # --- 门外椭圆形草坪花坛 ---
                # GLB y 越小=越靠校园外侧(南)/越靠路面；v36 按用户要求把花坛+石碑
                # 整体再往路前移：中心从 cy-13 前移到 cy-28，石碑始终在花坛正中。
                fy = cy - 28.0
                rx, ry = 13.0, 4.6
                bed=[(cx+rx*math.cos(2*math.pi*k/24), fy+ry*math.sin(2*math.pi*k/24)) for k in range(24)]
                add_prism('B_pGateS_flowerbed', bed, 0.25, M['court'], build_col, z0=0.04)
                # 花坛浅色石质路缘（大一圈的环）
                orx,ory=rx+0.9,ry+0.9
                outer=[(cx+orx*math.cos(2*math.pi*k/24), fy+ory*math.sin(2*math.pi*k/24)) for k in range(24)]
                add_prism_ring('B_pGateS_bedkerb', outer, bed, 0.28, M['gate_light'], build_col, z0=0.02)
                # --- 独立校名石碑：花坛中央, 浅石深字, 高约 3.5m ---
                add_box('B_pGateS_stele',(cx,fy,1.75),(17.0,1.2,3.5),M['gate_sign'],build_col,parent)
                add_box('B_pGateS_stelecap',(cx,fy,3.6),(17.6,1.5,0.3),M['gate_light'],build_col,parent)
                add_box('B_pGateS_stelebase',(cx,fy,0.42),(18.2,1.8,0.45),M['gate_light'],build_col,parent)
            else:
                # 校门：两侧门柱 + 横梁门楼 + 顶檐（其余门可辨识）
                bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
                for s in (-1,1):
                    add_box('B_%s_pier_%d'%(name,s),(cx+s*bx*0.62,cy,5.5),(4.5,5.0,11),M['gate_stone'],build_col,parent)
                add_box('B_%s_beam'%name,(cx,cy,10.5),(bx*1.45,4.0,2.2),M['gate_stone'],build_col,parent)
                add_box('B_%s_cap'%name,(cx,cy,12.2),(bx*1.6,5.2,1.1),M['roof_blue'],build_col,parent)
        elif b['kind']=='commercial':
            # 商业街：低层商铺 + 连续骑楼雨棚 + 招牌色带
            ey=min(ys); bx=(max(xs)-min(xs))/2
            add_box('B_%s_arcade'%name,(cx,ey-3.0,4.2),(bx*1.9,5.0,0.7),M['trim'],build_col,parent)
            for k in range(-3,4):
                add_cyl('B_%s_col_%d'%(name,k),(cx+k*bx*0.28,ey-5.0,2.1),0.35,4.2,M['trim'],build_col,parent=parent)
            add_prism('B_%s_sign'%name,pts,1.4,M['shop_warm'],build_col,z0=b['height']-1.4).parent=parent
        elif b['kind']=='gym':
            # 体育训练馆：大跨度拱形屋顶（蓝色）
            bx,by=(max(xs)-min(xs))/2,(max(ys)-min(ys))/2
            add_frustum('B_%s_gymroof'%name,cx,cy,bx,by,bx*0.9,by*0.78,
                        b['height'],b['height']+5.0,M['roof_blue'],build_col).parent=parent
        if b['kind']!='gate':   # v34: 校门不加通用屋顶设备/女儿墙
            add_roof_details(name,pts,b,build_col,parent)

# ---------- landscape ----------
site_parent=empty('GRP_landscape',site_col)
lx,ly=0,0

# v22 立体植被：卫星图地面树冠是俯视贴图，斜视角下显得平。
# 用 scripts/make_vegetation.py 从真实卫星影像绿区检测的树位，批量生成树干+树冠，
# 让斜视角有真实树林层次。用合并网格避免上千次 bpy.ops。
VEG_PATH = os.path.join(OUT, 'vegetation.json')
if os.path.exists(VEG_PATH):
    _veg = json.load(open(VEG_PATH, encoding='utf-8'))['trees']
    # 三种自然绿的树冠材质（按卫星明度分深浅）+ 树干
    _crown_mats = [
        mat('crown_dark', (0.16, 0.34, 0.17), rough=.95),
        mat('crown_mid',  (0.24, 0.45, 0.22), rough=.95),
        mat('crown_light',(0.34, 0.54, 0.28), rough=.95),
    ]
    _trunk_mat = mat('trunk_v22', (0.32, 0.24, 0.17), rough=1.0)

    # 手工构建：每棵树 = 树干(6边柱) + 树冠(8边锥/球组合)，按树高分 3 档材质
    tverts, tfaces, tslots = [], [], []
    slotmap = {}
    def _slot(m):
        k = m.name
        if k not in slotmap:
            slotmap[k] = len(tslots); tslots.append(m)
        return slotmap[k]
    def _add_cyl(cx, cy, z0, r, h, mi, n=6):
        base = len(tverts)
        for k in range(n):
            a = 2 * math.pi * k / n
            tverts.append((cx + r*math.cos(a), cy + r*math.sin(a), z0))
            tverts.append((cx + r*math.cos(a), cy + r*math.sin(a), z0 + h))
        for k in range(n):
            j = (k+1) % n
            tfaces.append(((base+2*k, base+2*j, base+2*j+1, base+2*k+1), mi))
    def _add_cone(cx, cy, z0, r, h, mi, n=8):
        base = len(tverts)
        for k in range(n):
            a = 2 * math.pi * k / n
            tverts.append((cx + r*math.cos(a), cy + r*math.sin(a), z0))
        tip = len(tverts); tverts.append((cx, cy, z0 + h))
        for k in range(n):
            j = (k+1) % n
            tfaces.append(((base+k, base+j, tip), mi))
    def _add_sphere(cx, cy, cz, r, mi, n=8, rings=4):
        """低多边形球状树冠，比尖锥更接近阔叶树"""
        base = len(tverts)
        for ri in range(rings + 1):
            phi = math.pi * ri / rings
            y = math.cos(phi) * r
            rr = math.sin(phi) * r
            for k in range(n):
                a = 2 * math.pi * k / n
                tverts.append((cx + rr*math.cos(a), cy + rr*math.sin(a), cz + y))
        for ri in range(rings):
            for k in range(n):
                j = (k+1) % n
                a = base + ri*n + k; b = base + ri*n + j
                c = base + (ri+1)*n + j; d = base + (ri+1)*n + k
                tfaces.append(((a,b,c,d), mi))

    for i, t in enumerate(_veg):
        x, y, h, r = t['x'], t['y'], t['h'], t['r']
        rng = random.Random(t.get('seed', i))
        _add_cyl(x, y, 0, r*0.13, h*0.45, _slot(_trunk_mat), n=6)
        # 球状树冠 + 顶部小锥，深浅按树高+随机，形态更接近真实阔叶树
        ci = 0 if h > 12 else (1 if h > 9 else 2)
        ci = min(2, max(0, ci + (1 if rng.random() < .3 else 0)))
        _add_sphere(x, y, h*0.72, r, _slot(_crown_mats[ci]), n=8, rings=4)
        _add_cone(x, y, h*0.92, r*0.55, h*0.30, _slot(_crown_mats[max(0,ci-1)]), n=7)

    tmesh = bpy.data.meshes.new('SITE_trees_mesh')
    tmesh.from_pydata(tverts, [], [f[0] for f in tfaces]); tmesh.update()
    for m in tslots: tmesh.materials.append(m)
    for poly, f in zip(tmesh.polygons, tfaces): poly.material_index = f[1]
    tobj = bpy.data.objects.new('SITE_trees', tmesh); site_col.objects.link(tobj)
    tobj.parent = site_parent
    print('vegetation trees:', len(_veg))
else:
    print('vegetation: no data, skip (run make_vegetation.py)')

# ---------- interiors (v5: full, room-divided, furnished, per-floor) ----------
class FloorBuilder:
    """Accumulate box/cylinder geometry into ONE mesh per floor with material slots.
    Avoids thousands of slow bpy.ops calls."""
    def __init__(self):
        self.verts=[]
        self.faces=[]      # (vertex_index_tuple, material_index)
        self.slots=[]
        self.slotmap={}
    def _slot(self, mat):
        k=mat.name
        if k not in self.slotmap:
            self.slotmap[k]=len(self.slots); self.slots.append(mat)
        return self.slotmap[k]
    def box(self, loc, dims, mat, rot=0):
        cx,cy,cz=loc; sx,sy,sz=dims
        hx,hy,hz=sx/2,sy/2,sz/2
        ca,sa=math.cos(rot),math.sin(rot)
        base=len(self.verts)
        for x,y,z in [(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),
                      (-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)]:
            self.verts.append((cx+x*ca-y*sa, cy+x*sa+y*ca, cz+z))
        s=self._slot(mat)
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.faces.append((tuple(base+i for i in f), s))
    def cyl(self, loc, r, h, mat, verts=10):
        cx,cy,cz=loc; base=len(self.verts); n=verts
        for dz in (-h/2,h/2):
            for i in range(n):
                a=2*math.pi*i/n
                self.verts.append((cx+r*math.cos(a), cy+r*math.sin(a), cz+dz))
        s=self._slot(mat)
        for i in range(n):
            j=(i+1)%n
            self.faces.append(((base+i,base+j,base+n+j,base+n+i), s))
        self.faces.append((tuple(base+i for i in range(n-1,-1,-1)), s))
        self.faces.append((tuple(base+n+i for i in range(n)), s))
    def commit(self, name, col, parent):
        if not self.verts: return None
        mesh=bpy.data.meshes.new(name+'_m')
        mesh.from_pydata(self.verts, [], [f for f,_ in self.faces])
        mesh.update()
        for m in self.slots: mesh.materials.append(m)
        for poly,(f,mi) in zip(mesh.polygons,self.faces):
            poly.material_index=mi
        o=bpy.data.objects.new(name, mesh); col.objects.link(o); o.parent=parent
        return o

def build_interior(b):
    name=b['id']; pts=b['pts']; kind=b['kind']
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    cx,cy=b['x'],b['y']
    w=(max(xs)-min(xs))*0.86; d=(max(ys)-min(ys))*0.86
    floors=b['floors']; fh=4.0
    root=empty('INT_'+name, interior_col)
    for lv in range(floors):
        z=lv*fh
        fl = empty('FL_%s_%d'%(name,lv), interior_col); fl.parent=root
        fb=FloorBuilder()
        def B(n,loc,dims,m,parent=None): fb.box(loc,dims,m)
        def C(n,loc,r,dep,m,verts=10,parent=None): fb.cyl(loc,r,dep,m,verts)

        # floor slab only (NO ceiling - so furniture below is visible from above in cutaway)
        B('slab',(cx,cy,z),(w,d,0.3),M['floor'])
        # low cutaway walls (1.3m) so interior is visible from a 3/4 view
        for s,dy in [('N',d/2),('S',-d/2)]:
            B('wall%s'%s,(cx,cy+dy,z+0.65),(w,0.35,1.3),M['wallin'])
        for s,dx in [('W',-w/2),('E',w/2)]:
            B('wall%s'%s,(cx+dx,cy,z+0.65),(0.35,d,1.3),M['wallin'])
        # stairs + service core (east side)
        sx=cx+w*0.40
        B('stair',(sx,cy,z+1.0),(5,d*0.30,2.0),M['stair'])
        for st in range(5):
            B('stairstep_%d'%st,(sx-2+st,cy-d*0.08+st*0.1,z+0.3+st*0.35),(1,d*0.28,0.3),M['trim'])
        B('core',(cx+w*0.40,cy+d*0.32,z+fh/2),(5,4,fh-0.4),M['wallin'])

        if kind=='library':
            if lv==0:
                B('infodesk',(cx,cy+d*0.30,z+1.3),(w*0.30,2.2,2.6),M['wood'])
                for k in range(3):
                    C('lamp%d'%k,(cx-w*0.2+k*w*0.2,cy,z+2.2),0.5,0.25,M['light'])
            for r in range(2):
                for c in range(3):
                    bx=cx-w*0.34+c*w*0.20; by=cy-d*0.30+r*d*0.34
                    B('shelf_%d_%d'%(r,c),(bx,by,z+1.7),(0.9,d*0.22,3.4),M['shelf'])
                    B('books_%d_%d'%(r,c),(bx+0.5,by,z+1.7),(0.25,d*0.20,3.0),M['book'])
            for t in range(3):
                tx=cx-w*0.28+t*w*0.26; ty=cy+d*0.12
                B('rtable_%d'%t,(tx,ty,z+0.9),(6,2.2,0.18),M['desk'])
                for q in (-1,1):
                    B('rchair_%d_%d'%(t,q),(tx,ty+q*1.6,z+0.55),(1.4,1.2,1.1),M['chair'])
            B('atrium_rail',(cx,cy,z+0.75),(w*0.30,0.25,1.5),M['rail'])
        elif kind=='gym':
            B('court',(cx,cy,z+0.25),(w*0.72,d*0.62,0.1),M['court'])
            for kx in range(3):
                B('courtline_x%d'%kx,(cx-w*0.36+kx*w*0.24,cy,z+0.32),(0.25,d*0.62,0.05),M['courtline'])
            B('courtline_mid',(cx,cy,z+0.32),(w*0.72,0.25,0.05),M['courtline'])
            for s in (-1,1):
                B('bleacher_%d'%s,(cx,cy+s*d*0.36,z+0.9),(w*0.72,3.2,1.8),M['seat'])
                for r in range(3):
                    B('bleachstep_%d_%d'%(s,r),(cx,cy+s*d*0.34+s*r*0.6,z+0.5+r*0.5),(w*0.72,0.6,0.5),M['stair'])
            for k in range(4):
                C('hoopole_%d'%k,(cx-w*0.2+k*w*0.13,cy-d*0.28,z+1.6),0.12,3.2,M['rail'])
        elif kind=='canteen':
            for c in range(3):
                B('counter_%d'%c,(cx-w*0.28+c*w*0.28,cy-d*0.32,z+1.1),(w*0.22,1.8,2.2),M['counter'])
                B('food_%d'%c,(cx-w*0.28+c*w*0.28,cy-d*0.32,z+2.3),(w*0.20,1.6,0.3),M['wood'])
            for r in range(2):
                for c in range(4):
                    tx=cx-w*0.32+c*w*0.21; ty=cy-d*0.05+r*d*0.28
                    C('dtable_%d_%d'%(r,c),(tx,ty,z+0.9),1.7,0.16,M['wood'],verts=10)
                    for q in (-1,1):
                        B('dstool_%d_%d_%d'%(r,c,q),(tx+q*2.2,ty,z+0.55),(1.1,1.1,1.1),M['chair'])
        elif kind=='dorm':
            nrooms=4
            for rm in range(nrooms):
                rx=cx-w*0.36+rm*w*0.24
                B('rpart_%d'%rm,(rx+w*0.12,cy,z+fh/2),(0.25,d*0.85,fh-0.4),M['wallin'])
                for bb in range(2):
                    B('bed_%d_%d'%(rm,bb),(rx,cy-d*0.18+bb*d*0.30,z+0.7+bb*0.9),(3.6,2.0,0.9),M['bed'])
                B('desk_%d'%rm,(rx,cy+d*0.28,z+0.9),(3.4,1.5,0.18),M['desk'])
                B('chair_%d'%rm,(rx,cy+d*0.20,z+0.55),(1.2,1.2,1.1),M['chair'])
                B('wardrobe_%d'%rm,(rx+w*0.08,cy+d*0.34,z+1.2),(1.2,1.0,2.4),M['wardrobe'])
            B('bathroom',(cx+w*0.40,cy-d*0.28,z+fh/2),(4,d*0.22,fh-0.5),M['toilet'])
            for k in range(2):
                C('wash_%d'%k,(cx+w*0.40-1+k*2,cy+d*0.30,z+0.7),0.5,1.4,M['toilet'])
        elif kind=='office':
            for rm in range(3):
                rx=cx-w*0.30+rm*w*0.26
                B('opart_%d'%rm,(rx+w*0.13,cy,z+fh/2),(0.25,d*0.80,fh-0.4),M['glasswall'])
                for dk in range(2):
                    B('odesk_%d_%d'%(rm,dk),(rx,cy-d*0.15+dk*d*0.32,z+0.85),(3.2,1.6,0.16),M['desk'])
                    B('monitor_%d_%d'%(rm,dk),(rx,cy-d*0.15+dk*d*0.32,z+1.3),(1.4,0.12,0.9),M['computer'])
                    B('ochair_%d_%d'%(rm,dk),(rx,cy-d*0.15+dk*d*0.32+1.2,z+0.55),(1.2,1.2,1.0),M['chair'])
            B('meeting',(cx+w*0.32,cy,z+0.9),(w*0.18,d*0.30,0.18),M['desk'])
        else:  # classroom / lab
            is_lab=(kind=='lab')
            B('blackboard',(cx,cy-d*0.42,z+1.8),(w*0.55,0.15,2.6),M['blackboard'])
            B('teacher',(cx,cy-d*0.32,z+0.9),(w*0.20,1.4,0.18),M['teacherdesk'])
            for r in range(3):
                for c in range(5):
                    dx=cx-w*0.36+c*w*0.18; dy=cy-d*0.10+r*d*0.20
                    if is_lab:
                        B('labbench_%d_%d'%(r,c),(dx,dy,z+0.95),(3.0,1.4,0.20),M['labbench'])
                        B('sink_%d_%d'%(r,c),(dx,dy-0.4,z+1.08),(0.8,0.5,0.1),M['counter'])
                    else:
                        B('desk_%d_%d'%(r,c),(dx,dy,z+0.85),(2.6,1.3,0.16),M['desk'])
                        B('chair_%d_%d'%(r,c),(dx,dy+1.0,z+0.5),(1.1,1.0,1.0),M['chair'])
            for k in range(3):
                B('light_%d'%k,(cx-w*0.25+k*w*0.25,cy,z+fh-0.35),(3.2,0.8,0.12),M['light'])

        fb.commit('IN_%s_L%d_all'%(name,lv), interior_col, fl)
    return root

for b in BUILDINGS:
    if b['id'] in INTERIOR_IDS: build_interior(b)

# ---------- camera / save / export ----------
bpy.ops.object.camera_add(location=(-500,-650,520),rotation=(math.radians(55),0,math.radians(-38)))
scene.camera=bpy.context.object
world=bpy.data.worlds.new('W'); scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.7,.8,.9,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'HUEL_Zhengdong_Campus.blend'))

def export_sel(path,pred):
    bpy.ops.object.select_all(action='DESELECT')
    for o in scene.objects:
        if pred(o.name): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,
        export_apply=False,export_yup=True,export_materials='EXPORT',export_extras=True,
        export_cameras=False,export_lights=False,export_normals=True,export_texcoords=True)

export_sel(os.path.join(OUT,'campus_exterior.glb'),
           lambda n: n.startswith(('B_','SITE_','GRP_')))
export_sel(os.path.join(OUT,'campus_interiors.glb'),
           lambda n: n.startswith(('INT_','FL_','IN_')))

# ---------- metadata ----------
# 网页数据不再由本脚本覆盖：它由 scripts/make_web_data.py v21 合并生成，
# 其中含 verify/tags、hasInterior/floorH 等网页侧字段。这里只输出一份渲染用元数据。
meta=[]
for b in BUILDINGS:
    lat,lon=xy_to_ll(b['x'],b['y'])
    meta.append(dict(id=b['id'],name=b['name'],kind=b['kind'],
        lat=round(lat,6),lon=round(lon,6),x=round(b['x'],2),y=round(b['y'],2),
        z=round(b['height']/2,2),height=b['height'],floors=b['floors'],
        floorH=4.0, pts=[[round(p[0],1),round(p[1],1)] for p in b['pts']],
        desc=b['desc'],interior=b['interior'],hasInterior=b['id'] in INTERIOR_IDS))
with open(os.path.join(OUT,'buildings_render_meta.json'),'w',encoding='utf-8') as f:
    json.dump(dict(campus=dict(name='河南财经政法大学（郑东校区）',lat0=LAT0,lon0=LON0,
        address='河南省郑州市金水东路180号'), buildings=meta),f,ensure_ascii=False,indent=2)
print('DONE',len(BUILDINGS),'RES',RES17,RES16)
print('网页数据请用: python scripts/make_web_data.py v21')
