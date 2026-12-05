from PIL import Image
import numpy as np
from scipy import ndimage

im = Image.open('web/plan_ground.jpg').convert('RGB')
a = np.asarray(im).astype(int)
H, W = a.shape[:2]

# 平面图配准: world_x=(px-562)*1.09, world_y=(1214-py)*1.09
LIB_PX, LIB_PY, MPP = 562, 1214, 1.09
def p2w(px, py):
    return (px-LIB_PX)*MPP, (LIB_PY-py)*MPP

# 图书馆北侧 50~700m
y_top = int(LIB_PY - 700/MPP)   # py for 700m north = 572
y_bot = int(LIB_PY - 50/MPP)    # py for 50m north = 1123
x_left = int(LIB_PX - 300/MPP)  # 300m west = 280
x_right = int(LIB_PX + 300/MPP) # 300m east = 844

print('search: px[%d,%d] py[%d,%d]' % (x_left, x_right, y_top, y_bot))
reg = a[y_top:y_bot, x_left:x_right]
r,g,b = reg[:,:,0], reg[:,:,1], reg[:,:,2]
grayish = (np.abs(r-g)<35)&(np.abs(g-b)<35)&(r<130)

lab, n = ndimage.label(grayish)
print('components:', n)

cands = []
for i in range(1, n+1):
    ys, xs = np.where(lab==i)
    if len(ys) < 15 or len(ys) > 1200: continue
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h > 60 or w > 300: continue
    aspect = min(h,w)/max(h,w)
    if aspect < 0.2: continue
    wx, wy = p2w(x_left+xs.min()+w/2, y_top+ys.min()+h/2)
    if wy < 50 or wy > 700: continue
    cands.append((wy, wx, len(ys), h, w))

cands.sort()
print('\ntext blobs (world_y, world_x, n, h, w):')
for wy, wx, n, h, w in cands[:40]:
    print('  y=%6.0f x=%6.0f  n=%3d  h=%2d w=%2d' % (wy, wx, n, h, w))
