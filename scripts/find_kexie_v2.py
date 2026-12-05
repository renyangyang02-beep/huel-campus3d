from PIL import Image
import numpy as np
from scipy import ndimage

# 1. 卫星图找图书馆北侧建筑
im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
print('sat size:', W, H)

# 卫星图配准 (与 plan_ground 同比例): LIB_PX=562, LIB_PY=1214, MPP=1.09
# 但卫星图尺寸不同，需要缩放
# 检查卫星图与平面图的对应关系
# plan 1100x1220 -> sat WxH
SX_sat = W / 1100.0
SY_sat = H / 1220.0

LIB_PX, LIB_PY, MPP = 562, 1214, 1.09

def sat_p2w(px, py):
    # sat pixel -> plan pixel -> world
    plan_px = px / SX_sat
    plan_py = py / SY_sat
    return (plan_px - LIB_PX) * MPP, (LIB_PY - plan_py) * MPP

# 图书馆北侧 100~500m 找建筑（白色/浅色屋顶）
y_top = int((LIB_PY - 500/MPP) * SY_sat)
y_bot = int((LIB_PY - 100/MPP) * SY_sat)
x_left = int((LIB_PX - 250/MPP) * SX_sat)
x_right = int((LIB_PX + 250/MPP) * SX_sat)

reg = a[y_top:y_bot, x_left:x_right]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
# 建筑屋顶：偏白/偏灰，亮度较高
bright = (r>140)&(g>140)&(b>130)&(np.abs(r-g)<40)&(np.abs(g-b)<40)

lab, n = ndimage.label(bright)
print('bright components north of library:', n)

bldgs = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 200: continue  # 建筑至少 200 像素
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 15 or w < 15: continue
    wx, wy = sat_p2w(x_left+xs.min()+w/2, y_top+ys.min()+h/2)
    bldgs.append((wy, wx, len(ys), int(w*MPP/SX_sat), int(h*MPP/SY_sat)))

bldgs.sort()
print('\nbuildings north of library (y, x, px, w_m, h_m):')
for wy, wx, n, wm, hm in bldgs[:25]:
    print('  y=%6.0f x=%6.0f  px=%4d  %2dm x %2dm' % (wy, wx, n, wm, hm))

# 2. 平面图文字：在图书馆北侧找较宽的灰黑文字簇
print('\n=== plan map text clusters ===')
im2 = Image.open('web/plan_ground.jpg').convert('RGB')
a2 = np.asarray(im2).astype(int)

y_top2 = int(LIB_PY - 500/MPP)
y_bot2 = int(LIB_PY - 100/MPP)
x_left2 = int(LIB_PX - 250/MPP)
x_right2 = int(LIB_PX + 250/MPP)

reg2 = a2[y_top2:y_bot2, x_left2:x_right2]
r2,g2,b2 = reg2[:,:,0], reg2[:,:,1], reg2[:,:,2]
grayish = (np.abs(r2-g2)<35)&(np.abs(g2-b2)<35)&(r2<130)

lab2, n2 = ndimage.label(grayish)
# 文字簇：多个小连通域聚在一起，整体宽高比 2~8
text_clusters = []
for i in range(1, n2+1):
    ys, xs = np.where(lab2==i)
    if len(ys) < 10 or len(ys) > 500: continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h > 40 or w > 200: continue
    aspect = w / max(h, 1)
    if aspect < 1.5: continue  # 文字簇应较宽
    wx, wy = (x_left2+xs.min()+w/2-LIB_PX)*MPP, (LIB_PY-y_top2-ys.min()-h/2)*MPP
    text_clusters.append((wy, wx, len(ys), w, h, aspect))

text_clusters.sort()
print('wide text clusters (y, x, n, w, h, aspect):')
for wy, wx, n, w, h, asp in text_clusters[:20]:
    print('  y=%6.0f x=%6.0f  n=%3d  w=%2d h=%2d  asp=%.1f' % (wy, wx, n, w, h, asp))
