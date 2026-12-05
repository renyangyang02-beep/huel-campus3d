from PIL import Image
import numpy as np

# 卫星图：图书馆北侧 y=200~450, x=-250~250 的建筑分布
im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
SX_sat = W / 1100.0; SY_sat = H / 1220.0
LIB_PX, LIB_PY, MPP = 562, 1214, 1.09

def sat_px(x, y):
    return int((x/MPP + LIB_PX) * SX_sat), int((LIB_PY - y/MPP) * SY_sat)

# 裁剪图书馆北侧 200~450m
x0, y0 = sat_px(-250, 450)
x1, y1 = sat_px(250, 200)
crop = im.crop((x0, y0, x1, y1))
crop.save('output/sat_north_of_lib.jpg')
print('sat crop saved: %dx%d' % (x1-x0, y1-y0))

# 平面图：同区域
im2 = Image.open('web/plan_ground.jpg').convert('RGB')
a2 = np.asarray(im2).astype(int)
px0 = int((-250/MPP + LIB_PX))
py0 = int(LIB_PY - 450/MPP)
px1 = int((250/MPP + LIB_PX))
py1 = int(LIB_PY - 200/MPP)
crop2 = im2.crop((px0, py0, px1, py1))
crop2.save('output/plan_north_of_lib.jpg')
print('plan crop saved: %dx%d' % (px1-px0, py1-py0))

# 在卫星图中找建筑（白色屋顶），标注位置
reg = a[y0:y1, x0:x1]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
bright = (r>140)&(g>140)&(b>130)&(np.abs(r-g)<40)&(np.abs(g-b)<40)

from scipy import ndimage
lab, n = ndimage.label(bright)
print('\nbuildings in crop (world_y, world_x, w_m, h_m):')
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 300: continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 20 or w < 20: continue
    wx = (x0+xs.min()+w/2)/SX_sat
    wy = LIB_PY - (y0+ys.min()+h/2)/SY_sat
    ww = w*MPP/SX_sat; hh = h*MPP/SY_sat
    print('  y=%6.0f x=%6.0f  %2dm x %2dm  px=%d' % (wy, wx, ww, hh, len(ys)))
