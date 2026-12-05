from PIL import Image
import numpy as np
from scipy import ndimage

im = Image.open('web/ground_aerial_true.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]
SX_sat = W / 1100.0; SY_sat = H / 1220.0
LIB_PX, LIB_PY, MPP = 562, 1214, 1.09

def sat2world(px, py):
    plan_px = px / SX_sat
    plan_py = py / SY_sat
    return (plan_px - LIB_PX) * MPP, (LIB_PY - plan_py) * MPP

# 图书馆北侧 y=180~480, x=-280~280
x0, y0 = int(((-280/MPP + LIB_PX) * SX_sat)), int(((LIB_PY - 480/MPP) * SY_sat))
x1, y1 = int(((280/MPP + LIB_PX) * SX_sat)), int(((LIB_PY - 180/MPP) * SY_sat))

reg = a[y0:y1, x0:x1]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
bright = (r>140)&(g>140)&(b>130)&(np.abs(r-g)<40)&(np.abs(g-b)<40)

lab, n = ndimage.label(bright)
print('buildings in y=180~480, x=-280~280:')
bldgs = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 300: continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h < 20 or w < 20: continue
    wx, wy = sat2world(x0+xs.min()+w/2, y0+ys.min()+h/2)
    ww = w*MPP/SX_sat; hh = h*MPP/SY_sat
    bldgs.append((wy, wx, ww, hh, len(ys)))
    print('  y=%6.0f x=%6.0f  %2dm x %2dm  px=%d' % (wy, wx, ww, hh, len(ys)))

bldgs.sort()
# 按y分行显示
print('\n--- 按y排序 ---')
for wy, wx, ww, hh, n in bldgs:
    print('  y=%6.0f x=%6.0f  %2dm x %2dm' % (wy, wx, ww, hh))
